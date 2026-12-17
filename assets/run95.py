from dev95 import *
from precision95 import detect
known=directory()
for k,rows in [*sets(),('val',cached('val')),('test',cached('test'))]:
 st=defaultdict(Counter)
 for i,(s,sp,p) in enumerate(rows):
  h=detect(s,p,known,.00045)
  update(st,s,sp,h)
  if k not in ('val','test'):
   for a,b,t in sp:
    if any(j not in covered(h) and not s[j].isspace() for j in range(a,b)):print(k,i,t)
 c=st['total']
 print(k,c['full'],c['full_texts'],c['extra'],round(c['correct']/c['masked'],4),c['clean_changed'],flush=True)
