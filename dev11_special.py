"""External-base conditional sensitivity, not a confirmed obtainable rare loadout.
The ordinary rare pool and identical rolls are held fixed only as a hypothesis.
"""
import json,copy
from pathlib import Path
import dev11_crossbow as x, gear_model as g,dev10_compare as m
ROOT=Path(__file__).parent
SPECIAL={'name':'Runemastered Dyad Crossbow','source':'https://poe2db.tw/us/Runemastered_Dyad_Crossbow','physical_min':35,'physical_max':142,'attack_rate':1.55,'reload_time':.5,'crit_chance':10,'requirements':{'level':65,'str':63,'dex':63},'runeforging':'Double Vision Runeforged Dyad Crossbow + 2000 Verisium + Uhtred\'s Crest of the Chalice','availability_confirmed':False}
def hypothetical(row):
    r=copy.deepcopy(row);q=r['q'];w=q['weapon'];base=copy.deepcopy(g.B['Gemini Crossbow']);bn=SPECIAL['name']
    base['name']=bn;base['id']='external-hypothesis';base['req']=SPECIAL['requirements'];base['tags']+=['runeforged','maraketh_basetype']
    base['weapon'].update(PhysicalMin=35,PhysicalMax=142,AttackRateBase=1.55,ReloadTimeBase=.5,CritChanceBase=10)
    g.B[bn]=base
    old=q['weapon_stats'];w.update(base=bn,id='external-hypothesis',implicit=base['implicit'],requirements=base['req'])
    q['weapon_stats']=g.weapon_stats(w,g.nonweapon_stat(r['gear']),'amazon_crossbow' if q['name']=='Amazon' else 'crossbow')
    # Same local accuracy, same passives and attribute choices. No socket bonus or extra quality.
    assert q['weapon_stats']['weapon_local_accuracy']==old['weapon_local_accuracy']
    return r
def main():
    report=[]
    for z in json.loads((ROOT/'crossbow_refinement_DEV0.11.json').read_text()):
        r=z['optimized'];rr=hypothetical(r)
        s={k:x.avg(rr,m.SCENARIOS[k],12,20831) for k in ('boss_static','boss_mobile','boss_hard','pack_dense','pack_rare')}
        gal=copy.deepcopy(r);gal['q']['rotation']=max((a for a in z['rotation_screen'] if a['rotation']['method']=='gal'),key=lambda a:a['score'])['rotation']
        galres={str(p):x.avg(gal,{**m.SCENARIOS['boss_mobile'],'chain_probability':p},12,20831) for p in (0,.25,.6,1)}
        report.append(dict(name=z['name'],stage=z['stage'],tier=z['tier'],base=rr['q']['weapon_stats'],special_results=s,gal_rotation=gal['q']['rotation'],gal_sensitivity=galres))
        print(z['name'],z['stage'],z['tier'],round(s['boss_mobile']['dps']),round(s['boss_hard']['dps']),s['pack_dense']['kills'],flush=True)
    (ROOT/'special_crossbow_sensitivity_DEV0.11.json').write_text(json.dumps(dict(metadata=SPECIAL,rows=report),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
