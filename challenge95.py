"""Additional post-freeze examples for measuring generalization."""

from pathlib import Path
import json
from collections import Counter, defaultdict
from audit95 import update
from corpus import annotated, corpus
from privacy95 import detector95


if __name__ == "__main__":
    predict = detector95()
    stats = defaultdict(Counter)
    seen = {s for split in ("train", "test") for s, _ in corpus(split)}
    for line in Path("challenge95.txt").read_text(encoding="utf8").splitlines():
        s, spans = annotated(line)
        assert s not in seen
        update(stats, s, spans, predict(s))
    Path("results/challenge95.json").write_text(
        json.dumps(stats, indent=2), encoding="utf8"
    )
    print(stats["total"])
