"""High-confidence contextual completions for short, mixed-format messages."""
import re
from indirect95 import ROLE, ATTRIBUTE, KIN, USUAL, REL, WORD, boundary, cut, left, morph
from formats95 import DATE

# Machine-generated references for stock and orders must not be confused with
# telephone numbers or account numbers solely on the basis of length.
BUSINESS = re.compile(
    r"\b(?:ваш\s+заказ|заказ|номер\s+(?:сборки|миграции)|артикул|код товара|"
    r"номер партии|накладная|позиция склада)\s*(?:№|номер|:|N)?\s*(\d{6,20})\b", re.I)
DOC = re.compile(
    r"\b(?:паспорт\w*|документ\w*|удостоверени\w*|в/у|полис\w*|свидетельств\w*|"
    r"военн\w+ билет\w*|права|снилс|инн|омс|лицензи\w*|загран\w*|доверенност\w*|"
    r"студенческ\w*|билет\w*|диплом\w*|пропуск\w*|сертификат\w*|серия)\b",re.I)
LABEL = re.compile(
    r"\b(?:регистраци\w*|номер\w*|код\w*|карточк\w*|карт[аыуе]|участни\w*|"
    r"грамот\w*|квитанци\w*|договор\w*|бейдж\w*|знач[ко]\w*|идентификатор\w*|"
    r"аккредитаци\w*|пропуск\w*|полис\w*|талон\w*|пригласительн\w*|абонемент\w*|"
    r"читательск\w*|приглашени\w*|анкета|жетон\w*|лицев\w*|личн\w*|табельн\w*|"
    r"клиент\w*|получател\w*|брон[ьи]|наклейк\w*|лотере\w*|лотерей\w*|брел[ок]\w*)\b",re.I)
CODE = re.compile(
    r"(?<![\w/-])(?:[IVXL]{1,5}[ -])?(?:(?:[А-ЯЁA-Z]{1,7}[-/–]){1,3}\d{2,10}"
    r"|[А-ЯЁA-Z]{2,5}\d{3,10}|[А-ЯЁA-Z]{2,4}\s+\d{5,9}|\d{2}\s+[А-ЯЁ]{2}\s+\d{6})"
    r"(?:[/–-][\dА-ЯЁA-Z]{1,8}){0,3}(?!\w)")
NUMERIC = re.compile(
    r"(?<!\w)(?:\d{2}[ -]?\d{2}[ -]?\d{6}|\d{2}[ -]\d{7}|"
    r"\d{3}[- ]\d{3}[- ]\d{3}[- ]\d{2}|\d{16}|\d{12})\b")
NONPERSONAL = re.compile(
    r"\b(?:заказ\w*|товар\w*|накладн\w*|артикул\w*|сумм\w*|тираж\w*|сборк\w*|партия|заявк\w*|"
    r"модел\w*|доставк\w*|мероприяти\w*|плат[её]ж\w*|поставк\w*)\b",re.I)
DATE_FIELD = re.compile(
    r"\b(?:выдач\w*|выдан\w*|действител\w*|родил\w*|рожд\w*|д[./]?\s*р|год рождения|"
    r"г\.\s*р\.|дата рождения|дата в паспорте|дата в документе)\s*(?:до|от)?\s*[:—-]?\s*$",re.I)
PERSONAL = re.compile(
    r"\b(?:примет\w*|описани\w*|узна\w*|ищу|разыскива\w*|это|вспомн\w*|видел\w*|"
    r"заметил\w*|запомнил\w*|клиент\w*|переда\w*|напомн\w*|сообщи\w*|попроси\w*)\b",re.I)
APPOSITION = re.compile(
    r",\s*(?:с|в|со|без|на|из|у|котор\w*|всегда|обычно|регулярно|постоянно|кажд\w+|"
    r"единственн\w*|[а-яё-]*(?:вш|ющ|ущ|ящ|ащ)(?:ая|ий|ему|его|ей|ую|им))\s+",re.I)
DISTINCT = re.compile(
    r"\b(?:[а-яё-]+(?:волос|глаз|бород|ног|рук|нос|ус|лиц|кож)(?:ый|ая|ого|ой|ую)|"
    r"наколк\w*|веснушк\w*|косичк\w*|лысин\w*|сер[её]г\w*|серьг\w*|ожерель\w*|"
    r"портфел\w*|пакет\w*|цепочк\w*|шнурк\w*|хвост\w*|кулон\w*|брош\w*|"
    r"тростью|усами|бандан\w*|тату\w*|жилет\w*|роста|телосложени\w*)\b",re.I)


