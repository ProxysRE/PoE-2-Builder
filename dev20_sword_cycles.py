"""DEV0.20 finite-time normalized sword mechanics experiment, no build ranking.

Two actual 1H swords, equal rare damage/hand. Each scenario is synthetic.
No tree/gear DPS, resistances, crit multiplier, parried damage multiplier, aura
payoffs, extra support damage, accuracy or price implied. Guide-derived charge
yield, overlap, mana, movement, and swap costs are sensitivity assumptions.
"""
from dataclasses import dataclass, asdict, replace
from itertools import product
from pathlib import Path
import math, json, statistics, random

ROOT=Path(__file__).parent
@dataclass(frozen=True)
class Config:
    family: str="evis"
    source: str="mark"
    cap:int=3
    aps:float=2.0
    rare_hit:float=100.0
    green_ratio:float=.30
    swap_time:float=.20
    green_yield:int=3
    mana_max:float=600
    mana_recovery:float=60
    crit:float=.35
    preserve:float=.10
    double:float=0.0
    gain_extra:float=0.0
    contact:float=1.0
    wave_overlap:float=.5
    slow_first:bool=True
    cap_replace:bool=False
    quality:int=20
    duration:float=120
    role:str="boss"
    pack_n:int=8
    aoe_targets:int=1
    pack_hp:float=1100
    pack_travel:float=.65
    support_cost:float=1.0

