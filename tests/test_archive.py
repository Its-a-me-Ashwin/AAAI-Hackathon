import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4

import app
from backend import archive


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        # Never clear or modify the real catalog in a shared test database.
        key = "fx:test:" + uuid4().hex
        self.enterContext(patch.object(archive, "KEY", key))
        self.addCleanup(app.db.delete, key)
        self.client = app.app.test_client()

    def post(self, mode="single", action="round", **data):
        response = self.client.post("/api/" + action, json=dict(mode=mode, archive=True, **data))
        self.assertEqual(response.status_code, 200)
        return response.json

    def test_concurrent_boot_and_repair(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            inserted = list(pool.map(archive.seed_archive, [app.db] * 4))
        self.assertEqual(sum(inserted), 54)
        self.assertEqual(app.db.hlen(archive.KEY), 54)
        self.assertEqual(app.db.ttl(archive.KEY), -1)
        app.db.hset(archive.KEY, "0", "preserve existing content")
        app.db.hdel(archive.KEY, "3")
        self.assertEqual(archive.seed_archive(app.db), 1)
        self.assertEqual(app.db.hget(archive.KEY, "0"), "preserve existing content")
        self.assertEqual(archive.seed_archive(app.db), 0)

    def test_reseed_after_loss_and_reset(self):
        first = self.post()
        answer = self.post(action="answer", id=first["id"], choice=0)
        app.db.delete(archive.KEY)
        self.assertEqual(self.client.get("/healthz").status_code, 200)
        self.assertEqual(app.db.hlen(archive.KEY), 54)
        self.assertEqual(self.post(), answer)
        app.db.delete(archive.KEY)
        self.post(next=first["id"])
        self.assertEqual(app.db.hlen(archive.KEY), 54)
        self.assertEqual(self.client.post("/api/reset", json={}).status_code, 204)
        self.assertEqual(app.db.hlen(archive.KEY), 54)

    @patch.dict(os.environ, OPENAI_API_KEY="test")
    @patch("backend.gpt.httpx.post", side_effect=AssertionError("Archive should not call OpenAI"))
    def test_complete_decks_and_grading(self, _):
        rows = [json.loads(raw) for raw in archive.ROWS]
        for mode, count in [("pair", 46), ("single", 54)]:
            seen = set()
            data = {}
            for _ in range(count):
                item = self.post(mode, **data)
                self.assertTrue(item["archive"])
                self.assertNotIn("answer", item)
                self.assertNotIn("explanation", item)
                claims = item["claims"]
                self.assertTrue(all(text.strip() for text in claims))
                self.assertEqual(len(claims), 2 if mode == "pair" else 1)
                index = next(i for i, row in enumerate(rows) if claims[0] in row.values())
                self.assertNotIn(index, seen)
                seen.add(index)
                row = rows[index]
                if mode == "pair":
                    self.assertCountEqual(claims, [row["real_summary"], row["fake_summary"]])
                    choice = claims.index(row["fake_summary"])
                else:
                    choice = int(claims[0] == row.get("fake_summary"))
                result = self.post(mode, "answer", id=item["id"], choice=choice)
                self.assertEqual(result["answer"], choice)
                self.assertTrue(result["explanation"])
                self.assertEqual(result["score"], item["score"] + 100)
                data = {"next": item["id"]}
            self.assertTrue(self.post(mode, **data)["claims"])

    def test_switching_decks_preserves_both_rounds(self):
        practice = self.client.post("/api/round", json={"mode": "single"}).json
        original = self.post()
        self.assertNotEqual(original["id"], practice["id"])
        self.assertEqual(self.client.post("/api/round", json={"mode": "single"}).json, practice)
        self.assertEqual(self.post(), original)
