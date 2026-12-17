import unittest
from collections import Counter, defaultdict
from audit95 import update, redact_spans
from evaluate import covered
from local_ner import LocalMasker
from privacy95 import combine
from verify_context95 import passes


class PrecisionTests(unittest.TestCase):
    def test_denominators(self):
        for key in ("masked", "positive_texts", "n"):
            c = dict(full=1, n=1, full_texts=1, positive_texts=1, masked=1, correct=1)
            c[key] = 0
            self.assertFalse(passes(c))
        self.assertFalse(passes(dict(full=1, n=1, full_texts=1, positive_texts=1)))

    def test_union(self):
        stats = defaultdict(Counter)
        update(stats, "1 23!", [(0, 4, "DOC")], [(0, 3), (2, 5)])
        self.assertEqual(stats["total"]["correct"], 3)
        self.assertEqual(stats["total"]["masked"], 4)
        self.assertFalse(passes(stats["total"]))

    def test_fields(self):
        for prefix, value in [
            ("Дата рождения: ", "03.09.1981"),
            ("Номер словами: ", "ноль два четыре девять семь один восемь три два один"),
            ("Паспорт: ", "32 45 673001"),
            ("СНИЛС: ", "111-222-333 44"),
            ("Моб. ", "+7 900 000 00 01"),
        ]:
            with self.subTest(prefix=prefix):
                text = prefix + value
                hit = covered(combine(text, [], contextual=True))
                self.assertEqual(hit, set(range(len(prefix), len(text))))

    def test_negative(self):
        for text in (
            "Поставка на 14.11.2026",
            "Заказ № 88005553535",
            "Партия 000123456789",
            "Операция по счёту завершена",
        ):
            self.assertFalse(combine(text, [], contextual=True))

    def test_real_preview(self):
        masker = LocalMasker()
        text = "Связь через workshop@example.org или @quiet_birch."
        hits = covered(redact_spans(masker, text))
        self.assertTrue(
            all(i in hits for i in range(text.index("@quiet"), len(text) - 1))
        )
        self.assertTrue(
            all(i in hits for i in range(text.index("workshop"), text.index(" или")))
        )
        self.assertFalse(set(range(5)) & hits)

    def test_contextual_values(self):
        for prefix, value in [
            ("Пишу под ником ", "Лесной_Звон"),
            ("Диплом № ", "ЛКТ 6543210"),
            ("Получатель, корр. счёт ", "30101 810 0000 00000001"),
            ("У неё ", "нарушение координации"),
            ("У меня ", "непереносимость молочного белка"),
            ("Живу ", "в крайнем доме, где растут два дуба"),
            ("Найдите ", "той самой участнице, которая принесла папку"),
            ("Адрес ", "ЖК «Озеро», дом 47"),
        ]:
            with self.subTest(value=value):
                text = prefix + value + ", уточните."
                hits = covered(combine(text, [], contextual=True))
                self.assertTrue(set(range(len(prefix), len(prefix + value))) <= hits)
                self.assertFalse(hits & set(range(len(prefix + value),len(text))))

    def test_negative_fields(self):
        for text in ("Номер заявки 20261216", "Артикул 40702810000000000001",
                     "Проверьте давление воды", "Партия 1100, тираж 250"):
            self.assertFalse(combine(text, [], contextual=True))

    def test_exact_gate(self):
        c = dict(full=95, n=100, full_texts=95, positive_texts=100, masked=100, correct=95)
        self.assertFalse(passes(c))
        c["full"] += 1
        self.assertTrue(passes(c))
