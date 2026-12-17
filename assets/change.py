from pathlib import Path
p=Path('speech95.py')
s=p.read_text(encoding="utf8")
s='\n'.join(l for l in s.splitlines() if not l.startswith('    re.compile(r"\\b(?:идентификатор'))
s=s.replace(r'(?:\s+[\w-]+){0,4}),\s+что',r'(?:\s+(?:с|в|со|на|без)\s+[\w-]+(?:\s+[\w-]+){0,3})?),\s+что')
s=s.replace("            yield m.span(1)",r"""            if re.match('договор',m[0],re.I) and not re.fullmatch(r'\d{6,}',m[1]):continue
            yield m.span(1)""")
s=s.replace("if len(m[0])==20 and not re.search(r'банк|сч[её]т|возврат|плат[её]ж|карт\w*|реквизит|бик|оплат|перевод|получател|деньг|взнос',s,re.I):continue",r"""if len(m[0])==20 and not re.search(r'\b(?:мой|ваш|его|её|е[её]|личный|получател\w*|передал\w*|для возврата)\s+(?:сч[её]т\s*)?$|[А-ЯЁ][а-яё]+\s+—\s*$',s[max(0,m.start()-30):m.start()],re.I):continue""")
p.write_text(s+'\n',encoding="utf8")
