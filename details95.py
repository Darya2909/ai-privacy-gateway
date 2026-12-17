"""Bounded Russian medical, descriptive and structured fields."""
import re
from robust95 import CODE, SEP, PERSON

CONDITION = re.compile(
    r"\b(?:(?:после|из-за|последстви\w+|осложнени\w+ после|приступ\w*|тяж[её]л\w+)\s+){0,2}"
    r"(?:пост(?:инсульт|инфаркт|операцион|травматич)\w+\s+(?:состояни|период|синдром|расстройств)\w*|"
    r"(?:эндо)?протезировани\w+|растяжени\w+(?! (?:ткан|материал|пружин))|разрыв\w*(?= (?:связ|сухожил))|перелом\w*|вывих\w*|"
    r"сколиоз\w*|кифоз\w*|поллиноз\w*|эпилепси\w*|остеопороз\w*|артрит\w*|бронхоспазм\w*|"
    r"миопи\w*|тугоухост\w*|анеми\w*|экзем(?:а|ы|ой|е|у)|пневмони\w*|аритми\w*|тромбоз\w*)"
    r"(?:\s+(?:(?:лев|прав|тазобедренн|плечев|коленн|голеностопн|локтев|лучезапястн)\w+\s+){0,2}"
    r"(?:сустав|ключиц|связ(?:ок|к)|сухожили|мышц|кист|рук|ног|бедр|голен|позвон|стоп|ребр|рёбер|кост)\w*)?"
    r"(?:\s+(?:[ivx\d]+(?:-?[яюйго]+)?|перв\w+|втор\w+|треть\w+)\s+(?:степен\w*|стади\w*|тип\w*))?"
    r"(?:\s+(?:под контролем|в ремиссии|в стадии обострения))?\b", re.I)

ATTRIBUTE = re.compile(
    rf"\b(?:{PERSON}|инструктор\w*|тренер\w*|пассажир\w*|ученик\w*|продавец|курьер\w*)"
    r"\s+(?:с|со|в|без)\s+(?:[а-яё-]+\s+){0,2}?"
    r"(?:дред\w*|пирсинг\w*|татуировк\w*|шрам\w*|бород\w*|кепк\w*|рюкзак\w*|пальто|очках|нашивк\w*)"
    r"(?:\s+и\s+\w+(?:\s+«[^»\n]{1,30}»)?(?:\s+(?:в|на|под)\s+\w+)?)?"
    r"(?:,\s*(?:постоянн\w+|регулярн\w+)\s+\w+(?:\s+\w+){0,3})?", re.I)
KIN = re.compile(
    r"\b(?:бабушк|дедушк|мам(?!онт)|пап(?!к)|отц|матер(?:ь|и|ью|ям|ей)\b|родител)\w*(?:\s+(?:мальчик|девочк|ученик|реб[её]нк)\w*)?"
    r",\s*котор\w+\s+[^.,;!?\n—]{3,100}", re.I)

FIELDS = [
    re.compile(rf"\b(?:личн\w+ номер|клиентск\w+ номер|код доступа|карт\w* (?:ученик|студент|гост|посетител)\w*)\b{SEP}({CODE})", re.I),
    re.compile(r"\bогрнип\s*[:№=-]?\s*(\d{15})\b", re.I),
    re.compile(r"\b(?:cvc2?|cvv2?|код безопасности карты)\s*[:=-]?\s*(\d{3,4})\b", re.I),
    re.compile(r"\b(?:токен\w*|token|api[-_ ]?key|bearer|ключ api)\b\s*[:=]?\s*['\"]?([\w.-]{12,}[\w-])", re.I),
    re.compile(r"\b((?:sk-|ghp_|xox[baprs]-|github_pat_)[a-zA-Z0-9_-]{16,})\b"),
    re.compile(r"\b(\d{3}\s*-\s*\d{3}\s*-\s*\d{3}\s+\d{2}|408(?:17|20)\d{15})\b"),
    re.compile(r"\b(?:верн\w*|возврат\w*|перевести|перевод\w*|карт\w*)\s+(?:на\s+)?([2456]\d{3}(?: \d{4}){3})\b", re.I),
    re.compile(r"\b([А-ЯЁ]{2,6}[а-яё]{1,5}\s*-\s*\d{3,5}[а-яё])\b"),
    re.compile(r"\b([А-ЯЁ][а-яё-]{2,}\s+[А-ЯЁ]\s+\.(?:\s+[А-ЯЁ]\s+\.)?)"),
    re.compile(r"\b([\w-]+(?: \. [\w-]+){0,3} @ [\w-]+(?: \. [a-zA-Zа-яё-]{2,}){1,3})\b"),
    re.compile(r"\b((?:https? : / / )?[a-z0-9]+(?: - [a-z0-9]+){0,5}(?: \. [a-z0-9]+){0,2} \. [a-z]{2,6} / [\w]+(?: [/?&=_#.-] [a-z0-9_]+){0,10})", re.I),
]
DOCUMENT = re.compile(r"\b(?:\d{2} \d{7}|\d{2} \d{2} \d{6})\b")
SERIES = re.compile(
    r"\b(?:сери[яюи]\s+)?(?:\d{2}(?: *[-=] *)?\d{2}|\d{2} +\d{2}|[IVXL]+ *- *[А-ЯЁ]{2}|[А-ЯЁ]{2})"
    r"(?: +, +| +и +| +)(?:номер|№|N) +\d{3}(?: *- *)? *\d{3,4}\b")
