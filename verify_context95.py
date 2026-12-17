"""Aggregate-only regression gate. Never pool sets to compensate for failures."""

import json
from pathlib import Path
from collections import Counter, defaultdict
from audit95 import update, cached
from corpus import annotated, train_data, corpus
from privacy95 import combine, directory
from scores95 import scorer


def coverage(c):
    return all(
        c.get(den, 0) > 0 and c.get(num, 0) * 100 >= 95 * c[den] + int(num == "full")
        for num, den in [("full", "n"), ("full_texts", "positive_texts")]
    )


def passes(c):
    return (
        coverage(c)
        and c.get("masked", 0) > 0
        and 100 * c.get("correct", 0) >= 95 * c["masked"]
    )


def evaluate():
    known = directory()
    score = scorer()
    report = {}
    seen = {s for split in ("train", "test") for s, _ in corpus(split)}

    def run(name, rows):
        stats = defaultdict(Counter)
        for s, sp, scores in rows:
            if name in ("challenge", "holdout", "freeform", "unseen", "final"):
                if s in seen:
                    raise ValueError("Duplicate freeform example")
                seen.add(s)
            update(stats, s, sp, combine(s, scores, known, contextual=True))
        c = stats["total"]
        report[name] = dict(stats=stats, passed=passes(c))
        print(name, passes(c), c, flush=True)

    for name in ["challenge", "holdout", "freeform", "unseen", "final"]:
        samples = [
            annotated(line)
            for line in Path(name + "95.txt").read_text(encoding="utf8").splitlines()
        ]
        run(name, ((s, sp, score(s)) for s, sp in samples))
    for split in ("val", "test"):
        run(split, cached(split))
    c = report["test"]["stats"]["total"]
    assert (c["texts"], c["n"], c["gold"]) == (2839, 5601, 60224)
    original = {s for s, _ in corpus("test")}
    complete = list(corpus("test", ignore_case=True))
    assert len(complete) == 2841
    recovered = [(s, sp) for s, sp in complete if s not in original]
    assert len(recovered) == 2
    run("recovered", ((s, sp, score(s)) for s, sp in recovered))
    combined = defaultdict(Counter)
    for split in ("test", "recovered"):
        for key, counts in report[split]["stats"].items():
            combined[key].update(counts)
    report["complete"] = dict(stats=combined, passed=passes(combined["total"]))
    synthetic = train_data()[6000:]
    assert len(synthetic) == 600
    run("synthetic", ((s, sp, score(s)) for s, sp in synthetic))
    Path("results/context95.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    company = json.loads(
        Path("results/company_context95.json").read_text(encoding="utf8")
    )
    messages = company["messages"]
    fields = ("Адрес", "Телефон", "ЭлектроннаяПочта", "Description")
    messages["n"] = sum(messages[k] for k in fields)
    messages["full"] = sum(messages[k + "_full"] for k in fields)
    names = company["names"]
    assert (
        messages["texts"] == 3036
        and names["n"] == 512
        and company["questions"]["texts"] == 6
    )
    return (
        all(x["passed"] for x in report.values())
        and coverage(messages)
        and coverage(company["questions"])
        and passes(names)
    )


if __name__ == "__main__":
    from deepseek_eval import main as deepseek_tests

    original_ok = evaluate()
    deepseek_ok = deepseek_tests(list("abcde"))
    from blind95 import run

    regression_ok = run(keys="fgh", regression=True)
    independent_ok = run(keys="ijk", regression=True)
    robust_ok = run(keys="lmn", regression=True) if Path("results/robust95_first.json").exists() else False
    raise SystemExit(
        0 if original_ok and deepseek_ok and regression_ok and independent_ok and robust_ok else 1
    )
