"""Additional generated questions. No names are written to the output."""

import os

os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
import json
import sys
from pathlib import Path
from local_ner import rows, shared, detector
from evaluate import covered
import pymorphy3


def examples():
    morph = pymorphy3.MorphAnalyzer()

    def change(w, role, case):
        for p in morph.parse(w):
            if role in p.tag and "nomn" in p.tag:
                form = p.inflect({case})
                if form:
                    return form.word.capitalize()
        return None

    clients = rows("Catalog_Контрагенты")
    people = {
        r["Description"] for r in clients if r["ТипКонтрагента"] == "Физическое лицо"
    }
    people.update(r["Description"] for r in rows("Catalog_ФизическиеЛица"))
    seen = set()
    for person in sorted(people):
        words = person.split()
        if len(words) < 2:
            continue
        for case, template in [
            ("gent", "Есть ли задолженность у {} за июнь?"),
            ("datv", "Что отгрузили {} на прошлой неделе?"),
        ]:
            pair = [change(words[0], "Surn", case), change(words[1], "Name", case)]
            if not all(pair):
                continue
            name = " ".join(pair)
            s = template.format(name)
            if s not in seen:
                seen.add(s)
                start = s.index(name)
                yield (
                    s,
                    {i for i in range(start, start + len(name)) if not s[i].isspace()},
                )


if __name__ == "__main__":
    data = list(examples())
    rules = shared()
    cache = [covered(rules(s)) for s, _ in data]
    for name in sys.argv[1:]:
        pred = detector(name)
        alone = both = over = 0
        for (s, gold), known in zip(data, cache):
            hits = covered(pred(s))
            alone += int(gold <= hits)
            both += int(gold <= hits | known)
            over += int(any(s[i].isalnum() for i in (known | hits) - gold))
        report = dict(total=len(data), alone=alone, combined=both, excess=over)
        Path("results").mkdir(exist_ok=True)
        Path("results", name + ".names.json").write_text(json.dumps(report, indent=2))
        print(name, report, flush=True)
