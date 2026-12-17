"""Refine Oracle rare armour/jewellery under unchanged affix caps.
Keep >= 75 elemental, stage-specific chaos res and >=90% original life/ES.
Small beam search, not all combinations or price estimates."""
import json,copy,math
from pathlib import Path
import dev08_casters as m,dev08_validation as sv
import gear_model as g
ROOT=Path(__file__).parent
GROUPS=('Intelligence','CriticalStrikeChance','CriticalStrikeMultiplier','SpellCriticalStrikeChance','SpellCriticalStrikeMultiplier','IncreasedCastSpeed','ManaRegeneration','IncreasedMana','MaximumManaIncreasePercent','LocalEnergyShield','LocalIncreasedEnergyShieldAndBase','LocalIncreasedEnergyShieldAndMana','BaseSpirit')
def refine(row,steps=4,width=6):
    q=row['character'];s=next(x for x in g.STAGES if x['name']==q['stage']);original=m.armour(q['stage']);minimum_chaos=(0,40,75)[g.STAGES.index(s)]
    def evaluate(gear):
        cc=m.derive(q['name'],q['stage'],q['profile'],q['weapon_form'],q['weapons'],gear_override=gear)
        if cc is None or min(cc['res'][k] for k in ('fire','cold','lightning'))<75 or cc['res']['chaos']<minimum_chaos or cc['life']<.90*q['life'] or cc['es']<.90*q['es']:return None
        x=m.cycle(cc,row['archetype'],row['archmage'])
        if x is None:return None
        return m.proxy(x),cc,x
    start=evaluate(original)
    if start is None:return None
    beam=[(start[0],original,start[1],start[2])];seen={json.dumps(original,sort_keys=True)};count=0
    for _ in range(steps):
        cand=beam.copy()
        for _,gear,_,_ in beam:
            for slot,it in gear.items():
                for removed in [None,*it['mods']]:
                    if removed is None and len(it['mods'])>=s['mod_cap']:continue
                    new0=copy.deepcopy(it)
                    if removed:new0['mods'].remove(removed)
                    for group in GROUPS:
                        new=copy.deepcopy(new0)
                        if not m.ordinary_add(new,group,s):continue
                        # Ring-base genesis_tree_caster tag also indexes special Genesis crafting.
                        # Exclude mods accessible only through this tag from ordinary rare budget.
                        tags=set(g.B[new['base']]['tags'])-{'genesis_tree_caster','genesis_tree_minion'}
                        if next((v for k,v in zip(new['mods'][-1]['keys'],new['mods'][-1]['vals']) if k in tags),0)<=0:continue
                        if removed and removed['type']!=new['mods'][-1]['type']:continue
                        qgear=dict(gear);qgear[slot]=new
                        key=json.dumps(qgear,sort_keys=True)
                        if key in seen:continue
                        seen.add(key);count+=1
                        result=evaluate(qgear)
                        if result:cand.append((result[0],qgear,result[1],result[2]))
        beam=sorted(cand,key=lambda z:z[0],reverse=True)[:width]
    p,gear,cc,x=beam[0]
    return {'archetype':row['archetype'],'character':cc,'gear':gear,'baseline':x,'score_proxy':p,'candidate_changes_checked':count,'changes':{slot:{'before':[m1['rolls'] for m1 in original[slot]['mods']],'after':[m1['rolls'] for m1 in it['mods']]} for slot,it in gear.items() if it!=original[slot]},'finite_checks':[{'threshold':th,'delay_s':delay,'results':sv.average(sv.sim_bomb,q=cc,arch=row['archmage'],threshold=th,wait_impact=delay)} for th in [25000,100000,400000] for delay in (0,.55)] if row['archetype']=='comet_bomb' else []}
def main():
    rows=json.load(open(ROOT/'comparison_DEV0.8.json'))['rows'];out=[]
    for st in ('maps','endgame'):
        r=max((a for a in rows if a['stage']==st and a['class']=='Oracle' and a['archetype']=='comet_bomb'),key=lambda a:m.proxy(a['baseline']))
        x=refine(r)
        if x:out.append(x);print(st,x['baseline'],x['character']['res'],x['character']['mana'],x['candidate_changes_checked'],flush=True)
    (ROOT/'oracle_refinement_DEV0.8.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
    storms=[]
    for st in ('maps','endgame'):
        for arche in ('comet_bomb','arc_orb'):
            r=max((a for a in rows if a['stage']==st and a['class']=='Stormweaver' and a['archetype']==arche),key=lambda a:m.proxy(a['baseline']))
            x=refine(r)
            if x:storms.append(x);print(st,arche,x['baseline'],x['candidate_changes_checked'],flush=True)
    (ROOT/'stormweaver_refinement_DEV0.8.json').write_text(json.dumps(storms,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
