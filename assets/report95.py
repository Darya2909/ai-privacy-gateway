from pathlib import Path
from collections import Counter, defaultdict
import json

def read(name):
    return json.loads(Path("results",name+".json").read_text(encoding="utf8"))

def percent(n,d):
    return f"{100*n/d:.2f}".replace(".",",")+"%"

def fraction(n,d):
    return f"{n}/{d} ({percent(n,d)})" if d else "—"

def row(name,c):
    return "| "+" | ".join([name, fraction(c["full"], c["n"]),fraction(c["full_texts"],c["positive_texts"]),fraction(c["correct"],c["masked"]),fraction(c["clean_changed"],c["clean_texts"])])+" |"

def merged(*items):
    result=defaultdict(Counter)
    for it in items:
        for key,counts in it['stats'].items():
            result[key].update(counts)
    return dict(result)

def table(items):
    return "\n".join(["| Набор | Значения | Целые тексты с ПДн | Точность символов | Изменено чистых |","|---|---:|---:|---:|---:|"]+[row(k,v['stats']['total']) for k,v in items])

def breakdown(stats):
    return "\n".join(["| Тип или формат | Целиком | Частично | Пропущено |","|---|---:|---:|---:|"]+[f"| {k} | {fraction(c['full'],c['n'])} | {c['partial']} | {c['miss']} |" for k,c in sorted(stats.items(), reverse=False) if "/" in k])

base=read("context95")
company=read("company_context95")
old=read("precision95_before")
before=merged(old['context95']['test'],old['context95']['recovered'])
abcde={k:read("deepseek_"+k) for k in "abcde"}
fgh=read("blind95")
ijk=read("independent95_first")
first=read("blind95_first")
public=merged(base["complete"])
blind=merged(*ijk.values())
assert read("preview95")["stats"]==base["complete"]["stats"]
assert ijk==read("independent95")
sets=[(k,base[k]) for k in ("test","recovered","complete","val","synthetic","challenge","holdout","freeform","unseen","final")]
assert all(v["passed"] for k,v in sets+list(abcde.items())+list(fgh.items()))
numbers=company["questions"]
assert company['names']['full']==512 and company['names']['correct']==company['names']['masked']
report=Path("assets/template95.md").read_text(encoding="utf-8-sig")
for key,value in {
"independent":table([(k.upper(),v) for k,v in ijk.items()]+[("I–K",dict(stats=blind))]),
"regression":table([("До изменений, 2 841",dict(stats=before))]+sets+[(k.upper(),v) for k,v in {**abcde,**fgh}.items()]),
"previous":table([(k.upper(),v) for k,v in first.items()]+[("F–H",dict(stats=merged(*first.values())))]),
"types":breakdown(blind),
"public":breakdown(public),
"questions":f"{numbers['correct']}/{numbers['masked']}",
"positive":str(sum(v['stats']['total']['positive_texts'] for v in ijk.values())),
"unprotected":str(blind["total"]["positive_texts"]-blind["total"]["full_texts"]),
"extra":str(blind["total"]["extra"]),
"falsepositive":str(public['total']['extra']),
}.items():
    report=report.replace("{{"+key+"}}",value)
Path("PRECISION95.md").write_text(report,encoding="utf8")
print(table([("A–E",dict(stats=merged(*abcde.values()))),("F–H",dict(stats=merged(*fgh.values()))),("I–K",dict(stats=blind))]))
