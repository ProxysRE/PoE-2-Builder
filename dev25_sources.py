"""Finite DEV0.25 source combinations; synthetic encounter, not actual DPS.

Greentusk yield, jewel availability, Pin buildup and timings are assumptions.
No manual parry, no free boss adds, no hypothetical third weapon set.
"""
from dataclasses import dataclass,asdict
from itertools import product
from pathlib import Path
import json,statistics
from dev24_tree_combat import TreeConfig,TreeSim,config

ROOT=Path(__file__).parent
SOURCES=("green","mark","blood","jewel","pin","dash")
@dataclass(frozen=True)
class MultiConfig(TreeConfig):
    sources:tuple=()
    engage_level:int=1
    engage_efficiency:bool=True
    pin_hits:int=12
    jewel_chance:float=.1
    blood_threshold:int=20
    profusion:bool=True
    spend_min:int=2
    gear_extra:float=0. # Idol 0.15; Core 0.50 on the equipped weapon set
    core_set:str="damage"
    # Extra skill/socket costs are explicit (Pin displaces Rapid from Cyclone).
    def __post_init__(self):
        super().__post_init__()
        if self.source!="multi":raise ValueError("use explicit sources only")
        if not set(self.sources)<=set(SOURCES) or len(set(self.sources))!=len(self.sources):raise ValueError("invalid sources")
        if self.engage_level not in (1,20) or self.pin_hits<1:raise ValueError("bad source parameters")
        if self.spirit_budget<30*(self.use_herald+("pin" in self.sources)):raise ValueError("Spirit exceeded")
        if "pin" in self.sources and "rapid" in self.cyclone_links:raise ValueError("Pin must take a socket")