class Sim:
    def __init__(self,c,seed):
        self.c=c;self.rng=random.Random(seed);self.t=0.;self.mana=c.mana_max
        self.frenzy=0;self.charge_end=0.;self.rage=0;self.mark_end=0.;self.mark_cd=0.;self.mark_target=None
        self.rage_cd=0.;self.rage_decay=float("inf");self.blood_cd=0.;self.life_spent=0
        self.dash_cd=0.;self.frenzy_cd=0.;self.wind_end=0.;self.wind_strength=0
        self.set="damage";self.turn=0;self.block_gain=False
        self.dmg=0.;self.wind_dmg=0.;self.evis_dmg=0.;self.kills=0;self.packs=0
        self.generated=0;self.wasted=0;self.spent=0;self.benefit=0;self.expired=0
        self.uses=0;self.swaps=0;self.mana_spent=0.;self.strikes=0;self.hits=0
        self.wind_time=0.;self.mana_wait=0.;self.max_stack=0;self.blades_lost=0
        self.sword_actions=0;self.mark_uses=0;self.charge_actions=0
        self.hp=[];self.blades=[];self.blade_end=[];self.new_pack()
    def new_pack(self):
        self.hp=[float("inf")] if self.c.role=="boss" else [self.c.pack_hp]*self.c.pack_n
        self.blades=[[] for _ in self.hp];self.blade_end=[0. for _ in self.hp]
        self.mark_end=0;self.mark_target=None
    def target(self): return next((i for i,h in enumerate(self.hp) if h>0),None)
    def advance(self,dt):
        end=min(self.c.duration,self.t+dt)
        while True:
            deadlines=[(x,i) for i,x in enumerate(self.blade_end) if self.blades[i] and self.t<=x<=end]
            if not deadlines:break
            x,i=min(deadlines);self._clock(x);self.pop(i,1)
        self._clock(end)
    def _clock(self,t):
        self.wind_time+=max(0,min(self.wind_end,t)-self.t)
        self.mana=min(self.c.mana_max,self.mana+(t-self.t)*self.c.mana_recovery)
        self.t=t
        if self.rage and t>=self.rage_decay:
            steps=1+int((t-self.rage_decay)/.2)
            self.rage=max(0,self.rage-steps);self.rage_decay+=steps*.2
        if self.frenzy and self.t>=self.charge_end:
            self.expired+=self.frenzy;self.frenzy=0
        if self.t>=self.wind_end:self.wind_strength=0
    def pay(self,cost,dt):
        if self.mana+1e-8<cost or self.t+dt>self.c.duration:return False
        self.mana-=cost;self.mana_spent+=cost;self.advance(dt);return True
    def gain(self,n):
        if self.block_gain:return
        actual=n+sum(self.rng.random()<self.c.gain_extra for _ in range(n))
        self.generated+=actual;n=min(actual,self.c.cap-self.frenzy);self.wasted+=actual-n
        self.frenzy+=n
        if actual:self.charge_end=self.t+15
    def consume(self,preserve=None,double=None):
        n=self.frenzy
        if not n:return 0
        p=self.c.preserve if preserve is None else preserve
        d=self.c.double if double is None else double
        consumed=sum(self.rng.random()>=p for _ in range(n))
        self.frenzy-=consumed;self.spent+=consumed
        benefit=n*(2 if self.rng.random()<d else 1);self.benefit+=benefit
        return benefit
    def deal(self,i,raw,kind):
        if i is None or self.hp[i]<=0:return False
        h=min(self.hp[i],raw);self.hp[i]-=h;self.dmg+=h
        if kind=="wind":self.wind_dmg+=h
        if kind=="evis":self.evis_dmg+=h
        if self.hp[i]<=0:
            self.kills+=1;self.blades[i]=[];self.blade_end[i]=0
            if self.mark_target==i:self.mark_end=0;self.mark_target=None
            return True
        return False
    def add_blade(self,i,raw):
        if self.hp[i]<=0:return
        b=self.blades[i]
        if len(b)==10:
            if not self.c.cap_replace:
                self.blades_lost+=1;return
            b.pop(0);self.blades_lost+=1
        b.append(.2*raw);self.blade_end[i]=self.t+2
        self.max_stack=max(self.max_stack,len(b))
    def pop(self,i,mul):
        dmg=sum(self.blades[i])*mul;self.blades[i]=[];self.blade_end[i]=0
        return self.deal(i,dmg,"wind")
    def contact_hit(self,i,raw,kind,wind=True):
        if i is None or self.hp[i]<=0 or self.rng.random()>=self.c.contact:return False
        self.hits+=1
        # Crit is solely a mark activation event. No free crit multiplier.
        if self.mark_target==i and self.mark_end>self.t and self.rng.random()<self.c.crit:
            self.mark_end=0;self.mark_target=None;self.gain(3 if self.c.role=="boss" else 1)
        if self.c.source=="jewel" and self.rng.random()<.1:self.gain(1)
        raw*=1+.01*self.rage
        if self.c.source=="rage" and kind=="slash" and self.t>=self.rage_cd:
            self.rage=min(30,self.rage+5);self.rage_cd=self.t+.5;self.rage_decay=self.t+4.2
        dead=self.deal(i,raw,kind)
        if wind and not dead and self.wind_strength:self.add_blade(i,raw)
        return dead
    def swap(self,target):
        if self.set==target:return True
        if self.t+self.c.swap_time>self.c.duration:return False
        self.advance(self.c.swap_time);self.set=target;self.swaps+=1;return True
    def hand_damage(self):
        return self.c.rare_hit*(self.c.green_ratio if self.set=="green" or self.c.source=="green_main" else 1)
    def filler(self):
        # Level 20 Sword Slash: alternating hands, 3.12 coefficient, zero mana.
        c=self.c;dt=1/(c.aps*1.3)
        if not self.pay(0,dt):return False
        self.sword_actions+=1;raw=3.12*self.hand_damage()
        old_hits=self.hits
        targets=[i for i,h in enumerate(self.hp) if h>0][:c.aoe_targets]
        for i in targets:self.contact_hit(i,raw,"slash")
        landed=self.hits>old_hits
        # Slicing Winds wave: 0.66 weapon coefficient, impact overlap varied.
        if self.wind_strength:
            for i in targets:
                if self.rng.random()<c.wave_overlap:self.contact_hit(i,.66*self.hand_damage(),"wave")
        # Explicit conditional proxy: a successful ailment event every available
        # ICD on landed filler, only in dedicated profile (not raw physical).
        if c.source=="combat" and self.t>=self.frenzy_cd and landed:
            self.gain(1);self.frenzy_cd=self.t+6.1
        return True
    def engage(self):
        c=self.c
        if self.mana<69:return False
        if c.source=="green_swap" and not self.swap("green"):return False
        if not self.pay(69,1/c.aps):return False
        self.charge_actions+=1;i=self.target();landed=False
        # Both separate hit rolls, no unverified explosion/global parry bonus.
        for _ in range(2):
            if i is not None and self.hp[i]>0 and self.rng.random()<c.contact:
                landed=True;self.deal(i,1.87*.65*self.hand_damage(),"engage")
        if landed:self.gain(c.green_yield)
        if c.source=="green_swap":self.swap("damage")
        return True
    def mark(self):
        if not self.pay(79,.5):return False
        self.mark_uses+=1;self.mark_target=self.target();self.mark_end=self.t+8;self.mark_cd=self.t+6;return True
    def blood_rage(self):
        if self.rage<20 or self.t<self.blood_cd or not self.pay(0,.35):return False
        expected=self.rage*.05;n=int(expected)+(self.rng.random()<(expected%1))
        self.rage=0;self.blood_cd=self.t+8;self.life_spent+=33;self.charge_actions+=1;self.gain(n);return True
    def evis(self):
        c=self.c;cost=85*c.support_cost
        if not self.frenzy or self.mana<cost:return False
        self.mana-=cost;self.mana_spent+=cost
        n=self.consume();left=n*(3+(c.quality==20));seq=0;self.block_gain=True;self.uses+=1
        # First slow / all fast timing sensitivity, per prior data snapshot.
        while left and self.target() is not None:
            dt=1/(c.aps*1.4*(1 if seq==0 and c.slow_first else 5.8))
            if self.t+dt>c.duration:break
            self.advance(dt)
            i=self.target()
            if i is None:break
            self.strikes+=1
            for _ in range(2):
                if self.contact_hit(i,2.65*self.hand_damage()*(1+.05*seq),"evis",False):
                    # Normal monster only in toy pack; no boss extension.
                    if c.role=="map":left+=1
            seq+=1;left-=1
        self.block_gain=False
        return True
    def slicing(self):
        if self.mana<65*self.c.support_cost:return False
        # Slicing reports six seconds per charge; no further double multiplier
        # for buff damage. Existing buff refresh only at expiry in this policy.
        n=self.frenzy
        if not n or self.t+.75>self.c.duration:return False
        self.mana-=65*self.c.support_cost;self.mana_spent+=65*self.c.support_cost
        n=self.consume();self.advance(.75);self.uses+=1;self.wind_strength=min(n,self.c.cap)
        self.wind_end=self.t+6*n*(1+.2*(self.c.quality==20));return True
    def dash(self):
        if not self.pay(92,1/(self.c.aps*.9)):return False
        self.dash_cd=self.t+4.1/(1+.3*(self.c.quality==20));i=self.target()
        if i is None:return True
        # Dash hand semantics unverified: only one equivalent hand credited.
        landed=self.rng.random()<self.c.contact
        if landed:
            killed_directly=self.deal(i,2.17*self.hand_damage()*(1+.01*self.rage),"dash")
            if self.hp[i]>0:self.pop(i,4.75)
            if self.c.role=="map" and killed_directly:self.gain(1)
        return True
    def run(self):
        c=self.c
        while self.t<c.duration-1e-8:
            if self.target() is None:
                self.packs+=1;self.advance(c.pack_travel);self.new_pack();continue
            if self.set=="green" and c.source=="green_swap":self.swap("damage")
            if c.family=="baseline":
                if self.filler():continue
            else:
                if c.family=="evis" and self.frenzy>=c.cap and self.evis():continue
                if c.family=="wind" and self.wind_strength==0 and self.frenzy and self.slicing():continue
                if c.family=="wind" and self.wind_strength and self.t>=self.dash_cd and len(self.blades[self.target()])>=6 and self.dash():continue
                need=self.frenzy<c.cap and (c.family=="evis" or not self.wind_strength)
                if need and c.source.startswith("green") and self.engage():continue
                if need and c.source=="mark" and self.t>=self.mark_cd and self.mark():continue
                if need and c.source=="rage" and self.blood_rage():continue
                # Eviscerate spends available charges when source on cooldown,
                # but waits for cap with on-hit source. One-charge Combat Frenzy.
                if c.family=="evis" and self.frenzy and (c.source in ("mark","combat","rage") or self.mana>=85*c.support_cost and c.source.startswith("green") and self.mana<69+85*c.support_cost) and self.evis():continue
                if self.filler():continue
            self.advance(c.duration-self.t)
        return dict(normalized_dps=self.dmg/c.duration,kills_per_min=self.kills*60/c.duration,
            evis_dps=self.evis_dmg/c.duration,wind_dps=self.wind_dmg/c.duration,
            uses=self.uses,swaps=self.swaps,charge_actions=self.charge_actions,mark_uses=self.mark_uses,
            gained=self.generated,spent=self.spent,expired=self.expired,wasted=self.wasted,remaining=self.frenzy,
            benefited=self.benefit,mana_per_sec=self.mana_spent/c.duration,
            wind_uptime=self.wind_time/c.duration,max_stack=self.max_stack,blades_lost=self.blades_lost,
            strikes=self.strikes,hits=self.hits,packs=self.packs,life_spent=self.life_spent)

