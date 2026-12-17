"""Company records stay in process. Only aggregate counts go to disk."""

import time
from collections import Counter, defaultdict
from pathlib import Path
import json
from evaluate import project, covered
from names_eval import examples
from privacy95 import detector95
from audit95 import update
from corpus import annotated


def measure(contextual=False):
    if contextual:
        from local_ner import LocalMasker
        from audit95 import redact_spans

        masker = LocalMasker()

        def predict(s):
            return redact_spans(masker, s)
    else:
        predict = detector95()
    predict("Прогрев.")
    report = defaultdict(Counter)
    times = []
    for group, s, sp in project():
        start = time.perf_counter()
        pred = predict(s)
        times.append((time.perf_counter() - start) * 1000)
        if group == "messages":
            hits = covered(pred)
            report[group]["texts"] += 1
            gold = {i for i in covered(sp) if not s[i].isspace()}
            if gold:
                report[group]["positive_texts"] += 1
                report[group]["full_texts"] += int(gold <= hits)
            for a, b, t in sp:
                goal = {i for i in range(a, b) if not s[i].isspace()}
                if goal:
                    report[group][t] += 1
                    report[group][t + "_full"] += int(goal <= hits)
        else:
            update(report, s, sp, pred)
    report["questions"] = report.pop("total")
    times.sort()
    report["cpu_ms"] = {
        k: round(times[int(len(times) * p)], 3)
        for k, p in [("p50", 0.5), ("p95", 0.95)]
    }
    for s, gold in examples():
        hits = covered(predict(s))
        report["names"].update(
            n=1,
            positive_texts=1,
            full_texts=int(gold <= hits),
            masked=sum(not s[i].isspace() for i in hits),
            correct=len(gold & hits),
            full=int(gold <= hits),
            excess=int(any(s[i].isalnum() for i in hits - gold)),
        )
    hold = defaultdict(Counter)
    for line in Path("holdout95.txt").read_text(encoding="utf8").splitlines():
        s, sp = annotated(line)
        update(hold, s, sp, predict(s))
    report["independent"] = hold
    dest = "results/company_context95.json" if contextual else "results/company95.json"
    Path(dest).write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )
    print(report["messages"], report["names"], hold["total"])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--contextual", action="store_true")
    measure(parser.parse_args().contextual)
