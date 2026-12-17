from corpus import *
from privacy95 import *
from evaluate import covered
orig={s for s,_ in corpus("test")}
rows=[(s,sp) for s,sp in corpus("test",ignore_case=True) if s not in orig]
p=ROOT/'rec_scores.json'
if not p.exists():
 score=scorer()
 p.write_text(json.dumps([list(score(s)) for s,_ in rows]))
for (s,sp),pred in zip(rows,json.loads(p.read_text())):
 h=covered(combine(s,pred,contextual=True))
 for a,b,t in sp:
  if any(j not in h and not s[j].isspace() for j in range(a,b)):
   print(t,s[a:b].istitle(),s[a:b].isascii(),[(i-a,j-a,round(v,5)) for i,j,v in pred if a<=i<b])