def personal_head(w):
    return any({"NOUN","anim","sing"} in p.tag and
               not p.tag.grammemes.intersection({"Name","Surn","Patr","Orgn","Geox"})
               and p.score>=0.15 for p in morph().parse(w.lower()))


def related(s):
    # Examine the noun phrase to the left of the relative clause, not only
    # the immediately preceding noun. This includes profession + genitive.
    for rel in REL.finditer(s):
        if not re.search(r"\bкотор(?:ый|ая|ую|ого|ой|ому)\b",rel[0],re.I):
            continue
        prefix=s[:rel.start()]
        clause=re.split(r"[,;.!?:—\n]",prefix)[-1]
        offset=len(prefix)-len(clause)
        words=list(WORD.finditer(clause))[-10:]
        if not words:
            continue
        end=boundary(s,rel.end(),relative=True)
        for i,m in enumerate(words):
            if not (ROLE.fullmatch(m[0]) or KIN.fullmatch(m[0]) or
                    (PERSONAL.search(prefix[max(0,offset+m.start()-45):offset+m.start()]) and personal_head(m[0]))):
                continue
            if re.match(r"сотруднич|мастерск|водительск",m[0],re.I):
                continue
            if any(morph().parse(w[0].lower())[0].tag.POS=="VERB" for w in words[i+1:]):
                continue
            if not (ATTRIBUTE.search(s,offset+m.start(),end) or DISTINCT.search(s,offset+m.start(),end)
                    or USUAL.search(s,rel.end(),end) or KIN.fullmatch(m[0])):
                continue
            a=left(s,offset+m.start())
            b=cut(s,a,end)
            if b>rel.end():
                yield a,b
            break
    for m in ROLE.finditer(s):
        part=s[m.end():m.end()+100]
        if not re.match(r"\s+(?:в|с|на|из|со|без|у|лет|около)\s",part,re.I):
            continue
        end=boundary(s,m.end())
        if DISTINCT.search(s,m.end(),end):
            yield left(s,m.start()),end


def finish(s,hits):
    exclude=[m.span(1) for m in BUSINESS.finditer(s)
             if not re.fullmatch(r"[78]\d{10}|\d{14,20}",m[1])]
    for a,b in hits:
        if not any(i<=a<b<=j for i,j in exclude):
            yield a,b
    yield from related(s)
    for m in re.finditer(
        r"\b(?:узнаете|узнать|опознать|ищите|найдёте|найдете|отличите|узнаешь)\s+"
        r"(?:(?:его|её|ее|их|меня|нас)\s+)?по\s+([^;:.!?\n,]{4,90})",s,re.I
    ):
        if ATTRIBUTE.search(m[1]) or DISTINCT.search(m[1]):
            yield m.span(1)
    for m in re.finditer(
        r"\b(?:сын|дочь|сыну|дочери|сестра|брат|отец|мать|жена|муж|супруг[аи]?|"
        r"внук|внучка|племянни[кц]а?)\s+(?:(?:бывш|нынешн|наш|ваш|старш|главн|местн|заслуженн)\w*\s+)?"
        r"(?:директор|врач|председател|главы|руководител|заведующ|преподавател|учител|"
        r"тренер|бухгалтер|ректор|профессор|судь[и]|начальни|смотрител|художни|организатор)\w*\b",s,re.I
    ):
        end=boundary(s,m.end())
        yield m.start(),max(m.end(),end)
    for m in CODE.finditer(s):
        if re.match(r"(?:ИНН|КПП|БИК|ОМС|ОГРН|СНИЛС|ID|РФ)\s",m[0]):
            continue
        pre=s[max(0,m.start()-54):m.start()]
        if not NONPERSONAL.search(pre[-28:]) and (DOC.search(pre[-26:]) or LABEL.search(pre[-25:])):
            yield m.span()
    if hits:
        for m in NUMERIC.finditer(s):
            pre=s[max(0,m.start()-45):m.start()]
            if DOC.search(pre[-22:]) and not NONPERSONAL.search(pre[-22:]):
                yield m.span()
        for m in DATE.finditer(s):
            pre=s[max(0,m.start()-55):m.start()]
            if DATE_FIELD.search(pre) and not NONPERSONAL.search(pre[-24:]) and re.search(r"рожд|родил|год|д[./]р|срок|действител",pre,re.I):
                yield m.span()
