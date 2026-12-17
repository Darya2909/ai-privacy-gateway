import csv
import json
import random
import re
from pathlib import Path

ROOT = Path("assets")
WEIGHTS = Path("weights")
WEIGHTS.mkdir(exist_ok=True)


def corpus(split, *, ignore_case=False):
    with (ROOT / split / f"{split}.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            text = row["text"]
            pos, spans = 0, []
            words, tags = map(json.loads, (row["tokens"], row["ner_tags"]))
            for word, tag in zip(words, tags, strict=True):
                i = text.find(word, pos)
                if i < 0 and ignore_case:
                    match = re.compile(re.escape(word), re.I).search(text, pos)
                    if match:
                        i = match.start()
                if i < 0:
                    break
                pos = i + len(word)
                if tag.startswith("I-") and spans and spans[-1][2] == tag[2:]:
                    spans[-1][1] = pos
                elif tag != "O":
                    spans.append([i, pos, tag[2:]])
            else:
                yield text, spans


def annotated(template):
    text, spans, pos = "", [], 0
    for m in re.finditer(r"\{(\w+):([^}]+)\}", template):
        text += template[pos : m.start()]
        spans.append([len(text), len(text) + len(m[2]), m[1]])
        text += m[2]
        pos = m.end()
    return text + template[pos:], spans


def train_data():
    rows = list(corpus("train"))
    rng = random.Random(317)
    rng.shuffle(rows)
    rows = rows[:6000]
    for i in range(600):
        name = rng.choice(
            [
                "Поляковой Анне",
                "Михаилу Ветрову",
                "Юдиной Инне",
                "Василию Петровичу",
                "Марии",
                "Олегу Тимофеевичу",
            ]
        )
        street = rng.choice(
            ["Кленовая", "Мостовая", "Сосновая", "Новосельская", "Болотная"]
        )
        addr = f"г. Липовск, ул. {street}, д. {rng.randint(1, 99)}, кв. {rng.randint(1, 200)}"
        rows.append(
            annotated(
                rng.choice(
                    [
                        "Заказ № %d на сумму 15000 рублей. Доставка завтра." % i,
                        "Смените адрес доставки на {ADDRESS:" + addr + "}.",
                        "Передай {NAME:" + name + "} накладную по заказу " + str(i),
                        "Сколько заплатили {NAME:" + name + "} за май?",
                        "Кому: {NAME:" + name + "}, куда: {ADDRESS:" + addr + "}",
                        "Связь через {EMAIL:client%d@example.org}." % i,
                    ]
                )
            )
        )
    return rows


def labels(offsets, spans):
    return [
        int(any(a < j and b > i for a, b, _ in spans)) if j > i else -100
        for i, j in offsets
    ]
