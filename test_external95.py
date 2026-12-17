import unittest
from collections import Counter
from details95 import details
from external95 import align, tokens
from verify_context95 import passes


class ExternalTests(unittest.TestCase):
    def test_inclusive_offsets(self):
        self.assertEqual(tokens(dict(tokenized_text=["x","яя","-","7"],ner=[[1,3,"id"]])),
                         ("x яя - 7",[(2,8,"id")]))

    def test_repeated(self):
        issues = Counter()
        s, spans = align(dict(text="abc abc",entities=[dict(text="abc",type="name")]*2),issues)
        self.assertEqual(spans,[(0,3,"name"),(4,7,"name")])
        self.assertEqual(issues["ambiguous_labels"],2)
        self.assertEqual(align(dict(text=s,entities=[]),issues),(s,[]))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            align(dict(text="abc",entities=[dict(text="b",start=0,end=1,type="id")]),Counter())
        with self.assertRaises(ValueError):
            tokens(dict(tokenized_text=["x"],ner=[[0,1,"id"]]))

    def test_fields(self):
        for phrase in ("после протезирования коленного сустава","сколиоз III степени",
                       "женщина с татуировкой и пирсингом в носу","48 9021635"):
            self.assertIn((0,len(phrase)),list(details(phrase,[])))
        self.assertFalse(list(details("Договор в двух экземплярах.",[])))

    def test_strict(self):
        c = dict(full=95,n=100,full_texts=95,positive_texts=100,correct=95,masked=100)
        self.assertFalse(passes(c))
        c["full"] += 1
        self.assertTrue(passes(c))
