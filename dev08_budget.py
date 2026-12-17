"""Socket / skill-level sensitivity on the same refined endgame rare gear.
Not prices of rare items; no promise of equal total budget."""
import json,copy,itertools
from pathlib import Path
import dev08_casters as m,dev08_validation as sv
ROOT=Path(__file__).parent
def main():
    q=next(x['character'] for x in json.load(open(ROOT/'oracle_refinement_DEV0.8.json')) if x['character']['stage']=='endgame')
    original=m.group;rows=[]
    try:
        for lv,slots in itertools.product((19,20),((3,3,3),(4,4,3),(4,4,4),(5,4,3),(5,5,3),(5,5,5))):
            a=copy.deepcopy(q);a['gem']=lv;a['archmage_floor']=True
            per=dict(zip(('comet','arc','living'),slots))
            def group(st,skill,variant):return original({3:'entry',4:'maps',5:'endgame'}[per.get(skill,5)],skill,variant)
            m.group=group
            x=m.cycle(a,'comet_bomb',True,threshold=100000)
            finite=sv.average(sv.sim_bomb,q=a,arch=True,threshold=100000,wait_impact=.55)
            rows.append({'uncut_level_all':lv,'support_slots':per,'curve':x,'finite_boss':finite['dps'],'perfect_needed':sum(k==5 for k in slots),'greater_needed':sum(k>=4 for k in slots)})
    finally:m.group=original
    (ROOT/'oracle_budget_DEV0.8.json').write_text(json.dumps(rows,indent=2))
    for r in rows:print(r['uncut_level_all'],r['support_slots'],round(r['finite_boss']),round(r['curve']['clear_sustained']))
if __name__=='__main__':main()
