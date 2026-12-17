"""Post-freeze synthetic stress test. No input text from the project in prompts."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from pathlib import Path
import tempfile
import subprocess
import shutil
import json
import sys
from run_external95 import check, record
from blind95 import TAGS, digest
from check_external95 import signatures, previous, index, rows, DEV, TEST
from generate_deepseek import PROMPT
from corpus import corpus, annotated
from audit95 import update, redact_spans
from local_ner import LocalMasker
from verify_context95 import passes

TOPICS = dict(o="сообщения в службу сопровождения пассажиров на вокзале, перевозка багажа и помощь в пути",
              p="переписка любительской школы керамики, занятия, абонементы, выставки и выезды")
TASK = (" В большинстве положительных текстов отметь несколько разных значений. "
        "В каждой из категорий HEALTH, INDIRECT и DOC нужно минимум 12 примеров. "
        "Используй редкие вымышленные сочетания имён и фамилий, разные падежи, "
        "описания людей без имени, медицинские состояния и ограничения, документы РФ. "
        "Не оставляй неразмеченных упоминаний людей или контактов. "
        "В отрицательных примерах используй суммы, даты мероприятий, артикулы и номера заявок.")

LOCK = Path("results/fresh95_freeze.json")


def prompts():
    return {k:PROMPT.format(v)+TASK for k,v in TOPICS.items()}


def plan():
    return dict(detector=check(), runner=digest(__file__), prompts=prompts())


def generate(k):
    prompt = prompts()[k]
    target = Path(f"assets/fresh95_{k}.txt")
    if target.exists():
        raise FileExistsError(target)
    with Path(f"assets/fresh95_{k}.jsonl").open("a",encoding="utf8") as log:
        print(json.dumps({"prompt":prompt},ensure_ascii=False),file=log)
    with tempfile.TemporaryDirectory(prefix="fiction-") as work:
        if list(Path(work).iterdir()) or Path(work).resolve().is_relative_to(Path.cwd()):
            raise ValueError("Expected empty external temporary folder")
        proc = subprocess.run([shutil.which("node"),str(Path("deepseek_cli.mjs").resolve())],
                              cwd=work,input=prompt.encode(),capture_output=True,timeout=600)
    if proc.returncode:
        Path(f"assets/fresh95_{k}.log").write_bytes(proc.stderr)
        raise RuntimeError(f"CLI failed {k}")
    with target.open("xb") as f:
        f.write(proc.stdout)


def evaluate():
    import csv
    refs = index(previous(),Counter())
    for split in ("train","test"):
        with Path(f"assets/{split}/{split}.csv").open(encoding="utf-8-sig",newline="") as f:
            from blind95 import normalize
            refs[0].update(normalize(r["text"]) for r in csv.DictReader(f))
        refs[1].update(index(corpus(split,ignore_case=True),Counter())[1])
    for key in (*DEV,*TEST):
        for base,part in zip(refs,index(rows(key,Counter()),Counter())):
            base.update(part)
    report = {}
    groups = {}
    for key in TOPICS:
        path = Path(f"assets/fresh95_{key}.txt")
        issues = Counter()
        data = []
        labels = Counter()
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            s,sp = annotated(line)
            if not s.strip() or "{" in s or "}" in s or any(t not in TAGS for _,_,t in sp):
                raise ValueError(key)
            text,form,values = signatures(s,sp,issues)
            issues.update(duplicates=int(text in refs[0]),templates=int(form in refs[1]),
                          positive=int(bool(sp)),multiple=int(len(sp)>1))
            for base,item in zip(refs,(text,form)):
                base.add(item)
            labels.update({t for _,_,t in sp})
            data.append((s,sp))
        groups[key] = data
        report[key] = dict(sha256=digest(path),lines=len(data),validation=issues,labels=labels)
    print(report,flush=True)
    target = Path("results/fresh95_validation.json")
    if target.exists():
        if report != json.loads(target.read_bytes()):
            raise ValueError("Fixtures changed")
    else:
        record(target,report)
    masker = LocalMasker("context95")
    for key,data in groups.items():
        stats = defaultdict(Counter)
        for s,sp in data:
            update(stats,s,sp,redact_spans(masker,s))
        c = stats["total"]
        v = report[key]["validation"]
        valid = len(data)==80 and v["positive"]==70 and not v["duplicates"] and not v["contact_outside"]
        report[key].update(stats=stats,passed=passes(c) and valid)
        print(key,c)
    if plan() != json.loads(LOCK.read_bytes()):
        raise ValueError("Freeze changed")
    record(Path("results/fresh95_first.json"),report)
    return all(r["passed"] for r in report.values())


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "freeze":
        record(LOCK,plan())
    elif plan() != json.loads(LOCK.read_bytes()):
        raise ValueError("Freeze mismatch")
    elif action == "generate":
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(generate,TOPICS))
    elif action == "evaluate":
        raise SystemExit(0 if evaluate() else 1)
    else:
        raise ValueError(action)
