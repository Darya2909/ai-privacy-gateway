"""Extra overlap checks on raw BIO tokens, including unalignable training rows."""
import csv
import json
from pathlib import Path
from collections import Counter
from blind95 import normalize
from check_external95 import index
from evaluate import project
from names_eval import examples
from external95 import rows, DEV, TEST
from corpus import annotated
from run_external95 import record


def token_index():
    forms, texts, values = set(),set(),set()
    n = 0
    with Path("assets/train/train.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            n += 1
            words = json.loads(row["tokens"])
            tags = json.loads(row["ner_tags"])
            result = []
            fragments = []
            prev = None
            for w,t in zip(words,tags,strict=True):
                if t == "O":
                    result.append(w)
                elif t.startswith("I-") and prev and prev[2:] == t[2:]:
                    fragments[-1] += w
                else:
                    fragments.append(w)
                    result.append("_")
                prev = t
            values.update(normalize(v) for v in fragments if len(normalize(v))>=6)
            texts.add(normalize("".join(words)))
            forms.add(normalize("".join(result)))
    return n,texts,forms,values


def supplement():
    n,texts,forms,values = token_index()
    local = {normalize(s) for _,s,_ in project()}
    local.update(normalize(s) for s,_ in examples())
    result = dict(training_rows=n)
    for k in (*DEV,*TEST,"o","p"):
        if k in DEV+TEST:
            data = rows(k,Counter())
        else:
            data = map(annotated,Path(f"assets/fresh95_{k}.txt").read_text(encoding="utf-8-sig").splitlines())
        t,f,v = index(data,Counter())
        result[k] = dict(token_texts=len(t & texts),token_forms=len(f & forms),
                         values=len(v & values),local_texts=len(t & local))
    return result


if __name__ == "__main__":
    record(Path("results/external95_supplement.json"),supplement())
