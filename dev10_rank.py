"""Weighted provisional ranking. Unknown rare prices remain unknown, not invented.
Score is stage-relative, 165 known/proxy pts + unscored 25 equipment availability.
"""
import json,math,statistics,itertools
from pathlib import Path
import dev10_compare as m,build_configs as b,gear_model as g
ROOT=Path(__file__).parent
BOSS=('boss_static','boss_mobile','boss_mobile','boss_hard')
CLEAR=('pack_light','pack_medium','pack_dense','pack_rare')
PRICE=dict(greater_ex=3.38,perfect_ex=191,skill19_ex=25.2,skill20_div=2.81,oisin_ex=7.9)
def defense(q):
    life=q['life'];es=q.get('es',0)
    # Chaos hits do double damage to ES; no CI etc credited. 75% cap.
    return math.sqrt((life+es)*(life+es*.5)/(1-min(.75,q['res']['chaos']/100)))
def kit(r):
    k=r['kind'];s=r['stage'];lv=19 if s!='endgame' else 20;slots=5 if s=='endgame' else 4
    if k=='comet_bomb':names=['Comet','Arc','Living Bomb']
    elif k=='arc_orb':names=['Arc','Orb of Storms']
    elif k=='crossbow':names=['Stormblast Bolts','Galvanic Rounds','Explosive Shot']
    elif k=='poison_growth':names=['Gas Arrow','Toxic Growth','Poisonburst Arrow']
    elif k=='poison_burst':names=['Gas Arrow','Poisonburst Arrow']
    else:names=['Skeletal Storm Mage']
    gems=[]
    for name in names:
        l=lv;n=slots
        if s=='endgame_economy_links' and name in ('Living Bomb','Orb of Storms','Explosive Shot'):
            l=17;n=3 if name!='Explosive Shot' else 4
        gems.append(dict(name=name,level=l,supports=n))
    ex=sum((PRICE['greater_ex'] if a['supports']>=4 else 0)+(PRICE['perfect_ex'] if a['supports']>=5 else 0)+(PRICE['skill19_ex'] if a['level']==19 else 0) for a in gems)+(PRICE['oisin_ex'] if r['q'].get('oisin') else 0)
    div=sum(PRICE['skill20_div'] for a in gems if a['level']==20)
    weapons=r['q'].get('weapons') or ([r['q']['bow'],r['q']['quiver']] if 'bow' in r['q'] else [r['q']['weapon']])
    return dict(gems=gems,minimum_ex=round(ex,2),minimum_div=round(div,2),unknown=['rare items','level 17 gems if used','Lesser Jeweller','support gems other than Oisin','spirit gem/utility','quality and catalysts'],weapon_mods=[dict(base=i['base'],mods=len(i['mods'])) for i in weapons],active_skills=len(names))
def comfort(r,k):
    # Rubric: 10 resource, 10 skill complexity, 5 damage during dodge. Judgement, not measured.
    results=r['results'];pause=statistics.mean(results[s]['mana_wait_s']/60 for s in ('boss_mobile','boss_hard','pack_medium','pack_rare'))
    resource=max(0,10*(1-2*pause));complexity=max(0,12-2*k['active_skills'])
    autonomy=5 if r['kind']=='minion' else 4 if r['kind'].startswith('poison') else 2 if r['kind']=='arc_orb' else 1
    return dict(total=min(25,resource+complexity+autonomy),resource=resource,complexity=complexity,autonomy=autonomy)
def rank(rows,stage,boss=BOSS,clear=CLEAR):
    group=[r for r in rows if r['stage']==stage]
    max_b={s:max(r['results'][s]['dps'] for r in group) for s in boss};max_c={s:max(r['results'][s]['kills'] for r in group) for s in clear}
    md=max(defense(r['q']) for r in group);out=[]
    for r in group:
        k=kit(r);f=comfort(r,k);bs=60*statistics.mean(r['results'][s]['dps']/max_b[s] for s in boss);cs=60*statistics.mean(r['results'][s]['kills']/max_c[s] for s in clear);ds=20*defense(r['q'])/md
        base=bs+cs+ds+f['total']
        out.append(dict(name=r['name'],stage=stage,boss=bs,clear=cs,defense=ds,comfort=f,availability=None,known_proxy_points=base,interval_possible_190=[base,base+25],known_gem_cost=k,defense_raw=defense(r['q'])))
    return sorted(out,key=lambda r:r['known_proxy_points'],reverse=True)
def decay_bounds():
    out=[]
    for le,supply,channel in itertools.product((20,25,30,35,40),(1,2,4,8),(0.5,.75,1)):
        ed=b.statrow('EssenceDrainPlayer',2,le)['stats'];ct=b.statrow('ContagionPlayer',1,le)['stats'];s=b.statrow('SoulExtractionPlayer',1,le)['stats']
        base=lambda x:x['base_chaos_damage_to_deal_per_minute']/60
        # Treat Decay amounts in data as one resource dimension; not intrinsic damage.
        raw=(ed['base_decay_to_inflict_per_minute']+ct['base_decay_to_inflict_per_minute'])/60
        consume=s['base_decay_to_consume_per_minute']/60
        enhanced=min(channel,raw*supply/consume)
        dmg=base(ed)+base(ct)+channel*base(s)+enhanced*s['base_chaos_damage_to_deal_per_minute_if_target_has_decay']/60
        out.append(dict(gem_level=le,decay_generation_multiplier_relative_to_consumption=supply,channel_fraction=channel,base_ed=base(ed),base_contagion=base(ct),base_extraction=base(s),base_decay_bonus=s['base_chaos_damage_to_deal_per_minute_if_target_has_decay']/60,decay_inflow=raw,decay_consumption=consume,enhanced_time_fraction=enhanced,combined_base_dps=dmg,net_multiplier_needed_for_100k=100000/dmg,net_multiplier_needed_for_150k=150000/dmg))
    return out
def main():
    data=m.read('comparison_DEV0.10.json');rr=data['rows'];rankings={}
    for s in sorted(set(r['stage'] for r in rr)):
        rankings[s]=rank(rr,s)
        print(s)
        for r in rankings[s][:6]:print(r['name'],round(r['known_proxy_points'],1),round(r['boss'],1),round(r['clear'],1),round(r['defense'],1),round(r['comfort']['total'],1),r['known_gem_cost']['minimum_ex'],r['known_gem_cost']['minimum_div'])
    sens={}
    for s in rankings:
        counts={}
        for bo,cl in itertools.product([('boss_static',),('boss_mobile',),('boss_hard',),BOSS],[('pack_light',),('pack_medium',),('pack_dense',),('pack_rare',),CLEAR]):
            lead=rank(rr,s,bo,cl)[0]['name'];counts[lead]=counts.get(lead,0)+1
        sens[s]=counts
    (ROOT/'ranking_DEV0.10.json').write_text(json.dumps({'weights':dict(boss=60,clear=60,defense=20,availability=25,comfort=25),'price_snapshot':PRICE,'rankings':rankings,'scenario_leader_counts_not_probabilities':sens,'decay_bounds':decay_bounds()},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
