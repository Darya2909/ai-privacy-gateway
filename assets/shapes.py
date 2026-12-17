from audit95 import *
from privacy95 import *
def shape(s):
 return re.sub('A+','A',re.sub('[а-яёА-ЯЁa-zA-Z]','A',re.sub(r'\d','9',s)))
def report(fn):
 stats=defaultdict(Counter); errs=defaultdict(Counter);ex=Counter()
 for s,sp,p in cached("test"):
  h=fn(s,p);update(stats,s,sp,h)
  marked=covered(h)
  for a,b,t in sp:
   miss=''.join(c for i,c in enumerate(s[a:b],a) if i not in marked and not c.isspace())
   if miss:errs[t][shape(miss)]+=1
  for m in re.finditer(r'\S+',s):
   x=set(range(*m.span()))&marked-covered(sp)
   if x:ex[shape(''.join(s[i] for i in sorted(x)))]+=len(x)
 print(stats['total'],ex.most_common(25))
 for k,v in errs.items():print(k,v.most_common(8))
if __name__=='__main__':report(lambda s,p:[(a,b) for a,b,v in p if v>=.005])
