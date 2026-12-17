from dev95 import *
from precision95 import *
for split in ('val','test'):
 freq=Counter()
 for s,sp,p in cached(split):
  g=covered(sp)
  for pat in [SPOKEN,PAIR if False else INITIAL,fmt.PLATE,fmt.LETTERS,RULES[2],RULES[3],RULES[5],RULES[14],fmt.DATE,NUMBER,DOC,fmt.CHAIN]:
   for m in pat.finditer(s):
    if pat==fmt.DATE:
     before=s[max(0,m.start()-32):m.start()]
     freq['date',str(BIRTH.search(before)[0].lower() if BIRTH.search(before) else ':' if before.rstrip().endswith(':') else '?')]+=1
    elif pat in [NUMBER,DOC]:
     if FIELD.search(s[max(0,m.start()-20):m.start()]) and not g.intersection(range(*m.span())):freq['number',FIELD.search(s[max(0,m.start()-20):m.start()])[0].lower()[:4]]+=1
    else:freq[pat.pattern[:15]]+=len(set(range(*m.span()))-g)
  for a,b in descriptions(s):
   for name,pat in [('family',FAMILY),('medical',MEDICAL),('ill',fmt.ILLNESS),('desc',DESCRIPTION),('clinical',fmt.CLINICAL),('kin',fmt.KIN),('person',fmt.PERSONAL),('relative',fmt.REFERENCE)]:
    if pat.search(s[a:b]):freq[name]+=b-a;break
   else:freq['other']+=b-a
 print(freq)
