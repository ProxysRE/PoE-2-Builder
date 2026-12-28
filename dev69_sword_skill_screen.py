"""Dark Blade: compare distinct sword attacks without inflating overlap.
Coefficients from PoE2DB live pages 2026-12-28 and local numeric modes.
No PoB DPS claim; both identical swords are one damage unit, one hand is 0.5.
Conditional damage is explicit, not applied as permanent bonus.
"""
from itertools import product
from statistics import median
from pathlib import Path
import json
from dev68_rage_swords import damage_pair, sequence, feature, add, BUDGET, CLASSES
from tree_plan import class_tree, shortest, route, validate
from collections import Counter
import math
import argparse
ROOT=Path(__file__).parent

# (level 20 damage per attack, base rate multiplier, fixed extra action time)
# pair coefficient: for alternating weapons, multiply by 0.5;
# for explicitly separate both hands, use full pair once.
def attack(damage, aps, speed=1., extra=0., hands=1., less=1.):
    return damage*hands*less/(1/(aps*speed)+extra)

def screen(aps, stance_sec, hit_overlap, charge_count, charge_setup, interruption, extra_blood):
    # Score in pair-equivalent damage units per second; all on-hit multipliers
    # excluded, same weapons and level. Interruption is attack uptime, not DPS.
    slash=attack(3.12,aps,1.30,hands=.5)
    skewer=attack(2.81,aps,.70,less=1.30)
    charged=attack(2.03,aps,1.15,less=.70)
    cyclone=attack(.72,aps,3.30*.65)
    bloodied=attack(1.87,aps,.90,.50,hands=1.5)
    sand=attack(1.87,aps,1,.25,less=.65)
    glad=attack(1.56,aps,1,.45)
    engage=attack(1.87,aps,less=.65)
    # First strike one hand, second and third both. Drill hit count varied,
    # one average weapon per drill tick hypothesis, not 23 hits.
    ptime=3/(aps*1.30)
    perf=1.40*2.5*.8/ptime
    perf_drill=perf+.50*.5*.8*hit_overlap/ptime
    # Conservative three actions; first+final both, middle one; no rupture.
    haem=.81*2.5*.8/(2/(aps*1.25)+1/(aps*1.25*.75))
    earth=attack(.94,aps,1.10,hands=.5)
    # Each ready attack needs fresh setup. Normal Sword Slash damage and
    # separate shockwave, do not assume shockwave overlaps boss.
    ready_slash=(3.12*.5+4.05*min(1,hit_overlap/2))/(1/(aps*1.30)+stance_sec)
    ready_charged=(2.03*1.5*.8+1.87*.5*min(1,hit_overlap))/(1/(aps*.60)+stance_sec)
    # Six-second stance effect; refresh overhead paid every six seconds.
    # Blood-wave rate scales with attack speed; aps/1.45 is explicit hypothesis
    # for global+local modifier, not the skill's 330% speed.
    bloodwave=2.18*(aps/1.45)/.62*extra_blood
    cyc_blood=(cyclone+bloodwave)*6/(6+stance_sec)
    # Sand disks fly away; 0..4 effective hits per disk, not all 8 ticks.
    cyc_sand=(cyclone+.31*hit_overlap/.333)*6/(6+stance_sec)
    # Earthrend + Charged Slash: half time planting, half slashing;
    # expected 0/1/2/4 effective simultaneously zapping blades. Do not
    # assume every blade's multi-target zap hits same boss three times.
    blade_combo=(earth+charged)/2+.43*.5*hit_overlap/.8
    # Compare Evis on same weapons, same gem level but 20% Evis quality.
    # 3 or 5 initial charges, 4 strikes/charge; no kills or double consume.
    n=4*charge_count
    evis=2.65*sequence(n)/(n/(aps*1.4*5.8)+n*.05+charge_setup)
    rows={
      'Sword Slash':slash,'Skewer':skewer,'Charged Slash':charged,
      'Cyclone':cyclone,'Bloodied Blade':bloodied,'Sand Scour':sand,
      "Gladiator's Prowess":glad,'Engage':engage,'Perforate (strikes)':perf,
      'Perforate (drill scenario)':perf_drill,'Haemorrhage (hits only)':haem,
      'Earthrend (fissure only)':earth,'Sword Slash + Ready':ready_slash,
      'Charged Slash + Ready':ready_charged,'Cyclone + Blood':cyc_blood,
      'Cyclone + Sand':cyc_sand,'Earthrend + Charged Slash':blade_combo,
      'Eviscerate':evis}
    # Move/interrupt factor is applied symmetrically; no map kill-rate claim.
    return {k:v*interruption for k,v in rows.items()}

def neutral_stats(f, tier='T2', berserk=True):
    # Same nonweapon inc and baseline average damage from DEV0.68.
    # No frenzy conditional, no unverified glory, no curse or Wither hit credit.
    rage=30+f['ragecap']+4
    ph,ch=damage_pair(tier,rage); ch+=.20*(ph+ch)
    inc=1+(170+f['inc'])/100
    flat=ph*(inc+f['physical']/100+f['rage_phys']/100*rage/10)*.70+ch*(inc+f['chaos']/100)*.75
    aps=1.45*1.24*(1+(f['speed']+4)/100)
    hit=flat*(1+.01*(1+.69*berserk)*rage)*1.05
    return hit,aps,rage

