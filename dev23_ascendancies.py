"""Partial ascendancy comparison on identical two-sword support profiles.
All gear/crit/accuracy/armour scenarios synthetic. No completed class builds.
"""
from dataclasses import dataclass, asdict, replace
from itertools import product
from pathlib import Path
import json, statistics
from dev22_hybrid import HybridConfig,HybridSim,PROFILES,E,C,G
ROOT=Path(__file__).parent

ROUTES={
 "neutral":(),
 "Deadeye":("Avidity","Thrilling Chase","Gathering Winds"),
 "Warbringer":("Anvil's Weight","Imploding Impacts"),
 "Amazon":("Penetrate","Critical Strike","Predatory Instinct","In for the Kill"),
 "Witchhunter":("Witchbane","No Mercy","Zealous Inquisition"),
 "Gemling Legionnaire":("Integrated Efficiency","Gem Studded"),
 "Titan":("Hulking Form",),
 "Assassin":("Reaper's Touch",),
}
RED={"brutality","efficiency","eroding","bloodlust"}
GREEN={"rapid","wind","heightened","sandstorm"}
BLUE={"perpetual"}
@dataclass(frozen=True)
class AscConfig(HybridConfig):
    asc:str="neutral"
    # Common calibration profile, no claims for actual gear or tree.
    increased_damage:float=1.
    base_crit:float=.15
    crit_multiplier:float=2.
    weapon_accuracy:float=160.
    excess_hit_chance:float=.2
    weakness_uptime:float=.5
    tailwind_stacks:int=5
    deadeye_additive:bool=True
    armour_negative_bonus:float=.25
    boss_concentration_life:float=300000.
    small_passive_damage:float=.6
    small_passive_speed:float=.2
    base_increased_speed:float=.25
    def __post_init__(self):
        super().__post_init__()
        if self.asc not in ROUTES:raise ValueError("unmodelled ascendancy")
        if not 0<=self.weakness_uptime<=1 or not 0<=self.tailwind_stacks<=10:raise ValueError("invalid uptime")
    def cost(self,skill,base):
        # Gem Studded: this loadout's red support majority, no free blue discount.
        return super().cost(skill,base)

