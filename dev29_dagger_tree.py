"""Connected 113 ordinary passive points; first dagger route screen.
No keystones, jewels, attr requirements, weapon set allocations or full build yet.
Only generic shared hit bonuses valued; no conditional 'full uptime' freebies.
"""
from tree_plan import class_tree,shortest,route,validate,plain
from collections import Counter
import math,re,json,itertools
from dataclasses import replace
from dev29_dagger_cycles import Config,avg,ROOT
def parse(n):
 f=Counter()
 for raw in n['stats']:
  t=plain(raw).strip()
  m=re.fullmatch(r'([+-]?\d+)% (increased|reduced) (.+)',t)
  if m:
   v=int(m[1])*(1 if m[2]=='increased' else -1); x=m[3]
   if x=='magnitude of poison you inflict':f['poison']+=v
   if x=='poison duration':f['duration']+=v
   if x=='impale magnitude':f['impale']+=v
   if x in ('damage','damage with hits','damage with attacks','attack damage','physical damage','physical attack damage','damage with daggers','attack damage while dual wielding','physical damage with attacks'):f['inc']+=v
   if x in ('attack speed','skill speed','attack speed with daggers','attack speed while dual wielding'):f['speed']+=v
   if x in ('evasion rating','energy shield','armour, evasion and energy shield','maximum life'):f['def']+=v
   if x=='mana regeneration rate':f['mana']+=v
  for pat,k in [(r'(\d+)% surpassing chance to extract an additional impale','extract'),(r'you can apply \+(\d+) maximum impales on targets','impale_cap'),(r'targets can be affected by \+(\d+) of your poisons at the same time','cap'),(r'poisons you inflict deal damage (\d+)% faster','fast')]:
   m=re.fullmatch(pat,t)
   if m:f[k]+=int(m[1])
 return f
def score(f,mode):
 def L(x,n):return math.log(max(.1,1+f[x]/n))
 return (L('inc',140)+L('speed',80)+1.2*L('poison',100)+1.15*L('duration',100)+
         (1.3 if mode=='vortex' else .2)*L('extract',90)+.30*L('impale',100)+
         .85*L('cap',2)+.18*L('impale_cap',20)+.1*L('fast',100)+.25*L('def',120)+.08*L('mana',50))
def plan(cl,mode,budget=113):
 start,nodes,g=class_tree(cl);fs={k:parse(v) for k,v in nodes.items()}; sel={start}; f=Counter(); order=[]
 # avoid nodes with unsupported substantial downsides (negative stats tracked where parsed)
 bad={k for k,n in nodes.items() if any(x in plain(' '.join(n['stats'])) for x in ('cannot deal','cannot inflict','cannot gain','cannot recover','lose life','less maximum life','reduced maximum life'))}
 for k in bad-{start}:
  if k in g:
   for v in g[k]:g[v].discard(k)
   del g[k]
 while len(order)<budget:
  d,p=shortest(g,sel);best=None;cur=score(f,mode)
  for k,di in d.items():
   if k in sel or not 1<=di<=min(6,budget-len(order)) or not fs[k]:continue
   path=route(p,sel,k);nf=f.copy()
   for v in path:nf.update(fs[v])
   key=((score(nf,mode)-cur)/di,-di,-int(k))
   if best is None or key>best[0]:best=(key,path,nf)
  if best is None:break
  _,path,f=best;order+=path;sel.update(path)
 assert len(order)==budget and validate(g,start,order)
 return dict(cls=cl,mode=mode,points=budget,ids=order,stats=dict(f),
          notables=[nodes[k]['name'] for k in order if nodes[k]['notable']])
def run():
 rows=[]
 for cl,mode in itertools.product(('Shadow','Ranger','Monk','Huntress','Duelist','Mercenary'),('vortex','strike')):
  p=plan(cl,mode)
  f=Counter(p['stats']); asc={'Shadow':'Infiltrator','Ranger':'Pathfinder'}.get(cl,'neutral')
  q=Config(asc=asc,family=mode,inc=.25+f['inc']/100,speed=.35+f['speed']/100,poison_inc=f['poison']/100,
           impale_inc=f['impale']/100,poison_duration=4*(1+f['duration']/100),poison_fast=f['fast']/100,
           poison_cap=1+int(f['cap']),impale_cap=20+int(f['impale_cap']),extra_extract=f['extract']/100,
           bite_impale=mode=='vortex',bite_poison=mode=='vortex',swarm=mode=='vortex',swarm_impale=mode=='vortex',
           target_blades=8)
  a=avg(q,8); b=avg(replace(q,level=26),8)
  p.update(level20=a,level26=b);rows.append(p)
  print(cl,mode,dict(f),a['dps'],b['dps'],flush=True)
 (ROOT/'dagger_trees_DEV0.29.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':run()
