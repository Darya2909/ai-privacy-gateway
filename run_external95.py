"""Frozen, append-only evaluation via the real reversible context95 preview."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
from audit95 import update, redact_spans
from blind95 import digest, validate
from check_external95 import audit
from corpus import corpus, annotated, train_data
from deepseek_eval import samples
from external95 import rows, DEV, TEST, ROOT
from local_ner import LocalMasker
from scores95 import validation
from verify_context95 import passes

OUT = Path("results")
FREEZE = OUT / "external95_freeze.json"


def record(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2, sort_keys=True)


def freeze():
    paths = set(json.loads((OUT/"robust95_freeze.json").read_bytes()))
    for pattern in ("*.py", "*95.txt", "fixtures/*.txt", "assets/*/*.csv",
                    "assets/external95/*.parquet", "assets/external95/*.json",
                    "assets/external95/alrosait*.jsonl", "assets/external95/*.md",
                    "results/external95_audit.json", "results/*_first.json",
                    "uchebnye-dannye/examples.json", "uchebnye-dannye/odata/InformationRegister_Сообщения.json"):
        paths.update(p.as_posix() for p in Path().glob(pattern))
    if audit() != json.loads((OUT/"external95_audit.json").read_bytes()):
        raise ValueError("Audit mismatch")
    record(FREEZE, {p:digest(p) for p in paths})


def check():
    for path, expected in json.loads(FREEZE.read_bytes()).items():
        if digest(path) != expected:
            raise ValueError(f"Freeze mismatch for {path}")
    return digest(FREEZE)


def groups(group):
    if group == "public":
        yield "val", validation()
        test = list(corpus("test"))
        seen = {s for s,_ in test}
        yield "test", test
        yield "recovered", [(s,sp) for s,sp in corpus("test",ignore_case=True) if s not in seen]
    elif group == "legacy":
        for key in ("challenge","holdout","freeform","unseen","final"):
            lines = Path(key+"95.txt").read_text(encoding="utf8").splitlines()
            yield key, map(annotated, lines)
        yield "synthetic", train_data()[6000:]
        for keys, stem in [("fgh","blind95"),("ijk","independent95"),("lmn","robust95")]:
            prior = json.loads((OUT/f"{stem}_first.json").read_bytes())
            for k, item in validate(keys).items():
                if item["sha256"] != prior[k]["sha256"] or item["validation"]["duplicates"]:
                    raise ValueError(k)
        for k in "abcdefghijklmn":
            yield k, samples(k)
    else:
        for key in {"hive":TEST,"sanorian":DEV[:2],"alrosait":DEV[2:]}[group]:
            yield key, rows(key,Counter())


def run(group, repeat=False):
    signature = check()
    suffix = "repeat" if repeat else "first"
    path = OUT / f"external95_{group}_{suffix}.json"
    if path.exists():
        raise FileExistsError(path)
    masker = LocalMasker("context95")
    report = {}
    counts = json.loads((OUT/"external95_audit.json").read_bytes())
    for name, data in groups(group):
        stats = defaultdict(Counter)
        for i,(s,sp) in enumerate(data,1):
            update(stats,s,sp,redact_spans(masker,s))
            if i % 500 == 0:
                print(name,i,flush=True)
        c = stats["total"]
        if name in DEV + TEST:
            ref = counts[name]
            if (c["texts"],c["clean_texts"],c["n"]) != (ref["n"],ref["negative"],sum(ref["labels"].values())):
                raise ValueError(name)
        report[name] = dict(stats=stats,passed=passes(c))
        print(name,passes(c),c,flush=True)
    if group == "public":
        combined = defaultdict(Counter)
        for part in ("test","recovered"):
            for key, values in report[part]["stats"].items():
                combined[key].update(values)
        c = combined["total"]
        if (c["texts"],c["n"]) != (2841,5614):
            raise ValueError("Incomplete public benchmark")
        report["complete"] = dict(stats=combined,passed=passes(c))
    if signature != check():
        raise ValueError("Freeze changed during evaluation")
    result = dict(freeze=signature,report=report)
    record(path,result)
    if repeat and result != json.loads((OUT/f"external95_{group}_first.json").read_bytes()):
        raise ValueError("Repeat mismatch")
    return all(r["passed"] for r in report.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=["freeze","legacy","public","sanorian","alrosait","hive"])
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    if args.group == "freeze":
        freeze()
    else:
        raise SystemExit(0 if run(args.group,args.repeat) else 1)
