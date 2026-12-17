from audit95 import *
from privacy95 import *
from deepseek_eval import samples
from corpus import annotated,train_data
import hashlib
def sets():
 for k in "abcde":
  rows=list(samples(k))
  digest=hashlib.sha256(json.dumps(rows,ensure_ascii=False).encode()).hexdigest()
  yield k,[(s,sp,p) for (s,sp),p in zip(rows,json.loads(Path(f'assets/ds_{digest}.json').read_text()))]
 for f in Path('.').glob('*95.txt'):
  rows=[annotated(l) for l in f.read_text(encoding='utf8').splitlines()]
  path=ROOT/(f.stem+'.json')
  if not path.exists():
   global predict
   if predict is None: predict=scorer()
   path.write_text(json.dumps([list(predict(s)) for s,_ in rows]))
  yield f.stem,[(s,sp,p) for (s,sp),p in zip(rows,json.loads(path.read_text()))]
predict=None
if __name__=='__main__':
 known=directory()
 import sys
 for k,rows in [("val",cached("val")),("test",cached("test"))] if "public" in sys.argv else sets():
  stats=defaultdict(Counter)
  extra=Counter()
  for i,(s,sp,p) in enumerate(rows):
   h=combine(s,p,known,contextual=True)
   update(stats,s,sp,h)
   err=covered(h)-covered(sp)
   if 'public' in sys.argv:
    for name,pred in [('score',[(a,b) for a,b,v in p if v>=.00045]),('dir',[m.span() for m in known(s)])]+[(str(j),[m.span() for m in pat.finditer(s)]) for j,pat in enumerate([INITIAL,*RULES])]+[('base',combine(s,p,known)),('context',combine(s,p,known,contextual=True,extended=False)),('all',h)]:
     extra[name]+=sum(not s[x].isspace() for x in covered(pred)&err)
   elif any(not s[x].isspace() for x in err):
    print(k,i, ' '.join(s[m.start():m.end()] for m in re.finditer(r'\S+',s) if err.intersection(range(*m.span()))))
  c=stats['total']
  print(k,c['full'],c['full_texts'],c['extra'],round(c['correct']/c['masked'],4),extra,flush=True)
