"""Additional local fields, symptoms and identifying descriptions in free speech."""

import re

# Include the value only. Require context for short or ambiguous numeric fields.
FIELDS = [
    re.compile(
        r"\b(?:формуляр\w*|читательск\w+ билет\w*|номер участника|лицев\w+ сч[её]т\w*|договор[ауе]?|абонент\w*|пропуск\w*|полис\w*|доверенност\w*|удостоверени\w*)\s*[:№-]?\s*(\d{2} [а-яё]{2} \d{6}|[\w-]*\d[\w/-]{4,})\b",
        re.I,
    ),
    re.compile(
        r"\b(?:ник|аккаунт|логин|псевдоним|телеграм\w*|telegram)\s*[:=@]?\s+(@?[a-z][a-z0-9._-]{2,}\w)\b",
        re.I,
    ),
]
DISEASE = re.compile(
    r"\b(?:(?:остр\w+|хроническ\w+|тяж[её]л\w+|сильн\w+|врожд[её]нн\w+)\s+)?"
    r"(?:глауком\w*|катаракт\w*|целиаки\w*|эмфизем\w*|тромбофлебит\w*|кардиостимулятор\w*|"
    r"от[её]к\w*|одышк\w*|мигрен\w*|инвалидност\w*|гипогликеми\w*|гипертони\w*|ишеми\w*|"
    r"инфаркт\w*|сотрясени\w*|растяжени\w*|разрыв\w*|вывих\w*|ушиб\w*|ожог\w*|"
    r"язв\w*|тахикарди\w*|бессонниц\w*|дислекси\w*|близорукост\w*|глухот\w*|"
    r"тугоухост\w*|слабовидящ\w*|слабослышащ\w*|ампутаци\w*|"
    r"(?:(?:[а-яё]+ск\w+|варикозн\w+)\s+)?болезн\w*)"
    r"(?:\s+(?:с аурой|по зрению|по слуху|при нагрузке|миокарда|головного мозга|мозга|сердца|л[её]гких|"
    r"(?:\w+\s+){0,3}(?:связк\w*|бедра|колена|плеча|руки|ноги|мышц\w*|сустава)|[IVX\d]+ групп\w*))?\b",
    re.I,
)
IDENTIFY = re.compile(
    r"\b(?:(?:узна\w+|найти|отличить|знают|опознать|отыскать)\s+(?:(?:меня|нас|е[её]|его|можно)\s+){0,2}(?:по|как)\s+|ищите\s+(?:меня|нас)\s+|ориентир\s*[:—-]\s*)"
    r"(?P<value>[^.;:!?\n,]{4,80}(?:,\s*(?:котор\w*|не)\s+[^.;:!?\n,]{1,60})?)",
    re.I,
)
RELATIVE = re.compile(
    r"\b(?:(?:тот|та|те)(?:\s+сам\w+)?(?:\s+[а-яё]+)?|(?:женщин\w*|мужчин\w*|парень|девушк\w*|старик\w*|пенсионер\w*|бабушк\w*|дедушк\w*|мам\w*|пап\w*|сосед\w*|продав\w*|тренер\w*|консьерж\w*)(?:\s+(?:с|в|со|на|без)\s+[\w-]+(?:\s+[\w-]+){0,3})?),\s+что\s+[^.;:!?\n,—]{4,100}",
    re.I,
)
FEATURE = re.compile(
    r"\b(?:консьерж\w*|диспетчер\w*|охранни\w*|бабушк\w*|дедушк\w*|сосед\w*|тренер\w*|мастер\w*|женщин\w*|мужчин\w*)\s+(?:с|со|в)\s+(?:[а-яё-]+\s+){0,2}(?:сумк\w*|кепк\w*|платк\w*|бород\w*|шарф\w*|плащ\w*|жилет\w*|бинт\w*|рюкзак\w*|папк\w*)(?:\s+[\w-]+){0,4}",
    re.I,
)


def additions(s, hits, dates):
    for pattern in FIELDS:
        for m in pattern.finditer(s):
            if re.match("договор", m[0], re.I) and not re.fullmatch(r"\d{6,}", m[1]):
                continue
            yield m.span(1)
    for m in DISEASE.finditer(s):
        end = m.end()
        if re.search("болезн|от[её]к", m[0], re.I):
            name = re.match(r"\s+[А-ЯЁ][а-яё]+\b", s[end:])
            if name:
                end += name.end()
        yield m.start(), end
    for m in IDENTIFY.finditer(s):
        if not re.match(
            r"(?:ссылке|нику|цену|срок|номер|стоимость|статус|заказ|заявк|товар|договор|накладн)",
            m["value"],
            re.I,
        ):
            yield m.span("value")
    for pattern in (RELATIVE, FEATURE):
        yield from (m.span() for m in pattern.finditer(s))
    for m in re.finditer(
        r"\b(?:п|ст|дер|пос)\.\s*(?=[А-ЯЁ][а-яё-]+(?:\s+[А-ЯЁ][а-яё-]+)?,\s*ул\.)", s
    ):
        yield m.span()
    for m in re.finditer(r"(?<=[«“\x22])[А-ЯЁA-Z]\.[А-ЯЁA-Z]", s):
        yield m.span()
    # Bare fields in lists with several other personal details.
    if hits:
        for m in dates.finditer(s):
            prefix = s[max(0, m.start() - 45) : m.start()]
            if (
                re.search(
                    r"указал\w*|действ\w+ до|отпуск|г\.\s*р\.|[А-ЯЁ]\.\s*[А-ЯЁ]\.,",
                    prefix,
                    re.I,
                )
                or re.match(r".*;\s*$", prefix)
                and re.search(r"19\d\d|@|кв\.", prefix + m[0])
            ):
                yield m.span()
        for m in re.finditer(r"(?<!\d)(?:\d{4}/\d{2}|\d{4} \d{6}|\d{20})(?!\d)", s):
            if len(m[0]) == 20 and not re.search(
                r"\b(?:мой|ваш|его|её|е[её]|личный|получател\w*|передал\w*|для возврата)\s+(?:сч[её]т\s*)?$|[А-ЯЁ][а-яё]+\s+—\s*$",
                s[max(0, m.start() - 30) : m.start()],
                re.I,
            ):
                continue
            if not re.search(
                r"(?:заказ|счёт на оплату|сумма|артикул|накладная)\s*[№:]?\s*$",
                s[max(0, m.start() - 24) : m.start()],
                re.I,
            ):
                yield m.span()
        for m in re.finditer(
            r"\b(?:192\.168|172\.(?:1[6-9]|2\d|3[01])|10\.\d{1,3})\.\d{1,3}\.\d{1,3}\b",
            s,
        ):
            yield m.span()
