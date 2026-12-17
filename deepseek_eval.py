"""Evaluate external synthetic fixtures locally. No network or execution of fixture content."""

import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter, defaultdict
from audit95 import update
from corpus import annotated, corpus
from evaluate import covered
from privacy95 import combine, directory
from scores95 import scorer
from verify_context95 import passes


def samples(key):
    path = Path("fixtures", f"deepseek_{key}.txt")
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        s, sp = annotated(line)
        if not s.strip() or "{" in s or "}" in s or len(s) > 1500:
            raise ValueError(f"{key} line {number}: invalid fixture")
        yield s, sp


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("keys", nargs="+", choices=list("abcde"))
    parser.add_argument("--errors", action="store_true")
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args(argv)
    known = directory()
    predict = None
    seen = {s for split in ("train", "test") for s, _ in corpus(split)}
    for f in Path(".").glob("*95.txt"):
        seen.update(
            annotated(line)[0] for line in f.read_text(encoding="utf8").splitlines()
        )
    ok = True
    for key in args.keys:
        rows = list(samples(key))
        digest = hashlib.sha256(
            json.dumps(rows, ensure_ascii=False).encode()
        ).hexdigest()
        cache = Path("assets", f"ds_{digest}.json")
        if not cache.exists():
            if predict is None:
                predict = scorer()
            results = [list(predict(s)) for s, _ in rows]
            cache.write_text(json.dumps(results))
        stats = defaultdict(Counter)
        duplicates = 0
        for i, ((s, sp), scores) in enumerate(
            zip(rows, json.loads(cache.read_text()), strict=True), 1
        ):
            duplicates += int(s in seen)
            seen.add(s)
            hits = combine(
                s, scores, known, contextual=True, extended=not args.baseline
            )
            update(stats, s, sp, hits)
            if args.errors:
                marked = covered(hits)
                missed = [
                    (t, s[a:b])
                    for a, b, t in sp
                    if any(j not in marked and not s[j].isspace() for j in range(a, b))
                ]
                if missed:
                    print(key, i, missed)
        c = stats["total"]
        passed = (
            passes(c)
            and not duplicates
            and c["texts"] == 80
            and c["positive_texts"] == 70
        )
        print(key, passed, duplicates, c, flush=True)
        suffix = "_baseline" if args.baseline else ""
        Path("results", f"deepseek_{key}{suffix}.json").write_text(
            json.dumps(
                dict(sha256=digest, duplicates=duplicates, passed=passed, stats=stats),
                indent=2,
            )
        )
        ok = ok and passed
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
