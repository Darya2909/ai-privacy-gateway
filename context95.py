"""Local patterns for compound Russian descriptions and entity boundaries."""

import re

# A settlement or street followed by a building number and optional sub-units.
PLACE = (
    r"(?:город\w*|пос[её]л\w*|деревн\w*|сел[оаеу]|станиц\w*|пгт|снт|"
    r"микрорайон\w*|мкр|квартал\w*|улиц\w*|проспект\w*|переул\w*|"
    r"проезд\w*|тупик\w*|бульвар\w*|шоссе|площад\w*|набережн\w*|алле\w*|"
    r"лини[яиюе]|тракт\w*|ул|пер|просп|пр-т|бул|наб|[гдс](?=\.)|пос|пл)\.?"
)
UNIT = r"(?:корпус\w*|строени\w*|подъезд\w*|литер\w*|квартир\w*|офис\w*|помещени\w*|этаж\w*|лит|корп|стр|кв|к)\.?"
NUMBER = r"№?\s*\d{1,5}(?:[-/]\d{1,4})?[а-яa-z]?"
ADDRESS = re.compile(
    rf"\b(?:{PLACE}\s+[\w-]+(?:\s+[\w-]+){{0,2}}?|[\w-]+(?:\s+[\w-]+)?\s+{PLACE})"
    rf",?\s+(?:(?:д(?:ом\w*)?\.?|владение)\s*)?{NUMBER}"
    rf"(?:,?\s+{UNIT}\s*(?:{NUMBER}|[а-яa-z]\b)){{0,5}}",
    re.I,
)
INITIAL = re.compile(r"\b(?:[А-ЯЁ]\.\s*[А-ЯЁ][а-яё-]{2,}|[А-ЯЁ][а-яё-]{2,}\s+[А-ЯЁ]\.)")
# Health-related word families and typical treatment or status predicates.
MEDICAL = re.compile(
    r"\b(?:(?:в|на|после|из-за|от|с|боле\w+|перен[её]с\w*|леч\w+|страда\w+|"
    r"выяв\w+|назнач\w+|прохо[жд]\w+|принима\w+|нужда\w+|диагност\w+)\s+)?"
    r"(?:госпитал\w*|больни[цч]\w*|стационар\w*|реабилитаци\w*|операци\w*|"
    r"поликлиник\w*|клиник\w*|хоспис\w*|диспансер\w*|реанимаци\w*|травмпункт\w*|"
    r"перелом\w*|травм\w*|инвалид\w*|беремен\w*|декрет\w*|протез\w*|"
    r"диагноз\w*|онкол\w*|опухол\w*|астм\w*|диабет\w*|аллерг\w*|инсулин\w*|"
    r"давлени\w*|сердечн\w*|обострен\w*|ковид\w*|грипп\w*|депресси\w*|"
    r"мигрен\w*|инфекци\w*|диализ\w*|гемодиализ\w*|гипертон\w*|"
    r"[а-яё]{3,}(?:терапи|эктоми|скопи|мони[яюией]|пати|емии|плеги|итис)\w*)"
    r"\b(?:[ \t]+(?!(?:и|но|поэтому|будет|нужно|прошу|можно|чтобы)\b)[\w-]+){0,4}",
    re.I,
)
# Descriptions of people by unique role, distinguishing attributes or achievements.
DESCRIPTION = re.compile(
    r"\b(?:единственн\w*|старейш\w*|младш\w*|перв\w+\s+(?:человек\w*|женщин\w*|мужчин\w*)|"
    r"чемпион\w*|приз[её]р\w*|лауреат\w*|победител\w*|рекордсмен\w*|"
    r"(?:сын|дочь|брат|сестра|супруг[а]?|жена|муж|внук|внучка|племянни[кц]а?)"
    r"(?=\s+[а-яё-]{3,}(?:а|я|ой|и|ы)\b)|"
    r"(?:мужчин\w*|женщин\w*|парн\w*|парень|девушк\w*|человек\w*|клиент\w*|"
    r"пенсионер\w*|сосед\w*|сотрудни[кц]\w*|курьер\w*)\s+(?:с|со|в|из|на|у|без))"
    r"\b(?:[ \t]+(?!(?:котор\w*|заказал\w*|просит|попросил\w*|звонил\w*)\b)[\w-]+){1,8}",
    re.I,
)

ADDRESS_SEPARATOR = re.compile(rf",\s*(?=(?:{PLACE}|{UNIT}|дом)(?:\s|\d))", re.I)


CARE = re.compile(
    r"\b(?:(?:на\s+при[её]м\w*|на\s+консультаци\w*)\s+)?(?:к|у|от)\s+"
    r"(?:лечащ\w+\s+)?(?:врач|доктор|терапевт|хирург|педиатр|психиатр|окулист|"
    r"стоматолог|ортопед|фельдшер|медсестр|акушер|[а-яё]{3,}(?:олог|иатр))"
    r"(?:у|а|е|и|ы|ю|я)\b",
    re.I,
)
QUALIFIER = re.compile(
    r"\b(?:[а-яё-]{3,}(?:ая|яя|ой|ый|ий|ого|ому|ую|ей|ые|ых)\s+){1,2}$", re.I
)


def extra_context(text):
    yield from (m.span() for m in CARE.finditer(text))
    for desc in DESCRIPTION.finditer(text):
        prefix = QUALIFIER.search(text, max(0, desc.start() - 60), desc.start())
        if prefix:
            yield prefix.start(), desc.end()


def extend(text, hits):
    for pattern in (INITIAL, ADDRESS, MEDICAL, DESCRIPTION):
        hits.extend(m.span() for m in pattern.finditer(text))
    # Retain attached separators when a confidently bounded field ends in one.
    ends = {b for a, b in hits if b - a >= 2 and b < len(text) and text[b] in ":;–"}
    hits.extend((b, b + 1) for b in ends)
    # A comma belongs to a compound address only between detected components.
    starts = {a for a, _ in hits}
    stops = {b for _, b in hits}
    hits.extend(
        m.span()
        for m in ADDRESS_SEPARATOR.finditer(text)
        if m.start() in stops and m.end() in starts
    )
    hits.extend(extra_context(text))