class MultiSim(TreeSim):
    def __init__(self,c,seed):
        self.by_source={s:0 for s in SOURCES};self.offered={s:0 for s in SOURCES}
        self.origin_gain="mark";self.blood_uses=0;self.pin_events=0;self.pin_progress=[]
        super().__init__(c,seed)
    def new_pack(self):
        super().new_pack();self.pin_progress=[0]*len(self.hp)
    def gain(self,n,source=None):
        if self.block_gain or not n:return
        src=source or "mark"
        c=self.c
        # Supported skill's extra same-type charge per event. Extra random
        # charge omitted; quality on Blood Rage/Combat Frenzy local only.
        if c.profusion and src in ("mark","blood","pin","dash"):
            n+=int(self.rng.random()<.30)
        if src in ("blood","pin") and c.quality==20:n+=int(self.rng.random()<.10)
        before=self.frenzy;generated=self.generated
        extra=min(1.,self.fs("extra_charge")/100+(.5 if c.asc=="Deadeye" else 0)+
                  (c.gear_extra if self.set==c.core_set or c.gear_extra<=.15 else 0))
        actual=n+sum(self.rng.random()<extra for _ in range(n))
        self.generated+=actual;accepted=min(actual,c.cap-self.frenzy)
        self.wasted+=actual-accepted;self.frenzy+=accepted
        self.charge_end=self.t+15*(1+self.fs("charge_duration")/100)
        self.by_source[src]+=self.frenzy-before
        self.offered[src]+=self.generated-generated
    def contact_hit(self,i,raw,kind,wind=True,bleed_mag=0.,wound=False):
        h=self.hits
        result=super().contact_hit(i,raw,kind,wind,bleed_mag,wound)
        if self.hits==h or self.block_gain:return result
        c=self.c
        if "jewel" in c.sources and self.rng.random()<c.jewel_chance:self.gain(1,"jewel")
        # Pin support on Slash and Cyclone only; never free affliction per hit.
        # Successful physical contacts on a surviving target accumulate a
        # scenario-defined threshold, not claimed game ailment calculations.
        if "pin" in c.sources and kind in ("slash","cyclone") and self.hp[i]>0:
            self.pin_progress[i]+=1
            if self.pin_progress[i]>=c.pin_hits:
                self.pin_progress[i]=0;self.pin_events+=1
                if self.t>=self.frenzy_cd:
                    self.frenzy_cd=self.t+6.1;self.gain(1,"pin")
        return result
    def engage(self):
        self.end_channel();c=self.c
        base=10 if c.engage_level==1 else 69
        cost=base*(.6 if c.engage_efficiency else 1)
        af=c.aux_tree or c.tree or {}
        cost*= (1+af.get("mana_cost_inc",0)/100)/(1+af.get("eff",0)/100)
        if self.mana<cost:return False
        if not self.swap("green"):return False
        if not self.pay(cost,1/self.speed("engage")):return False
        self.charge_actions+=1;self.action_count+=1
        i=self.target();h=self.hits
        for _ in range(2):self.contact_hit(i,(.60 if c.engage_level==1 else 1.87)*.65*self.hand_damage(),"engage")
        # One successful payoff per cast assumption, no free second proc or
        # explosion; low level same charge yield is conditional.
        if self.hits>h:self.gain(c.green_yield,"green")
        self.swap("damage")
        return True
    def mark(self):
        self.end_channel()
        cost=79*.6*(1.2 if self.c.profusion else 1)/(1+(self.fs("eff")+self.fs("mark_eff"))/100)
        if not self.pay(cost,.5):return False
        self.action_count+=1;self.mark_uses+=1;self.mark_target=self.target();self.mark_end=self.t+8;self.mark_cd=self.t+6
        return True
    def blood(self):
        if self.rage<self.c.blood_threshold or self.t<self.blood_cd:return False
        self.end_channel()
        if self.t+.35>self.c.duration:return False
        n=self.rage*.05
        self.rage=0;self.life_spent+=33;self.blood_uses+=1;self.action_count+=1
        self.advance(.35);self.blood_cd=self.t+8
        self.gain(int(n)+int(self.rng.random()<n-int(n)),"blood")
        return True
    def dash(self):
        c=self.c;i=self.target()
        if i is None or c.role!="map" or self.hp[i]>.30*c.pack_hp:return False
        self.end_channel()
        if not self.pay(c.cost("dash",92)*(1.2 if c.profusion else 1),1/(self.speed("dash")*.9)):return False
        self.dash_cd=self.t+4.1/(1+.3*(c.quality==20));self.dash_uses+=1;self.action_count+=1
        h=self.hits;dead=self.contact_hit(i,2.17*self.hand_damage(),"dash")
        if self.hits>h:
            if self.hp[i]>0 and self.hp[i]<=.30*c.pack_hp:
                dead=self.deal(i,self.hp[i],"cull")
            if dead:self.gain(1,"dash")
            if self.hp[i]>0:self.activate_blades(i,5.)
        return True
    def utility(self):
        c=self.c
        if self.frenzy>=c.cap:return False
        if "mark" in c.sources and self.t>=self.mark_cd and (self.mark_target is None or self.mark_end<=self.t):
            if self.mark():return True
        if "blood" in c.sources and self.blood():return True
        if "dash" in c.sources and self.t>=self.dash_cd and self.dash():return True
        if "green" in c.sources and self.engage():return True
        return False
    def run(self):
        c=self.c
        while self.t<c.duration-1e-8:
            if self.target() is None:
                self.end_channel();self.packs+=1;self.advance(c.pack_travel);self.new_pack();continue
            if self.set=="green":
                if not self.swap("damage"):break
                if self.target() is None:continue
            if c.use_sandblast and self.glory>=100-1e-6 and self.t>=self.sand_end and self.mana>=c.cost("sandblast",60):
                if self.sandblast():continue
            if c.family=="cyclone":
                expired=self.t>=self.empower_end and not self.paired
                if expired:
                    if self.frenzy and self.gladiator():continue
                    if not self.frenzy and self.utility():continue
                if self.cyclone():continue
            else:
                if self.frenzy>=2 and self.t>=self.next_prep and self.gladiator():
                    self.prep_count+=1;self.next_prep=self.t+c.prep_cd;continue
                if self.frenzy>=c.cap and self.evis():continue
                if self.utility():continue
                if self.frenzy>=c.spend_min and self.evis():continue
            self.end_channel()
            if self.filler():self.action_count+=1;continue
            self.advance(c.duration-self.t)
        out=dict(dps=self.dmg/c.duration,kpm=self.kills*60/c.duration,mana=self.mana_spent/c.duration,
                 swaps=self.swaps,actions=self.action_count*60/c.duration,mark=self.mark_uses,engage=self.charge_actions,
                 blood=self.blood_uses,dash=self.dash_uses,pin_events=self.pin_events,
                 evis=self.uses,life=self.life_spent/c.duration,rage=self.rage_damage_samples/max(1,self.rage_samples),
                 generated=self.generated,wasted=self.wasted,spent=self.spent,expired=self.expired,remaining=self.frenzy,
                 spirit=30*(c.use_herald+("pin" in c.sources)))
        out.update({"gain_"+s:self.by_source[s] for s in SOURCES})
        assert self.generated==self.spent+self.expired+self.wasted+self.frenzy
        assert sum(self.by_source.values())==self.generated-self.wasted
        return out

