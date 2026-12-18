"""One-slot perturbation of Screamheart Maps. Normalized damage budgets, not game DPS.
No invented missing gear, gem levels, enemy stats or exact rotations.
"""
import json, itertools, math
from pathlib import Path
ROOT=Path(__file__).parent
BASE=json.loads((ROOT/'screamheart_maps_DEV0.37.json').read_text())
DB=json.loads((ROOT/'index.json').read_text())
SK={s['name']:s for s in DB['skills']}
def stat(name,key):
    return SK[name]['constants'][key]/100
def support_ratio(name, distance, physical, strike, scaled, bleed, uptime, rate_limited):
    """scaled: fraction of original 15s damage attributable to scalable Viper payload
    (not extraction or independent skills). Physical fraction of poison-eligible basis;
    strike fraction of scalable payload eligible for Melee. All variables scenario inputs.
    """
    if name=='Chaos Attunement':
        # Equal weighted damage of added chaos and existing scaled payload assumed.
        delta=stat(name,'non_skill_base_all_damage_%_to_gain_as_chaos')
    elif name=='Close Combat II':
        delta=stat(name,'support_close_combat_attack_damage_+%_final_from_distance')*max(0,min(1,(3.5-distance)/2.5))*uptime
    elif name=='Heavy Swing':
        bonus=stat(name,'support_melee_physical_damage_+%_final')*physical*strike
        speed=1+stat(name,'support_melee_physical_damage_attack_speed_+%_final')
        delta=(1+bonus)*((1-rate_limited)+rate_limited*speed)-1
    elif name=='Poison III':
        delta=stat(name,'mixed_maladies_poison_effect_+%_final_vs_bleeding')*bleed
    elif name=='Magnified Area II':
        delta=0
    else: raise ValueError(name)
    return 1+scaled*delta
def weapon(base_min,base_max,inc,flat_min,flat_max,aps,ias):
    avg=(base_min+base_max+flat_min+flat_max)/2*(1+inc/100)
    return {'avg':avg,'aps':aps*(1+ias/100),'pdps':avg*aps*(1+ias/100)}
def run():
    names=['Magnified Area II','Chaos Attunement','Close Combat II','Heavy Swing','Poison III']
    # Poison III requires bleed AND assumes whole scalable payload is poison;
    # if direct hit contributes significantly, its effect is smaller.
    conditions=list(itertools.product([.75,1.75,3.0],[.8,1.],[.6,1.],[.25,.5,.75],[0.,.5,1.],[.7,1.],[0.,1.]))
    results={}
    for n in names:
        values=[support_ratio(n,*x) for x in conditions]
        results[n]={'min_pct':min(values)*100,'max_pct':max(values)*100,
                    'central_pct':100*support_ratio(n,.75,.9,.8,.5,.5,.85,.5)}
    original=weapon(15,45,245,26,44,1.75,26)
    gear={}
    for n,args in {'baseline':(245,26,44,26),'phys_275':(275,26,44,26),'flat_32_52':(245,32,52,26),'speed_32':(245,26,44,32)}.items():
        v=weapon(15,45,args[0],args[1],args[2],1.75,args[3])
        v['pdps_pct']=v['pdps']/original['pdps']*100
        gear[n]=v
    return {'source':BASE['link'],'variant':BASE['name'],'scenarios_per_link':len(conditions),'support_scenarios':results,'weapon_local':gear,
            'warning':'Conditional normalized 15s damage sensitivity; no actual boss DPS, no clear weighting, no extraction scaling, no actual price. Gear is Weapon2 only, other dagger unspecified.'}
if __name__=='__main__':
    out=run()
    (ROOT/'screamheart_ab_DEV0.37.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(out,indent=2,ensure_ascii=False))
