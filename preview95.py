"""Run a local end-to-end benchmark through the actual preview and vault."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from audit95 import redact_spans, update
from corpus import corpus
from local_ner import LocalMasker
from verify_context95 import passes


def main():
    masker = LocalMasker()
    stats = defaultdict(Counter)
    for text, spans in corpus("test", ignore_case=True):
        update(stats, text, spans, redact_spans(masker, text))
    counts = stats["total"]
    if (counts["texts"], counts["n"]) != (2841, 5614):
        raise ValueError("Unexpected corpus size")
    print(counts)
    report = dict(stats=stats, passed=passes(counts))
    Path("results/preview95.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    return report["passed"]


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
