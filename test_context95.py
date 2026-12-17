import unittest
from unittest.mock import patch
from collections import Counter, defaultdict
from audit95 import update
from local_ner import LocalMasker
from privacy95 import combine
from verify_context95 import passes


class ContextTests(unittest.TestCase):
    def test_gate(self):
        for full, texts, correct, ok in [
            (96, 95, 95, True),
            (95, 100, 100, False),
            (99, 94, 100, False),
            (100, 100, 94, False),
        ]:
            self.assertEqual(
                passes(
                    dict(
                        masked=100,
                        correct=correct,
                        full=full,
                        n=100,
                        full_texts=texts,
                        positive_texts=100,
                    )
                ),
                ok,
            )
        self.assertFalse(passes(Counter()))

    def test_message_unit(self):
        counters = defaultdict(Counter)
        update(counters, "А Б", [(0, 1, "A"), (2, 3, "B")], [(0, 1)])
        update(counters, "нет", [], [(0, 1)])
        c = counters["total"]
        self.assertEqual((c["full"], c["full_texts"], c["positive_texts"]), (1, 0, 1))
        self.assertEqual(c["clean_changed"], 1)

    @patch(
        "privacy95.detector95", return_value=lambda s: combine(s, [], contextual=True)
    )
    def test_roundtrip(self, factory):
        masker = LocalMasker()
        factory.assert_called_once_with(contextual=True)
        for value in [
            "г. Угловой, ул. Сухая, д. 16, кв. 8",
            "В. Котов",
            "на приёме у стоматолога",
            "человек в клетчатом пальто",
        ]:
            original = "Запись: " + value + "!"
            masked, values = masker.redact(original)
            self.assertEqual(masked, "Запись: [PII_1]!")
            self.assertEqual(values.restore(masked), original)

    def test_keep_separate(self):
        text = "Сроки с мая по 15 июня, доплата 1234 руб."
        self.assertFalse(combine(text, [], contextual=True))
