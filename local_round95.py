"""Local-only prospective evaluation and replay. No CLI calls."""
import csv
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict
from round95 import OUT, data, digest, record, groups, passes, update, redact_spans, LocalMasker
from blind95 import TAGS, normalize
from check_external95 import index, previous, signatures
from corpus import annotated, corpus
from external95 import rows, DEV, TEST
from supplement95 import token_index

PREFIX="local_round95"
LOCK=OUT/f"{PREFIX}_freeze.json"
HOLDOUT={"x":"фестиваль науки и выставочный зал", "y":"почта, доставка и работа пункта выдачи"}


def source(k):
    return Path(f"assets/local_round95_{k}.txt")


def freeze():
    prior=json.loads((OUT/"indirect95_freeze.json").read_bytes())
    paths=set(prior["files"])
    paths.update(["general95.py","local_round95.py","test_general95.py"])
    paths.update(f"assets/indirect95_{k}.txt" for k in "st")
    paths.update(p.as_posix() for p in OUT.glob("indirect95_*.json"))
    if any(source(k).exists() for k in HOLDOUT):
        raise ValueError("Holdout must be created after freeze")
    record(LOCK,dict(files={p:digest(p) for p in paths},topics=HOLDOUT,
                     design=dict(lines=80,positive=70,multiple_min=55,
                                 indirect_min=30,documents_min=12,
                                 negative=10,author="local, same author")))


def check():
    for path,sha in json.loads(LOCK.read_bytes())["files"].items():
        if digest(path)!=sha:
            raise ValueError(path)
    return digest(LOCK)


def local_data(k):
    for line in source(k).read_text(encoding="utf-8-sig").splitlines():
        s,sp=annotated(line)
        if not s.strip() or "{" in s or "}" in s or any(t not in TAGS or s[a:b]!=s[a:b].strip() for a,b,t in sp):
            raise ValueError(k)
        yield s,sp


def validate():
    refs=index(previous(),Counter())
    for split in ("train","test"):
        with Path(f"assets/{split}/{split}.csv").open(encoding="utf-8-sig",newline="") as f:
            refs[0].update(normalize(r["text"]) for r in csv.DictReader(f))
        refs[1].update(index(corpus(split,ignore_case=True),Counter())[1])
    refs[1].update(token_index()[2])
    for key in (*DEV,*TEST,*"opqrst"):
        for base,part in zip(refs,index(rows(key,Counter()) if key in DEV+TEST else data(key),Counter())):
            base.update(part)
    from evaluate import project
    from names_eval import examples
    refs[0].update(normalize(s) for _,s,_ in project())
    refs[0].update(normalize(s) for s,_ in examples())
    result={}
    for k in HOLDOUT:
        c=Counter()
        labels=Counter()
        for s,sp in local_data(k):
            text,form,_=signatures(s,sp,c)
            c.update(lines=1,positive=int(bool(sp)),multiple=int(len(sp)>1),
                     duplicates=int(text in refs[0]),templates=int(form in refs[1]))
            refs[0].add(text)
            refs[1].add(form)
            labels.update({t for a,b,t in sp})
        valid=(c["lines"]==80 and c["positive"]==70 and c["multiple"]>=55 and
               labels["INDIRECT"]>=30 and labels["DOC"]>=12 and
               not c["duplicates"] and not c["contact_outside"])
        result[k]=dict(validation=c,labels=labels,sha256=digest(source(k)),valid=valid)
    print(result,flush=True)
    target=OUT/f"{PREFIX}_validation.json"
    if target.exists():
        if json.loads(target.read_bytes())!=result:
            raise ValueError("Input changed")
    else:
        record(target,result)
    return result


def run(group,repeat=False):
    signature=check()
    base=OUT/f"{PREFIX}_{group}_first.json"
    target=OUT/f"{PREFIX}_{group}_repeat.json" if repeat else base
    if target.exists():
        raise FileExistsError(target)
    report={}
    if group=="local":
        report=validate()
        sets=((k,local_data(k)) for k in HOLDOUT)
    elif group=="prior":
        sets=((k,data(k)) for k in "opqrst")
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
        row=report.setdefault(k,{})
        if k in HOLDOUT and digest(source(k))!=row["sha256"]:
            raise ValueError(k)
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
    elif action in ("legacy","public","sanorian","alrosait","hive","prior","local"):
        raise SystemExit(0 if run(action,"--repeat" in sys.argv) else 1)
    else:
        raise ValueError(action)
