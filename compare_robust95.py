"""Compare the archived and frozen modes without changing either detector."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile
from collections import Counter, defaultdict

from blind95 import digest, samples, redact_spans, update, LocalMasker
from evaluate import covered


def compare():
    first = json.loads(Path("results/robust95_first.json").read_text())
    for name, expected in json.loads(Path("results/robust95_freeze.json").read_text()).items():
        if digest(name) != expected:
            raise ValueError(name)
    masker = LocalMasker()
    with tempfile.TemporaryDirectory() as work, ZipFile("results/pre_robust95.zip") as old:
        # Only these two runtime modules changed. Load both into an isolated process.
        for name in ("context95", "precision95"):
            path = old.extract(name+".py", work)
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
        previous = {}
        for k in first:
            if digest(f"fixtures/deepseek_{k}.txt") != first[k]["sha256"]:
                raise ValueError(k)
            stats = defaultdict(Counter)
            masks = []
            for s,sp in samples(k):
                pred = redact_spans(masker, s)
                update(stats, s, sp, pred)
                masks.append(covered(pred))
            previous[k] = (stats, masks)
    for name in ("precision95", "context95"):
        del sys.modules[name]
    out = {}
    for k,(stats,masks) in previous.items():
        current = defaultdict(Counter)
        pairs = Counter()
        for (s,sp),before in zip(samples(k),masks,strict=True):
            pred = redact_spans(masker,s)
            update(current,s,sp,pred)
            after = covered(pred)
            gold = {i for i in covered(sp) if not s[i].isspace()}
            if gold:
                pairs.update(gained=int(not gold <= before and gold <= after),
                             lost=int(gold <= before and not gold <= after))
        if current != first[k]["stats"]:
            raise ValueError("Current detector did not reproduce first run")
        out[k] = dict(before=stats, paired_texts=pairs)
        print(k, stats["total"],pairs,flush=True)
    Path("results/robust95_comparison.json").write_text(json.dumps(out,indent=2))


if __name__ == "__main__":
    compare()
