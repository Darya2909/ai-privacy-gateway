"""Pair original and new previews on the same fixtures, after the first evaluation."""
from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

from evaluate import covered
from local_round95 import check, local_data as data, digest, OUT, record, source
from audit95 import update, redact_spans
from local_ner import LocalMasker


def compare(group):
    signature = check()
    first = json.loads((OUT / f"local_round95_{group}_first.json").read_bytes())
    original = json.loads((OUT / "external95_freeze.json").read_bytes())
    if first["freeze"] != signature:
        raise ValueError("Wrong detector")
    for path, expected in original.items():
        if path != "precision95.py" and digest(path) != expected:
            raise ValueError(path)
    with tempfile.TemporaryDirectory() as work, ZipFile(OUT/"pre_indirect95.zip") as old:
        raw = old.read("precision95.py")
        if sha256(raw).hexdigest() != original["precision95.py"]:
            raise ValueError("Old detector has changed")
        target = Path(work)/"precision95.py"
        target.write_bytes(raw)
        spec = importlib.util.spec_from_file_location("prior_precision95",target)
        prior = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(prior)
    import precision95
    masker = LocalMasker("context95")
    out = {}
    for key, entry in first["report"].items():
        if group=="local":
            if entry["sha256"] != digest(source(key)):
                raise ValueError(key)
        stats = defaultdict(Counter)
        baseline = defaultdict(Counter)
        pairs = Counter()
        for s,sp in data(key):
            try:
                sys.modules["precision95"] = prior
                before = redact_spans(masker,s)
            finally:
                sys.modules["precision95"] = precision95
            after = redact_spans(masker,s)
            update(baseline,s,sp,before)
            update(stats,s,sp,after)
            for label,subset in [("positive",sp),("indirect",[r for r in sp if r[2]=="INDIRECT"])]:
                gold = {i for i in covered(subset) if not s[i].isspace()}
                if gold:
                    a,b = gold <= covered(before), gold <= covered(after)
                    pairs[label+"_gained"] += int(b and not a)
                    pairs[label+"_lost"] += int(a and not b)
        if stats != entry["stats"]:
            raise ValueError("First run not reproduced")
        out[key] = dict(before=baseline,changes=pairs)
        print(key,baseline["total"],pairs,flush=True)
    if signature != check():
        raise ValueError("Detector changed")
    record(OUT/f"local_round95_{group}_paired.json",out)


if __name__ == "__main__":
    compare("local")
