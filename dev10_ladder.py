"""Small marginal-upgrade screen, no invented rare prices. Fixed 85/90 gear."""
import json,copy
from pathlib import Path
import dev10_compare as m,dev10_rank as rank,dev05_mechanics as d,dev05_mechanics as req
ROOT=Path(__file__).parent
def run():
    data=m.read('comparison_DEV0.10.json');out=[]
    for st in ('maps','endgame'):
      for name in ('Amazon crossbow standard','Witchhunter crossbow standard'):
        r=next(r for r in data['rows'] if r['stage']==st and r['name']==name)
        base_level=19 if st=='maps' else 20;offset=r['q']['gem_level']-base_level
        variants=[((19,19,17),s) for s in [(3,3,3),(4,3,3),(3,4,3),(4,4,3),(4,4,4)]]
        if st=='endgame':variants += [((19,19,17),s) for s in [(5,4,3),(4,5,3),(5,5,3)]]+[((20,19,17),(4,4,3)),((19,20,17),(4,4,3)),((20,20,20),(5,5,5))]
        for levels,slots in variants:
          t=copy.deepcopy(r);q=t['q'];q['skill_levels']=[l+offset for l in levels];q['support_groups']=[d.ammo_groups(n)[i] for i,n in enumerate(slots)]
          if any(q['attrs'][k]<v for k,v in req.support_req(q['support_groups']).items()):continue
          sc={k:m.avg(t,m.SCENARIOS[k],seeds=12) for k in ('boss_mobile','boss_hard','pack_medium','pack_dense')}
          cost=sum((rank.PRICE['greater_ex'] if n>=4 else 0)+(rank.PRICE['perfect_ex'] if n==5 else 0)+(rank.PRICE['skill19_ex'] if l==19 else 0) for l,n in zip(levels,slots))
          div=sum(rank.PRICE['skill20_div'] for l in levels if l==20)
          out.append(dict(stage=st,name=name,levels=levels,slots=slots,minimum_ex=cost,minimum_div=div,results=sc))
          print(st,name,levels,slots,round(cost,2),round(div,2),round(sc['boss_mobile']['dps']),round(sc['pack_medium']['kills'],1),flush=True)
    (ROOT/'crossbow_ladder_DEV0.10.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':run()