def average(c,seeds=16):
    rows=[Sim(c,s).run() for s in range(seeds)]
    return {k:round(statistics.mean(r[k] for r in rows),4) for k in rows[0]}

def run():
    # Factorial sensitivity: paired profiles use identical assumed gear,
    # mana and encounter assumptions; no ascendancy tree advantage credited.
    rows=[]
    for role, mana,contact,source,family in product(("boss","map"),(30,60,120),(.75,1.),("mark","combat","jewel","rage","green_main","green_swap"),("evis","wind")):
        c=Config(role=role,mana_recovery=mana,contact=contact,source=source,family=family)
        rows.append({"config":asdict(c),"result":average(c)})
    for role,mana,contact in product(("boss","map"),(30,60,120),(.75,1.)):
        c=Config(role=role,mana_recovery=mana,contact=contact,family="baseline",source="none")
        rows.append({"config":asdict(c),"result":average(c)})
    # Alternative benefits/preservation/cap/swap tests on boss only; no
    # simultaneous 25% + 50% doubling or independent/additive assumptions.
    sensitivity=[]
    for source,family,cap,double,preserve in product(("mark","green_swap"),("evis","wind"),(3,4,5),(0.,.25,.5),(.10,.25,.35)):
        c=Config(source=source,family=family,cap=cap,double=double,preserve=preserve,
                 gain_extra=.5 if double==.5 else 0.,support_cost=1.3 if preserve>.10 else 1.0)
        sensitivity.append({"config":asdict(c),"result":average(c)})
    for ratio,swap,yield_n in product((.2,.3,.5),(.1,.2,.4),(1,3)):
        for source in ("green_main","green_swap"):
            c=Config(source=source,green_ratio=ratio,swap_time=swap,green_yield=yield_n)
            sensitivity.append({"config":asdict(c),"result":average(c)})
    for overlap,replace_cap in product((0.,.5,1.),(False,True)):
        c=Config(source="mark",family="wind",wave_overlap=overlap,cap_replace=replace_cap)
        sensitivity.append({"config":asdict(c),"result":average(c)})
    for source,family,aoe in product(("mark","green_swap","rage"),("evis","wind"),(2,3)):
        c=Config(source=source,family=family,role="map",aoe_targets=aoe)
        sensitivity.append({"config":asdict(c),"result":average(c)})
    for source,family in product(("mark","green_swap","rage"),("evis","wind")):
        c=Config(source=source,family=family,duration=600)
        sensitivity.append({"config":asdict(c),"result":average(c)})
    d={"scope":"normalized finite rotation hypotheses; not measured DPS, real map speed or completed builds",
       "rows":rows,"sensitivity":sensitivity,"seeds_per_row":16}
    (ROOT/"dual_sword_cycles_DEV0.20.json").write_text(json.dumps(d,indent=2)+"\n")
    print("Rows",len(rows),"sensitivity",len(sensitivity),"runs",(len(rows)+len(sensitivity))*16)
    for r in rows:
        c,z=r["config"],r["result"]
        if c["role"]=="boss" and c["mana_recovery"]==60 and c["contact"]==1:
            print(c["family"],c["source"],z["normalized_dps"],z["uses"],z["mana_per_sec"],z["wind_uptime"])
if __name__=="__main__":run()
