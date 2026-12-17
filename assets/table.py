from collections import Counter
import json
from pathlib import Path
import sys
def row(name,c):
 a,b,c1,d,e,f,g,h=[c.get(k,0) for k in ('full','n','full_texts','positive_texts','correct','masked','clean_changed','clean_texts')]
 print(f'| {name} | {a}/{b} ({100*a/b:.2f}%) | {c1}/{d} ({100*c1/d:.2f}%) | {e}/{f} ({100*e/f:.2f}%) | {g}/{h} |')
def load(name):
 return json.loads(Path('results/'+name+'.json').read_text(encoding='utf8'))
r=load('context95')
for k in r:row(k,r[k]['stats']['total'])
a=Counter()
for k in 'abcde':
 c=load('deepseek_'+k)['stats']['total']
 row(k,c)
 a.update(c)
row('A–E',a)
for k,c in r['complete']['stats'].items():
 if '/' in k:print(k,c['full'],c['n'])
if Path('results/blind95_first.json').exists():
 a=Counter()
 b={}
 for k,t in load('blind95_first').items():
  c=t['stats']['total']
  row(k,c)
  a.update(c)
  for n,v in t['stats'].items():
   b.setdefault(n,Counter()).update(v)
 row('F–H',a)
 for k,c in b.items():
  if '/' in k:print(k,c['full'],c['n'])