def make(p,role,sources,yield_=3,**overrides):
    c=config(p,role,250.,9000.,0,30.,source="multi")
    d=asdict(c);d.update(sources=tuple(sources),green_yield=yield_ if role=="boss" else 1)
    if "pin" in sources:d["cyclone_links"]=tuple(x for x in d["cyclone_links"] if x!="rapid")
    d.update(overrides)
    return MultiConfig(**d)
def avg(c,seeds=4):
    a=[MultiSim(c,s).run() for s in range(seeds)]
    return {k:round(statistics.mean(x[k] for x in a),4) for k in a[0]}
def run():
    plans=json.loads((ROOT/"sword_trees_DEV0.24.json").read_text())
    rows=[]
    def add(p,role,sources,tag="screen",seeds=4,**kw):
        c=make(p,role,sources,**kw)
        rows.append(dict(asc=c.asc,layout=p["layout"],role=role,sources=sources,tag=tag,settings=kw,seeds=seeds,result=avg(c,seeds)))
    pp=[p for p in plans if p["class_"] in ("Ranger","Huntress") and p["layout"]=="normal"]
    # Dash cannot generate on an infinite-health sole boss. Do not copy
    # map results into boss, nor multiply duplicate boss candidates.
    for p,role in product(pp,("boss","map")):
        ss=SOURCES[:-1] if role=="boss" else SOURCES
        for mask in product((False,True),repeat=len(ss)):
            sources=tuple(s for s,on in zip(ss,mask) if on)
            add(p,role,sources)
    # Sensitivity: 3 vs 1 yield, hit contact, actual source availability;
    # weaker Pin/jewel proc input, cap and weapon-set overhead.
    for p,role in product(pp,("boss","map")):
        combos=[("green",),("mark",),("jewel",),("mark","blood","jewel"),
                ("mark","blood","pin"),("green","mark","blood","jewel","pin")]
        for sources in combos:
            for tag,kw in [("low_yield",dict(yield_=1)),("engage20",dict(engage_level=20)),
                           ("less_contact",dict(contact=.65)),("slow_pin",dict(pin_hits=48)),
                           ("no_jewel",dict(jewel_chance=0.)),("slow_swap",dict(swap_time=.45)),
                           ("cap_plus_one",dict(cap=5)),("spend_one",dict(spend_min=1)),
                           ("no_profusion",dict(profusion=False))]:
                if tag in ("engage20","low_yield","slow_swap") and "green" not in sources:continue
                if tag=="low_yield" and role=="map":continue
                if tag=="slow_pin" and "pin" not in sources:continue
                if tag=="no_jewel" and "jewel" not in sources:continue
                if tag=="spend_one" and role=="map":continue
                add(p,role,sources,tag,**kw)
    (ROOT/"sources_DEV0.25.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("ROWS",len(rows),"RUNS",sum(r["seeds"] for r in rows))
    for asc,role in product(("Amazon","Deadeye"),("boss","map")):
        rr=[r for r in rows if r["asc"]==asc and r["role"]==role and r["tag"]=="screen"]
        key="dps" if role=="boss" else "kpm"
        print(asc,role)
        for group in (rr,[x for x in rr if "green" not in x["sources"]]):
            for x in sorted(group,key=lambda x:x["result"][key],reverse=True)[:5]:
                z=x["result"];print("+".join(x["sources"]),z[key],z["mana"],z["swaps"],z["evis"])
if __name__=="__main__":run()
