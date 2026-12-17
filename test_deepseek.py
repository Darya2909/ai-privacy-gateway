import unittest
from deepseek_eval import samples
from evaluate import covered
from privacy95 import combine


class DeepSeekTests(unittest.TestCase):
    def test_sets(self):
        seen = set()
        for key in "abcde":
            rows = list(samples(key))
            self.assertEqual(len(rows), 80)
            self.assertEqual(sum(bool(sp) for _, sp in rows), 70)
            for s, sp in rows:
                self.assertNotIn(s, seen)
                seen.add(s)
                for a, b, tag in sp:
                    self.assertTrue(s[a:b].strip() and tag.isupper())

    def test_boundaries(self):
        for value in [
            "Р. К.",
            "9 января 1997 года",
            "16.02.1998",
            "г. Зимний, Круглый бульвар, д. 55",
            "клиент, который заказывал шкаф со стеклом",
            "тяжёлый приступ мигрени",
            "женщина с пакетом, у которой потерялась карта",
        ]:
            with self.subTest(value=value):
                text = f"Запись: {value}, проверьте."
                hits = covered(combine(text, [], contextual=True))
                self.assertTrue(
                    all(i in hits or c.isspace() for i, c in enumerate(value, 8))
                )
                self.assertFalse(
                    any(i in hits for i in range(len(text) - 10, len(text)))
                )

    def test_ordinary(self):
        for s in ["Срок до 15 мая, сумма 1980 рублей.", "Нужны 4 кресла и 12 столов."]:
            self.assertFalse(combine(s, [], contextual=True))
