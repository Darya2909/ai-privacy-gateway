from dev95 import *
from precision95 import detect
for k,rows in sets():
 for i,(s,sp,p) in enumerate(rows):
  h=covered(detect(s,p,None,.00045))
  for a,b,t in sp:
   if any(j not in h and not s[j].isspace() for j in range(a,b)):print(k,i,t,s[max(0,a-17):a],re.sub(r'\d','9',s[a:b]))
