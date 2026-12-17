"""Aggregate locked runs without changing inputs, model or prior evaluations."""
import json
from collections import Counter
from pathlib import Path
from local_round95 import check, digest, OUT, source, PREFIX
from report_external95 import table, ratio
from verify_context95 import passes, coverage


def load(name):
    return json.loads((OUT/(name+".json")).read_bytes())


def report():
    signature=check()
    data={}
    for group in ("legacy","public","prior","sanorian","alrosait","hive","local"):
        run=load(f"{PREFIX}_{group}_first")
        if run["freeze"]!=signature:
            raise ValueError(group)
        data.update(run["report"])
    if load(PREFIX+"_local_first")!=load(PREFIX+"_local_repeat"):
        raise ValueError("Non-reproducible local assessment")
    c={k:r["stats"]["total"] for k,r in data.items()}
    for key in "xy":
        if digest(source(key))!=data[key]["sha256"] or not data[key]["valid"]:
            raise ValueError(key)
    prior=load(PREFIX+"_local_paired")
    text=["# Сводка для текущего context95", "",
          "[Методика и ограничения](INDIRECT95.md). Сводные строки справочные.",
          "", "## Локальные тесты после фиксации кода", "",
          "Автор детектора и X–Y один. Проверялись 80 исходных строк на набор, в том числе 10 отрицательных."]
    table(text,[(k.upper(),c[k]) for k in "xy"]+[("X–Y",Counter(c["x"])+Counter(c["y"]))])
    text.append("## Сопоставление на одних и тех же новых текстах")
    table(text,[(k.upper()+" до",prior[k]["before"]["total"]) for k in "xy"])
    text.extend(["| Партия | Целые описания до | После | Полностью защищённых текстов прибавилось | Потеряли защиту |",
                 "|---|---:|---:|---:|---:|"])
    for k in "xy":
        old=prior[k]["before"]["type/INDIRECT"]
        new=data[k]["stats"]["type/INDIRECT"]
        delta=prior[k]["changes"]
        text.append(f"| {k.upper()} | {ratio(old['full'],old['n'])} | {ratio(new['full'],new['n'])} | {delta['positive_gained']} | {delta['positive_lost']} |")
    text.extend(["","## Типы значений в X и Y","",
                 "| Набор | Тип | Целиком | Частично | Пропущено |","|---|---|---:|---:|---:|"])
    for k in "xy":
        for name,stats in sorted(data[k]["stats"].items()):
            if name.startswith("type/"):
                text.append(f"| {k.upper()} | {name[5:]} | {ratio(stats.get('full',0),stats['n'])} | {stats.get('partial',0)} | {stats.get('miss',0)} |")
    text.extend(["","## Регрессия прежних и разработочных наборов"])
    old=["challenge","holdout","freeform","unseen","final","val","test","recovered","complete","synthetic",*"abcdefghijklmnopqrst"]
    table(text,[(k.upper() if len(k)==1 else k,c[k]) for k in old])
    text.append("## Внешние наборы")
    table(text,[(k,c[k]) for k in ("weak_v2","domain","alrosait","hive_domain","hive_entity")])
    company=load("company_local95")
    m=company["messages"]
    keys=("Адрес","ЭлектроннаяПочта","Телефон","Description")
    m.update(n=sum(m[k] for k in keys),full=sum(m[k+"_full"] for k in keys))
    questions=company["questions"]
    names=company["names"]
    assert (m["texts"],m["n"],questions["texts"],questions["n"],names["n"])==(3036,1460,6,2,512)
    text.extend(["## Компания","",f"В {m['texts']} сообщениях закрыто {m['full']}/{m['n']} известных значений. "
            f"Полностью защищены по известным меткам {m['full_texts']}/{m['positive_texts']} положительных сообщений. "
            f"В шести вопросах закрыто {questions['full']}/{questions['n']} известных имён. "
            "Разметка частичная, общую точность на этих данных оценить нельзя."])
    table(text,[("Падежные примеры",dict(names,clean_texts=0))])
    Path("LOCAL95_TABLES.md").write_text("\n".join(text),encoding="utf8")
    print("Failed:",[k for k,r in data.items() if not r["passed"]])
    return all(r["passed"] for r in data.values()) and passes(names) and coverage(m) and coverage(questions)


if __name__=="__main__":
    raise SystemExit(0 if report() else 1)
