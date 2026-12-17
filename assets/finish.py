from pathlib import Path
p=Path("precision95.py")
s=p.read_text(encoding="utf8").replace(chr(8),r'\b')
s='\n'.join(l for l in s.splitlines() if not l.startswith(('CUE =','BIRTH =','PERSON =')))
s=s.replace("            if pattern==MEDICAL:\n                tail","                tail").replace("len(' '.join(m[0].split()[:3]))","re.match(r'\\S+(?:\\s+\\S+){0,2}',m[0]).end()")
s=s.replace('    for m in SPECIAL',r'''    # Distinctive features and named medical conditions outside the NER label set.
    for m in re.finditer(r"\b(?:человек|парень|мужчина|женщина|девушка|старик|дедушка|бабушка|мальчик|девочка|клиент\w*|посетител\w*|покупател\w*)\s+(?:с|со|в|без)\s+(?:[\w-]+\s+){0,3}(?:шрам\w*|тату\w*|трость\w*|тростью|бород\w*|усами|косой|волос\w*|родинк\w*|рюкзак\w*|пальто|шляп\w*|очках|собак\w*|коляск\w*)(?:\s+(?!просит|звонил|хочет|приш)[\w-]+){0,5}",s,re.I):
        yield m.span()
    for m in re.finditer(r"\b(?:мигрень|эпилепси\w*|глухот\w*|тугоухост\w*|дцп|вич|орви|аутизм\w*|энцефалит\w*|пневмони\w*|онкологи\w*|бронхиальн\w+ астм\w+|непереносимост\w* [\w-]+|на больничном|реабилитаци\w* после [\w-]+)\b",s,re.I):
        yield m.span()
    for m in SPECIAL''')
s=s.replace("    for m in fmt.DATE",r'''    for m in re.finditer(r'\b(?:р/с|к/с|расч[её]тн\w+ сч[её]т)\s*[:№]?\s*(\d{20})\b',s,re.I):
        hits.append(m.span(1))
    for m in fmt.DATE''')
s=s.replace('    return hits',r'''    if re.fullmatch(r'\s*(?:\+?\d[ ().-]{0,3}){9,19}\d\s*',s):
        hits.append((0,len(s)))
    return hits''')
p.write_text(s+'\n',encoding='utf8')
p=Path('privacy95.py')
s=p.read_text(encoding='utf8').replace('    hits = [(a, b)', '''    if contextual and extended:
        from precision95 import detect
        return detect(s, scores, known, threshold)
    hits = [(a, b)''')
s=s[:s.index('        if extended:')]+s[s.index('    return hits'):]
p.write_text(s,encoding='utf8')
