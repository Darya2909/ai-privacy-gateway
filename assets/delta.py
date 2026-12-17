from new import *
import speech95 as st
from first_fgh import detect as old
for k,rows in [*sets(),*more(),('test',cached('test'))]:
 f=Counter()
 for i,(s,sp,p) in enumerate(rows):
  a=covered(old(s,p,None,.00045));b=covered(detect(s,p,None,.00045))
  extra=b-a-covered(sp)
  if not extra:continue
  for x,y in st.additions(s,list(a),__import__('formats95').DATE):
   if not set(range(x,y))&extra:continue
   name=next((str(j) for j,pat in enumerate([*st.FIELDS,st.DISEASE,st.IDENTIFY,st.RELATIVE,st.FEATURE]) if any(m.start()<=x<m.end() for m in pat.finditer(s))),('numeric',y-x) if s[x].isdigit() else 'other')
   f[name]+=len(set(range(x,y))&extra)
   if k!='test':print(k,i,name, ''.join(s[j] for j in sorted(extra) if x<=j<y)[:35])
 print(k,f)
