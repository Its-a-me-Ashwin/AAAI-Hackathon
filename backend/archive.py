"""The original hackathon examples, separate from sessions and training exports."""
import json
import random
from pathlib import Path

from backend.deck import Story

# Keep positions stable. Bump the namespace if editing/reordering existing entries.
KEY = "fx:archive:v1"
NOTICE = "These AI-generated reports may contain false claims. Play against the original labels, which have not been independently verified."


def load_catalog():
    rows = json.loads(Path(__file__).with_name("archive.json").read_text(encoding="utf-8"))
    pairs = []
    for i, row in enumerate(rows):
        if set(row) == {"real_summary", "fake_summary", "explanation"}:
            pairs.append(i)
            if row["real_summary"].strip() == row["fake_summary"].strip():
                raise ValueError(f"Identical reports in archive row {i}")
        elif set(row) != {"true_story", "why_it_sounds_fake", "what_actually_happened"}:
            raise ValueError(f"Unknown archive format in row {i}")
        if not all(isinstance(value, str) and value.strip() for value in row.values()):
            raise ValueError(f"Empty archive field in row {i}")
    if not pairs:
        raise ValueError("Archive needs at least one pair")
    return [json.dumps(row, ensure_ascii=False) for row in rows], pairs


ROWS, PAIRS = load_catalog()


def seed_archive(db):
    """Atomically insert only missing rows, including on concurrent worker boots."""
    with db.pipeline(transaction=True) as pipe:
        for i, row in enumerate(ROWS):
            pipe.hsetnx(KEY, i, row)
        return sum(pipe.execute())


def ensure_archive(db):
    # The datastore can restart separately from the web service.
    if db.hlen(KEY) < len(ROWS):
        seed_archive(db)


def draw_archive(db, state, mode):
    decks = state.setdefault("archive_remaining", {})
    if not decks.get(mode):
        decks[mode] = PAIRS.copy() if mode == "pair" else list(range(len(ROWS)))
        random.shuffle(decks[mode])
    index = decks[mode].pop()
    raw = db.hget(KEY, index)
    if raw is None:  # Eviction between the availability check and the read.
        seed_archive(db)
        raw = db.hget(KEY, index)
    row = json.loads(raw)
    if "true_story" in row:
        return Story("2025 archive", NOTICE, row["true_story"], "",
                     row["why_it_sounds_fake"] + " " + row["what_actually_happened"])
    return Story("2025 archive", NOTICE, row["real_summary"], row["fake_summary"],
                 row["explanation"])
