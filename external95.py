"""Lossless row adapters. Never discard an example on alignment failure."""
from collections import Counter
import json
from fetch_external95 import ROOT


def tokens(row):
    words = row["tokenized_text"]
    offsets = []
    pos = 0
    for word in words:
        offsets.append(pos)
        pos += len(word) + 1
    spans = []
    for a, b, label in row["ner"]:
        if not 0 <= a <= b < len(words):
            raise ValueError("Invalid inclusive token range")
        spans.append((offsets[a], offsets[b] + len(words[b]), label))
    return " ".join(words), sorted(spans)


def align(row, issues):
    s = row["text"]
    spans = []
    used = Counter()
    for e in row["entities"]:
        value = e["text"]
        if "start" in e:
            a, b = e["start"], e["end"]
        else:
            if s.count(value) > 1:
                issues["ambiguous_labels"] += 1
            a = s.find(value, used[value])
            b = a + len(value)
            used[value] = b
        if not (0 <= a < b <= len(s) and s[a:b] == value and value.strip()):
            raise ValueError("Label mismatch")
        spans.append((a, b, e["type"]))
    return s, sorted(spans)


DEV = ("weak_v2", "domain", "alrosait")
TEST = ("hive_domain", "hive_entity")


def rows(key, issues):
    if key in TEST:
        import pyarrow.parquet as pq
        path = ROOT / f"hivetrace_{key[5:]}-00000-of-00001.parquet"
        for row in pq.read_table(path).to_pylist():
            yield align(row, issues)
    elif key == "alrosait":
        with (ROOT / "alrosait_synthetic_pii.jsonl").open(encoding="utf8") as f:
            for line in f:
                yield align(json.loads(line), issues)
    elif key in DEV:
        for row in json.loads((ROOT / f"Sanorian_synth_{key}.json").read_bytes()):
            yield tokens(row)
    else:
        raise KeyError(key)
