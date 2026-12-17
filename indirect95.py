"""Local Russian mention boundaries using morphology and clause structure."""
from functools import lru_cache
import re
from robust95 import PERSON

WORD = re.compile(r"[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")
ROLE = re.compile(
    rf"\b(?:{PERSON}|пассажир\w*|ветеран\w*|инструктор\w*|жител\w*|подрост\w*|"
    r"курьер\w*|старик\w*|старушк\w*|гост[ьяюией]+|продав[еацщ]\w*|мужик\w*|"
    r"консьерж\w*|посетительниц\w*|работни[кц]\w*|хозя[ий]\w*|владел[ие]\w*|"
    r"тренер\w*|учител\w*|учен[иь]\w*|школьни\w*|студент\w*|участни\w*|"
    r"заказчи[кц]\w*|сосед\w*|старш\w+ по (?:дому|подъезду|смене)|жильц\w*|жилец|жилиц\w*|собственни[кц]\w*|контрол[её]р\w*|семь[яиею]|пар[аяуеы]|малыш\w*|электрик\w*|председател\w*|сантехни[кц]\w*|смотрител\w*|реб[её]н[ок]\w*)\b", re.I)
KIN = re.compile(
    r"\b(?:мам[аыуеой]+|пап[аыуеой]+|мать|матери|матерью|отец|отц[аоуе]+|сын\w{0,3}|"
    r"дочь|дочер[иьяюей]+|вну[кч]\w*|брат[аоуе]*|сестр[аоуыей]+|супруг[ауеои]*|"
    r"муж[ауе]?|жен[аеуойы]+|родител[ьяюей]+|племянни[кц]\w*)\b", re.I)
REL = re.compile(
    r",\s*(?:(?:у|с|из|на|для|о|к|за|в)\s+)?(?:котор\w*|кто|что|чей|чья|где)\b",re.I)
ATTRIBUTE = re.compile(
    r"\b(?:бород|усат|усами|шрам|тату|дред|косич|пирсинг|трость|тростью|бейсболк|кепк|шапк|"
    r"куртк|плащ|пальто|платк|шляп|футболк|шарф|рюкзак|очк|сумк|собак|коляск|"
    r"самокат|велосипед|чемодан|костюм|фартук|берет[аеу]|волос|глаз|седин|жилет|"
    r"повязк|родинк|перчатк|брюк|плать|свитер|капюшон|ботинк|кроссовк|зонт|"
    r"нашивк|кольц|сер[её]жк|знач[ок]|бандан|ожерель|пиджак|шляп|бинт|"
    r"бородат|длинноволос|седо|рыж|хром|лыс|высок|худощав|пожил|сутул|толстовк|ветровк|комбинезон|наушник|косой|дождевик|панам|шорт|пуховик|форме)\w*", re.I)
USUAL = re.compile(r"\b(?:всегда|кажд\w+|обычно|постоянно|регулярно|по утрам|по вечерам|по выходным|часто)\b", re.I)
POINTER = re.compile(r"\b(?:тот|та|того|тому|ту|той|тем|те|тех)(?:\s+сам\w+)?\b",re.I)
UNIQUE = re.compile(r"\b(?:единственн\w*|старейш\w*|бессменн\w*)\b",re.I)
STOP = re.compile(r'[;!?…\n—]|(?<!\d):|:(?!\d)|\.(?!\d)|,(?!\d)')
TRAIL = re.compile(r"\s+(?:а|но|чтобы|потому|так что|поэтому|телефон|адрес|почта|паспорт|его номер|её номер|мой номер)\b",re.I)
JOIN = re.compile(r",\s*(?:с |со |в |без |всегда |обычно |кажд\w+ |по выходным |постоянн\w+ |у (?:него|неё|нее) |[а-яё-]*(?:вш|ющ|ущ|ящ|ащ)(?:ая|ий|ему|его|ей|ую|им) )", re.I)


@lru_cache(maxsize=1)
def morph():
    import pymorphy3
    return pymorphy3.MorphAnalyzer()


def tag(word):
    # Avoid caching user tokens between calls.
    return morph().parse(word.lower())[0].tag


def left(s, start):
    """Include immediately preceding modifiers but leave requests outside."""
    pos = start
    for _ in range(3):
        m = re.search(r"\b([а-яё-]+)[ \t]+$",s[max(0,pos-40):pos],re.I)
        if not m:
            break
        w = m[1].lower()
        if w in {"тот","та","ту","той","того","тому","самый","такая","этот","эта"}:
            pos -= len(m[0])
            break
        if not any(p.tag.POS in {"ADJF","PRTF"} and p.score>=0.15 for p in morph().parse(w)) or w in {"наш","ваш","свой","мой","моя","этого","эту"}:
            break
        pos -= len(m[0])
    prefix=re.search(r"\b(?:од(?:ин|на|ного|ной|ну|ному) из|кто-то из)(?: наших| ваших)?\s+$",s[:start],re.I)
    return prefix.start() if prefix else pos