class AscSim(HybridSim):
    def __init__(self,c,seed):
        self.concentration=[];self.last_concentration_hit=[];self.crit_hits=0;self.extra_explosions=0
        self.overbreak_damage=0.;self.max_negative=0.;self.weakness_period=4.
        if c.asc=="Deadeye":c=replace(c,gain_extra=.5)
        super().__init__(c,seed)
    def new_pack(self):
        super().new_pack()
        self.concentration=[.3*(self.c.boss_concentration_life if self.c.role=="boss" else self.c.pack_hp) for _ in self.hp]
        self.last_concentration_hit=[0.]*len(self.hp)
    def skill_for(self,kind):
        if kind in ("glad","glad_explosion"):return "glad"
        if kind in ("cyclone","bloodwave"):return "cyclone"
        if kind=="disk":return self.origin
        return kind
    def weak(self):
        return self.c.role=="boss" and self.t%self.weakness_period<self.weakness_period*self.c.weakness_uptime
    def crit_chance(self,skill):
        c=self.c;p=c.base_crit
        if c.asc=="Amazon":p+=.25*c.excess_hit_chance
        if c.asc=="Gemling Legionnaire":
            # Assuming base 5% weapon crit before increased modifiers.
            p+=.05*.2*len(set(self.links(skill))&BLUE)
        return min(1.,p)
    def speed(self,skill):
        c=self.c;inc=c.base_increased_speed+.2*("rapid" in self.links(skill))
        if c.asc=="Deadeye":inc+=.02*c.tailwind_stacks
        if c.asc=="Amazon" and self.weak():inc+=.4
        if c.asc=="Gemling Legionnaire":inc+=.06*len(set(self.links(skill))&GREEN)
        if c.asc=="Titan":inc+=.5*c.small_passive_speed
        return c.aps*(1+inc)
    def hand_damage(self):
        x=super().hand_damage()
        if self.c.asc=="Amazon":
            # Weapon-local accuracy on rare damage set only; utility sword not credited.
            if self.set=="damage":x+=.25*self.c.weapon_accuracy
        return x
    def consume(self,preserve=None,double=None):
        if self.c.asc=="Deadeye":
            double=(double or 0.)
            double=min(1.,double+.5) if self.c.deadeye_additive else max(double,.5)
        return super().consume(preserve,double)
    def remaining_armour(self,i):
        if self.c.asc!="Warbringer":return super().remaining_armour(i)
        if self.broken_until[i]>0 and self.t>=self.broken_until[i]:
            self.breaks[i]=0.;self.broken_until[i]=0.
        return self.c.armour-self.breaks[i]
    def add_break(self,i,amount):
        if self.hp[i]<=0 or self.c.armour<=0:return
        old=self.remaining_armour(i);amount*=3 if self.c.role=="map" else 1
        limit=2*self.c.armour if self.c.asc=="Warbringer" else self.c.armour
        self.breaks[i]+=min(max(0,limit-self.breaks[i]),amount)
        self.tot_break+=max(0,old-self.remaining_armour(i))
        if self.breaks[i]>=self.c.armour and self.broken_until[i]<=self.t:
            self.broken_until[i]=self.t+15;self.broke+=1
        self.max_negative=max(self.max_negative,-self.remaining_armour(i))
    def break_armour(self,i):
        if self.c.asc=="Warbringer":self.add_break(i,self.c.break_amount)
        else:super().break_armour(i)
    def mitigated(self,i,raw):
        if self.c.asc!="Warbringer":return super().mitigated(i,raw)
        if raw<=0:return 0.
        a=self.remaining_armour(i)
        # Exact negative armour formula not verified. Bound effect by a
        # conditional bonus at full negative base armour, not a game formula.
        if a<0:damage=raw*(1+self.c.armour_negative_bonus*(-a/self.c.armour))
        else:damage=raw*(1-min(.9,a/(a+10*raw)))
        if self.broken_until[i]>self.t:damage*=1.25
        return damage
    def deal(self,i,raw,kind):
        if i is None or self.hp[i]<=0:return False
        hit=kind not in ("bleed","rupture")
        c=self.c
        # Warbringer makes broken armour affect elemental hits as well.
        if c.asc=="Amazon" and self.weak():raw*=1.2
        if kind=="lightning" and c.asc=="Warbringer" and self.broken_until[i]>self.t:raw*=1.25
        amount=min(self.hp[i],raw*(1-c.lightning_res) if kind=="lightning" else self.mitigated(i,raw) if hit else raw)
        dead=super().deal(i,raw,kind)
        if hit and c.asc=="Warbringer" and not dead:self.add_break(i,.1*amount)
        if hit and c.asc=="Witchhunter":
            self.concentration[i]=max(0.,self.concentration[i]-amount)
            self.last_concentration_hit[i]=self.t
        if dead and c.asc=="Witchhunter" and c.role=="map" and self.rng.random()<.1:
            self.extra_explosions+=1
            for j in self.live():self.deal(j,c.pack_hp,"witch_explosion")
        return dead
    def contact_hit(self,i,raw,kind,wind=True,bleed_mag=0.,wound=False):
        if i is None or self.hp[i]<=0:return False
        c=self.c;skill=self.skill_for(kind)
        inc=c.increased_damage
        if c.asc=="Titan":inc+=.5*c.small_passive_damage
        if c.asc=="Gemling Legionnaire":inc+=.2*len(set(self.links(skill))&RED)
        raw*=1+inc
        if c.asc=="Assassin" and c.role=="boss":raw*=1.15
        if c.asc=="Amazon" and self.weak():raw*=1.25
        if c.asc=="Witchhunter":
            cap=.3*(c.boss_concentration_life if c.role=="boss" else c.pack_hp)
            elapsed=max(0,self.t-self.last_concentration_hit[i]-5)
            if elapsed>0:self.concentration[i]=min(cap,self.concentration[i]+cap*.1*elapsed)
            raw*=1+.4*(1-self.concentration[i]/cap)
        crit=self.rng.random()<self.crit_chance(skill)
        marked=self.mark_target==i and self.mark_end>self.t
        if crit:raw*=1+(c.crit_multiplier-1)*(1+(.77+.15*(c.quality==20) if marked else 0))
        # Use the same crit event for Sniper's Mark and damage, rather than a
        # second independent roll. The parent must not consume the mark.
        mark_end=self.mark_end
        if marked:self.mark_target=None
        h=self.hits
        result=super().contact_hit(i,raw,kind,wind,bleed_mag,wound)
        landed=self.hits>h
        if landed and crit:self.crit_hits+=1
        if marked:
            if landed and crit:
                self.mark_end=0;self.mark_target=None;self.gain(3 if c.role=="boss" else 1)
            elif self.hp[i]>0:self.mark_target=i;self.mark_end=mark_end
        return result
    def run(self):
        z=super().run()
        z.update(crit_hits=self.crit_hits,extra_explosions=self.extra_explosions,max_negative=self.max_negative)
        return z

