"""Contextual evidence for expanding model spans, shared across all inputs."""

import re
from context95 import (
    ADDRESS,
    INITIAL,
    MEDICAL,
    DESCRIPTION,
    CARE,
    QUALIFIER,
    ADDRESS_SEPARATOR,
)
import formats95 as fmt

NUMBER = re.compile(r"(?<!\d)(?:\+?\d[ ().-]{0,3}){9,19}\d(?!\d)")
FIELD = re.compile(
    r"\b(?:документ\w*|паспорт\w*|прав[ао]|водительск\w*|удостоверени\w*|в/у|инн|снилс|полис\w*|омс|бик|сч[её]т\w*|карт\w*|тел\w*|номер\w*|моб\w*|звон\w*|связ\w*|ватсап\w*|whatsapp|р/с)\b",
    re.I,
)
LABEL = re.compile(
    r"\b(?:бик|сч[её]т|паспорт|в/у|инн|снилс|полис|права|карта)\s*[:№-]?\s*(\d{6,20})\b",
    re.I,
)
BUSINESS = re.compile(
    r"\b(?:заказ\w*|срок\w*|поставк\w*|доставк\w*|отгруз\w*|оплат\w*|сумм\w*|отч[её]т\w*|накладн\w*|артикул\w*|партия|товар\w*|договор\w*|сч[её]т)\s*(?:от|до|на|№|:|N|номер)?\s*$",
    re.I,
)
DOC = re.compile(r"(?<!\w)(?:\d{2}[ -]?\d{2}|\d{2}[ -]?[А-ЯЁа-яё]{2})[ -]?\d{6}(?!\w)")
STOP = re.compile(
    r"\b(?:переда\w*|подтвержда\w*|требу\w*|искрит|принадлеж\w*|пахнет|сгорел\w*|переоформ\w*|мига\w*|просит|просил\w*|попросил\w*|хочет|нужн\w*|звонит|пишет|сказал\w*|опять|будет|прошу|завтра|до конца|приш[её]л|оформил\w*|прин[её]с\w*|пришла|передал\w*|забер[её]т)\b",
    re.I,
)


DIGIT = r"(?:н[оу]ль|один|одна|два|две|три|четыре|пять|шесть|семь|восемь|девять)"
SPOKEN = re.compile(rf"\b{DIGIT}(?:[\s,‐‑–—-]*{DIGIT}){{5,}}\b", re.I)
FAMILY = re.compile(
    r"\b(?:отец|мать|брат|сестра|хозя[ий]\w*|сам(?:ый|ая|ого|ой|ому|ую)(?=\s+\w+(?:ий|ый|ая|ой)\b)|владелец(?=\s+\w+(?:ого|ой|ей)))\s+(?!\w+\s+(?:просит|звонил))\w+(?:\s+[-\w]+){1,5}",
    re.I,
)
SPECIAL = re.compile(
    r"\b(?:VIN\s*[:№]?\s*([a-z0-9]{17})|диагностир\w*\s+(?:[а-яё-]+\s+)?[а-яё-]+)|[•*хx]{4}\s*\d{4}\b",
    re.I,
)
FACILITY = re.compile(
    r"\b(?:поликлиник|клиник|больниц|стационар|операци|госпитал[ьея]|давлени)\w*", re.I
)


