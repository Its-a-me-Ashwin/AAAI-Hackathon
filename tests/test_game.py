"""Run against a local Redis. Each client only touches disposable, random session keys."""
import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import httpx
from redis import ConnectionError

import app
from backend.deck import DECK
from backend.gpt import choose_story, generate_story


class GameTest(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        env = patch.dict(os.environ, OPENAI_API_KEY="")
        env.start()
        self.addCleanup(env.stop)

    def post(self, action="round", mode="single", **data):
        return self.client.post("/api/" + action, json=dict(mode=mode, **data))

    def session_key(self):
        return "fx:v1:" + self.client.get_cookie(app.COOKIE).value

    def test_anonymous_cookie_resume_and_reset(self):
        with patch.object(app, "SECURE", True):
            response = self.post()
        for flag in ["HttpOnly", "SameSite=Lax", "Secure", f"Max-Age={app.TTL}"]:
            self.assertIn(flag, response.headers["Set-Cookie"])
        self.assertNotIn("answer", response.json)
        self.assertNotIn("explanation", response.json)
        self.assertEqual(response.json, self.post().json)
        key = self.session_key()
        self.assertGreater(app.db.ttl(key), 0)
        self.assertEqual(self.post("reset").status_code, 204)
        self.assertIsNone(self.client.get_cookie(app.COOKIE))
        self.assertFalse(app.db.exists(key))
        self.assertNotEqual(response.json["id"], self.post().json["id"])

    def test_two_modes_score_and_voice(self):
        with patch("app.secrets.randbelow", return_value=1):
            first = self.post().json
            pair = self.post(mode="pair").json
        self.assertEqual(len(first["claims"]), 1)
        self.assertEqual(len(pair["claims"]), 2)
        self.assertNotEqual(first["brief"], pair["brief"])
        self.assertEqual(self.post().json, first)
        good = self.post("answer", id=first["id"], choice=1, heard=True).json
        self.assertEqual((good["score"], good["streak"]), (100, 1))
        self.assertTrue(good["explanation"])
        self.assertEqual(good, self.post().json)
        bad = self.post("answer", "pair", id=pair["id"], choice=0, answer=0).json
        self.assertEqual((bad["score"], bad["streak"], bad["attempts"]), (100, 0, 2))
        self.assertEqual(bad["answer"], 1)
        following = self.post(next=first["id"]).json
        self.assertNotEqual(following["voice"], first["voice"])
        self.assertEqual(self.post(next=first["id"]).status_code, 409)

    def test_unrecognized_session_and_expiry(self):
        self.client.set_cookie(app.COOKIE, "0" * 64)
        first = self.post().json
        self.assertNotEqual(self.client.get_cookie(app.COOKIE).value, "0" * 64)
        app.db.delete(self.session_key())
        self.assertEqual(self.post("answer", id=first["id"], choice=0).status_code, 409)
        self.assertNotEqual(first["id"], self.post().json["id"])

    def test_replay_and_foreign_round(self):
        first = self.post().json
        other = app.app.test_client()
        other.post("/api/round", json={"mode": "single"})
        payload = dict(mode="single", id=first["id"], choice=1)
        self.assertEqual(other.post("/api/answer", json=payload).status_code, 409)
        self.assertEqual(self.post(next=first["id"]).status_code, 409)
        sid = self.client.get_cookie(app.COOKIE).value

        def submit(_):
            client = app.app.test_client()
            client.set_cookie(app.COOKIE, sid)
            return client.post("/api/answer", json=payload).status_code

        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertCountEqual(pool.map(submit, range(4)), [200, 409, 409, 409])
        self.assertEqual(self.post().json["attempts"], 1)

    def test_invalid_and_store_failure(self):
        self.assertEqual(self.post(mode="other").status_code, 400)
        self.assertEqual(self.client.post("/api/reset", data="{}").status_code, 400)
        first = self.post().json
        for choice in (True, 2, "1", None):
            self.assertEqual(self.post("answer", id=first["id"], choice=choice).status_code, 400)
        with patch.object(app.db, "ping", side_effect=ConnectionError("private details")):
            response = self.client.get("/healthz")
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("private", response.text)

    def test_deck_no_repeats(self):
        self.assertEqual(len(set(s.brief for s in DECK)), len(DECK))
        state = {"remaining": []}
        draws = [choose_story(None, state, "")[0] for _ in DECK]
        self.assertCountEqual(draws, DECK)
        self.assertIn(choose_story(None, state, "")[0], DECK)


class GeneratorTest(unittest.TestCase):
    @staticmethod
    def reply(data):
        return httpx.Response(200, request=httpx.Request("POST", "https://example.test"),
                              json={"choices": [{"finish_reason": "stop",
                                                 "message": {"content": json.dumps(data)}}]})

    @patch("backend.gpt.httpx.post")
    def test_structured_output(self, post):
        post.return_value = self.reply(DECK[0]._asdict())
        self.assertEqual(generate_story("City", "test"), DECK[0])
        self.assertTrue(post.call_args.kwargs["json"]["response_format"]["json_schema"]["strict"])
        for bad in ({}, {"brief": "x"}, dict(DECK[0]._asdict(), supported="  "),
                    dict(DECK[0]._asdict(), supported=DECK[0].misleading)):
            post.return_value = self.reply(bad)
            with self.assertRaises(ValueError):
                generate_story("City", "test")

    @patch.dict(os.environ, OPENAI_API_KEY="test", AI_REQUESTS_PER_HOUR="2")
    @patch("backend.gpt.httpx.post", side_effect=httpx.TimeoutException("timeout"))
    def test_timeout_and_budget(self, post):
        from unittest.mock import MagicMock
        db = MagicMock()
        pipe = db.pipeline.return_value.__enter__.return_value
        pipe.incr.return_value.expire.return_value.execute.side_effect = [(1, True), (3, True)]
        for _ in range(2):
            item, generated = choose_story(db, {"remaining": []}, "test")
            self.assertIn(item, DECK)
            self.assertFalse(generated)
        self.assertEqual(post.call_count, 1)
