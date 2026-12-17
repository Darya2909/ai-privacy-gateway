"""Independent, local validation and first-pass audit of synthetic fixtures."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from audit95 import update, redact_spans
from corpus import corpus, annotated, train_data
from deepseek_eval import samples
from local_ner import LocalMasker
from verify_context95 import passes

TAGS = set(
    "NAME INITIAL PHONE EMAIL HANDLE ADDRESS DOC BANK DATE HEALTH INDIRECT IP URL OTHER".split()
)
FREEZE = Path("results/precision95_freeze.json")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def normalize(s):
    return re.sub(r"[^\w]+", "", s.casefold().replace("ё", "е"))


def template(s, spans):
    for a, b, t in reversed(spans):
        s = s[:a] + " " + t + " " + s[b:]
    return normalize(s)


def validate(keys="fgh"):
    seen, templates, people = set(), set(), set()

    def remember(s, sp):
        seen.add(normalize(s))
        templates.add(template(s, sp))
        people.update(
            normalize(s[a:b]) for a, b, t in sp if t == "NAME" and " " in s[a:b]
        )

    for split in ("train", "test"):
        for s, sp in corpus(split, ignore_case=True):
            remember(s, sp)
    for s, sp in train_data()[6000:]:
        remember(s, sp)
    for f in Path(".").glob("*95.txt"):
        for line in f.read_text(encoding="utf8").splitlines():
            remember(*annotated(line))
    for k in {"fgh":"abcde", "ijk":"abcdefgh", "lmn":"abcdefghijk"}[keys]:
        for row in samples(k):
            remember(*row)

    report = {}
    for key in keys:
        rows = list(samples(key))
        counts = Counter()
        for i, (s, sp) in enumerate(rows, 1):
            counts.update(
                texts=1,
                positive=int(bool(sp)),
                duplicates=int(normalize(s) in seen),
                repeated_templates=int(template(s, sp) in templates),
            )
            if keys == "lmn":
                counts.update(multiple=int(len(sp)>1))
                outside = list(s)
                for a,b,_ in sp:
                    outside[a:b] = " " * (b-a)
                if re.search(r"@[\w.-]+|https?://|\+7(?:[ ()-]*\d){10}", "".join(outside)):
                    raise ValueError(f"{key} line {i}: check unlabelled contact")
            for a, b, t in sp:
                v = s[a:b]
                if not v.strip() or t not in TAGS or v != v.strip():
                    raise ValueError(f"{key} line {i}: invalid annotation")
                if t == "NAME" and " " in v:
                    counts.update(
                        full_names=1, repeated_names=int(normalize(v) in people)
                    )
                if t == "EMAIL" and "@" not in v:
                    raise ValueError(f"{key} line {i}: malformed email")
            remember(s, sp)
        if keys == "lmn" and (counts["duplicates"] or counts["texts"] != 80 or counts["positive"] != 70):
            raise ValueError(f"{key}: {counts}")
        report[key] = dict(
            validation=counts, sha256=digest(f"fixtures/deepseek_{key}.txt")
        )
    return report


def run(first=False, check=False, keys="fgh", regression=False):
    if first and regression:
        raise ValueError("A regression cannot be a first evaluation")
    report = validate(keys)
    print(report, flush=True)
    if check:
        return True
    if (keys == "lmn" and not regression) or first:
        if keys not in ("ijk","lmn"):
            raise ValueError("First round already recorded")
        manifest = Path("results/robust95_freeze.json") if keys == "lmn" else FREEZE
        for path, expected in json.loads(manifest.read_text(encoding="utf8")).items():
            if digest(path) != expected:
                raise ValueError(f"Freeze mismatch for {path}")
    dest = Path("results/blind95_first.json" if first else "results/blind95.json")
    if keys == "ijk":
        dest = Path(
            "results/independent95_first.json"
            if first
            else "results/independent95.json"
        )
    if keys == "lmn":
        original = Path("results/robust95_first.json")
        dest = original if first else Path("results/robust95_repeat.json")
        if not first:
            prior = json.loads(original.read_text())
            if any(report[k]["sha256"] != prior[k]["sha256"] for k in keys):
                raise ValueError("Changed independent fixtures")
    if regression:
        dest = Path(f"results/regression_{keys}.json")
    if first and dest.exists():
        raise FileExistsError(dest)
    masker = LocalMasker()
    for key, entry in report.items():
        stats = defaultdict(Counter)
        for s, sp in samples(key):
            update(stats, s, sp, redact_spans(masker, s))
        c = stats["total"]
        entry.update(
            stats=stats, passed=passes(c) and not entry["validation"]["duplicates"]
        )
        print(key, entry["passed"], c, flush=True)
    with dest.open("x" if first else "w", encoding="utf8") as f:
        json.dump(report, f, indent=2)
    return all(x["passed"] for x in report.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--keys", choices=["fgh", "ijk","lmn"], default="fgh")
    parser.add_argument("--first", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--regression", action="store_true")
    raise SystemExit(0 if run(**vars(parser.parse_args())) else 1)