def boundary(s, pos, *, relative=False):
    end = min(len(s),pos+160)
    for m in STOP.finditer(s,pos,end):
        if s.count("«",pos,m.start()) > s.count("»",pos,m.start()):
            continue
        end=m.start()
        break
    stop = TRAIL.search(s,pos,end)
    if stop:
        end = stop.start()
    if relative:
        if re.match(r",\s*(?:когда|пока|где|что|чтобы|куда|откуда|(?!(?:прос|позвон|звон|спраш|уточн|переда|присла|остав|напис|пиш|заказ))[а-яё]+(?:ла|ил|ал|ет|ит))\s",s[end:],re.I):
            next_stop=STOP.search(s,end+1,min(len(s),end+85))
            end=next_stop.start() if next_stop else min(len(s),end+85)
    else:
        for w in WORD.finditer(s,pos,end):
            if w.start()==pos or w[0].lower() in {"с","в","и","у","на","из","без","по","за","со","под","над","к"}:
                continue
            form = tag(w[0])
            if form.POS == "VERB" and "impr" not in form and not USUAL.search(s,pos,w.start()):
                end = w.start()
                break
    return len(s[:end].rstrip())


def phrases(s):
    heads = {m.span() for pat in (ROLE,KIN,POINTER,UNIQUE) for m in pat.finditer(s)}
    # Other occupations and family roles inferred from Russian animacy.
    for rel in REL.finditer(s):
        last = re.search(r"\b([а-яё-]{3,})$",s[max(0,rel.start()-36):rel.start()],re.I)
        if last and "котор" in rel[0].lower() and not last[1].lower().startswith(("юрлиц","физлиц","контрагент")):
            head = tag(last[1])
            if {"anim","sing","NOUN"} in head and not head.grammemes.intersection({"Name","Surn","Patr","Orgn"}):
                heads.add((rel.start()-len(last[1]),rel.start()))
    for a,b in sorted(heads):
        head=s[a:b]
        if head.lower().startswith(("сотруднич","водительск","учительск","мастерск")):
            continue
        snippet=s[b:b+110]
        rel=REL.search(snippet)
        if rel and re.search(r"котор(?:ые|ых|ыми|ым)\b",rel[0],re.I):
            rel=None
        if POINTER.fullmatch(head) and head.lower() not in ("тот","та","ту","той","тому","того"):
            continue
        if rel and re.search(r"\b(?:где|что|кто)\b",rel[0],re.I):
            if not (head.lower() in ("тот","та","ту","той") or UNIQUE.fullmatch(head)):
                rel=None
        if rel and not re.search(r"[,;.!?:—\n]",snippet[:rel.start()]) and len(snippet[:rel.start()].split())<=9:
            gap=snippet[:rel.start()]
            if POINTER.fullmatch(head) and gap.strip() and not ROLE.search(gap):
                continue
            if gap.strip() and not (ATTRIBUTE.search(gap) or KIN.fullmatch(head) or UNIQUE.fullmatch(head) or re.match(r"\s+(?:в|с|со|без|из|на|у|лет|средних лет)\b",gap,re.I) or (ROLE.fullmatch(head) and len(gap.split())<=2 and "gent" in tag(gap.split()[-1]))):
                continue
            if not any(tag(w[0]).POS=="VERB" for w in WORD.finditer(gap)):
                yield left(s,a),boundary(s,b+rel.end(),relative=True)
                continue
        prep = re.match(r"(?:\s+лет\s+[\w-]+)?\s+(?:в|с|со|без|на|из|у)\s+",snippet,re.I)
        kin=KIN.fullmatch(head)
        unique=UNIQUE.fullmatch(head)
        if kin and re.match(r",\s*(?:[а-яё-]+\s+)?(?:студент|школьни|ученик|женщин|мужчин|девушк|парн|парень|пенсионер)\w*\s+(?:в|с|со|без|на)\s",snippet,re.I):
            yield a,b+1
            continue
        if not (prep or kin or unique):
            continue
        end=boundary(s,b)
        tail=s[b:end]
        if not tail.strip():
            continue
        if kin and not re.search(r"\b(?:из|по|с|в|у|на|для)\b",tail,re.I):
            continue
        if unique:
            first=WORD.search(tail)
            if not first or ("anim" not in tag(first[0]) and not ROLE.search(tail)):
                continue
        elif not (ATTRIBUTE.search(s[max(0,a-18):end]) or
                  kin and ROLE.match(tail.lstrip()) or
                  re.match(r"\s+из (?:\d+|квартир\w*|дома|подъезд\w*)",tail,re.I)):
            continue
        continuation=JOIN.match(s,end)
        if continuation:
            end=boundary(s,continuation.end(),relative=True)
        yield left(s,a),end


