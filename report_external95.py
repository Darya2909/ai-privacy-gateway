"""Rebuild aggregate tables from immutable first runs without loading texts."""
from collections import Counter
import json
from pathlib import Path
from run_external95 import OUT, check
from verify_context95 import passes, coverage


def ratio(a,b):
    if not b:
        return "—"
    return f"{a}/{b} ({100*a/b:.2f}%)".replace(".",",")


def table(out, items):
    out.extend(["","| Набор | Значения | Положительные тексты | Точность символов | Изменено чистых | Пороги |",
                "|---|---:|---:|---:|---:|---|"])
    for k,c in items:
        fields = [ratio(c.get(a,0),c[b]) for a,b in (
            ("full","n"),("full_texts","positive_texts"),("correct","masked"),("clean_changed","clean_texts"))]
        out.append("| " + " | ".join([k,*fields,"да" if passes(c) else "нет"])+" |")
    out.append("")


def load(name):
    return json.loads((OUT/name).read_bytes())


def build():
    sha = check()
    reports = {}
    for group in ("public","legacy","alrosait","sanorian","hive"):
        source = load(f"external95_{group}_first.json")
        if source["freeze"] != sha:
            raise ValueError(group)
        reports.update(source["report"])
    reports.update(load("fresh95_first.json"))
    total = {k:r["stats"]["total"] for k,r in reports.items()}
    for k,c in total.items():
        if reports[k]["passed"] != passes(c):
            raise ValueError(f"{k} validation failed")
    out = ["# Проверка context95 от 17 декабря 2026 года", "",
           "[Методика и ограничения](EXTERNAL95.md). В последней колонке только числовые пороги. "
           "Объединённые строки приведены для справки.", "", "## Контрольные наборы"]
    table(out,[(k,total[k]) for k in ["hive_domain","hive_entity","o","p"]])
    out.append("## Ошибки на контрольных наборах")
    out.extend(["","| Набор | Тип | Целиком | Частично | Пропущено |","|---|---|---:|---:|---:|"])
    for k in ("hive_domain","hive_entity","o","p"):
        for t,c in sorted(reports[k]["stats"].items()):
            if t.startswith("type/"):
                out.append(f"| {k} | {t[5:]} | {ratio(c.get('full',0),c['n'])} | {c.get('partial',0)} | {c.get('miss',0)} |")
    out.extend(["","## Корпуса разработки", "",
                "Исходная версия измерена по сохранённым выходам модели до изменения правил. "
                "Новая версия проверена через LocalMasker.redact. У Sanorian и alrosait ограниченная разметка."])
    before = load("external95_development_before.json")
    table(out,[(k+" до",before[k]) if old else (k,total[k])
               for k in ["weak_v2","domain","alrosait"] for old in [True,False]])
    out.append("## Регрессия прежних наборов")
    names = ["challenge","holdout","freeform","unseen","final","val","test","recovered","complete","synthetic",*"abcdefghijklmn"]
    table(out,[(k.upper() if len(k)==1 else k,total[k]) for k in names]+[
        ("L–N до",sum((Counter(before[k]) for k in "lmn"),Counter())),
        ("L–N",sum((Counter(total[k]) for k in "lmn"),Counter()))])
    company = load("company_external95.json")
    m = company["messages"]
    keys = ("Адрес","ЭлектроннаяПочта","Телефон","Description")
    m.update(n=sum(m[k] for k in keys),full=sum(m[k+"_full"] for k in keys))
    if (m["texts"],company["questions"]["texts"],company["names"]["n"]) != (3036,6,512):
        raise ValueError("Incomplete company run")
    out += ["## Компания", "", f"В {m['texts']} сообщениях закрыто {ratio(m['full'],m['n'])} известных значений. "
            f"Полностью защищены по известным меткам {ratio(m['full_texts'],m['positive_texts'])} сообщений. "
            f"В шести вопросах закрыто {company['questions']['full']}/{company['questions']['n']} известных имён. "
            "Разметка частичная, общую точность на этих данных оценить нельзя."]
    table(out,[("Падежные примеры",dict(company["names"],clean_texts=0))])
    Path("EXTERNAL95_TABLES.md").write_text("\n".join(out),encoding="utf8")
    print("Failed:",[k for k,r in reports.items() if not r["passed"]])
    return all(r["passed"] for r in reports.values()) and passes(company["names"]) and coverage(m) and coverage(company["questions"])


if __name__ == "__main__":
    raise SystemExit(0 if build() else 1)
