"""DEV0.22: shared charge/Spirit/weapon-set rotation plus support socket ablation.
Synthetic encounter, not actual character DPS. See DEV0.22_HYBRID_RU.md.
"""
from dataclasses import dataclass, asdict, replace
from itertools import product
from pathlib import Path
import json, statistics
from dev21_stances import StanceConfig, StanceSim

ROOT=Path(__file__).parent
# Each item consumes one socket; costs multiply. No double-stacking categories.
SUPPORTS={
    "brutality":("brutality",1.2), "efficiency":("efficiency",.6),
    "perpetual":("perpetual",1.3), "heightened":("heightened",1.15),
    "wind":("wind",1.2), "eroding":("eroding",1.), "sandstorm":("sandstorm",1.),
    "bloodlust":("bloodlust",1.), "rapid":("rapid",1.),
}
COMPAT={
    "evis":{"brutality","efficiency","perpetual","heightened","wind","bloodlust","rapid"},
    "glad":{"brutality","efficiency","perpetual","wind","eroding","sandstorm","rapid"},
    "cyclone":{"brutality","efficiency","wind","eroding","sandstorm","rapid"},
    "sandblast":{"brutality","efficiency","wind","eroding","sandstorm","rapid"},
    "dash":{"brutality","efficiency","bloodlust","rapid"}
}
@dataclass(frozen=True)
class HybridConfig(StanceConfig):
    family:str="evis"
    evis_links:tuple=()
    glad_links:tuple=()
    cyclone_links:tuple=()
    sandblast_links:tuple=()
    dash_links:tuple=()
    armour:float=0.
    # This is an assumed elemental resistance, not an actual boss value.
    lightning_res:float=.3
    break_amount:float=820.
    preserve_stacks:bool=False # whether saturated blades overwrite oldest
    prepare_secs:float=2.
    prep_cd:float=6.
    dash_threshold:int=6
    use_dash:bool=False
    # Inherited base contact, weapon stats, etc. One actual auxiliary set.
    # No separate third set of rare weapons for Cyclone.
    def __post_init__(self):
        super().__post_init__()
        for skill,allowed in COMPAT.items():
            links=getattr(self,skill+"_links")
            if len(links)>5 or len(set(links))!=len(links) or not set(links)<=allowed:
                raise ValueError(f"illegal links {skill}: {links}")
        if self.family not in ("evis","prep","hybrid","cyclone"):
            raise ValueError("unknown rotation")
        if self.armour<0 or not 0<=self.lightning_res<=1:raise ValueError("invalid mitigation")
    def links(self,skill):return getattr(self,skill+"_links",())
    def cost(self,skill,base):
        for x in self.links(skill):base*=SUPPORTS[x][1]
        return base

