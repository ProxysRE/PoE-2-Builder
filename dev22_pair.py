"""Both jobs on a single loadout, changing only active rotation, not links/gear."""
from dev22_hybrid import *
# All role variants share their entire support layout, same Spirit and source.
PAIRS={
 "evis_both":("evis","evis",dict(evis_links=E+("perpetual","heightened","rapid"))),
 "prep_both":("prep","prep",dict(evis_links=E+("perpetual","heightened","bloodlust"),glad_links=G+("eroding","perpetual"),use_herald=True)),
 "evis_cyclone":("evis","cyclone",dict(evis_links=E+("perpetual","heightened","rapid"),glad_links=G+("perpetual","eroding"),cyclone_links=C+("rapid","eroding","wind"),sandblast_links=C+("eroding",),dash_links=E,use_herald=True)),
 "prep_cyclone":("prep","cyclone",dict(evis_links=E+("perpetual","heightened","bloodlust"),glad_links=G+("perpetual","eroding"),cyclone_links=C+("rapid","eroding","wind"),sandblast_links=C+("eroding",),dash_links=E,use_herald=True)),
 "hybrid_cyclone":("hybrid","cyclone",dict(evis_links=E+("perpetual","heightened","bloodlust"),glad_links=G+("perpetual","eroding"),cyclone_links=C+("rapid","eroding","wind"),sandblast_links=C+("eroding",),dash_links=E,use_herald=True)),
}
def run():
    rows=[]
    for name,(boss,map_,links) in PAIRS.items():
        for armour,mana,coverage,pack_hp in product((3000.,9000.),(30.,60.),(.75,1.),(1100.,2200.)):
            common=dict(armour=armour,mana_recovery=mana,contact=coverage,pack_hp=pack_hp,sand_overlap=.85,wave_overlap=.85,**links)
            b=HybridConfig(family=boss,role="boss",**common)
            m=HybridConfig(family=map_,role="map",aoe_targets=3,use_dash=map_=="cyclone",use_sandblast=map_=="cyclone",**common)
            rows.append(dict(name=name,common=common,boss=average(b,8),map=average(m,8)))
    (ROOT/"paired_DEV0.22.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("PAIR ROWS",len(rows),"RUNS",len(rows)*16)
    for r in rows:
        c=r['common']
        if c['armour']==3000 and c['mana_recovery']==60 and c['contact']==1 and c['pack_hp']==1100:
            print(r['name'],r['boss']['normalized_dps'],r['map']['kills_per_min'],r['boss']['mana_per_sec'],r['map']['mana_per_sec'],r['map']['actions_per_min'])
    # Performance score only, NOT full 190 weighted final score.
    for name in PAIRS:
        vals=[]
        for r in rows:
            if r['name']!=name:continue
            base=next(x for x in rows if x['name']=="evis_both" and all(x['common'][k]==r['common'][k] for k in ('armour','mana_recovery','contact','pack_hp')))
            vals.append(60*r['boss']['normalized_dps']/base['boss']['normalized_dps']+60*r['map']['kills_per_min']/base['map']['kills_per_min'])
        print("relative_performance",name,round(statistics.mean(vals),2),round(min(vals),2),round(max(vals),2))
if __name__=="__main__":run()
