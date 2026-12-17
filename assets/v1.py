"""Contextual evidence for expanding model spans, shared across all inputs."""
import re
from context95 import ADDRESS, INITIAL, MEDICAL, DESCRIPTION, CARE, QUALIFIER, ADDRESS_SEPARATOR
import formats95 as fmt

NUMBER = re.compile(r'(?<!\d)(?:\+?\d[ ().-]{0,3}){9,19}\d(?!\d)')
FIELD = re.compile(r'\b(?:паспорт\w*|прав[ао]|водительск\w*|удостоверени\w*|в/у|инн|снилс|полис\w*|омс|бик|сч[её]т\w*|карт\w*|тел\w*|номер\w*|моб\w*|звон\w*|связ\w*|ватсап\w*|whatsapp|р/с)\b',re.I)
LABEL = re.compile(r'\b(?:бик|сч[её]т|паспорт|в/у|инн|снилс|полис|права|карта)\s*[:№-]?\s*(\d{6,20})\b',re.I)
BIRTH = re.compile(r'рож[дт]|родил|\bдр\b|\b[дг]\.\s*р\.|\bbirth|\bdob|паспорт|выдан|действител|анкет',re.I)
BUSINESS = re.compile(r'\b(?:заказ\w*|срок\w*|поставк\w*|доставк\w*|отгруз\w*|оплат\w*|сумм\w*|отч[её]т\w*|накладн\w*|артикул\w*|партия|товар\w*|договор\w*|сч[её]т)\s*(?:от|до|на|№|:|N|номер)?\s*$',re.I)
DOC = re.compile(r'(?<!\w)(?:\d{2}[ -]?\d{2}|\d{2}[ -]?[А-ЯЁа-яё]{2})[ -]?\d{6}(?!\w)')
STOP = re.compile(r'\b(?:просил\w*|попросил\w*|хочет|нужн\w*|звонит|пишет|сказал\w*|опять|будет|прошу|завтра|до конца|приш[её]л|оформил\w*|прин[её]с\w*|пришла|передал\w*|забер[её]т)\b',re.I)
CUE = re.compile(r'(?:по адресу|прописан\w*|по ул\.|ул\.|д\.|кв\.|адрес|улиц\w*|дом\w*|корпус\w*|переул\w*|проспект\w*)\b',re.I)

def descriptions(s):
    for pattern in (MEDICAL, DESCRIPTION, fmt.PERSONAL, fmt.KIN):
        for m in pattern.finditer(s):
            a,b=m.span()
            if pattern in (fmt.PERSONAL,fmt.KIN) and re.search(r'по адресу|\bул\.|\bг\.|\bпрописан',s[a:b+3],re.I):
                continue
            if pattern==MEDICAL and re.match(r'(?:операци\w* (?:по|с|в|на сч)|диагноз\b|давлени\w* (?:воды|в |воздуха))',m[0],re.I):
                continue
            stop=STOP.search(s,a+1,b)
            if stop:b=stop.start()
            if pattern in (DESCRIPTION,MEDICAL):
                prefix=(QUALIFIER if pattern==DESCRIPTION else fmt.MODIFIER).search(s,max(0,a-60),a)
                if prefix:a=prefix.start()
            yield a,b
    for pattern in (CARE, fmt.ILLNESS,fmt.CONDITION,fmt.HISTORY,fmt.CLINICAL,fmt.APPEARANCE):
        yield from (m.span() for m in pattern.finditer(s))
    for pattern in (DESCRIPTION,fmt.REFERENCE):
        for m in pattern.finditer(s):
            clause=fmt.RELATIVE.match(s,m.end())
            if clause:yield m.start(),clause.end()
    for pattern in (MEDICAL,fmt.CLINICAL,fmt.ILLNESS):
        for m in pattern.finditer(s):
            detail=fmt.DETAIL.match(s,m.end())
            if detail:yield m.start(),detail.end()

def detect(s,scores,known,threshold):
    from privacy95 import WORD,INITIAL as PAIR,RULES
    scores=list(scores)
    evidence=bytearray(len(s))
    hits=[]
    for a,b,p in scores:
        if p>=threshold:
            evidence[a:b]=b'1'*(b-a)
        if p>=.01 or p>=threshold and s[a:b].isdigit():
            hits.append((a,b))
    def supported(m):
        return any(evidence[m.start():m.end()])
    if known:
        hits.extend(m.span() for m in known(s))
    for pattern in (PAIR,INITIAL,fmt.PLATE,fmt.LETTERS,RULES[2],RULES[3],RULES[5],RULES[6],RULES[14]):
        hits.extend(m.span() for m in pattern.finditer(s))
    for pat in (RULES[0],RULES[1],RULES[8],RULES[10],RULES[11],RULES[12],ADDRESS,fmt.CHAIN):
        for m in pat.finditer(s):
            if supported(m) or CUE.search(m[0]) or (pat==RULES[1] and m[0].count(':')>=3) or pat==RULES[0] and all(int(v)<=255 for v in m[0].split(':')[0].split('.')):
                hits.append(m.span())
    for pat in (NUMBER,DOC):
        for m in pat.finditer(s):
            before=s[max(0,m.start()-45):m.start()]
            if supported(m) or FIELD.search(before) and not BUSINESS.search(before) or re.match(r'\+\d',m[0]):
                hits.append(m.span())
    hits.extend(m.span(1) for m in LABEL.finditer(s))
    for m in fmt.DATE.finditer(s):
        before=s[max(0,m.start()-55):m.start()]
        if BIRTH.search(before) or (not BUSINESS.search(before) and (not before.strip() or before.rstrip().endswith(':') or re.search('19[0-9]{2}',m[0]))):
            hits.append(m.span())
    hits.extend(m.span('value') for m in fmt.IDENTIFIER.finditer(s) if re.search(r'[0-9_@.-]',m['value']))
    marked=bytearray(len(s))
    for a,b in hits:marked[a:b]=b'1'*(b-a)
    for m in WORD.finditer(s):
        if any(marked[m.start():m.end()]) or supported(m) and m[0].istitle():
            hits.append(m.span())
    hits.extend(descriptions(s))
    starts={a for a,b in hits}
    ends={b for a,b in hits}
    hits.extend(m.span() for m in ADDRESS_SEPARATOR.finditer(s) if m.start() in ends and m.end() in starts)
    hits.extend((b,b+1) for b in ends if b<len(s) and s[b] in ':;–')
    return hits
