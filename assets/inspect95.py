from corpus import *
from collections import Counter
for k in 'fgh':
 p=ROOT/f'deepseek_{k}.txt'
 if not p.exists():continue
 lines=p.read_text(encoding="utf-8-sig").splitlines()
 print(k,len(lines),Counter(t for l in lines for a,b,t in annotated(l)[1]))
 for i,l in enumerate(lines,1):
  s,sp=annotated(l)
  plain=re.sub(r'\{\w+:[^}]+\}', '*',l)
  if not sp or re.search(r'[{}@]|\d{4}|(?<!^)\b[А-ЯЁ][а-яё]{2,}\b',plain) or any(s[a:b]!=s[a:b].strip() for a,b,t in sp):
   print(i,plain[:135])
