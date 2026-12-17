"""Integration checks for the local RuBERT-base INT8 artifact."""

import unittest

from corpus import ROOT, WEIGHTS


@unittest.skipUnless(
    (WEIGHTS / "base.int8.safetensors").exists()
    and (ROOT / "base/tokenizer.json").exists(),
    "Run fetch_models.py base and bert_trial.py --quantize-base first",
)
class QuantizedBertTests(unittest.TestCase):
    def test_cpu_inference(self):
        for mode in ("base8", "base8w"):
            with self.subTest(mode=mode):
                self.check_backend(mode)

    def check_backend(self, mode):
        import torch
        from bert_trial import load, Int8Embedding

        torch.set_num_threads(2)
        tok, model = load(mode)
        self.assertFalse(any(t.is_meta for t in model.buffers()))
        self.assertEqual(
            any(isinstance(m, torch.nn.Linear) for m in model.modules()),
            mode == "base8w",
        )
        self.assertIsInstance(model.bert.embeddings.word_embeddings, Int8Embedding)
        self.assertEqual(model.bert.embeddings.word_embeddings.weight.dtype, torch.int8)
        if mode == "base8":
            self.assertEqual(model.classifier.weight().dtype, torch.qint8)
        else:
            self.assertEqual(model.classifier.weight.dtype, torch.float32)
        text = "Почта для связи: test@example.com"
        e = tok.encode(text)
        with torch.inference_mode():
            logits = model(torch.tensor([e.ids])).logits[0]
        self.assertTrue(torch.isfinite(logits).all())
        marked = {
            i
            for (a, b), tag in zip(e.offsets, logits.argmax(-1).tolist())
            if tag
            for i in range(a, b)
        }
        self.assertTrue(set(range(text.index("test"), len(text))) <= marked)
        self.assertNotIn(0, marked)
