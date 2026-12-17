"""Build local aggregate-only regression and independent reports."""
from collections import Counter
import json
from pathlib import Path
from round95 import check, digest, OUT, source
from verify_context95 import passes, coverage
from report_external95 import table, ratio


def load(name):
    return json.loads((OUT / (name+".json")).read_bytes())


def tables():
    signature=check()
    data={}
    groups=("dev","blind","legacy","public","sanorian","alrosait","hive")
    for group in groups:
        result=load(f"indirect95_{group}_first")
        if signature != result["freeze"]:
            raise ValueError(group)
        data.update(result["report"])
    for k in "qrst":
        if data[k]["sha256"] != digest(source(k)):
            raise ValueError(k)
    total={k:r["stats"]["total"] for k,r in data.items()}
    text=["# Результаты context95 с разбором косвенных признаков","",
          "[Методика](INDIRECT95.md). В таблицах показано выполнение численных порогов по каждой строке. "
          "Статус проверки самих данных приведён отдельно. Сводные строки справочные.",
          "", "## Новые независимые партии"]
    table(text,[(k.upper(),total[k]) for k in "st"]+
          [("S–T",Counter(total["s"])+Counter(total["t"]))])
    text.extend(["## Проверка входных данных","",
                 "| Партия | Строк | Положительных | Несколько значений | Текстов с описаниями | Текстов с документами | Дубли | Повтор шаблона | Структура и квоты |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|---|"])
    for k in "qrst":
        r=data[k]
        v=r["validation"]
        labels=r["labels"]
        text.append(f"| {k.upper()} | {v['lines']} | {v['positive']} | {v['multiple']} | {labels['INDIRECT']} | {labels['DOC']} | {v['duplicates']} | {v['templates']} | {'да' if r['valid'] else 'нет'} |")
    text.extend(["","## По типам на независимых партиях","",
                 "| Партия | Тип | Целиком | Частично | Пропущено |","|---|---|---:|---:|---:|"])
    for k in "st":
        for name,c in sorted(data[k]["stats"].items()):
            if name.startswith("type/"):
                text.append(f"| {k.upper()} | {name[5:]} | {ratio(c.get('full',0),c['n'])} | {c.get('partial',0)} | {c.get('miss',0)} |")
    paired=load("indirect95_dev_paired")|load("indirect95_blind_paired")
    text.extend(["","## Сравнение версий на одних и тех же текстах","",
                 "Прирост и потери посчитаны попарно для целых положительных текстов по всем типам.",
                 "","| Партия | Косвенные до | Косвенные после | Целые тексты до | Целые тексты после | Получили защиту | Потеряли защиту |",
                 "|---|---:|---:|---:|---:|---:|---:|"])
    for k in "opqrst":
        old=paired[k]["before"]
        new=data[k]["stats"]
        p=paired[k]["changes"]
        values=[ratio(c.get("full",0),c["n"]) for c in (old["type/INDIRECT"],new["type/INDIRECT"])]
        values.extend(ratio(c["full_texts"],c["positive_texts"]) for c in (old["total"],new["total"]))
        text.append("| "+" | ".join([k.upper(),*values,str(p["positive_gained"]),str(p["positive_lost"])])+" |")
    text.extend(["","## Прежние и разработочные наборы"])
    names=["challenge","holdout","freeform","unseen","final","val","test","recovered","complete","synthetic",*"abcdefghijklmnopqr"]
    table(text,[(k.upper() if len(k)==1 else k,total[k]) for k in names])
    text.append("## Внешние наборы из предыдущего раунда")
    table(text,[(k,total[k]) for k in ("weak_v2","domain","alrosait","hive_domain","hive_entity")])
    company=load("company_indirect95")
    m=company["messages"]
    keys=("Адрес","ЭлектроннаяПочта","Телефон","Description")
    m.update(n=sum(m[k] for k in keys),full=sum(m[k+"_full"] for k in keys))
    questions=company["questions"]
    names=company["names"]
    assert (m["texts"],m["n"],questions["texts"],questions["n"],names["n"])==(3036,1460,6,2,512)
    text.extend(["## Компания","",f"Во всех {m['texts']} сообщениях закрыто {m['full']}/{m['n']} известных значений. "
            f"Полностью защищены по известным меткам {m['full_texts']}/{m['positive_texts']} положительных сообщений. "
            f"В шести вопросах закрыто {questions['full']}/{questions['n']} известных имён. "
            "Разметка частичная, общую точность на этих данных оценить нельзя."])
    table(text,[("Падежные примеры",dict(names,clean_texts=0))])
    Path("INDIRECT95_TABLES.md").write_text("\n".join(text),encoding="utf8")
    print("Failed:",[k for k,r in data.items() if not r["passed"]])
    return all(r["passed"] for r in data.values()) and passes(names) and coverage(m) and coverage(questions)


if __name__=="__main__":
    raise SystemExit(0 if tables() else 1)
