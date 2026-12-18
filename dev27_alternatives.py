"""DEV0.27: conditional Shocked Ground + Resonance ablations.
Synthetic normalized encounter, no claim of actual boss ailment thresholds.
"""
from dataclasses import dataclass,asdict,replace
from itertools import product
from pathlib import Path
import math,statistics,json,csv
from dev26_support_sim import LinkConfig,LinkSim,config
from dev22_hybrid import COMPAT,SUPPORTS
ROOT=Path(__file__).parent
# Tested support hosts, not blanket tag match. 100% mana multiplier
# for unmodified links; Elemental Armament II costs 120%.
for name in ("armour_charge","stun_charge","eonyr","elemental"):
    SUPPORTS[name]=(name,1.2 if name=="elemental" else 1.)
for skill in ("glad","cyclone","evis","sandblast"):
    COMPAT[skill].update(("armour_charge","stun_charge"))
COMPAT["cyclone"].update(("eonyr","elemental"))

@dataclass(frozen=True)
class AltConfig(LinkConfig):
    charged_mark:bool=False
    berek:bool=False
    ground_contact:float=1.
    shock_effect:float=.20
    resonance:bool=False
    cranial:bool=False
    stun_threshold:float=10000.
    stun_recovery:float=10.
    elec_threshold:float=10000.
    elec_recovery:float=8.
    eonyr:bool=False
    slash_links:tuple=()
    def reservation(self):
        return super().reservation()+30*self.eonyr
    def __post_init__(self):
        super().__post_init__()
        if self.charged_mark and ("mark" not in self.sources or self.lunar):raise ValueError("Charged Mark replaces Lunar")
        if self.resonance and self.sources:raise ValueError("native Frenzy sources disabled under conversion")
        if self.cranial and not self.resonance:raise ValueError("Cranial needs Resonance in this study")
        if self.eonyr and ("eonyr" not in self.cyclone_links or "pin" in self.sources):raise ValueError("Electrocution uses a link and separate Combat Frenzy")
        if not 0<=self.ground_contact<=1 or min(self.stun_threshold,self.elec_threshold)<=0:raise ValueError("bad threshold")

