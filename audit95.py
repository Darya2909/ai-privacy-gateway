import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from scores95 import validation, corpus, ROOT
from evaluate import covered


def format_of(v):
    if re.search(r"\d", v):
        return "digits-separated" if re.search(r"\s", v) else "digits-compact"
    if v.isupper():
        return "upper"
    if v.islower():
        return "lower"
    if all(w.istitle() for w in v.split() if w.isalpha()):
        return "title"
    return "mixed"


def update(stats, s, spans, pred):
    valid = {i for i, c in enumerate(s) if not c.isspace()}
    gold = covered(spans) & valid
    hits = covered(pred) & valid
    stats["total"].update(
        texts=1,
        positive_texts=int(bool(gold)),
        full_texts=int(bool(gold) and gold <= hits),
        clean_texts=int(not gold),
        clean_changed=int(not gold and bool(hits)),
        unmarked=len(valid - gold),
        extra=len(hits - gold),
        correct=len(gold & hits),
        masked=len(hits),
        gold=len(gold),
        extra_texts=int(bool(hits - gold)),
        extra_alnum=sum(s[i].isalnum() for i in hits - gold),
    )
    for a, b, t in spans:
        goal = set(range(a, b)) & valid
        if goal:
            status = "full" if goal <= hits else "partial" if goal & hits else "miss"
            for key in ["total", "type/" + t, "format/" + format_of(s[a:b])]:
                stats[key].update(["n", status])


def cached(split):
    data = validation() if split == "val" else corpus("test")
    with (ROOT / (split + "95.jsonl")).open() as f:
        for (s, sp), line in zip(data, f, strict=True):
            yield s, sp, json.loads(line)


def sweep():
    data = list(cached("val"))
    for threshold in [0.5, 0.1, 0.02, 0.005, 0.001, 0.0002, 0.00005, 0.00001]:
        stats = defaultdict(Counter)
        for s, sp, scores in data:
            update(stats, s, sp, [(a, b) for a, b, p in scores if p >= threshold])
        c = stats["total"]
        print(threshold, c["full"] / c["n"], c["correct"] / c["masked"], c)
        if threshold == 0.005:
            print({k: v["n"] - v["full"] for k, v in stats.items()})


def audit(split):
    from privacy95 import combine, directory

    known = directory()
    stats = defaultdict(Counter)
    strict = defaultdict(Counter)
    for s, sp, scores in cached(split):
        update(stats, s, sp, combine(s, scores, known))
        update(strict, s, sp, combine(s, scores, known, 0.005))
    c = stats["total"]
    if split == "test":
        assert (c["texts"], c["n"], c["gold"]) == (2839, 5601, 60224)
    print(split, c, c["full"] / c["n"], c["correct"] / c["masked"])
    stats["strict_threshold_005"] = strict["total"]
    Path(f"results/{split}95.json").write_text(
        json.dumps(stats, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    sweep()
    audit("val")
    audit("test")


def redact_spans(masker, s):
    """Measure the actual preview by reconstructing offsets from its local vault."""
    masked, values = masker.redact(s)
    if values.restore(masked) != s:
        raise ValueError("Redaction round trip failed")
    spans = []
    pos = end = 0
    for m in re.finditer(r"\[PII_\d+\]", masked):
        pos += m.start() - end
        stop = pos + len(values.restore(m[0]))
        spans.append((pos, stop))
        pos, end = stop, m.end()
    return spans