def score(f,defence_weight):
    hit,aps,_=neutral_stats(f)
    defence=(.65*math.log(1+min(f['deflect'],70)/35)+math.log(1+(f['evasion']+f['armour']+f['es'])/180)+math.log(1+f['life_pct']/45+f['life']/500)+.006*f['res_chaos']+.002*f['flex_attr']+.002*f['eff']+.002*f['regen']+.001*f['accuracy']+.02*f['jewels'])
    return math.log(hit*aps)+defence_weight*defence

def noncharge_tree(cls,defence_weight,anchors=()):
    st,n,g=class_tree(({**CLASSES,'Amazon':'Huntress','Assassin':'Shadow'})[cls])
    fs={k:feature(n[k],cls=='Titan') for k in g}
    for k in list(g):
        if k!=st and any(t in ' '.join(n[k]['stats']).lower() for t in ('cannot deal','cannot gain','cannot recover','lose life','less maximum life','reduced maximum life')):
            for v in g[k]:g[v].discard(k)
            del g[k]
    S={st}; f=Counter()
    for a in anchors:
        d,p=shortest(g,S)
        if a in d and len(S)-1+d[a]<=BUDGET:
            q=route(p,S,a);S.update(q);f.update(add(fs,q))
    while len(S)-1<BUDGET:
        d,p=shortest(g,S); best=None; old=score(f,defence_weight)
        for k in d:
            if not 1<=d[k]<=min(6,BUDGET+1-len(S)) or not fs[k]:continue
            q=route(p,S,k); nf=f+add(fs,q)
            key=((score(nf,defence_weight)-old)/len(q),-len(q),-int(k))
            if best is None or key>best[0]:best=(key,q,nf)
        if best is None:raise RuntimeError('No valid extension')
        _,q,f=best;S.update(q)
    assert len(S)-1==BUDGET and validate(g,st,S-{st})
    h,a,r=neutral_stats(f)
    return dict(cls=cls,style=defence_weight,anchors=anchors,hit=h,aps=a,rage=r,raw=h*a,ids=sorted(S-{st},key=int),features=dict(f))

def main(trees=False):
    scenarios=list(product((2.2,2.7,3.4),(.45,.8,1.2),(0,1,2,4),(3,5),(1.05,2.1,3.15),(.65,1.),(0,.35,.7)))
    scores={}
    for s in scenarios:
        vals=screen(*s)
        for k,v in vals.items():
            scores.setdefault(k,[]).append(v/vals['Sword Slash'])
    # separate class tree allocation: reuse already verified connected trees,
    # but no frenzy-dependent stats credited for ordinary attacks.
    prior=ROOT/'rage_swords_DEV0.68.json'
    data=json.loads(prior.read_text()) if prior.exists() else {'plans':[]}
    cls={}
    for p in data['plans']:
        if p.get('control'):continue
        f=p['features']; rage=30+f.get('ragecap',0)+4
        ph,ch=damage_pair('T2',rage); ch+=.20*(ph+ch)
        inc=1+(170+f.get('inc',0))/100
        flat=ph*(inc+f.get('physical',0)/100)*.70+ch*(inc+f.get('chaos',0)/100)*.75
        aps=1.45*1.24*(1+(f.get('speed',0)+4)/100)
        damage=flat*(1+.0169*rage)*1.05
        # Diagnostic of current plans, not a fully optimized non-charge tree.
        cls.setdefault(p['cls'],[]).append((damage*aps,rage,aps,p['style']))
    result={'scenario_count':len(scenarios),'evaluations':len(scenarios)*len(scores),
            'unit':'relative to unbuffed Sword Slash, same blades and attack uptime',
            'rank':[dict(skill=k,low=min(v),median=median(v),high=max(v)) for k,v in sorted(scores.items(),key=lambda kv:-median(kv[1]))],
            'fixed_scenario':screen(2.7,.8,2,5,2.1,1,.35),
            'existing_tree_diagnostic':{k:max(v) for k,v in cls.items()},
            'conditional_unranked':{
             'Rain of Steel':'glory + projectile overlap','Blade Conduit':'6s cooldown; auxiliary shock ground',
             'Rending Dash':'cooldown; wind blades physical storage; cull',
             'Slicing Winds':'frenzy expenditure, physical wave + wind blade storage',
             'Seething Metal':'30 spirit, one blade per 2s, ready release, overlap unknown',
             'Sandblast':'glory/extension/hit geometry','Shock and Awe':'shock glory, triggered bolts',
             'Echoing Strikes':'frenzy + cooldown, afterimage overlap','Parry':'reaction, not sustained main attack'},
            'excluded':'Blade Plunge, Worldcutter, Arctic Cyclone, Fangs of Agnar, Infernal Step: 2H/unique; Perfect Draw, Siege of Sands/Time, Tear Through Reality, Reflection: granted skills not native to two Dark Blades'}
    if trees:
        result['new_trees']=[]
        for c,style,anchors in product((*CLASSES,'Amazon','Assassin'),(.35,2.0),((),('37276','8881'))):
            p=noncharge_tree(c,style,anchors);result['new_trees'].append(p)
            print('New tree',c,style,round(p['raw']),p['rage'],round(p['aps'],3),flush=True)
    (ROOT/'sword_skill_screen_DEV0.69.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print('Scenarios',len(scenarios),'evaluations',result['evaluations'])
    for row in result['rank']:print(row['skill'],*(round(row[k]*100,1) for k in ('low','median','high')))
    print('Fixed',result['fixed_scenario'])
    print('Trees',result['existing_tree_diagnostic'])
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--trees',action='store_true');main(p.parse_args().trees)