class HybridSim(StanceSim):
    def __init__(self,c,seed):
        self.origin="none";self.breaks=[];self.broken_until=[];self.broke=0;self.tot_break=0.
        self.blade_token=[];self.wind_added=0;self.wind_overflow=0;self.wind_pops=0
        self.lightning_dmg=0.;self.prep_count=0;self.next_prep=0.;self.prep_end=0.
        self.dash_uses=0;self.action_count=0;self.gladiator_kept=0;self.opening=True
        super().__init__(c,seed)
    def new_pack(self):
        super().new_pack()
        self.breaks=[0.]*len(self.hp);self.broken_until=[0.]*len(self.hp)
        self.blade_token=[0]*len(self.hp)
        self.opening=True;self.prep_end=0.
    def links(self,skill):return self.c.links(skill)
    def remaining_armour(self,i):
        if self.broken_until[i]>self.t:return 0.
        if self.broken_until[i]>0:
            self.breaks[i]=0.;self.broken_until[i]=0.
        return max(0,self.c.armour-self.breaks[i])
    def mitigated(self,i,raw):
        if raw<=0:return 0.
        armour=self.remaining_armour(i)
        damage=raw*(1-min(.9,armour/(armour+10*raw)))
        if self.broken_until[i]>self.t:damage*=1.25
        return damage
    def deal(self,i,raw,kind):
        if i is None or self.hp[i]<=0:return False
        if kind=="lightning":
            z=min(self.hp[i],raw*(1-self.c.lightning_res));self.lightning_dmg+=z
            return super().deal(i,z,kind)
        # Wind Blades release stored damage as an unscalable Hit; apply armour
        # but no additional skill multiplier. Bleeding/rupture ignore armour.
        if kind not in ("bleed","rupture"):raw=self.mitigated(i,raw)
        return super().deal(i,raw,kind)
    def break_armour(self,i):
        if self.hp[i]<=0 or self.c.armour<=0 or self.broken_until[i]>self.t:return
        old=self.remaining_armour(i);amount=self.c.break_amount*(3 if self.c.role=="map" else 1)
        self.breaks[i]+=min(old,amount);self.tot_break+=min(old,amount)
        if self.breaks[i]>=self.c.armour:
            self.broken_until[i]=self.t+15;self.broke+=1
    def put_blade(self,i,raw):
        if self.hp[i]<=0:return
        b=self.blades[i]
        if len(b)==10:
            self.wind_overflow+=1
            if self.c.preserve_stacks:b.pop(0)
            else:
                # Cap-hit refresh is a sensitivity; conservative no refresh
                # when no actual blade is created.
                return
        b.append(.2*raw);self.wind_added+=1;self.max_stack=max(self.max_stack,len(b))
        self.blade_token[i]+=1
        self.schedule(self.t+2,"wind_exp",(i,self.blade_token[i]))
    def activate_blades(self,i,mul):
        if self.hp[i]<=0 or not self.blades[i]:return
        raw=sum(self.blades[i])*mul
        self.blades[i]=[];self.blade_token[i]+=1;self.wind_pops+=1
        self.deal(i,raw,"wind")
    def contact_hit(self,i,raw,kind,wind=True,bleed_mag=0.,wound=False):
        skill=("glad" if kind in ("glad","glad_explosion") else
               "cyclone" if kind in ("cyclone","bloodwave") else
               "sandblast" if kind=="sandblast" else self.origin if kind=="disk" else kind)
        links=self.links(skill)
        if "brutality" in links:raw*=1.3
        if "bloodlust" in links:
            if self.bl[i]:raw*=1.3
            bleed_mag=0.
        before=self.hits
        result=super().contact_hit(i,raw,kind,wind,bleed_mag,wound)
        if self.hits==before or self.hp[i]<=0:return result
        if "wind" in links and skill!="dash":self.put_blade(i,raw)
        if kind in ("disk","sandblast"):
            if "eroding" in links:self.break_armour(i)
            if "sandstorm" in links:
                # Brutality II's less elemental damage is applied separately.
                # Physical damage gain interaction not compounded recursively.
                lightning=raw*.3*(.5 if "brutality" in links else 1.)
                if "brutality" in links:lightning/=1.3
                if self.deal(i,lightning,"lightning"):result=True
        return result
    def create_disk(self,coeff,duration,radius,count=1):
        for _ in range(count):
            self.disk_count+=1
            if self.t<self.sand_end:
                self.sand_end=min(self.sand_start+2*self.c.sandblast_duration,self.sand_end+self.c.sandblast_duration*.1*radius)
            for k in range(1,int((duration+1e-8)/.15)+1):
                self.schedule(self.t+k*.15,"supported_disk",(coeff,self.origin,self.hand_damage()))
    def event(self,kind,payload):
        if kind=="wind_exp":
            i,token=payload
            if self.blade_token[i]==token:self.activate_blades(i,1.)
        elif kind=="supported_disk":
            coeff,origin,hit=payload;old=self.origin;self.origin=origin
            for i in self.live():
                for _ in range(self.c.extra_hands):
                    if self.rng.random()<self.c.sand_overlap:self.contact_hit(i,coeff*hit,"disk")
            self.origin=old
        else:super().event(kind,payload)
    def speed(self,skill):
        # Added attack speed in zero-other-increased-speed toy baseline.
        return self.c.aps*(1.2 if "rapid" in self.links(skill) else 1.)
    def gladiator(self):
        self.end_channel();c=self.c;cost=c.cost("glad",62)
        dt=1/self.speed("glad")+.45+c.stance_hold
        if self.mana<cost or self.t+dt>c.duration:return False
        charged=self.frenzy>0
        if charged:
            if "perpetual" in c.glad_links and self.rng.random()<.25:self.gladiator_kept+=1
            else:self.frenzy-=1;self.spent+=1;self.stance_spends+=1
        if not self.pay(cost,dt):return False
        self.action_count+=1;self.stance_uses+=1;self.ready=True;self.paired=charged
        for i in self.live():
            for _ in range(2):self.contact_hit(i,1.56*self.hand_damage(),"glad")
            if charged:self.contact_hit(i,2.45*self.hand_damage(),"glad_explosion",bleed_mag=1.1)
        if charged:
            self.origin="glad";self.create_disk(.47,1.4,.7,4 if c.quality==20 else 3);self.origin="none"
        return True
    def cyclone(self):
        c=self.c
        if not self.channel:
            if self.t+c.startup>=c.duration:return False
            self.advance(c.startup);self.channel=True;self.action_count+=1
            self.empower_end=self.t+6 if self.paired else 0
            self.paired=False;self.ready=False;self.next_wave=self.t+.62;self.next_disk=self.t+.333
        dt=1/(self.speed("cyclone")*3.3*.65)
        # Skill tooltip: attack speed modifiers affect channel cost and wave rate.
        cost=c.cost("cyclone",49.28*dt*self.speed("cyclone")/2.)
        if not self.pay(cost,dt):self.end_channel();return False
        for i in self.live():
            for _ in range(2):self.contact_hit(i,.56*self.hand_damage(),"cyclone")
        if self.t<=self.empower_end+1e-9:
            self.origin="cyclone"
            while self.next_disk<=self.t+1e-9:self.create_disk(.31,1.2,.9);self.next_disk+=.333
            self.origin="none"
            while self.next_wave<=self.t+1e-9:
                for i in self.live():
                    for _ in range(c.extra_hands):
                        if self.rng.random()<c.wave_overlap:self.contact_hit(i,2.18*self.hand_damage(),"bloodwave",bleed_mag=1)
                self.next_wave+=.62*2/self.speed("cyclone")
        return True
    def sandblast(self):
        self.end_channel()
        if self.glory<100-1e-6 or self.t<self.sand_end or not self.pay(self.c.cost("sandblast",60),.35):return False
        self.glory=0.;self.sand_start=self.t;self.sand_end=self.t+self.c.sandblast_duration
        self.sand_next=self.t+.15;self.sand_uses+=1;self.action_count+=1;return True
    def evis(self):
        self.end_channel();c=self.c;cost=c.cost("evis",85)
        if not self.frenzy or self.mana<cost:return False
        self.mana-=cost;self.mana_spent+=cost;self.ready=False;self.paired=False
        # Perpetual states per charge. Evis quality separate preservation
        # chance; combined +25pp assumed additive, capped.
        n=self.consume(preserve=min(1.,.1*(c.quality==20)+.25*("perpetual" in c.evis_links)),
                       double=.25*("heightened" in c.evis_links))
        left=n*(3+(c.quality==20));seq=0;self.block_gain=True;self.uses+=1;self.action_count+=1
        while left and self.target() is not None:
            dt=1/(self.speed("evis")*1.4*(1 if seq==0 and c.slow_first else 5.8))
            if self.t+dt>c.duration:break
            self.advance(dt);i=self.target()
            if i is None:break
            self.strikes+=1
            for _ in range(2):
                if self.contact_hit(i,2.65*self.hand_damage()*(1+.05*seq),"evis",False) and c.role=="map":left+=1
            seq+=1;left-=1
        self.block_gain=False
        return True
    def dash(self):
        self.end_channel();c=self.c
        if not self.pay(c.cost("dash",92),1/(self.speed("dash")*.9)):return False
        self.dash_cd=self.t+4.1/(1+.3*(c.quality==20));self.dash_uses+=1;self.action_count+=1
        i=self.target()
        if i is None:return True
        hits=self.hits
        direct=self.contact_hit(i,2.17*self.hand_damage(),"dash")
        if self.hits>hits:
            # 1 equivalent hand. No cull or blood-loss payout claimed;
            # only normal monster killed by direct Dash gives charge.
            if direct and c.role=="map":self.gain(1)
            if self.hp[i]>0:self.activate_blades(i,4.75)
        return True
    def run(self):
        c=self.c
        while self.t<c.duration-1e-8:
            if self.target() is None:
                self.end_channel();self.packs+=1;self.advance(c.pack_travel);self.new_pack();continue
            if self.set=="green" and c.source=="green_swap":self.swap("damage")
            i=self.target()
            if c.use_dash and self.t>=self.dash_cd and len(self.blades[i])>=c.dash_threshold and self.mana>=c.cost("dash",92):
                if self.dash():continue
            if c.use_sandblast and self.glory>=100-1e-6 and self.t>=self.sand_end and self.mana>=c.cost("sandblast",60):
                if self.sandblast():continue
            if c.family=="cyclone":
                expired=self.t>=self.empower_end and not self.paired
                if expired:
                    if self.frenzy and self.gladiator():continue
                    if not self.frenzy and c.source.startswith("green") and self.engage():continue
                    if not self.frenzy and c.source=="mark" and self.t>=self.mark_cd and self.mark():continue
                if self.cyclone():continue
            else:
                if c.family=="hybrid" and self.t<self.prep_end:
                    if self.cyclone():continue
                    self.prep_end=0.
                if c.family!="evis" and self.frenzy>=2 and self.t>=self.next_prep and self.gladiator():
                    self.prep_count+=1;self.next_prep=self.t+c.prep_cd
                    if c.family=="hybrid":self.prep_end=self.t+c.prepare_secs
                    continue
                if self.frenzy>=c.cap and self.evis():continue
                if self.frenzy<c.cap and c.source.startswith("green") and self.mana>=69:
                    if self.engage():self.action_count+=1;continue
                if self.frenzy<c.cap and c.source=="mark" and self.t>=self.mark_cd and self.mark():self.action_count+=1;continue
                if self.frenzy and self.evis():continue
            self.end_channel()
            if self.filler():self.action_count+=1;continue
            self.advance(c.duration-self.t)
        return dict(normalized_dps=self.dmg/c.duration,kills_per_min=self.kills*60/c.duration,
                    wind_dps=self.wind_dmg/c.duration,bleed_dps=self.bleed_dmg/c.duration,
                    lightning_dps=self.lightning_dmg/c.duration,herald_dps=self.herald_dmg/c.duration,
                    evis_dps=self.evis_dmg/c.duration,sand_dps=self.sand_dmg/c.duration,
                    mana_per_sec=self.mana_spent/c.duration,swaps=self.swaps,actions_per_min=self.action_count*60/c.duration,
                    wind_added=self.wind_added,wind_overflow=self.wind_overflow,wind_pops=self.wind_pops,
                    armour_breaks=self.broke,armour_removed=self.tot_break,prep_count=self.prep_count,
                    dash_uses=self.dash_uses,gladiator_kept=self.gladiator_kept,
                    gained=self.generated,spent=self.spent,expired=self.expired,wasted=self.wasted,remaining=self.frenzy,
                    sand_uptime=self.sand_time/c.duration,enhanced_uptime=self.enhanced_time/c.duration)

