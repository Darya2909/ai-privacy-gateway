"""Versioned direct regression, isolation checks and prospective evaluation."""
import csv
import json
import sys
from pathlib import Path
from collections import defaultdict, Counter
from audit95 import update, redact_spans
from blind95 import TAGS, normalize, digest
from corpus import corpus, annotated
from check_external95 import index, previous, signatures
from external95 import rows, DEV, TEST
from fresh95 import TOPICS
from indirect_data95 import source, task, generate, DEV as DEVELOPMENT, HOLDOUT
from run_external95 import OUT, record, groups
from local_ner import LocalMasker
from verify_context95 import passes
from supplement95 import token_index

LOCK = OUT / "indirect95_freeze.json"


def freeze():
    paths=set(json.loads((OUT/"external95_freeze.json").read_bytes()))
    paths.update(p.as_posix() for p in Path().glob("*.py"))
    for k in TOPICS:
        paths.add(f"assets/fresh95_{k}.txt")
    for k in DEVELOPMENT:
        paths.add(source(k).as_posix())
    for p in OUT.glob("*_first.json"):
        paths.add(p.as_posix())
    record(LOCK,dict(files={p:digest(p) for p in paths},
                     prompts={k:task(k) for k in (*DEVELOPMENT,*HOLDOUT)}))


def check():
    lock=json.loads(LOCK.read_bytes())
    for path,sha in lock["files"].items():
        if digest(path)!=sha:
            raise ValueError(f"Freeze mismatch for {path}")
    if lock["prompts"] != {k:task(k) for k in (*DEVELOPMENT,*HOLDOUT)}:
        raise ValueError("Generation instructions changed")
    return digest(LOCK)


def data(k):
    path=Path(f"assets/fresh95_{k}.txt") if k in TOPICS else source(k)
    for i,line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(),1):
        s,sp=annotated(line)
        if not s.strip() or "{" in s or "}" in s or any(t not in TAGS for _,_,t in sp):
            raise ValueError(f"Invalid annotation {k} line {i}")
        yield s,sp


def validate(keys,group):
    refs=index(previous(),Counter())
    for split in ("train","test"):
        with Path(f"assets/{split}/{split}.csv").open(encoding="utf-8-sig",newline="") as f:
            refs[0].update(normalize(r["text"]) for r in csv.DictReader(f))
        refs[1].update(index(corpus(split,ignore_case=True),Counter())[1])
    refs[1].update(token_index()[2])
    for key in (*DEV,*TEST,*TOPICS,*(() if group=="dev" else DEVELOPMENT)):
        for base,part in zip(refs,index(rows(key,Counter()) if key in DEV+TEST else data(key),Counter())):
            base.update(part)
    from evaluate import project
    from names_eval import examples
    refs[0].update(normalize(s) for _,s,_ in project())
    refs[0].update(normalize(s) for s,_ in examples())
    result={}
    for key in keys:
        issues=Counter()
        labels=Counter()
        for s,sp in data(key):
            text,form,_=signatures(s,sp,issues)
            issues.update(lines=1,positive=int(bool(sp)),multiple=int(len(sp)>1),
                          duplicates=int(text in refs[0]),templates=int(form in refs[1]))
            refs[0].add(text)
            refs[1].add(form)
            labels.update({t for a,b,t in sp})
        valid=(issues["lines"]==80 and issues["positive"]==70 and
               issues["multiple"]>35 and labels["INDIRECT"]>=25 and labels["DOC"]>=12 and
               not issues["duplicates"] and not issues["contact_outside"])
        result[key]=dict(validation=issues,labels=labels,sha256=digest(source(key)),valid=valid)
    print(result,flush=True)
    target=OUT/f"indirect95_{group}_validation.json"
    if target.exists():
        if json.loads(target.read_bytes())!=result:
            raise ValueError("Fixtures changed")
    else:
        record(target,result)
    return result


def run(group,repeat=False):
    signature=check()
    base=OUT/f"indirect95_{group}_first.json"
    target=OUT/f"indirect95_{group}_repeat.json" if repeat else base
    if target.exists():
        raise FileExistsError(target)
    report={}
    if group in ("dev","blind"):
        keys=HOLDOUT if group=="blind" else DEVELOPMENT
        report=validate(keys,group)
        sets=((k,data(k)) for k in (keys if group=="blind" else (*TOPICS,*keys)))
    else:
        sets=groups(group)
    masker=LocalMasker("context95")
    for k,items in sets:
        stats=defaultdict(Counter)
        for i,(s,sp) in enumerate(items,1):
            update(stats,s,sp,redact_spans(masker,s))
            if i%500==0:
                print(k,i,flush=True)
        c=stats["total"]
        if k in DEV+TEST:
            ref=json.loads((OUT/"external95_audit.json").read_bytes())[k]
            assert (c["texts"],c["n"],c["clean_texts"]) == (ref["n"],sum(ref["labels"].values()),ref["negative"])
        if k in (*DEVELOPMENT,*HOLDOUT) and digest(source(k))!=report[k]["sha256"]:
            raise ValueError("Data changed")
        row=report.setdefault(k,{})
        row.update(stats=stats,passed=passes(c) and row.get("valid",True))
        print(k,row["passed"],c,flush=True)
    if group=="public":
        combined=defaultdict(Counter)
        for part in ("test","recovered"):
            for name,c in report[part]["stats"].items():
                combined[name].update(c)
        assert combined["total"]["texts"]==2841
        report["complete"]=dict(stats=combined,passed=passes(combined["total"]))
    if check()!=signature:
        raise ValueError("Version changed")
    result=dict(freeze=signature,report=report)
    record(target,result)
    if repeat and result!=json.loads(base.read_bytes()):
        raise ValueError("Repeat mismatch")
    return all(r["passed"] for r in report.values())


if __name__=="__main__":
    action=sys.argv[1]
    if action=="freeze":
        freeze()
    elif action=="generate":
        check()
        generate(HOLDOUT)
    elif action in ("legacy","public","sanorian","alrosait","hive","dev","blind"):
        raise SystemExit(0 if run(action,"--repeat" in sys.argv) else 1)
    else:
        raise ValueError(action)