def avg(c,seeds=6):
    rows=[AscSim(c,i).run() for i in range(seeds)]
    return {k:round(statistics.mean(z[k] for z in rows),4) for k in rows[0]}

def route_audit():
    rows=json.loads((ROOT/"ascendancy_routes.json").read_text())
    out=[]
    for r in rows:
        wanted=ROUTES.get(r["name"])
        eligible=[p for p in r["plans"] if wanted and set(wanted)<=set(p["names"]) and p["points"]<=8]
        out.append(dict(name=r["name"],class_=r["class"],status="numeric partial" if eligible else "retained, not numerically ranked",
            minimum_plan=min(eligible,key=lambda x:x["points"]) if eligible else None,
            incomplete_dynamic=bool(r["excluded_dynamic_nodes"])))
    return out

LOAD=dict(evis_links=E+("perpetual","heightened","bloodlust"),glad_links=G+("perpetual","eroding"),
          cyclone_links=C+("rapid","eroding","sandstorm"),sandblast_links=C+("eroding","sandstorm"),use_herald=True)
def run():
    rows=[]
    for asc,role,source,armour,hit in product(ROUTES,("boss","map"),("green_swap","mark"),(3000.,9000.),(100.,250.)):
        c=AscConfig(asc=asc,role=role,source=source,armour=armour,rare_hit=hit,pack_hp=2200,
             family="prep" if role=="boss" else "cyclone",use_sandblast=role=="map",aoe_targets=1 if role=="boss" else 3,
             sand_overlap=.75,wave_overlap=.75,mana_recovery=60,**LOAD)
        rows.append(dict(config=asdict(c),result=avg(c)))
    extra=[]
    for asc,role,v in product(("Deadeye","Warbringer","Amazon","Witchhunter","Titan"),("boss","map"),(0.,.5,1.)):
        special={"Deadeye":dict(tailwind_stacks=int(10*v),deadeye_additive=v!=0),
            "Warbringer":dict(armour_negative_bonus=v*.5),"Amazon":dict(weakness_uptime=v,weapon_accuracy=320*v),
            "Witchhunter":dict(boss_concentration_life=100000+v*900000),
            "Titan":dict(small_passive_damage=v,small_passive_speed=v*.3)}[asc]
        c=AscConfig(asc=asc,role=role,armour=9000,rare_hit=250,pack_hp=2200,
            family="prep" if role=="boss" else "cyclone",use_sandblast=role=="map",aoe_targets=1 if role=="boss" else 3,
            sand_overlap=.75,wave_overlap=.75,**LOAD,**special)
        extra.append(dict(config=asdict(c),result=avg(c)))
    for asc,role,yield_n in product(ROUTES,("boss","map"),(1,)):
        c=AscConfig(asc=asc,role=role,armour=9000,rare_hit=250,pack_hp=2200,green_yield=yield_n,
            family="prep" if role=="boss" else "cyclone",use_sandblast=role=="map",aoe_targets=1 if role=="boss" else 3,
            sand_overlap=.75,wave_overlap=.75,**LOAD)
        extra.append(dict(config=asdict(c),result=avg(c)))
    d=dict(scope="partial class mechanics, shared gear hypotheses; no full class ranking",seeds=6,rows=rows,sensitivity=extra,audit=route_audit())
    (ROOT/"ascendancy_DEV0.23.json").write_text(json.dumps(d,indent=2)+"\n")
    print("ROWS",len(rows),len(extra),"RUNS",6*(len(rows)+len(extra)))
    for asc in ROUTES:
        z=[]
        for role in ("boss","map"):
            x=next(r for r in rows if all(r["config"][k]==v for k,v in dict(asc=asc,role=role,source="green_swap",armour=9000.,rare_hit=250.).items()))
            z.append(x["result"]["normalized_dps" if role=="boss" else "kills_per_min"])
        print(asc,*z)
if __name__=="__main__":run()
