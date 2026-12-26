"""DEV0.68: bounded elemental Eviscerate comparison.
Run: python audit/agnar_audit.py export.txt
Ratios to same loadout; not PoB DPS or simulated monster AI.
Model shares DEV0.64 charge and per-strike ramp equations; hypotheses bracketed.
Input must be the matching dual-Agnar/Greentusk snapshot, not a generic PoB calculator.
"""
import base64, zlib, xml.etree.ElementTree as ET
import itertools as it
import statistics as st
import json, sys, math
from collections import Counter

BASE=('Cita','Cita','Farrul','Saqawal','Fenumus','Cita')
RUNES=('Cita','Farrul','Saqawal','Fenumus','Topotante','Alacrity','Glacial')
SINGLE={'Farrul','Saqawal','Fenumus','Topotante'}
# Generic additive damage, additional cold increase, tree pen: sensitivity
# not extracted from the graph; no false precision in predicted absolute DPS.
TREE=((2.5,.24,.15),(3.5,.6,.30),(5,.95,.40))
def export(path):
    s=open(path,encoding='utf-8-sig').read().strip()
    r=ET.fromstring(zlib.decompress(base64.urlsafe_b64decode(s+'='*(-len(s)%4))))
    stats={x.get('stat'):float(x.get('value')) for x in r.findall('Build/PlayerStat')}
    skills={g[0].get('nameSpec'):[x.get('nameSpec') for x in g[1:]]
            for g in r.findall('Skills/SkillSet/Skill') if len(g)}
    items=[x.text or '' for x in r.findall('Items/Item')]
    assert sum('\nAgnar\n' in x for x in items)==2
    assert sum('Rune: Soul Core of Citaqualotl' in x for x in items)==2
    assert {'Heightened Charges','Ice Bite II',"Atalui's Bloodletting",'Close Combat II','Elemental Armament II'}==set(skills['Eviscerate'])
    assert stats['FrenzyChargesMax']==5
    return int(r.find('Build').get('level')),stats,skills

def hit(level, runes, support, tree, res, frozen, rare, local=False, ice=1., exposure=0., close=1., rage=30.):
    inc,coldinc,pen=tree
    total=0.
    # two weapons; A runemastered (121.5 native avg cold), B regular (24 physical)
    for i,(p,c) in enumerate(((18.,121.5+4.5*level),(42.,5.5*level))):
        c+=30*1.20+30*1.23
        # Same rune modifiers are global in primary assumption; local bracket.
        rr=Counter(runes[i*3:i*3+3] if local else runes)
        c+=18*Counter(runes[i*3:i*3+3])['Glacial']
        raw=[p,c,13.,0.,0.]; b=sum(raw)
        # 13*1.2 heart, uncertain 3 notables at 4% (sensitivity in tree)
        gain=[.16 if support not in ('no_at','rage_at','cold_at','embitter_at') else 0.,.156+.12+.30*ice,0.,0.,0.]
        if rr['Saqawal']:
            for j in (1,2,3):gain[j]+=.05
        gain[4]+=.13*rr['Fenumus']
        if support in ('cold_attune','cold_at'):gain[1]+=.25
        if support in ('embitter','embitter_at','embitter_close'):gain=[0.,sum(gain),0.,0.,0.]
        a=[x+b*g for x,g in zip(raw,gain)]
        gen=1+inc+(.68 if rare else 0)+(.5*rr['Farrul'] if rare else 0)
        el=gen+.4*rr['Cita']
        e=1.25 if support!='no_armament' else 1.
        # exposure can go below 0, penetration cannot by default
        def remaining(r,p):return 1-(min(0,r) if r<0 else max(0,r-p))
        localpen=.25*Counter(runes[i*3:i*3+3])['Topotante']
        cf=(1-frozen)*remaining(res-exposure,pen+localpen)+frozen*remaining(res-exposure,pen+.50+localpen)
        other=remaining(res,localpen)
        if support in ('cold_attune','cold_at'):a[2]*=.5;a[3]*=.5
        dmg=a[0]*gen*.78+(a[1]*(el+coldinc)*cf+(a[2]+a[3])*el*other)*e+a[4]*gen*(1-res*.5)
        dmg*=1 if support in ('no_close','embitter_close') else 1+.30*close
        if support=='concentrated':dmg*=1.30/(1+.30*close)
        dmg*=1+.01*rage
        total+=dmg
    return total/2
def burst(n,double):return (1-double)*(n+.025*n*(n-1))+double*(2*n+.025*2*n*(2*n-1))
def seq(n,double):return n*(1+double)
def case(level, stats, runes, support, env, local):
    tree,res,frozen,rare,ice,close,double,engage=env
    # Alternative support always replaces specified slot; preserve other links.
    hitmode=support
    if support in ('rageforged','rapid','perpetual','cold_attune','embitter','ice_move_rage'):
        # all replace Ice Bite (or move it on aux for last candidate)
        ice=ice if support=='ice_move_rage' else 0.
    rage=30.
    if support in ('rageforged','ice_move_rage','rage_at'):
        # average first cast with 30% skipped cost: lose 7 rage; may lower subsequent rage
        rage=23.
    dmg=hit(level,runes,hitmode,tree,res,frozen,rare,local,ice,0.,close,rage)
    if support in ('rageforged','ice_move_rage','rage_at'):dmg*=1.35
    if support=='exposure': # replace Ice Bite; 30% exposure only when freeze applied
        ice=0.; dmg=hit(level,runes,support,tree,res,frozen,rare,local,0.,.30*frozen,close,rage)
    if support=='external_exposure':
        dmg=hit(level,runes,'base',tree,res,frozen,rare,local,ice,.30,close,30.)
    if support=='noheight':double=.5
    retain=.10+(1-.10)*.25 if support=='perpetual' else .10
    n=20
    # legacy timing: 580% more attack sequence speed + 0.05s fixed per strike
    # treat export speed as attack speed; no absolute DPS claim
    speed=stats['Speed']*(1+(.08*Counter(runes)['Alacrity']+(.20 if support=='rapid' else 0))/1.47)
    duration=seq(n,double)*(1/(speed*5.8)+.05)
    cycle=duration+engage*5*(1-retain)
    return dmg*burst(n,double), dmg*burst(n,double)/cycle
