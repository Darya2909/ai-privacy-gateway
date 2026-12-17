from dev95 import *
from precision95 import *
extra=Counter()
for s,sp,p in cached("test"):
 g=covered(sp)
 for a,b in descriptions(s):
  for key,pat in list(vars(fmt).items())+[('family',FAMILY)]:
   if isinstance(pat,re.Pattern) and pat.search(s[a:b]) and key not in ['REFERENCE','RELATIVE','MODIFIER']:
    extra['desc',key]+=b-a;break
  else:extra['desc','etc']+=b-a
 for m in WORD.finditer(s):
  sub=[(a,b,v) for a,b,v in p if m.start()<=a<m.end()]
  mx=max([v for a,b,v in sub]+[0])
  if mx<.00045:continue
  kind='lat' if re.fullmatch('[A-Za-z-]+',m[0]) else 'dig' if any(c.isdigit() for c in m[0]) else 'cyr'
  base=covered([(a,b) for a,b,v in sub if v>=.45]);pos=set(range(*m.span()))-base
  if kind=='lat' or base:
   extra[kind,int(mx>=.45),int(mx>=.01),'fp']+=len(pos-g)
   extra[kind,int(mx>=.45),int(mx>=.01),'tp']+=len(pos&g)
print(extra)