def descriptions(s):
    for m in re.finditer(
        r"\b(?:после\s+(?:инсульт|инфаркт)\w*|стационар[ае]|(?:после\s+)?операци\w*\s+на\s+\w+\s+(?:нельзя|тяжело|запрещено)(?:\s+\w+){1,3})",
        s,
        re.I,
    ):
        yield m.span()
    for m in re.finditer(r"\b(?:я|он|она|мы|лежу|лежит)\s+(в\s+больнице)\b", s, re.I):
        yield m.span(1)
    # Distinctive features and named medical conditions outside the NER label set.
    for m in re.finditer(
        r"\b(?:человек|парень|мужчина|женщина|девушка|старик|дедушка|бабушка|мальчик|девочка|клиент\w*|посетител\w*|покупател\w*)\s+(?:с|со|в|без)\s+(?:[\w-]+\s+){0,3}(?:шрам\w*|тату\w*|трость\w*|тростью|бород\w*|усами|косой|волос\w*|родинк\w*|рюкзак\w*|пальто|шляп\w*|очках|собак\w*|коляск\w*)(?:\s+(?!просит|звонил|хочет|приш)[\w-]+){0,5}",
        s,
        re.I,
    ):
        yield m.span()
    for m in re.finditer(
        r"\b(?:мигрень|эпилепси\w*|глухот\w*|тугоухост\w*|дцп|вич|орви|аутизм\w*|энцефалит\w*|пневмони\w*|онкологи\w*|бронхиальн\w+ астм\w+|непереносимост\w* [\w-]+|на больничном|реабилитаци\w* после [\w-]+)\b",
        s,
        re.I,
    ):
        yield m.span()
    for m in SPECIAL.finditer(s):
        yield m.span(1) if m[1] else m.span()
    for pattern in (MEDICAL, DESCRIPTION, fmt.PERSONAL, fmt.KIN, FAMILY):
        for m in pattern.finditer(s):
            a, b = m.span()
            if (
                pattern == MEDICAL
                and FACILITY.search(m[0])
                and not re.search(
                    r"\b(?:леж\w+|попал\w+|выпис\w+|после|перене\w+|перен[её]с\w*|был\w*|повышенн\w+|низк\w+|высок\w+|леч\w+|боле\w+)\b",
                    s[max(0, a - 24) : b],
                    re.I,
                )
            ):
                continue
            if (
                pattern == DESCRIPTION
                and re.match(
                    r"(?:клиент|сотрудник|человек|курьер)\w*\s+(?:с|в|из|на|у)\b",
                    m[0],
                    re.I,
                )
                and not re.search(
                    "цвет|волос|шрам|тату|куртк|очк|собак|бород", m[0], re.I
                )
            ):
                continue
            if pattern == fmt.PERSONAL and not re.search(
                r"одна?|крайн|узнать|единствен|передвиг|напротив|рядом|последн|цвет|собак",
                m[0],
                re.I,
            ):
                continue
            if pattern in (fmt.PERSONAL, fmt.KIN) and re.search(
                r"по адресу|\bул\.|\bг\.|\bпрописан", s[a : b + 3], re.I
            ):
                continue
            if pattern == MEDICAL and re.match(
                r"(?:операци\w* (?:по|с|в|на сч)|диагноз\b|давлени\w* (?:воды|в |воздуха))",
                m[0],
                re.I,
            ):
                continue
            if pattern == MEDICAL:
                if re.match(r"(?:госпитал|больниц|поликлиник|клиник)", m[0], re.I):
                    b = a + len(m[0].split()[0])
                if re.match(
                    r"(?:сердечн|беремен|инвалид|обострен|травм|перелом|астм|диабет)",
                    m[0],
                    re.I,
                ):
                    b = min(b, a + re.match(r"\S+(?:\s+\S+){0,2}", m[0]).end())
                tail = re.search(
                    r"\s+(?:в|по|к|для|при|из|от|за|до|и|а|под|с|у|без|не|это|или|после)\s",
                    m[0],
                    re.I,
                )
                if tail and not re.search("реабилитаци", m[0], re.I):
                    b = min(b, a + tail.start())
            stop = STOP.search(s, a + 1, b)
            if stop:
                b = stop.start()
            if pattern in (DESCRIPTION, MEDICAL):
                prefix = (QUALIFIER if pattern == DESCRIPTION else fmt.MODIFIER).search(
                    s, max(0, a - 60), a
                )
                if prefix:
                    a = prefix.start()
            yield a, b
    for m in CARE.finditer(s):
        if not re.fullmatch(
            r"(?:к|у|от)\s+(?:врача?|врачу|доктор[ау])", m[0], re.I
        ) and (
            len(m[0].split()) > 2
            or re.search(
                r"\b(?:я|мне|меня|он|она|ему|ей|мы|был\w*|пойд\w*|запис\w*|при[её]м\w*|обследован\w*|леч\w*|иду|пош\w*)\b",
                s[max(0, m.start() - 35) : m.start()],
                re.I,
            )
        ):
            yield m.span()
    for pattern in (
        fmt.ILLNESS,
        fmt.CONDITION,
        fmt.HISTORY,
        fmt.CLINICAL,
        fmt.APPEARANCE,
    ):
        yield from (m.span() for m in pattern.finditer(s))
    for pattern in (DESCRIPTION, fmt.REFERENCE):
        for m in pattern.finditer(s):
            clause = fmt.RELATIVE.match(s, m.end())
            if clause:
                yield m.start(), clause.end()
    for pattern in (MEDICAL, fmt.CLINICAL, fmt.ILLNESS):
        for m in pattern.finditer(s):
            if pattern == fmt.CLINICAL:
                prefix = fmt.MODIFIER.search(s, max(0, m.start() - 60), m.start())
                if prefix:
                    yield prefix.start(), m.end()
            detail = fmt.DETAIL.match(s, m.end())
            if detail:
                yield m.start(), detail.end()


