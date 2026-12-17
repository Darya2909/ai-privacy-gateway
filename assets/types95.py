from dev95 import *
from precision95 import *
freq=Counter();desc=Counter()
for s,sp,p in cached("test"):
 h=covered(detect(s,p,None,.00045))
 for a,b,t in sp:
  x=s[a:b]
  miss=''.join(c for i,c in enumerate(x,a) if i not in h and not c.isspace())
  if any(c.isalpha() for c in miss):
   freq[t, 'latin' if re.search('[a-z]',miss,re.I) else 'cyr',miss.isupper(),len(miss)//5, bool(re.search(r'один|два|нол|три|четыр|пят|семь|восем|девят|шест',miss,re.I)), bool(re.search(r'\d',x))]+=1
 for name,pat in vars(fmt).items():
  if isinstance(pat,re.Pattern):
   for m in pat.finditer(s):desc[name]+=len(set(range(*m.span()))-covered(sp))
print(freq,desc)
