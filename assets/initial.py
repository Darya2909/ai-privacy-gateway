from dev95 import *
from precision95 import *
for k,rows in [*sets(),('test',cached('test'))]:
 f=Counter()
 for s,sp,p in rows:
  g=covered(sp)
  for m in fmt.LETTERS.finditer(s):
   x=set(range(*m.span()))-g
   f[bool(x-set(i for i,c in enumerate(s) if c.isspace())),bool(re.search(r'[А-ЯЁ][а-яё]{2,}\s*$',s[:m.start()])),bool(re.match(r'\s*[А-ЯЁ][а-яё]{2,}',s[m.end():])),m[0].count('.'),any(v>.00045 and m.start()<=a<m.end() for a,b,v in p)]+=1
 print(k,f)
