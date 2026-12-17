from new import *
for k,rows in more():
 for i,(s,sp,p) in enumerate(rows):
  h=covered(detect(s,p,None,.00045))
  extra=h-covered(sp)
  if any(s[j].isalnum() for j in extra):
   print(k,i,''.join(s[j] if j in extra else '_' for j in range(len(s))).strip('_').replace('___','_')[:80])
  if any(t=='ADDRESS' and any(j not in h and not s[j].isspace() for j in range(a,b)) for a,b,t in sp):
   print('ADDR',[(re.sub('[А-ЯЁ][а-яё]+','X',re.sub(r'\d','9',s[a:b])),[j-a for j in range(a,b) if j not in h and not s[j].isspace()]) for a,b,t in sp if t=='ADDRESS'])