FIELD = re.compile(
    r"\b(?:квитанци\w*|договор\w*|лицев\w+ сч[её]т\w*|пропуск\w*|багаж\w*|"
    r"удостоверени\w*|талон\w*|абонемент\w*|билет\w*|номер\w*|код[ауе]?|"
    r"карт[аыеу]|страховк\w*|сертификат\w*|полис\w*|брон[ьи]|брелок\w*|брелк\w*|наклейк\w*|бирк\w*|шкафчик\w*|жетон\w*|ключ\w*|бейдж\w*|читательск\w*|пропуск\w*|приглашени\w*|анкета|серийн\w*|идентификатор\w*|табельн\w*|лицензи\w*|доверенност\w*)\b", re.I)
ID = re.compile(r"(?<!\w)[А-ЯЁA-Z]{1,6}[-/]\d{2,8}(?:[-/]\d{1,8}){0,3}\b")
EXPIRY = re.compile(r"\b(?:действ\w*(?: до)?|год[её]н до|срок карты|exp)\s*[:=]?\s*((?:0[1-9]|1[012])/(?:20)?\d\d)\b",re.I)
REQUEST = re.compile(r"\b(?:Передайте|Позвоните|Напишите|Отправьте|Спросите|Попросите|Заберите|Найдите|Сообщите|Уточните|Для|Прошу|Кому|Здравствуйте|Уважаемый|Уважаемая|Подскажите|Доставьте|Пассажирка|Пассажир)\b(?=\s+[А-ЯЁ](?:\.|[а-яё]))")
ACTION = re.compile(r"\s+(?:спрашива\w*|вернул\w*|потерял\w*|изменил\w*|оставил\w*|просил\w*|получил\w*|передал\w*|забыл\w*|забрал\w*|хочет|нужн\w*|позвонил\w*|приш[её]л|пришла|оплатил\w*)\b",re.I)


def cut(s,a,b):
    # A finite verb without coordination often starts the main clause.
    rel=REL.search(s,a,b)
    if not rel or not re.search(r"котор\w*",rel[0],re.I):
        return b
    predicate=False
    for word in WORD.finditer(s,rel.end(),b):
        w=word[0].lower()
        if w in {"и","а","или","но","что","когда","где","чтобы","кто","который","которая"}:
            predicate=False
            continue
        if w in {"с","в","на","из","по","о","не","к","за","у","без","под","для","своей","со"}:
            continue
        if not re.search(r"(?:[еи]т|[аюяу]т|[ая]л[иоа]?|ил[иоа]?|ся|сь|ла|ли|л|ена|лена|прошу|звонить|ть)$",w):
            continue
        parses=morph().parse(w)
        if any("NOUN" in p.tag for p in parses) and re.search(r"\b(?:носит|надел\w*|держит|выбрал\w*)\s+$",s[rel.end():word.start()],re.I):
            continue
        pos=parses[0].tag.POS
        if predicate and (pos in {"VERB","PRTS"} or w in {"позвонить","написать","подойти"}):
            if s[word.start()-2:word.start()]==", ":
                continue
            if re.search(r"\b(?:кто|когда|что|где|не только|либо)\s*$",s[rel.end():word.start()],re.I):
                continue
            return len(re.sub(r"\s+не\s*$","",s[:word.start()]).rstrip())
        if pos=="VERB":
            predicate=True
    return b


