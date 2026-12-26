"""Rank speech settings using the original hackathon's UCB-inspired score."""
import math

ACCENTS = ["en-US", "en-GB", "en-IN", "en-AU", "en-CA"]
SETTINGS = [(0.9, 1.2), (1.0, 1.0), (1.1, 0.9), (1.2, 0.8)]


def select_next_accent_and_convincingness(tags):
    total = 1 + sum(entry["attempts"] for entry in tags.values())

    def rank(option):
        entry = tags.get(option, {})
        attempts = entry.get("attempts", 0)
        if not attempts:
            return math.inf
        return entry["weight"] / attempts + 2 * math.sqrt(math.log(total) / attempts)

    options = ((lang, rate, pitch) for lang in ACCENTS for rate, pitch in SETTINGS)
    lang, rate, pitch = max(options, key=lambda item: rank(f"{item[0]}_{item[1]}_{item[2]}"))
    return lang, {"rate": rate, "pitch": pitch}


def update_tags(tags, accent, settings, was_tricked):
    key = f"{accent}_{settings['rate']}_{settings['pitch']}"
    entry = tags.setdefault(key, {"attempts": 0, "weight": 0})
    entry["attempts"] += 1
    entry["weight"] = max(0, entry["weight"] + (1 if was_tricked else -0.5))