def average(c,seeds=6):
    rows=[HybridSim(c,i).run() for i in range(seeds)]
    return {k:round(statistics.mean(z[k] for z in rows),4) for k in rows[0]}

E=("brutality","efficiency")
C=("brutality","efficiency")
G=("efficiency",)
# Legal, named partial loadouts, deliberately no unsupported generic multipliers.
PROFILES={
 "evis_base":dict(family="evis"),
 "evis_2":dict(family="evis",evis_links=E),
 "evis_charges":dict(family="evis",evis_links=E+("perpetual","heightened")),
 "evis_rapid":dict(family="evis",evis_links=E+("perpetual","heightened","rapid")),
 "evis_wind":dict(family="evis",evis_links=E+("perpetual","heightened","wind"),use_dash=True,dash_links=E),
 "evis_prep":dict(family="prep",evis_links=E+("perpetual","heightened","bloodlust"),glad_links=G+("eroding","perpetual"),use_herald=True),
 "evis_hybrid":dict(family="hybrid",evis_links=E+("perpetual","heightened","bloodlust"),glad_links=G+("eroding","perpetual"),cyclone_links=C+("eroding",),use_herald=True),
 "evis_hybrid_wind":dict(family="hybrid",evis_links=E+("perpetual","heightened","bloodlust"),glad_links=G+("eroding","perpetual"),cyclone_links=C+("eroding","wind"),use_herald=True,use_dash=True,dash_links=E),
 "cyclone_base":dict(family="cyclone",use_herald=True,use_sandblast=True),
 "cyclone_phys":dict(family="cyclone",use_herald=True,use_sandblast=True,glad_links=G+("perpetual",),cyclone_links=C+("rapid",),sandblast_links=C),
 "cyclone_eroding":dict(family="cyclone",use_herald=True,use_sandblast=True,glad_links=G+("perpetual","eroding"),cyclone_links=C+("rapid","eroding"),sandblast_links=C+("eroding",)),
 "cyclone_wind":dict(family="cyclone",use_herald=True,use_sandblast=True,glad_links=G+("perpetual","eroding"),cyclone_links=C+("rapid","eroding","wind"),sandblast_links=C+("eroding",),use_dash=True,dash_links=E),
 "cyclone_sandstorm":dict(family="cyclone",use_herald=True,use_sandblast=True,glad_links=G+("perpetual","eroding","sandstorm"),cyclone_links=C+("rapid","eroding","sandstorm"),sandblast_links=C+("eroding","sandstorm")),
}
def run():
    rows=[]
    for role,armour,mana,overlap,(name,profile) in product(("boss","map"),(0.,3000.,9000.),(30.,60.),(.5,.85),PROFILES.items()):
        c=HybridConfig(role=role,armour=armour,mana_recovery=mana,
                       sand_overlap=overlap,wave_overlap=overlap,aoe_targets=1 if role=="boss" else 3,**profile)
        rows.append(dict(name=name,config=asdict(c),result=average(c)))
    extra=[]
    for role,name,hand,replace_cap,source in product(("boss","map"),("evis_wind","evis_hybrid_wind","cyclone_wind","cyclone_sandstorm"),(1,2),(False,True),("mark","green_swap")):
        c=HybridConfig(role=role,armour=3000,mana_recovery=60,sand_overlap=.85,wave_overlap=.85,
            extra_hands=hand,preserve_stacks=replace_cap,source=source,aoe_targets=1 if role=="boss" else 3,**PROFILES[name])
        extra.append(dict(name=name,config=asdict(c),result=average(c)))
    out=dict(scope="synthetic partial support profiles; no complete builds",seeds=6,rows=rows,sensitivity=extra)
    (ROOT/"hybrid_DEV0.22.json").write_text(json.dumps(out,indent=2)+"\n")
    print("ROWS",len(rows),len(extra),"RUNS",6*(len(rows)+len(extra)))
    for r in rows:
        c=r["config"];z=r["result"]
        if c["armour"]==3000 and c["mana_recovery"]==60 and c["sand_overlap"]==.85:
            print(c["role"],r["name"],z["normalized_dps"],z["kills_per_min"],z["mana_per_sec"],z["armour_breaks"],z["wind_dps"])
if __name__=="__main__":run()
