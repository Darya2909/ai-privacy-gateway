"""Local-only span detectors. Never forward their output automatically."""

from corpus import ROOT
import json
import re
import sys
from pathlib import Path
from functools import lru_cache

sys.path.insert(0, str(ROOT / "libs"))
sys.path.insert(0, "llm-anonymizer.zip/llm-anonymizer")
DATA = Path("uchebnye-dannye")


def rows(table):
    return json.loads((DATA / "odata" / (table + ".json")).read_text(encoding="utf8"))[
        "value"
    ]


def shared():
    import pymorphy3
    from llm_anonymizer.detectors import RegexDetector

    morph = pymorphy3.MorphAnalyzer()
    regex = RegexDetector()
    names = set()

    @lru_cache(maxsize=30000)
    def forms(s):
        return {
            p.normal_form
            for p in morph.parse(s)
            if {"Name", "Surn", "Patr"} & set(p.tag.grammemes)
        }

    addresses = set()
    for r in rows("Catalog_ФизическиеЛица") + rows("Catalog_Контрагенты"):
        person = (
            r["Description"] if r.get("ТипКонтрагента") != "Юридическое лицо" else ""
        )
        for w in re.findall(
            "[А-ЯЁа-яё]{3,}", person + " " + (r.get("КонтактноеЛицо") or "")
        ):
            names.update(forms(w.lower()))
        address = r.get("Адрес") or r.get("АдресРегистрации")
        if address:
            addresses.add(address)
    known = re.compile(
        "|".join(map(re.escape, sorted(addresses, key=lambda a: (-len(a), a)))), re.I
    )

    def predict(s):
        result = [(e.start, e.end) for e in regex.detect(s)]
        result.extend(m.span() for m in known.finditer(s))
        result.extend(
            m.span()
            for m in re.finditer(r"\b[А-ЯЁа-яё]{3,}\b", s)
            if forms(m[0].lower()) & names
        )
        return result

    return predict


def detector(name):
    if name in ("privacy95", "context95"):
        from privacy95 import detector95
        return detector95(contextual=name == "context95")
    if name == "rules":
        return shared()
    if name in ("crf", "small", "cnn", "student"):
        from compact import predictor

        return predictor(name)
    if name == "slovnet":
        from slovnet import NER
        from navec import Navec
        import importlib.util

        root = Path(importlib.util.find_spec("natasha").origin).parent
        ner = NER.load(str(next(root.rglob("slovnet_ner*.tar"))))
        ner.navec(Navec.load(str(next(root.rglob("navec*.tar")))))
        return (
            lambda s: [
                (x.start, x.stop) for x in ner(s).spans if x.type in ("PER", "LOC")
            ]
            if s.strip()
            else []
        )
    if name in ("a1", "a1fp"):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        p = ROOT / "a1"
        cfg = json.loads((p / "inference_config.json").read_text())
        tok = Tokenizer.from_file(str(p / "tokenizer.json"))
        tok.no_padding()
        tok.enable_truncation(max_length=cfg["max_length"], stride=cfg["stride"])
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        weights = "model.int8.onnx" if name == "a1" else "model.onnx"
        sess = ort.InferenceSession(
            str(p / weights), opts, providers=["CPUExecutionProvider"]
        )

        def predict(s):
            encoding = tok.encode(s)
            hits = []
            for e in [encoding] + encoding.overflowing:
                data = {
                    "input_ids": e.ids,
                    "attention_mask": e.attention_mask,
                    "token_type_ids": e.type_ids,
                }
                feed = {
                    i.name: np.array([data[i.name]], dtype=np.int64)
                    for i in sess.get_inputs()
                }
                tags = sess.run(["ner_logits"], feed)[0][0].argmax(-1).any(-1)
                hits.extend(
                    (a, b) for (a, b), tag in zip(e.offsets, tags) if tag and b > a
                )
            return hits

        return predict
    if name == "spacy":
        import spacy
        from spacy.util import load_config

        p = ROOT / "spacy"
        cfg = load_config(p / "config.cfg")["components"]["ner"]
        nlp = spacy.blank("ru")
        ner = nlp.add_pipe("ner", config={"model": cfg["model"]})
        ner.from_disk(p, exclude=["vocab"])
        return lambda s: [
            (x.start_char, x.end_char)
            for x in nlp(s).ents
            if x.label_ in ("PER", "LOC")
        ]
    if name not in ("base", "base8", "base8w", "tiny", "tiny8"):
        raise ValueError(name)
    import torch
    from bert_trial import load

    tok, model = load(name)
    tok.enable_truncation(max_length=512, stride=32)

    @torch.inference_mode()
    def predict(s):
        encoding = tok.encode(s)
        hits = []
        for e in [encoding] + encoding.overflowing:
            tags = model(torch.tensor([e.ids])).logits[0].argmax(-1).tolist()
            hits.extend((a, b) for (a, b), tag in zip(e.offsets, tags) if tag and b > a)
        return hits

    return predict


class LocalMasker:
    """Local preview with a fresh mapping for each call. No network access."""

    def __init__(self, name="context95"):
        self.predict = detector(name)
        if name == "a1" and not self.predict("Почта: test@example.com"):
            raise RuntimeError("A1 INT8 failed its smoke test. Try a1fp or tiny8.")
        self.private = name in ("privacy95", "context95")
        self.rules = shared() if name != "rules" and not self.private else lambda s: []

    def redact(self, text):
        if self.private:
            from privacy95 import LocalValues
        else:
            from llm_anonymizer import Vault, Entity

        # A literal token must never be treated as a generated reference.
        if re.search(r"\[PII_\d+\]", text):
            raise ValueError("Reserved placeholder in input")
        spans = sorted(self.predict(text) + self.rules(text))
        merged = []
        for a, b in spans:
            if not 0 <= a < b <= len(text):
                raise ValueError("invalid span")
            if merged and (a <= merged[-1][1] or text[merged[-1][1] : a].isspace()):
                merged[-1][1] = max(b, merged[-1][1])
            else:
                merged.append([a, b])
        vault = LocalValues() if self.private else Vault()
        parts = []
        pos = 0
        for a, b in merged:
            parts.append(text[pos:a])
            if self.private:
                parts.append(vault.add(text[a:b]))
            else:
                parts.append(vault.placeholder_for(Entity(a, b, "PII", text[a:b])))
            pos = b
        return "".join(parts) + text[pos:], vault


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Local masking preview only")
    parser.add_argument("model", nargs="?", default="context95")
    parser.add_argument("--examples", action="store_true")
    args = parser.parse_args()
    masker = LocalMasker(args.model)
    if args.examples:
        for q in json.loads((DATA / "examples.json").read_text(encoding="utf8")):
            print(q["id"], masker.redact(q["вопрос"])[0])
    else:
        for line in sys.stdin:
            print(masker.redact(line.rstrip())[0])