STREET = re.compile(
    r"\b(?:(?:г\. +)?[А-ЯЁ][а-яё-]+, +)?(?:ул\.|пер\.|бул\.|наб\.|просп\.|пр-т|ш\.|пл\.|пр\.) +"
    r"(?:[\w-]+ +){0,2}[\w-]+,? +(?:д\. *)?\d{1,4}(?:/\d+)?[а-яА-Я]?"
    r"(?:,? +(?:кв\.|корп\.|стр\.|оф\.|подъезд|этаж|к\.) *\d+\w*){0,6}\b")


def details(s, hits):
    for pattern in (CONDITION, ATTRIBUTE, KIN, STREET):
        yield from (m.span() for m in pattern.finditer(s))
    if re.search(r"\b(?:групп\w*|студент\w*|курс\w*|уч[её]б\w*|одногруппни\w*|деканат\w*|поступ\w*)\b", s, re.I):
        yield from (m.span() for m in re.finditer(
            r"\b(?:(?:[А-ЯЁ][а-яё]+ )?(?:государственный |технический )?университет|УНИВЕРСИТЕТ|ВУЗ|[А-ЯЁ]{1,5}ГУ)\b", s))
    for pattern in FIELDS:
        if pattern is FIELDS[8] and len(list(pattern.finditer(s))) > 1:
            continue
        for m in pattern.finditer(s):
            if " / " in m[1] and ("<" in s or re.search(r"\b(?:src|href|import|function|class)\b", s)):
                continue
            yield m.span(1)
    for m in re.finditer(r"\b[А-ЯЁ][а-яё-]+, +(?:[А-ЯЁ][а-яё-]+ +){1,2}\d{1,4}[а-я]?(?: +(?:кв\.? +)?\d{1,4})?\b", s):
        if re.search(r"адрес|достав|живу|привез|отправ|зарегистр|курьер|пропис", s, re.I):
            yield m.span()
    for m in DOCUMENT.finditer(s):
        if not re.search(r"(?:сумм\w*|цен\w*|заказ\w*|артикул\w*|руб\w*|шт)\b", s[max(0,m.start()-15):m.end()+6], re.I):
            yield m.span()
    for m in SERIES.finditer(s):
        # In a short token-spaced form, keep a compound document field intact.
        # In prose leave the surrounding field labels readable.
        if " N " in m[0] or (
            (" , " in m[0] or " и номер " in m[0])
            and not re.search(r"[.,:!?;]\S|\S[.,:!?;]", s)
            and len(re.findall(r"\b[а-яё]+\b", s, re.I)) <= 12
        ):
            yield m.span()
    for m in re.finditer(r"\b\d{1,2}:\d{2}\b", s):
        if any(a <= m.start() < b for a,b in hits) and re.search(r"котор\w+", s[max(0,m.start()-75):m.start()], re.I):
            yield m.span()
    for m in re.finditer(r"(?<=\d),\s*((?:[0-3]\d)\.[01]\d\.19\d\d)\b", s):
        if sum(c.isdigit() for c in s[max(0, m.start()-32):m.start()]) >= 10:
            yield m.span(1)
