from pathlib import Path
p=Path('company95.py')
s=p.read_text(encoding="utf8").replace('    predict = detector95(contextual=contextual)','''    if contextual:
        from local_ner import LocalMasker
        from audit95 import redact_spans
        masker = LocalMasker()
        def predict(s):
            return redact_spans(masker, s)
    else:
        predict = detector95()''').replace('            n=1,','''            n=1, positive_texts=1, full_texts=int(gold <= hits),
            masked=sum(not s[i].isspace() for i in hits), correct=len(gold & hits),''')
p.write_text(s,encoding='utf8')
p=Path('verify_context95.py')
s=p.read_text().replace('def passes(c):','def coverage(c):').replace('c[num] * 100 >= 95 * c[den]','c.get(num, 0) * 100 >= 95 * c[den] + int(num == "full")').replace('c[den] > 0','c.get(den, 0) > 0').replace('def evaluate():','''def passes(c):
    return coverage(c) and c.get("masked",0)>0 and 100*c.get("correct",0)>=95*c["masked"]


def evaluate():''').replace('    synthetic =','''    combined = defaultdict(Counter)
    for split in ("test","recovered"):
        for key, counts in report[split]["stats"].items():
            combined[key].update(counts)
    report["complete"] = dict(stats=combined,passed=passes(combined["total"]))
    synthetic =''').replace('and passes(messages)','and coverage(messages)').replace('and passes(company["questions"])','and coverage(company["questions"])').replace('and names["full"] * 100 >= 95 * names["n"]','and passes(names)')
p.write_text(s,encoding='utf8')
p=Path('test_context95.py')
s=p.read_text().replace('for full, texts, ok in [(95, 95, True), (94, 100, False), (99, 94, False)]:','''for full, texts, correct, ok in [(96, 95, 95, True), (95, 100, 100, False), (99, 94, 100, False), (100, 100, 94, False)]:''').replace('dict(full=full','dict(masked=100,correct=correct,full=full')
p.write_text(s)
