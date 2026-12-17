import unittest
from evaluate import covered
from general95 import finish


class CompletionTests(unittest.TestCase):
    def test_numeric_business_context(self):
        text = "Ваш заказ № 882201"
        self.assertEqual(list(finish(text,[(12,len(text))])),[])

    def test_keep_phone(self):
        text = "Ваш заказ 79990000001"
        self.assertIn((10,len(text)),list(finish(text,[(10,len(text))])))

    def test_indirect(self):
        text="Это дочь директора местной школы."
        self.assertEqual(covered(finish(text,[])),set(range(4,len(text)-1)))

    def test_composite(self):
        text="Пропуск № АВ-23/6789"
        self.assertIn((10,len(text)),list(finish(text,[])))
