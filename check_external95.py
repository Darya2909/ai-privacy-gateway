"""Audit without returning any sample, prediction or identifier."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
from blind95 import normalize
from corpus import corpus, train_data, annotated
from deepseek_eval import samples
from external95 import rows, DEV, TEST

CONTACT = re.compile(r"[\w.+-]+\s*@\s*[\w-]+\s*\.\s*\w+|https?://|\+7(?:[ ()-]*\d){10}")


def signatures(s, spans, issues):
    parts = []
    pos = 0
    for a, b, _ in sorted(spans):
        if not (0 <= a < b <= len(s) and s[a:b].strip()):
            raise ValueError("Invalid span")
        if a < pos:
            issues["overlapping"] += 1
        parts.extend([s[pos:a], "§"])
        pos = max(b, pos)
    parts.append(s[pos:])
    outside = "".join(parts)
    issues["contact_outside"] += bool(CONTACT.search(outside))
    return normalize(s), normalize(outside.replace("§", "_")), {
        normalize(s[a:b]) for a,b,_ in spans if len(normalize(s[a:b])) >= 6
    }


def index(data, issues):
    texts, forms, values = set(), set(), set()
    for s, sp in data:
        text, form, vals = signatures(s, sp, issues)
        texts.add(text)
        forms.add(form)
        values.update(vals)
    return texts, forms, values


def previous():
    yield from train_data()[6000:]
    for path in Path().glob("*95.txt"):
        for line in path.read_text(encoding="utf8").splitlines():
            yield annotated(line)
    for k in "abcdefghijklmn":
        yield from samples(k)


def audit():
    refs = {}
    report = {}
    for split in ("train", "test"):
        refs[split] = index(corpus(split, ignore_case=True), Counter())
        with Path(f"assets/{split}/{split}.csv").open(encoding="utf-8-sig", newline="") as f:
            raw = [normalize(r["text"]) for r in csv.DictReader(f)]
        report[split] = dict(raw=len(raw), unavailable_for_templates=len(set(raw)-refs[split][0]))
        refs[split][0].update(raw)
    refs["previous"] = index(previous(), Counter())
    for key in (*DEV, *TEST):
        issues = Counter()
        data = list(rows(key, issues))
        texts, forms, vals = index(data, issues)
        counts = Counter(t for _, sp in data for _, _, t in sp)
        overlaps = {}
        for ref, (old, patterns, values) in refs.items():
            overlaps[ref] = dict(texts=len(texts & old), templates=len(forms & patterns),
                                 values=len(vals & values))
        report[key] = dict(n=len(data), negative=sum(not sp for _,sp in data),
                           labels=counts, issues=issues, repeats=len(data)-len(texts),
                           templates=len(forms), overlaps=overlaps)
        refs[key] = texts, forms, vals
    return report


if __name__ == "__main__":
    with Path("results/external95_audit.json").open("x") as f:
        json.dump(audit(), f, indent=2)
