import os

import collections
import sys
import time
import json
import re
from corpus import corpus
from pathlib import Path
from local_ner import DATA, detector, shared, rows

if __name__ == "__main__":
    for var in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]:
        os.environ[var] = "2"


def project():
    questions = json.loads((DATA / "examples.json").read_text(encoding="utf8"))
    for q in questions:
        s = q["вопрос"]
        spans = []
        for person in ("Нагорновой Веры", "Грачёвой Вере"):
            if person in s:
                i = s.index(person)
                spans.append((i, i + len(person), "PERSON"))
        yield "questions", s, spans
    clients = rows("Catalog_Контрагенты")
    patterns = {}
    for key in ["Адрес", "Телефон", "ЭлектроннаяПочта", "Description"]:
        values = {
            r[key]
            for r in clients
            if r[key]
            and (key != "Description" or r["ТипКонтрагента"] == "Физическое лицо")
        }
        patterns[key] = re.compile(
            "|".join(map(re.escape, sorted(values, key=lambda v: (-len(v), v))))
        )
    for message in rows("InformationRegister_Сообщения"):
        s = message["Текст"]
        spans = [
            (m.start(), m.end(), label)
            for label, p in patterns.items()
            for m in p.finditer(s)
        ]
        yield "messages", s, spans


def covered(spans):
    return {i for a, b, *_ in spans for i in range(a, b)}


def measure(name):
    pred = detector(name)
    common = shared() if name != "rules" else lambda s: []
    pred("Тестовый текст для прогрева.")
    stats = collections.defaultdict(collections.Counter)
    times = []
    for group, s, spans in [("public", s, sp) for s, sp in corpus("test")] + list(
        project()
    ):
        valid = {i for i, c in enumerate(s) if not c.isspace()}
        gold = covered(spans) & valid
        t = time.perf_counter()
        raw = pred(s)
        times.append((time.perf_counter() - t) * 1000)
        both = raw + common(s)
        for version, hits in [("alone", raw), ("combined", both)]:
            c = stats[group + "_" + version]
            c["texts"] += 1
            marked = covered(hits) & valid
            if group != "messages":
                c["correct_chars"] += len(gold & marked)
                c["masked_chars"] += len(marked)
                c["gold_chars"] += len(gold)
            for a, b, tag in spans:
                key = tag if group == "messages" else "all"
                goal = set(range(a, b)) & valid
                if goal:
                    c[key] += 1
                    c[key + "_full"] += int(goal <= marked)
    times.sort()
    report = {
        "name": name,
        "median_ms": round(times[len(times) // 2], 3),
        "p95_ms": round(times[int(0.95 * len(times))], 3),
        "stats": dict(stats),
    }
    Path("results").mkdir(exist_ok=True)
    Path("results", name + ".json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(name, report["median_ms"], stats["public_combined"], flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        measure(name)
