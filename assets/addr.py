from dev95 import *
from precision95 import *
for split in ('val','test'):
 freq=Counter()
 for s,sp,p in cached(split):
  g=covered(sp)
  for pat in [INITIAL,fmt.LETTERS,ADDRESS,fmt.CHAIN,RULES[5],RULES[2]]:
   for m in pat.finditer(s):
    if pat in (INITIAL,fmt.LETTERS):key=('initial',bool(re.search(r'[a-z]',m[0],re.I)),len(m[0])>6,bool(re.search(r'[А-ЯЁ][а-яё]{2,}',s[max(0,m.start()-14):m.end()+14])),len(s)>150)
    elif pat in (ADDRESS,fmt.CHAIN):key=('addr',bool(re.search('г\\.|обл|район|росси',s[max(0,m.start()-60):m.end()],re.I)),len(s)>150,m[0].count(','))
    else:key=('card' if pat==RULES[5] else 'email',bool(re.search('[*хx]',m[0])))
    freq[key]+=len({i for i in range(*m.span()) if not s[i].isspace()}-g)
 print(freq)
