"""Build aggregate tables after both runs. No source text is read."""
import json
from collections import Counter, defaultdict
from pathlib import Path


def load(name):
    return json.loads(Path("results", name + ".json").read_text(encoding="utf8"))


def ratio(a, b):
    if not b:
        return "—"
    return f"{a}/{b} ({100*a/b:.2f}%)".replace(".", ",")


def table(entries):
    yield "| Набор | Значения | Целые тексты с ПДн | Точность символов | Изменено чистых |"
    yield "|---|---:|---:|---:|---:|"
    for name, stats in entries.items():
        c = stats["total"]
        metrics = [ratio(c.get(a, 0), c[b]) for a,b in (
            ("full","n"), ("full_texts","positive_texts"),
            ("correct","masked"), ("clean_changed","clean_texts"))]
        yield "| " + " | ".join([name, *metrics]) + " |"


def breakdown(stats):
    yield "| Группа | Целиком | Частично | Пропущено |"
    yield "|---|---:|---:|---:|"
    for key,c in sorted(stats.items()):
        if key == "total":
            continue
        yield f'| {key} | {ratio(c.get("full",0), c["n"])} | {c.get("partial",0)} | {c.get("miss",0)} |'


def aggregate(data):
    combined = defaultdict(Counter)
    for stats in data.values():
        for key,c in stats.items():
            combined[key].update(c)
    return combined


def report():
    first = load("robust95_first")
    if first != load("robust95_repeat"):
        raise ValueError("Independent runs differ")
    dev = {k:v["stats"] for k,v in load("context95").items()}
    if dev["complete"] != load("preview95")["stats"]:
        raise ValueError("Cached and direct results differ")
    for key in "abcde":
        dev[key.upper()] = load("deepseek_" + key)["stats"]
    for file in ("blind95","independent95"):
        dev.update({k.upper():v["stats"] for k,v in load(file).items()})
    new = {k.upper():v["stats"] for k,v in first.items()}
    new["L–N"] = aggregate(new)
    yield "## Новые тексты L–N\n"
    yield from table(new)
    yield "\n### Ошибки по типам и форматам на L–N\n"
    yield from breakdown(new["L–N"])
    yield "\n## Известные наборы\n"
    yield from table(dev)
    yield "\n### Ошибки на полном публичном тесте\n"
    yield from breakdown(dev["complete"])


if __name__ == "__main__":
    Path("ROBUST95_TABLES.md").write_text("\n".join(report())+"\n", encoding="utf8")