def run(path):
    level,s,skills=export(path)
    envs=[(t,r,f,rare,ice,close,d,e) for t,r,f,rare,ice,close,d,e in it.product(
        TREE,[0.,.50,.75],[0.,.5,1.],[False,True],[0.,1.],[.5,1.],[.625,.75],[.4,.8])]
    # 3 slots each; each group order irrelevant; global limited runes <=1
    combos=list(it.combinations_with_replacement(RUNES,3))
    pairs=[a+b for a in combos for b in combos if all(Counter(a+b)[k]<=1 for k in SINGLE)]
    def score(runes, sup='base', local=False):
        rows=[]
        for env in envs:
            a=case(level,s,BASE,'base',env,local)
            b=case(level,s,runes,sup,env,local)
            rows.append((env[3],env[2],env[4],b[0]/a[0],b[1]/a[1]))
        def group(i,rows):return round(100*(st.mean(v[i] for v in rows)-1),2)
        return {'boss_burst':group(3,[x for x in rows if x[0]]),
                'boss_cycle':group(4,[x for x in rows if x[0]]),
                'clear_cycle_proxy':group(4,[x for x in rows if not x[0]]),
                'cold_start_boss':group(3,[x for x in rows if x[0] and x[2]==0]),
                'frozen_buffed_boss':group(3,[x for x in rows if x[0] and x[1]==1 and x[2]==1]),
                'worst_cycle':round(100*(min(x[4] for x in rows)-1),2)}
    # global model makes permutations duplicate; enumerate unique counts but local arrangement matters.
    # Test every one-slot change in both scopes and unique global combinations.
    singles=sorted({BASE[:i]+(r,)+BASE[i+1:] for i in range(6) for r in RUNES
                   if r!=BASE[i] and all(Counter(BASE[:i]+(r,)+BASE[i+1:])[k]<=1 for k in SINGLE)})
    rune_rows=[{'runes':v,'global':score(v),'local':score(v,local=True)} for v in singles]
    rune_rows.sort(key=lambda x:x['global']['boss_cycle']+x['global']['clear_cycle_proxy'],reverse=True)
    links={x:score(BASE,x) for x in ('base','no_close','no_armament','no_at','noheight','concentrated','rageforged','rapid','perpetual','cold_attune','embitter','exposure','ice_move_rage','rage_at','cold_at','embitter_at','embitter_close','external_exposure')}
    # Additional same-link variations not replacing current supports:
    # armor and two empty Greentusk sockets, nothing removed.
    armor=dict(fire=s['FireResist'],cold=s['ColdResist'],lightning=s['LightningResist']+s['LightningResistOverCap'])
    res=[dict(choice='ring lightning 34 -> all 14',fire=armor['fire']+14,cold=armor['cold']+14,lightning=armor['lightning']-20),
         dict(choice='one cold rune +22',fire=armor['fire'],cold=armor['cold']+22,lightning=armor['lightning']),
         dict(choice='ring + one cold rune',fire=armor['fire']+14,cold=armor['cold']+36,lightning=armor['lightning']-20)]
    # Base 1.47 attack/skill multiplier is a bracket, not observed Engage skill speed.
    aux_speed=[dict(base_multiplier=m,action_time_reduction=round(100*(1-m/(m+.16)),2)) for m in (1.3,1.5,1.8,2.0)]
    # expected rage cost 7; long-run replenishment threshold. First cast full; lower bound no bonus.
    rage_threshold=7/s['RageRegenRecovery']
    return dict(aux_speed=aux_speed,rage_sustain_interval=rage_threshold,level=level,stats={k:s[k] for k in ['TotalDPS','AverageDamage','Speed','Life','EnergyShield','Evasion','DeflectChance','Spirit','SpiritUnreserved','RageRegenRecovery','LifeCost']},skills=skills,scenario_count=len(envs),one_slot_rune_candidates=len(singles),potential_rune_combos=len(pairs),runes=rune_rows,links=links,resistance=res,
                limitations=['not full PoB engine; ratios only; tree stats bracketed, not exact','no HH buffs, Freezing Mark extra damage, actual freeze uptime or pack deaths modelled','global/local rune stat scope bracketed; local penetration applied per weapon','all charge doubles treated as single double, not quadruple','rageforged first cast with sufficient rage; long fight regen separately','no support cost/attribute validation beyond current gear; no_at is removal only','concentrated models upper bound if every hit area damage'])
if __name__=='__main__':
    out=run(sys.argv[1]);print(json.dumps(out,indent=2))
