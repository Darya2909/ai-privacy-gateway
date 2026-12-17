from audit95 import *
import formats95 as f
for split in ['val','test']:
 for pat in [f.MEDICAL,f.DESCRIPTION,f.PERSONAL,f.CLINICAL,f.IDENTIFIER]:
  terms=re.findall('[а-яё]{3,}',pat.pattern)
  print(Counter(next((w for w in sorted(terms,key=len,reverse=True) if w in m[0].lower()),'?') for s,sp,p in cached(split) for m in pat.finditer(s)))