class AltSim(LinkSim):
    def __init__(self,c,seed):
        self.stuns=self.full_breaks=self.electrocutes=self.explosions=self.ground_procs=0
        self.extra_ele=0.;self.ground_end=0.;self.ground_target=None
        self.active_coated=False
        super().__init__(c,seed)
        for k in ("endurance","electrocute"):
            self.by_source[k]=self.offered[k]=0
    def new_pack(self):
        super().new_pack()
        self.shock_until=[0.]*len(self.hp);self.stun_meter=[0.]*len(self.hp)
        self.stun_ready=[0.]*len(self.hp);self.elec_meter=[0.]*len(self.hp)
        self.elec_ready=[0.]*len(self.hp);self.elec_until=[0.]*len(self.hp)
        self.ground_end=0.;self.ground_target=None;self.active_coated=False
    def links(self,skill):
        return self.c.slash_links if skill=="slash" else super().links(skill)
    def shocked(self,i):
        return self.shock_until[i]>self.t or (i==self.ground_target and self.t<self.ground_end)
    def mitigated(self,i,raw):
        return super().mitigated(i,raw)*(1+self.c.shock_effect*self.shocked(i))
    def endurance(self,n):
        if not self.c.resonance or self.block_gain or not n:return
        # The 0.4 patch specifies bonus rolls before conversion.
        # Fervour/Deadeye bonus Frenzy roll does not apply to Endurance.
        self.generated+=n;accepted=min(n,self.c.cap-self.frenzy)
        self.wasted+=n-accepted;self.frenzy+=accepted
        self.by_source["endurance"]+=accepted;self.offered["endurance"]+=n
        self.charge_end=self.t+15*(1+self.fs("charge_duration")/100)
    def surpass(self,x):
        return int(x)+int(self.rng.random()<x-int(x))
    def gain(self,n,source=None):
        if self.c.resonance:return # normal Frenzy converts to Power, never re-converts
        super().gain(n,source)
    def end_channel(self):
        super().end_channel();self.active_coated=False
    def deal(self,i,raw,kind):
        if i is None or self.hp[i]<=0:return False
        c=self.c;sk=self.skill_for(kind)
        extra=0.
        coated=(kind=="cyclone" and (c.berek or self.active_coated or
                 (self.ground_end>self.t and self.ground_target==i)))
        if coated:
            self.active_coated=True
            # Treat coating as lasting until channel ends; separate sensitivity
            # via ground_contact. No recursive gain of Brutality's bonus.
            brutal="brutality" in c.cyclone_links
            extra=raw*.5*(.5/1.3 if brutal else 1.)*(1.25 if "elemental" in c.cyclone_links else 1.)
        if kind in ("bleed","rupture","lightning") and self.shocked(i):
            raw*=1+c.shock_effect
        heavy=0
        if kind not in ("bleed","rupture","lightning","herald","wind","cull") and self.c.resonance:
            if ("stun_charge" in self.links(sk) or c.cranial) and self.t>=self.stun_ready[i]:
                actual=self.mitigated(i,raw)
                self.stun_meter[i]+=actual*(1.3 if c.cranial else 1.)
                if self.stun_meter[i]>=c.stun_threshold:
                    heavy=1
                    self.stun_meter[i]=0.;self.stun_ready[i]=self.t+c.stun_recovery
        dead=super().deal(i,raw,kind)
        if heavy and not dead:
            self.stuns+=1
            self.endurance((self.surpass(.15*(20 if c.role=="boss" else 1)) if "stun_charge" in self.links(sk) else 0)
                           +int(c.cranial and c.role=="boss"))
        if coated and not dead:
            before=self.dmg
            # Ground debuff applied after first hit; Eonyr cannot apply shock itself.
            if not c.eonyr:self.shock_until[i]=max(self.shock_until[i],self.t+1.)
            dmg=extra*(1+c.shock_effect*self.shocked(i))
            dead=super().deal(i,dmg,"lightning")
            self.extra_ele+=self.dmg-before
            if c.eonyr and not dead and self.t>=self.elec_ready[i]:
                self.elec_meter[i]+=extra*(1-c.lightning_res)
                if self.elec_meter[i]>=c.elec_threshold:
                    self.electrocutes+=1;self.elec_meter[i]=0.;self.elec_ready[i]=self.t+c.elec_recovery
                    self.elec_until[i]=self.t+3.
                    if self.t>=self.frenzy_cd:
                        self.frenzy_cd=self.t+6.1
                        self.gain(1+int(c.profusion and self.rng.random()<.30)+int(c.quality==20 and self.rng.random()<.10),"electrocute")
        if dead and c.eonyr and self.elec_until[i]>self.t:
            self.elec_until[i]=0.;self.explosions+=1
            for j in self.live():self.deal(j,.15*c.pack_hp,"lightning")
        return dead
    def contact_hit(self,i,raw,kind,wind=True,bleed_mag=0.,wound=False):
        if i is None or self.hp[i]<=0:return False
        old=self.mark_procs;broken=self.broken_until[i]>self.t
        v=super().contact_hit(i,raw,kind,wind,bleed_mag,wound)
        if self.c.charged_mark and self.mark_procs>old:
            self.ground_procs+=1
            if self.rng.random()<self.c.ground_contact:
                self.ground_end=self.t+6;self.ground_target=i
        if self.c.resonance and not broken and self.broken_until[i]>self.t and "armour_charge" in self.links(self.skill_for(kind)):
            self.full_breaks+=1;self.endurance(self.surpass(.10*(20 if self.c.role=="boss" else 1)))
        return v
    def run(self):
        z=super().run()
        z.update(stuns=self.stuns,full_breaks=self.full_breaks,ground_procs=self.ground_procs,extra_ele_dps=self.extra_ele/self.c.duration,
                 electro=self.electrocutes,explosions=self.explosions,gain_endurance=self.by_source["endurance"],gain_electrocute=self.by_source["electrocute"])
        return z

