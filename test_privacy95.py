import unittest
from unittest.mock import patch

from audit95 import update, Counter, defaultdict
from evaluate import covered
from local_ner import LocalMasker
from privacy95 import combine, LocalValues


class PrivacyTests(unittest.TestCase):
    def test_fragment(self):
        text = "у Аль-Хакима, сегодня"
        self.assertEqual(covered(combine(text, [(7, 9, 0.003)])), set(range(2, 12)))

    def test_structured(self):
        for value in [
            "+7 (800) 123-45-67",
            "e.v+office@example.net",
            "2001:db8::1",
            "1111 **** **** 5678",
            "И. В. Новиков",
            "VI-ЯА № 785423",
            "42301010101234567890",
        ]:
            with self.subTest(value=value):
                self.assertEqual(covered(combine(value, [])), set(range(len(value))))

    def test_metric(self):
        stats = defaultdict(Counter)
        update(stats, "я А. Б", [(2, 6, "N")], [(0, 3), (5, 6)])
        self.assertEqual(stats["total"]["partial"], 1)
        self.assertEqual(stats["total"]["extra_alnum"], 1)
        self.assertEqual(stats["total"]["full"], 0)

    @patch("privacy95.detector95", return_value=lambda s: combine(s, []))
    def test_preview(self, _):
        masker = LocalMasker("privacy95")
        text = "Напиши @username или test@demo.com"
        redacted, mapping = masker.redact(text)
        self.assertEqual(redacted, "Напиши [PII_1] или [PII_2]")
        self.assertIsInstance(mapping, LocalValues)
        self.assertEqual(mapping.restore(redacted), text)
        with self.assertRaises(ValueError):
            masker.redact("[PII_2]")
        with self.assertRaises(KeyError):
            masker.redact("")[1].restore(redacted)
        clean = "Отгрузили 124 листа за июнь."
        self.assertEqual(masker.redact(clean)[0], clean)
