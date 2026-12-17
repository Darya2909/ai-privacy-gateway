from dev95 import *
from precision95 import *
for split in ('val','test'):
 freq=Counter()
 for s,sp,p in cached(split):
  for a,b in descriptions(s):
   for name,pat in [('family',FAMILY),('medical',MEDICAL),('ill',fmt.ILLNESS),('desc',DESCRIPTION),('clinical',fmt.CLINICAL),('kin',fmt.KIN),('person',fmt.PERSONAL),('relative',fmt.REFERENCE),('care',CARE),('special',SPECIAL),('app',fmt.APPEARANCE)]:
    if pat.search(s[a:b]):
     terms=re.findall('[а-яё]{3,}',pat.pattern)
     freq[name,next((w for w in sorted(terms,key=len,reverse=True) if w in s[a:b].lower()),'?')]+=b-a;break
   else:freq['other']+=b-a
 print(freq)
