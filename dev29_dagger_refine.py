"""Refinement around the connected Shadow route, independent holdout seeds."""
import json,itertools
from dataclasses import replace,asdict
from collections import Counter
from dev29_dagger_cycles import Config,Sim,avg,ROOT
from statistics import mean
def base():
 p=next(x for x in json.load(open(ROOT/'dagger_trees_DEV0.29.json')) if x['cls']=='Shadow' and x['mode']=='vortex')
 f=Counter(p['stats'])
 return Config(asc='Infiltrator',inc=.25+f['inc']/100,speed=.35+f['speed']/100,poison_inc=f['poison']/100,
  impale_inc=f['impale']/100,poison_duration=4*(1+f['duration']/100),poison_fast=f['fast']/100,
  poison_cap=1+int(f['cap']),impale_cap=20+int(f['impale_cap']),extra_extract=f['extract']/100,
  bite_impale=True,bite_poison=True,swarm=True,swarm_impale=True,target_blades=8,level=26)
def run():
 rows=[]
 for arm,instilled,despair,target,serp,swarm in itertools.product((False,True),(False,True),(0.,.245,.49),(4,8,12),(False,True),(False,True)):
  c=replace(base(),arm=arm,instilled=instilled,despair=despair,target_blades=target,serpent_impale=serp,swarm=swarm,swarm_impale=swarm)
  rows.append(dict(config=asdict(c),result=avg(c,4)))
 rows.sort(key=lambda x:x['result']['dps'],reverse=True)
 # select against only assumptions with reduced curse effect & no serpent Impale
 candidates=[x for x in rows if x['config']['despair']==.245 and not x['config']['serpent_impale']]
 best=Config(**candidates[0]['config']);hold=[]
 for dur,contact,orb,level,combo,thresh in itertools.product((30.,120.),(.65,1.),(.4,.8),(20,26),(False,True),(200000.,1000000.)):
  c=replace(best,duration=dur,contact=contact,orbit_contact=orb,level=level,spectral_combo=combo,threshold=thresh)
  a=[Sim(c,s).run() for s in range(100,108)]
  hold.append(dict(config=asdict(c),result={k:round(mean(z.get(k,0) for z in a),3) for k in set().union(*a)}))
 (ROOT/'dagger_refined_DEV0.29.json').write_text(json.dumps(dict(screen=rows,holdout=hold),separators=(',',':'))+'\n')
 print('refined',len(rows),'holdout',len(hold),'runs',4*len(rows)+8*len(hold))
 print('best constrained',asdict(best),candidates[0]['result'])
 for x in hold:
  c=x['config']
  if c['spectral_combo'] and c['level']==26:print('HOLD',c['duration'],c['contact'],c['orbit_contact'],c['threshold'],x['result']['dps'])
if __name__=='__main__':run()
