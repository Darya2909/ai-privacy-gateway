from corpus import *
from collections import Counter
for k in 'ijk':
 path=ROOT/f'deepseek_{k}.txt'
 if not path.exists():continue
 rows=path.read_text(encoding="utf-8-sig").splitlines()
 tags=Counter()
 for i,l in enumerate(rows,1):
  s,sp=annotated(l)
  tags.update(t for a,b,t in sp)
  plain=re.sub(r'\{\w+:[^}]+\}', '*',l)
  if not sp or re.search(r'[{}@]|(?:\d[ ().-]*){9,}',plain) or any(s[a:b]!=s[a:b].strip() for a,b,t in sp):
   print(k,i,plain[:180])
 print(k,len(rows),tags)
