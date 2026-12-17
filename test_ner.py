import unittest
from corpus import corpus, train_data, annotated, labels
from local_ner import LocalMasker
from llm_anonymizer import restore


class LocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = LocalMasker("crf")

    def test_roundtrip(self):
        for text in [
            "Сколько начислили Грачёвой Вере?",
            "Заказы Нагорновой Веры",
            "Связь через user@example.org",
        ]:
            result, vault = self.model.redact(text)
            self.assertIn("[PII_1]", result)
            self.assertEqual(restore(result, vault).text, text)
            self.assertNotIn("Веры", result)
            self.assertNotIn("Вере", result)
            self.assertNotIn("@", result)

    def test_collision(self):
        with self.assertRaises(ValueError):
            self.model.redact("литерал [PII_1]")

    def test_empty(self):
        self.assertEqual(self.model.redact("")[0], "")

    def test_overlap(self):
        model = LocalMasker("rules")
        model.predict = lambda s: [(4, 8), (2, 6)]
        self.assertEqual(model.redact("0123456789")[0], "01[PII_1]89")

    def test_split(self):
        train = {s for s, _ in train_data()}
        test = {s for s, _ in corpus("test")}
        self.assertFalse(train & test)
        self.assertEqual(len(test), 2839)

    def test_annotation(self):
        text, spans = annotated("Где {NAME:Иван}?")
        self.assertEqual(text, "Где Иван?")
        self.assertEqual(labels([(0, 3), (4, 6), (6, 8), (8, 9)], spans), [0, 1, 1, 0])


if __name__ == "__main__":
    unittest.main()
