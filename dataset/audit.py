"""Read-only structural audit of the two February exports. No API or database access."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).parent


def read(name):
    with (ROOT / name).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


if __name__ == "__main__":
    records = read("mongoDump_formatted_02_20_2025.JSONL")
    prepared = read("mongoDump_formatted_02_20_2025_prepared.jsonl")
    counts = Counter()
    pairs = []
    for row, copy in zip(records, prepared, strict=True):
        if copy["completion"] != row["completion"] or copy["prompt"] != row["prompt"] + " ->":
            raise ValueError("Prepared export differs beyond the prompt suffix")
        data = json.loads(row["completion"])
        real = bool(data["real_summary"].strip())
        fake = bool(data["fake_summary"].strip())
        if real and fake:
            pairs.append((len(data["real_summary"].split()), len(data["fake_summary"].split())))
        counts[{(True, True): "both", (False, True): "misleading only",
                (True, False): "real only", (False, False): "neither"}[real, fake]] += 1
        counts["with explanation"] += bool(data["explanation"].strip())
    print(f"{len(records)} matching rows. Field availability: {dict(counts)}")
    print("Median words per individual report in complete pairs:",
          median(length for pair in pairs for length in pair))
    print("Median combined words per complete pair:", median(map(sum, pairs)))
