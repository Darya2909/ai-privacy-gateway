from audit95 import *
from privacy95 import *
data=list(cached("test"))
for q in [.9,.5,.1,.02,.005,.001,.00045]:
 st=defaultdict(Counter)
 fp=Counter()
 for s,sp,p in data:
  h=[(a,b) for a,b,v in p if v>=q]
  update(st,s,sp,h)
  for m in re.finditer(r'\S+',s):
   x=set(range(*m.span()))&covered(h)-covered(sp)
   if x:fp[('digit' if any(s[i].isdigit() for i in x) else 'word' if any(s[i].isalpha() for i in x) else 'punct',bool(sp))]+=len(x)
 c=st['total']
 print(q,c['full'],c['full_texts'],c['extra'],fp,flush=True)
