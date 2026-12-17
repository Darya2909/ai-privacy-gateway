from dev95 import *
from precision95 import detect
def more():
 global predict
 predict=None
 for k in 'fgh':
  rows=list(samples(k))
  path=ROOT/f'new_{k}.json'
  if not path.exists():
   if predict is None:predict=scorer()
   path.write_text(json.dumps([list(predict(s)) for s,_ in rows]))
  yield k,[(s,sp,p) for (s,sp),p in zip(rows,json.loads(path.read_text()))]
if __name__=='__main__':
 for k,rows in more():
  stats=defaultdict(Counter)
  for i,(s,sp,p) in enumerate(rows):
   hits=detect(s,p,None,.00045)
   update(stats,s,sp,hits)
   h=covered(hits)
   for a,b,t in sp:
    if any(j not in h and not s[j].isspace() for j in range(a,b)):
     print(k,i,t,re.sub(r'[\d]','9',s[max(0,a-15):a]),re.sub(r'\d','9',s[a:b]) if t in ['HEALTH','INDIRECT'] else re.sub('[a-zа-яё]','A',re.sub(r'\d','9',s[a:b]),flags=re.I))
  print(k,stats['total'],flush=True)
