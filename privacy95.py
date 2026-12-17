"""Local Russian PII filter. Redactions are for local use only."""

import re
from scores95 import scorer


class LocalValues:
    """Request-scoped mapping. Only restore trusted local previews."""

    def __init__(self):
        self._data = {}

    def add(self, value):
        key = f"[PII_{len(self._data) + 1}]"
        self._data[key] = value
        return key

    def restore(self, preview):
        return re.sub(r"\[PII_\d+\]", lambda m: self._data[m[0]], preview)


WORD = re.compile(r"\w+(?:[-’']\w+)*")
INITIAL = re.compile(
    r"\b(?:[А-ЯЁ][а-яё-]{2,}\s+[А-ЯЁ]\.\s*[А-ЯЁ]\.|[А-ЯЁ]\.\s*[А-ЯЁ]\.\s*[А-ЯЁ][а-яё-]{2,})"
)
RULES = [
    re.compile(pattern, re.I)
    for pattern in [
        r"(?<!\d)(?:\d{1,3}\s*\.\s*){3}\d{1,3}(?::\d{1,5})?(?!\d)",
        r"(?<!\w)(?=[a-f\d:]*:[a-f\d:]*:)[a-f\d:]{3,}(?:%\w+)?",
        r"(?<!\w)(?:[\w.+-]+@|https?://|www\s*\.\s*)[\w-]+(?:\s*\.\s*[\w-]+)*(?::\d+)?(?:[/?#][^\s,;]*)?",
        r"(?<!\w)@\w{3,}",
        r"(?<!\d)(?:\+?\d[\s().-]{0,3}){9,19}\d(?:\s*(?:ext|x|доб\.?)\s*\d+)?(?!\d)",
        r"(?<!\w)(?:[\d*хx•]{4}[\s-]*){3}[\d*хx•]{4}\b",
        r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?\b",
        r"\b(?:бик|сч[её]т|паспорт|в/у|инн|снилс|полис|права|карта)\s*[:№-]?\s*\d{6,20}\b",
        r"\b(?:[IVXLCDM]+[\s-]+)?[А-ЯЁ]{2}\s*№?\s*\d{6,7}\b",
        r"\b(?:дата рождения|родил(?:ся|ась))\s*[:—-]?\s*\d{1,2}\s*[./-]\s*\d{1,2}\s*[./-]\s*\d{2,4}\b",
        r"\b(?:г|ул|пер|просп|д|кв|корп|обл|стр)\s*\.\s*[\w/-]+(?:\s*,?\s*(?:д|кв|корп|стр|подъезд|корпус|офис)\s*\.?\s*[\d/-]+\w*)*",
        r"\b(?:улиц\w*|проспект\w*|переул\w*|шоссе|набережн\w*)\s+[\w-]+,?\s+\d+[\w/-]*",
        r"\b[\w-]+,?\s+\d+[\w/-]*\s*,?\s*(?:корпус|кв\.?|строение|подъезд)\s*\d+",
        r"\b(?:диагноз\w*|диагностир\w*|болею|страдаю|аллерги\w*|инвалидност\w*|беременн\w*)\b(?:[ \t]+[\w-]+){0,4}",
        r"\b(?:астм[аыеу]|диабет\w*|онколог\w*|гемодиализ\w*|инсульт\w*|инфаркт\w*|вич|туберкул[её]з\w*|эпилепси\w*)\b",
        r"\b(?:единственн\w*|сам(?:ый|ая|ого|ой|ому|ую)|владел\w*|хозя[ий]\w*|отец|мать)\b(?:[ \t]+[\w-]+){2,6}",
    ]
]


def directory():
    from local_ner import rows
    import pymorphy3

    morph = pymorphy3.MorphAnalyzer()
    values = set()
    for row in rows("Catalog_ФизическиеЛица") + rows("Catalog_Контрагенты"):
        for key in (
            "Адрес",
            "АдресРегистрации",
            "Телефон",
            "ЭлектроннаяПочта",
            "СНИЛС",
            "ИНН",
            "ПаспортныеДанные",
        ):
            if row.get(key):
                values.add(row[key])
        for key in ("Description", "КонтактноеЛицо"):
            if key == "Description" and row.get("ТипКонтрагента") == "Юридическое лицо":
                continue
            for word in re.findall("[А-ЯЁа-яё-]{3,}", row.get(key) or ""):
                values.add(word)
                for parse in morph.parse(word):
                    if parse.tag.grammemes & {"Name", "Surn", "Patr"}:
                        values.update(form.word for form in parse.lexeme)
    words = {v.casefold() for v in values if v.isalpha()}
    literal = re.compile(
        "|".join(
            map(
                re.escape,
                sorted(
                    (v for v in values if not v.isalpha()), key=lambda v: (-len(v), v)
                ),
            )
        ),
        re.I,
    )

    def lookup(s):
        yield from literal.finditer(s)
        yield from (m for m in WORD.finditer(s) if m[0].casefold() in words)

    return lookup


def combine(
    s, scores, known=None, threshold=0.00045, *, contextual=False, extended=True
):
    if contextual and extended:
        from precision95 import detect

        return detect(s, scores, known, threshold)
    hits = [(a, b) for a, b, p in scores if p >= threshold]
    hits.extend(m.span() for pat in [INITIAL, *RULES] for m in pat.finditer(s))
    if known is not None:
        hits.extend(m.span() for m in known(s))
    marked = bytearray(len(s))
    for a, b in hits:
        marked[a:b] = b"\1" * (b - a)
    for m in WORD.finditer(s):
        if any(marked[m.start() : m.end()]):
            hits.append(m.span())
    if contextual:
        from context95 import extend

        extend(s, hits)
    return hits


def detector95(company=True, *, contextual=False):
    score = scorer()
    known = directory() if company else None
    if contextual:
        return lambda s: combine(s, score(s), known, contextual=True)
    return lambda s: combine(s, score(s), known)