def avg(c,seeds=4):
    a=[AltSim(c,s).run() for s in range(seeds)]
    return {k:round(statistics.mean(z[k] for z in a),4) for k in a[0]}
def build(p,role,sources,**kw):
    p={**p,"common":[k for k in p["common"] if k!="25520"]} if p["class_"]=="Warrior" else p
    d=asdict(config(p,role,sources));d.update(kw)
    if d.get("rage_link"):d["cyclone_links"]=tuple(x for x in d["cyclone_links"] if x!="rapid")
    return AltConfig(**d)
def run():
    pp=[p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"] in ("Ranger","Huntress") and p["layout"]=="normal"]
    rp=[p for p in json.loads((ROOT/"resonance_trees_DEV0.26.json").read_text()) if p["class_"] in ("Ranger","Huntress","Warrior","Mercenary")]
    rows=[]
    def add(p,role,tag,ss,**kw):
        c=build(p,role,ss,**kw);rows.append(dict(asc=c.asc,role=role,tag=tag,layout=p["layout"],sources="+".join(ss),settings=json.dumps(kw,sort_keys=True),**avg(c)))
    for p,role,family,ss in product(pp,("boss","map"),("prep","cyclone"),(("mark","blood","jewel"),("green","mark"))):
        base=dict(family=family,eternal_mark=True,mark_cdr=True,blood_cdr="blood" in ss,rage_link=True,attrition=role=="boss")
        add(p,role,"lunar",ss,lunar=True,**base)
        for coverage in (.5,1.):
            add(p,role,"charged",ss,charged_mark=True,ground_contact=coverage,**base)
        for penalty in (0.,.10,.20):
            add(p,role,"berek",ss,berek=True,rare_hit=250*(1-penalty),**base)
            add(p,role,"berek_charged",ss,berek=True,charged_mark=True,rare_hit=250*(1-penalty),**base)
        if family=="cyclone":
            for threshold in (1500.,6000.,24000.):
                for gem in ("brutality","elemental"):
                    # Replace Rapid with Eonyr; choose Brutality or Elemental Armament.
                    links=(gem,"efficiency","eroding","sandstorm","eonyr")
                    add(p,role,"berek_eonyr",ss,berek=True,eonyr=True,rare_hit=225.,cyclone_links=links,elec_threshold=threshold,**{**base,"rage_link":False})
    for p,role,threshold,recovery in product(rp,("boss","map"),(5000.,20000.,80000.),(5.,15.)):
        # Break Endurance is the obtainable 1.0 replacement for Armour Break III.
        # Eroding existing disk mechanic is responsible for armour break.
        cranial=p["layout"]=="resonance_cranial"
        for mode in ("armour","stun","both"):
            glad=("efficiency","perpetual","eroding")+tuple(k for k in ("armour_charge","stun_charge") if mode in (("armour","both") if k=="armour_charge" else ("stun","both")))
            cyc=("brutality","efficiency","eroding")+tuple(k for k in ("armour_charge","stun_charge") if k in glad)
            add(p,role,"res_"+mode,(),resonance=True,cranial=cranial,glad_links=glad,cyclone_links=cyc,
                stun_threshold=threshold if role=="boss" else threshold/10,stun_recovery=recovery,
                slash_links=tuple(k for k in ("armour_charge","stun_charge") if k in glad),
                sandblast_links=("brutality","efficiency","eroding")+tuple(k for k in ("armour_charge","stun_charge") if k in glad),
                attrition=role=="boss",rage_link=True)
    with (ROOT/"alternatives_DEV0.27.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print("ROWS",len(rows),"RUNS",4*len(rows))
    for asc,role in product(("Amazon","Deadeye","Warbringer","Witchhunter"),("boss","map")):
        x=[r for r in rows if r["asc"]==asc and r["role"]==role]
        for tag in sorted(set(r["tag"] for r in x)):
            y=max((r for r in x if r["tag"]==tag),key=lambda r:r["dps" if role=="boss" else "kpm"])
            print(asc,role,tag,y["dps"],y["kpm"],y["gain_endurance"],y["gain_electrocute"],y["settings"])
if __name__=="__main__":run()
