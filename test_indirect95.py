import unittest

from evaluate import covered
from indirect95 import refine
from formats95 import DATE


class IndirectTests(unittest.TestCase):
    def assert_phrase(self, text, phrase):
        start = text.index(phrase)
        hits = covered(refine(text,[],DATE))
        self.assertEqual(hits,set(range(start,start+len(phrase))))

    def test_role(self):
        self.assert_phrase("Видели пожилого электрика, который живёт у реки и носит берет?",
                           "пожилого электрика, который живёт у реки и носит берет")

    def test_verb(self):
        self.assert_phrase("Сосед, который носит очки передал письмо.",
                           "Сосед, который носит очки")

    def test_negatives(self):
        for text in ["После того, что произошло, проверим заказ.",
                     "Выберите тот тип бумаги, который вам нужен.",
                     "Покупатель взял товар, артикул ММ-128."]:
            self.assertFalse(list(refine(text,[],DATE)))

    def test_identifier(self):
        self.assert_phrase("Срок действия паспорта РФ 30 55 456789", "30 55 456789")

    def test_contact(self):
        self.assert_phrase("Код безопасности карты — 487", "487")
