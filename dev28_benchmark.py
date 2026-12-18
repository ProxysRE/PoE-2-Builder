"""Fubgun Hybrid Endgame 1.0 exported guide vs DEV0.27 Amazon.
Simulated sustained damage, not validated in-game/PoB. No prices or jewel stats.
Inputs derived from guide export and PoB passive string-id mapping.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import product
from statistics import mean
import json
from dev27_mark_sensitivity import RefreshSim,build,ROOT
from dev18_bows import d

@dataclass(frozen=True)
class Scenario:
    name:str
    contact:float
    rod_overlap:float
    chains:float
    beam_return:float
    copies_hit:float
    shock_uptime:float
    close:float
    mana_recovery:float
    tailwind:float

SC=[
 Scenario('mobile',.90,.50,2.,0.,.25,.65,.25,95.4,5),
 Scenario('typical',.95,.75,4.,.5,.75,.9,.65,160.,8),
 Scenario('ideal',1.,1.,8.,1.,1.5,1.,1.,1000.,10),
]
# bow base+listed flat gear. Raw components before conversion and global damage.
def parts(quality=20):
    return ((70+28.5)*2.55*(1+quality/100)+14+10.5+14,
            24.5+30.5+24.5+21+21,20.5+26.5+20.5)
def bow(s,level=26,seconds=120,raw_scale=1.,mark=True,mirage_rods=True):
    ph,li,co=[x*raw_scale for x in parts()]
    # 255 generic, +8 attack/move, +33 ailment, +20 per ailment (1/2),
    # Feathered Fletching 30 tree +36 affix + quiver arrow-speed implicit omitted,
    # +36 quiver bow dmg; flask uptime 0/50/100%; +80 elemental and +40 lightning from Herald.
    inc=255+8+33*s.shock_uptime+20*s.shock_uptime+30+36+36+25*s.close
    mult=1+inc/100; emult=mult+.80; lmult=emult+.40
    res=.30; lightning=1-max(0,res-.45); cold=1-max(0,res-.12)
    shock=1+.35*s.shock_uptime
    point=1+.20*s.close
    # Mark activation frequency is a sensitivity, not a confirmed ailment threshold.
    mark_coverage={'mobile':.25,'typical':.65,'ideal':1.}[s.name] if mark else 0.
    mark_gain=.4*mark_coverage
    # Crit: no crit gear in listed guide, 5% base, 100% extra damage on crit.
    crit=1.05
    def hit(coeff,conv,extra=0.,sup=1.25,area=1.,close=1.):
        p=ph*(1-conv)*coeff*mult
        # Physical mitigation is per hit, use same 9000 armour proxy as sword.
        p=p*(1-9000/(9000+10*p)) if p else 0
        e=((li+ph*conv+(extra+mark_gain)*(ph+li+co))*lmult*lightning+co*emult*cold)*coeff*sup
        return (p+e)*area*close*point*crit*shock
    def gem(id):return d.b.statrow(id,1,level,20)['fields']
    la,rod,tor=map(gem,['LightningArrowPlayer','LightningRodPlayer','TornadoShotPlayer'])
    la_hit=hit(la['baseMultiplier'],.8,.2)
    mir_hit=hit(la['baseMultiplier'],.8,area=1.2)
    rod_hit=hit(rod['baseMultiplier'],1.,area=1.3*1.2,close=1+.3*s.close)
    beam_hit=hit(la['baseMultiplier'],1.,.2)
    mir_beam_hit=hit(la['baseMultiplier'],1.,area=1.2)
    speed=1.15*(1+.17+.35+.28+.02*s.tailwind+.06*s.close)
    aps=1.15*(1+.17+.35+.28+.02*s.tailwind+.06*s.close+.2)
    rod_cost=rod['cost']['Mana']*1.2**3
    la_cost=la['cost']['Mana']*1.2**2*1.1
    tor_cost=tor['cost']['Mana']*1.1
    # Discrete actions; available rod activations have finite 20s lifetime.
    # An arrow action places two rods (Endless Munitions), max12 active.
    # Tornado has finite charge, no recursive copy. Mirages each have a separate
    # cooldown; their beams may activate player's rods without duplicating damage scaling.
    t=0.; mana=600.; rods=[]; dmg=Counter(); uses=Counter(); mnext=[0.,0.]; mend=[0.,0.]
    macc=[0.,0.]; tornado=0.; mcd=10/1.4; mdu=[6.,7.]; mf=[.5,.7]
    mana_spent=0.; mark_next=0.
    def proc(n):
        nonlocal rods
        taken=0.
        for i in range(len(rods)):
            expiry,remaining=rods[i]
            p=min(n-taken,remaining)
            rods[i]=(expiry,remaining-p); taken+=p
            if taken>=n:break
        rods=[r for r in rods if r[1]>1e-8]
        dmg['rod_trigger']+=taken*rod_hit*s.rod_overlap
        uses['rod_procs']+=taken
    def fire(m=None):
        nonlocal tornado
        base=la_hit if m is None else mir_hit*mf[m]
        beam=beam_hit if m is None else mir_beam_hit*mf[m]
        extra=min(1.,tornado)*s.copies_hit
        if tornado>0:tornado=max(0.,tornado-1)
        dmg['arrow' if m is None else 'mirages']+=(base+beam*s.beam_return)*s.contact
        dmg['tornado_copies']+=extra*base*.59*1.15*s.contact
        if m is None or mirage_rods:proc((1+extra)*s.chains*s.contact)
    while t<seconds-1e-8:
        rods=[r for r in rods if r[0]>t]
        pool=sum(r[1] for r in rods)
        # 6–8 rods before first attack; replenish when their chain pool dwindles.
        if mark and t>=mark_next and mana>=85:
            kind='mark';dt=.85;cost=85.;mark_next=t+12.
        elif uses['rod']<4 and mana>=rod_cost:
            kind='rod'; dt=1/(speed*1.2); cost=rod_cost
        elif tornado<=0 and pool>=8 and mana>=tor_cost:
            kind='tornado';dt=1/(aps*1.2);cost=tor_cost
        elif pool<12 and mana>=rod_cost:
            kind='rod'; dt=1/(speed*1.2); cost=rod_cost
        elif mana>=la_cost:
            kind='arrow';dt=1/aps;cost=la_cost
        else:
            kind='wait';dt=.1;cost=0
        if t+dt>seconds:break
        mana-=cost;mana_spent+=cost
        # Roll animation to summon projected mirage; ascendancy mirage occurs on shot.
        if t>=mnext[1]:
            mend[1]=t+mdu[1];mnext[1]=t+mcd;dt+=.22
        if kind in ('rod','arrow','tornado') and t>=mnext[0]:
            mend[0]=t+mdu[0];mnext[0]=t+mcd
        for j in range(2):
            macc[j]+=max(0,min(t+dt,mend[j])-t)*aps
            while macc[j]>=1:
                fire(j);macc[j]-=1
        t+=dt;mana=min(600.,mana+s.mana_recovery*dt);uses[kind]+=1
        if kind=='rod':
            rods=(rods+[(t+20,8.)]*2)[-12:]
            dmg['rod_landing']+=2*1.2*rod_hit*s.rod_overlap
        elif kind=='tornado':
            tornado=(10. if level>=25 else 8.)+2. # Durability I
        elif kind=='arrow':fire()
    return dict(dps=sum(dmg.values())/seconds,breakdown={k:v/seconds for k,v in dmg.items()},actions=dict(uses),
                mana=mana_spent/seconds,raw_hit=sum(parts())*raw_scale,raw_dps=sum(parts())*raw_scale*1.15,
                arrow_hit=la_hit,rod_hit=rod_hit,attack_rate=aps)

def sword(s,hand,source,seeds=12,seconds=120):
    plan=next(p for p in json.loads((ROOT/'sword_trees_DEV0.24.json').read_text()) if p['class_']=='Huntress' and p['layout']=='normal')
    c=build(plan,'boss',source,rare_hit=hand,contact=1 if s.name=='ideal' else .65 if s.name=='mobile' else .8,
            eternal_mark=True,mark_cdr=True,blood_cdr='blood' in source,rage_link=True,
            attrition=True,family='prep',charged_mark=True,ground_contact=s.rod_overlap,
            mana_recovery=s.mana_recovery,duration=seconds)
    rows=[]
    for seed in range(seeds):
        sim=RefreshSim(c,seed); r=sim.run()
        rows.append(dict(dps=r['dps'],evis_dps=sim.evis_dmg/seconds,swaps=r['swaps'],mana=r['mana']))
    return {k:mean(r[k] for r in rows) for k in rows[0]}

def run():
    rows=[]
    hand=sum(parts())*1.15/4 # normalize combined raw weapon/gear hit throughput
    for s in SC:
        a=bow(s); row=dict(scenario=s.name,bow=a,bow_nomark=bow(s,mark=False),bow_no_mirage_rod=bow(s,mirage_rods=False),bow_level25=bow(s,level=25),bow_30s=bow(s,seconds=30),sword_equal_hand=hand)
        for tag,src in [('native',('mark','blood')),('greentusk',('green','mark'))]:
            row[tag+'_equal']=sword(s,hand,src)
            row[tag+'_legacy']=sword(s,250.,src)
            row[tag+'_30s']=sword(s,hand,src,seconds=30)
        rows.append(row)
        print(s.name,json.dumps(row,ensure_ascii=False),flush=True)
    (ROOT/'benchmark_DEV0.28.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':run()