def detect(s, scores, known, threshold):
    from privacy95 import WORD, INITIAL as PAIR, RULES

    scores = list(scores)
    evidence = bytearray(len(s))
    hits = []
    labels = set()
    for m in re.finditer(r"\b(?:СНИЛС|ИНН|КПП|БИК|ОМС|паспорт|телефон|полис|номер|серия)\b(?=\s*[:№=-]?\s*\d)", s, re.I):
        labels.update(range(*m.span()))
    for a, b, p in scores:
        if a in labels and b - 1 in labels:
            continue
        if p >= threshold:
            evidence[a:b] = b"1" * (b - a)
        if (
            p >= 0.98
            or p >= 0.9
            and s[a:b].isalpha()
            and not s[a:b].isascii()
            or p >= 0.45
            and (s[a:b].isdigit() or s[a:b].istitle() and len(s[a:b]) >= 3)
            or p >= 0.1
            and s[a:b] in ("@", "/", "www", "https")
        ):
            hits.append((a, b))

    def supported(m):
        return any(evidence[m.start() : m.end()])

    if known:
        hits.extend(
            m.span()
            for m in known(s)
            if supported(m)
            or not m[0].isalpha()
            or (
                m[0].istitle()
                and re.search(
                    r"\b(?:кому|у|для|от|к|про|по|переда\w*|скажи\w*|позвон\w*)\s*$",
                    s[: m.start()],
                    re.I,
                )
            )
        )
    for pattern in (
        SPOKEN,
        PAIR,
        INITIAL,
        fmt.PLATE,
        fmt.LETTERS,
        RULES[2],
        RULES[3],
        RULES[14],
    ):
        for m in pattern.finditer(s):
            if pattern == INITIAL and re.match(r"[ГДС]\.", m[0]) and not supported(m):
                continue
            hits.append(m.span())
    for m in re.finditer(
        r"\b[a-z]{2,}(?:ov|ev|in|sky|skiy|ova|eva|ina|skaya|ovich|ovna)\b", s, re.I
    ):
        if supported(m) and (
            m[0].istitle()
            or re.search(r"(?:ov|ev|ova|eva|skiy|sky|ovich|ovna)$", m[0], re.I)
        ):
            hits.append(m.span())
            pair = re.match(r"\s+[A-Z][a-z]{2,}\b", s[m.end() :])
            if pair:
                hits.append((m.end(), m.end() + pair.end()))
    for m in RULES[5].finditer(s):
        if (
            supported(m)
            or re.search(r"[*хx•]", m[0], re.I)
            or FIELD.search(s[max(0, m.start() - 20) : m.start()])
        ):
            hits.append(m.span())
    for pat in (RULES[0], RULES[1], RULES[8], ADDRESS, fmt.CHAIN):
        for m in pat.finditer(s):
            if pat in (ADDRESS, fmt.CHAIN):
                if not re.search(
                    r"\b(?:линии|линию|бульвар|площадь|переулок|пер\.|кв\.|д\.|ул\.|корп\.|оф\.|подъезд|квартира|дом|ул\b|улица|проспект)",
                    m[0],
                    re.I,
                ):
                    continue
                if not re.search(r"\d", m[0]):
                    continue
                if (
                    pat == fmt.CHAIN
                    and not re.search(r"пер\.|оф\.|лит\.|бульвар", m[0], re.I)
                    and not re.search(
                        r"\b(?:кв\.|лит\.|оф\.|корп\.|подъезд|этаж|квартира|строение|стр\.|дом\b|\d{6},)",
                        m[0],
                        re.I,
                    )
                    and not re.search(
                        r"\b(?:адрес|на|по|в|здесь|куда|жив\w*|достав\w*)\b",
                        s[max(0, m.start() - 24) : m.start()],
                        re.I,
                    )
                ):
                    continue
                if (
                    pat == ADDRESS
                    and not re.search(
                        r",\s*\d|,\s*дом|кв\.|подъезд|офис|корпус|лит\.", m[0], re.I
                    )
                    and supported(m)
                ):
                    continue
            elif not supported(m) and not (
                pat == RULES[1]
                and m[0].count(":") >= 3
                or re.search(
                    r"\b(?:ip|узла|сервер\w*)\b",
                    s[max(0, m.start() - 18) : m.start()],
                    re.I,
                )
            ):
                continue
            if pat == fmt.CHAIN:
                stop = STOP.search(s, m.start() + 1, m.end())
                if stop:
                    hits.append((m.start(), stop.start()))
                    continue
            hits.append(m.span())
    for pat in (NUMBER, DOC):
        for m in pat.finditer(s):
            before = s[max(0, m.start() - 45) : m.start()]
            if (
                (
                    any(
                        a >= m.start() and b <= m.end() and v >= 0.35
                        for a, b, v in scores
                    )
                    and "." not in m[0]
                )
                or FIELD.search(before[-18:])
                and not BUSINESS.search(before)
                and (supported(m) or re.search(r"\d[ -]\d", m[0]))
                or re.match(r"\+\d", m[0])
                or len(m[0]) == 20
                and re.search(
                    r"(?:(?:на|расч[её]тный) сч[её]т|[кр]/с)\s*$", before, re.I
                )
            ):
                hits.append(m.span())
    hits.extend(
        m.span(1)
        for m in LABEL.finditer(s)
        if supported(m) and not BUSINESS.search(s[m.start() : m.start(1)])
    )
    for m in re.finditer(
        r"\b(?:бик|пропуск\w*(?: на этаж)?)\s*[:№—-]?\s*(\d{4,9})\b", s, re.I
    ):
        hits.append(m.span(1))
    for m in re.finditer(
        r"\b(?:р/с|к/с|расч[её]тн\w+ сч[её]т)\s*[:№]?\s*(\d{20})\b", s, re.I
    ):
        hits.append(m.span(1))
    for m in fmt.DATE.finditer(s):
        before = s[max(0, m.start() - 55) : m.start()]
        if (
            re.search(r"рож[дт]", s[max(0, m.start() - 50) : m.end() + 24], re.I)
            or re.search(
                r"выдан|рож[дт]|родил|\bдр\b|\b[дг]\.\s*р\.|\bbirth|\bdob|анкет|свидетельств|при[её]м|врачу|мои данные|срок действия",
                before[-32:],
                re.I,
            )
            or (
                not BUSINESS.search(before)
                and (
                    not before.strip()
                    or re.search(r"запись:\s*$", before, re.I)
                    or re.search(r"[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+,\s*$", before)
                )
            )
        ):
            hits.append(m.span())
    hits.extend(
        m.span("value")
        for m in fmt.IDENTIFIER.finditer(s)
        if re.search(r"[0-9_@.-]", m["value"])
        and (not re.search("договор", m[0], re.I) or "/" in m[0])
    )
    marked = bytearray(len(s))
    for a, b in hits:
        marked[a:b] = b"1" * (b - a)
    for m in WORD.finditer(s):
        if (
            any(marked[m.start() : m.end()])
            or supported(m)
            and (
                (m[0].istitle() or m[0].isupper())
                and any(marked[max(0, m.start() - 2) : m.end() + 2])
            )
        ):
            hits.append(m.span())
    for m in re.finditer(r"(?<!\d)\d(?:[^\w\n]{0,6}\d){8,19}(?!\d)", s):
        if sum(bool(x) for x in marked[m.start() : m.end()]) >= 5:
            hits.append(m.span())

    # Mixed letter series and OCR punctuation inside document numbers.
    for m in re.finditer(
        r"(?<!\w)(?:\d{2}[^\w\n]{1,6})?(?:[а-яёa-z]{2}|\d{2})[^\w\n]{1,6}\d{6}(?!\w)",
        s,
        re.I,
    ):
        if any(marked[m.start() : m.end()]):
            hits.append(m.span())
    for m in re.finditer(r"(?<=\w)[^\w\s]{1,5}(?=\w)", s):
        if (
            marked[m.start() - 1]
            and marked[m.end()]
            and (s[m.end()].isdigit() or s[m.start() - 1].isdigit())
        ):
            hits.append(m.span())
    for m in re.finditer(
        r"\b\d{2}[^\w\n]{1,5}[А-ЯЁA-Z]{1,2}[^\w\n]{1,5}\d{6}\b|\b\d{2}[^\w\n]{1,5}\d{2}[^\w\n]{1,5}\d{6}\b",
        s,
        re.I,
    ):
        if supported(m) or FIELD.search(s[max(0, m.start() - 40) : m.start()]):
            hits.append(m.span())
    for a, b in descriptions(s):
        if re.match(r"(?:самый|самая|самое|единственном)\b", s[a:b], re.I) and not re.search(
            r"человек|мужчин|женщин|парень|девушк|сотрудни|тренер|чемпион|мастер|сосед|жител|врач|котор|жив[уеё]|работа|носит|единственн\w+ (?:дом|здани)", s[max(0,a-24):b+12], re.I
        ):
            continue
        if re.search(r"\b(?:больничного листа|операци\w* по сч[её]ту|единственном числе|восстановление после сбоя)\b", s[a:b], re.I):
            continue
        if re.search(
            r"\b(?:хроническ|обострен|травм|реабилитаци|госпитал|восстановлени|клиник|поликлиник|больниц|инвалид|аллерг|сердечн|беремен)\w*",
            s[a:b],
            re.I,
        ) and not re.search(
            r"\b(?:у|он|она|мне|меня|ему|ей|мы|я|мой|его|наш|ваш|после|из-за|боле\w*|леч\w*|был\w*|перен\w*|групп\w*|приступ\w*|недел\w*|на|леж\w*|начал\w*|сообщил\w*|страд\w*)\b",
            s[max(0, a - 40) : b],
            re.I,
        ):
            continue
        if re.search(
            r"\b(?:хроническ|обострен|поликлиник|реабилитаци|госпитал|восстановлени|клиник|больниц|инвалид|младш|владел|сотрудник|курьер|сердечн|отец|брат|жена|мужчин|человек)\w*",
            s[a:b],
            re.I,
        ):
            if not re.search(
                r"\b(?:у|он|она|мне|меня|ему|ей|мы|я|мой|его|наш|ваш|этот|после|из-за|боле\w*|леч\w*|звон\w*|прид[её]т|с|со|в|на|из|котор\w*|кто|единствен\w*|перен\w*|травм\w*|групп\w*|приступ\w*)\b",
                s[max(0, a - 24) : b],
                re.I,
            ):
                continue
        hits.append((a, b))
    from speech95 import additions

    hits.extend(list(additions(s, hits, fmt.DATE)))
    from robust95 import extract

    hits.extend(list(extract(s, hits, scores)))
    from details95 import details

    hits.extend(list(details(s, hits)))
    from indirect95 import refine

    hits = list(refine(s, hits, fmt.DATE))
    starts = {a for a, b in hits}
    ends = {b for a, b in hits}
    hits.extend(
        m.span()
        for m in ADDRESS_SEPARATOR.finditer(s)
        if m.start() in ends and m.end() in starts
    )
    hits.extend((b, b + 1) for b in ends if b < len(s) and s[b] in ":;–")
    if re.fullmatch(r"\s*(?:\+?\d[ ().-]{0,3}){9,19}\d\s*", s):
        hits.append((0, len(s)))
    from general95 import finish

    return list(finish(s, hits))
