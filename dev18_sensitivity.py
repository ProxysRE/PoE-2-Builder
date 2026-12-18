"""Refined bow uncertainty grid; no claims about real boss hitbox or landing rate."""
import itertools,json
import dev18_bows as b
def main():
 j=b.d.read('comparison_DEV0.18.json');out=[]
 for r in j['refined']:
  if r['policy'] not in ('rain','barrage'):continue
  q=r['config'];res={}
  if r['policy']=='rain':
   cases=[(f'{ct}/{speed}',dict(rain_contact=ct,charged_rain_speed=speed)) for ct,speed in itertools.product((.10,.22,.45),(1,1.25,1.5))]
  else:
   cases=[(f'{t}/{ch}',dict(repeat_spacing=t,rod_chain=ch)) for t,ch in itertools.product((.1,.16,.5),(.35,.6,.9))]
  for label,extra in cases:res[label]=b.avg(q,b.c.SCENARIOS['boss_mobile']|extra,seeds=8,seed0=31019)
  out.append(dict(name=r['name'],policy=r['policy'],results=res))
  print(r['name'],r['policy'],round(min(z['dps'] for z in res.values())),round(max(z['dps'] for z in res.values())),flush=True)
 j['refined_sensitivity']=out;j['counts']['refined_sensitivity_runs']=sum(len(r['results'])*8 for r in out);(b.ROOT/'comparison_DEV0.18.json').write_text(json.dumps(j,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':main()
