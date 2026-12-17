from dev95 import *
import precision95 as pr,inspect
from collections import defaultdict
src=inspect.getsource(pr.detect)
src=src.replace('hits=[]','hits=Tracker()')
class Tracker(list):
 def append(self,x):
  f=__import__('sys')._getframe(1)
  name=str(f.f_lineno)
  if name in ['18','19','20','21','22','23','24']: name+=str(f.f_locals.get('pat',''))[:26]
  if name in ['14','15','16','17']:name+=str(f.f_locals.get('pattern',''))[:26]
  groups[name].append(x)
  super().append(x)
 def extend(self,vals):
  name=str(__import__('sys')._getframe(1).f_lineno)
  for v in vals:groups[name].append(v);super().append(v)
pr.Tracker=Tracker
exec(src,vars(pr))
print(*enumerate(src.splitlines(),1),sep='\n')
known=directory()
for k in ['val','test']:
 freq=Counter();uniq=Counter();gain=Counter()
 for s,sp,p in cached(k):
  groups=pr.groups=defaultdict(list)
  h=pr.detect(s,p,known,.00045)
  g=covered(sp);valid={i for i,c in enumerate(s) if not c.isspace()}
  seen=set()
  for name,spans in groups.items():
   pos=covered(spans)&valid
   freq[name]+=len(pos-g);uniq[name]+=len(pos-g-seen);gain[name]+=len((pos&g)-seen)
   seen.update(pos)
 print(k,[(n,freq[n],uniq[n],gain[n]) for n in freq])