def refine(s,hits,dates):
    """Keep instructions before initials and main-clause actions readable."""
    skip = {m.start():m.end()+1 for m in REQUEST.finditer(s)}
    for a,b in [*hits,*phrases(s)]:
        if b-a>12:
            kin=KIN.match(s,a,b)
            if kin:
                name=re.match(r"\s+([А-ЯЁ][а-яё-]+(?:\s+[А-ЯЁ][а-яё-]+){1,2})",s[kin.end():b])
                if name:
                    yield kin.end()+name.start(1),kin.end()+name.end(1)
                    continue
            b=cut(s,a,b)
        if a in skip:
            a=skip[a]
        if a>=b:
            continue
        if b-a>15 and ATTRIBUTE.search(s,a,b) and ROLE.search(s,a,b):
            stop=ACTION.search(s,a,b)
            if stop and not (REL.search(s,a,stop.start()) or USUAL.search(s,a,stop.start())):
                b=stop.start()
        if b>a:
            yield a,b
    for m in re.finditer(r"\b(?:[A-Za-z0-9_=-]{16,128}(?:\.[A-Za-z0-9_-]{8,128}){0,2})\b",s):
        pre=s[max(0,m.start()-64):m.start()]
        if re.search(r"токен|token|ключ|секрет|авторизац|доступ|восстановлен|парол|secret|bearer|api.key",pre,re.I):
            if re.search("[a-zA-Z]",m[0]) and re.search(r"\d",m[0]):
                yield m.span()
    for m in re.finditer(r"\b\d{3,4}\b",s):
        pre=s[max(0,m.start()-55):m.start()]
        if re.search(r"\b(?:cv[cv]2?|код (?:проверки|защиты|безопасности)|на обороте карты|с обратной стороны карты)\b",pre,re.I):
            yield m.span()
    for m in re.finditer(r"\b(?:паспор\w*|загран\w*|удостоверени\w*|документ\w*)\s*(?:рф\s*)?[:№—-]?\s*(\d{2}[ -]?\d{2}[ -]?\d{6}|\d{2}[ -]?\d{7})\b",s,re.I):
        yield m.span(1)
    for m in re.finditer(
        r"\b(?:он|она|я|мы)\s+(?:сейчас\s+|жив[уеё]\w*\s+|работа\w+\s+)?"
        r"((?:в|на)\s+[^,;.!?\n]{4,80},\s*(?:куда|где|откуда)\s+[^,;.!?\n]{5,80})",s,re.I
    ):
        if re.search(r"\b(?:доме|здани\w+|квартир\w*|этаже|пос[её]лке|лагере|общежитии|офисе|подъезде|мастерской|сбор\w*|смене)\b",m[1],re.I):
            yield m.span(1)
    # Keep dependent qualifiers attached to a state or impairment.
    for m in re.finditer(
        r"\b(?:(?:высок\w*|хроническ\w*|детск\w*|посттравматическ\w*|тяж[её]л\w* форм\w*|сахарн\w*|последстви\w*)\s+)?"
        r"(?:слепот\w*|амнези\w*|миопи\w*|(?:почечн|сердечн|дыхательн)\w+ недостаточност\w*|"
        r"церебральн\w+ паралич\w*|спинальн\w+ травм\w*|(?:бронхиальн\w+ )?астм\w*|диабет\w*|инсульт\w*|"
        r"перелом\w*(?: шейки бедра)?|ограничени\w+ подвижности|болезн\w* сердца)"
        r"(?:,\s*(?:(?:тяж[её]л|л[её]гк|спастическ)\w+ форм\w*|установлен\w* кардиостимулятор\w*|"
        r"парализован\w* \w+ \w+|(?:хож\w+|ходи\w*|передвига\w*) (?:с|на) (?:костыл|ходунк|трость|коляск)\w*))?\b",
        s,re.I
    ):
        yield m.span()
    if hits:
        for m in re.finditer(r"\b\d{3}-\d{3}-\d{3}\b",s):
            if re.search(r"документ|снилс|копи[яию]|полис|страхов",s,re.I):
                yield m.span()
        for m in ID.finditer(s):
            pre=s[max(0,m.start()-54):m.start()]
            if FIELD.search(pre) and not re.search(r"заказ\w*|артикул\w*|заявк\w*|партия|товар\w*|накладн\w*",pre,re.I):
                yield m.span()
        for m in dates.finditer(s):
            pre=s[max(0,m.start()-38):m.start()]
            if re.search(r"\bи дат(?:а|ой|у)\s*$",pre,re.I) or re.search(r"\d{4,},\s*дата выдачи\s*[:—]?\s*$",pre,re.I) or (
                re.match(r"\d\d[./-]\d\d[./-]19\d\d",m[0]) and re.search(r"\d{6,}\s+(?:и\s+)?$",pre)):
                yield m.span()
        yield from (m.span(1) for m in EXPIRY.finditer(s))
    for m in re.finditer(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?!\w)",s):
        if max(map(int,m[0].split(".")))<256 and re.search(r"отправ\w*|адрес\w*|вход\w*|подключ\w*|заш[её]л|сесси\w*|доступ\w*",s,re.I):
            yield m.span()
