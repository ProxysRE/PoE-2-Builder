"""DEV0.21: finite dual-one-handed sword stance/bleed/sand experiments.
Extends DEV0.20 normalized encounter. All geometry, unverified hand semantics,
animation overhead and resource assumptions are explicit; no full-build rank.
"""
from dataclasses import dataclass, asdict, replace
from itertools import product
from pathlib import Path
import heapq, json, statistics
from dev20_sword_cycles import Config, Sim, average as old_average

ROOT=Path(__file__).parent
@dataclass(frozen=True)
class StanceConfig(Config):
    family:str="cyclone"
    source:str="green_swap"
    sand_overlap:float=.5
    wave_overlap:float=.5
    extra_hands:int=1
    drill_ticks:int=4
    drill_hands:int=1
    stance_hold:float=.15
    startup:float=.25
    stop_time:float=.15
    use_sandblast:bool=False
    use_herald:bool=False
    open_wound:bool=False
    aggravated:bool=False
    rupture:bool=False
    spirit_budget:int=100
    herald_targets:int=2
    bleed_mag:float=1.
    sandblast_duration:float=13.
    mana_cost_factor:float=1.
    # Per-target chance of periodic sand contact, then ordinary hit chance.
    def __post_init__(self):
        if self.extra_hands not in (1,2) or self.drill_hands not in (1,2):raise ValueError("unverified hand semantics must be 1 or 2")
        if self.spirit_budget < 30*(self.use_herald+(self.source=="combat")):raise ValueError("spirit budget exceeded")

@dataclass
class Bleed:
    rate:float
    end:float
    wound:bool=False

class StanceSim(Sim):
    def __init__(self,c,seed):
        self.queue=[];self.seq=0;self.epoch=0
        self.glory=0.;self.last_glory=0.;self.sand_end=0.;self.sand_start=0.;self.sand_next=float("inf")
        self.sand_time=0.;self.enhanced_time=0.;self.cyclone_time=0.
        self.channel=False;self.ready=False;self.paired=False;self.empower_end=0.
        self.next_disk=0.;self.next_wave=0.
        self.stance_uses=0;self.stance_spends=0;self.sand_uses=0;self.disk_count=0;self.rupture_uses=0
        self.bleed_applied=0;self.bleed_dmg=0.;self.rupture_dmg=0.;self.herald_dmg=0.;self.sand_dmg=0.;self.cyclone_dmg=0.
        self.bl=[];self.blood_loss=[];self.next_glory=[];self.rupture_granted=0.
        super().__init__(c,seed)
    def new_pack(self):
        super().new_pack()
        self.epoch+=1;self.bl=[[] for _ in self.hp];self.blood_loss=[0. for _ in self.hp]
        self.next_glory=[0. for _ in self.hp]
    def live(self,n=None):
        a=[i for i,h in enumerate(self.hp) if h>0]
        return a[:self.c.aoe_targets if n is None else n]
    def schedule(self,when,kind,payload):
        self.seq+=1;heapq.heappush(self.queue,(when,self.seq,self.epoch,kind,payload))
    def wound_factor(self,i,t):
        return 1.15 if any(b.wound and b.end>t for b in self.bl[i]) else 1.
    def bleed(self,i,raw,magnitude,wound=False):
        if self.hp[i]<=0:return
        c=self.c;rate=raw*.3*magnitude*c.bleed_mag*(1.26 if c.use_herald else 1)
        if c.aggravated:rate*=2
        if rate>0:
            self.bl[i].append(Bleed(rate,self.t+8*(1.15 if wound else 1),wound));self.bleed_applied+=1
    def deal(self,i,raw,kind):
        if i is None or self.hp[i]<=0:return False
        dmg=min(self.hp[i],raw)
        if kind in ("bleed","rupture"):
            self.blood_loss[i]+=dmg;self.bleed_dmg+=dmg
            if kind=="rupture":self.rupture_dmg+=dmg
        if kind=="herald":self.herald_dmg+=dmg
        if kind in ("disk","sandblast"):self.sand_dmg+=dmg
        if kind=="cyclone":self.cyclone_dmg+=dmg
        dead=super().deal(i,raw,kind)
        if dead:
            self.bl[i]=[]
            # Fixed base damage, not weapon; one explosion per actual corpse.
            if self.c.use_herald and self.blood_loss[i]>0:
                x=133.5+.19*self.blood_loss[i]
                for j in self.live(self.c.herald_targets):
                    self.deal(j,x*self.wound_factor(j,self.t),"herald")
        return dead
    def contact_hit(self,i,raw,kind,wind=True,bleed_mag=0.,wound=False):
        if i is None or self.hp[i]<=0 or self.rng.random()>=self.c.contact:return False
        self.hits+=1
        if self.mark_target==i and self.mark_end>self.t and self.rng.random()<self.c.crit:
            self.mark_end=0;self.mark_target=None;self.gain(3 if self.c.role=="boss" else 1)
        if self.c.source=="jewel" and self.rng.random()<.1:self.gain(1)
        if self.c.source=="combat" and self.t>=self.frenzy_cd:
            # Combat profile expressly presumes eligible ailment once per ICD.
            self.gain(1);self.frenzy_cd=self.t+6.1
        if self.c.use_sandblast and self.t>=self.sand_end and self.t>=self.next_glory[i]:
            self.glory=min(100,self.glory+(10 if self.c.role=="boss" else 1))
            self.next_glory[i]=self.t+.5;self.last_glory=self.t
        dead=self.deal(i,raw*self.wound_factor(i,self.t),kind)
        if not dead and bleed_mag:self.bleed(i,raw,bleed_mag,wound)
        return dead
    def rupture_one(self,i,amount):
        # Only the strongest currently active bleed; reserve its remaining
        # damage once, shorten its expiry, pay at +0.1s. No new damage.
        alive=[b for b in self.bl[i] if b.end>self.t]
        if not alive or self.hp[i]<=0:return 0.
        b=max(alive,key=lambda b:b.rate)
        taken=min(amount,(b.end-self.t)*b.rate)
        if taken<=1e-8:return 0.
        b.end-=taken/b.rate;self.rupture_granted+=taken
        self.schedule(self.t+.1,"rupture",(i,taken))
        return taken
    def create_disk(self,coeff,duration,radius,count=1):
        for _ in range(count):
            self.disk_count+=1
            if self.t<self.sand_end:
                self.sand_end=min(self.sand_start+2*self.c.sandblast_duration,self.sand_end+self.c.sandblast_duration*.1*radius)
            for k in range(1,int((duration+1e-8)/.15)+1):
                self.schedule(self.t+k*.15,"disk",coeff)
    def event(self,kind,payload):
        if kind=="rupture":
            i,v=payload
            if self.hp[i]>0:self.deal(i,v*self.wound_factor(i,self.t),"rupture")
        elif kind=="disk":
            for i in self.live():
                for _ in range(self.c.extra_hands):
                    if self.rng.random()<self.c.sand_overlap:self.contact_hit(i,payload*self.c.rare_hit,"disk")
    def advance(self,dt):
        end=min(self.c.duration,self.t+dt)
        while self.t<end-1e-9:
            now=self.t
            # Natural bleed only strongest rate at any instant. Substep expiry
            # and projectile events exactly; death/Herald within interval is
            # booked at interval end (max .15s approximation).
            times=[end,now+.15]
            if self.queue:times.append(max(now,self.queue[0][0]))
            if self.sand_next<self.sand_end-1e-9:times.append(max(now,self.sand_next))
            times.extend(b.end for bs in self.bl for b in bs if b.end>now+1e-9)
            nxt=min(times)
            dots=[(i,max((b.rate for b in bs if b.end>now+1e-9),default=0)*self.wound_factor(i,now)*(nxt-now))
                  for i,bs in enumerate(self.bl) if self.hp[i]>0]
            self.sand_time+=max(0,min(self.sand_end,nxt)-now)
            if self.channel:
                self.cyclone_time+=nxt-now
                self.enhanced_time+=max(0,min(self.empower_end,nxt)-now)
            if not self.sand_end>now:
                self.glory=max(0,self.glory-2*max(0,nxt-max(now,self.last_glory+15)))
            super()._clock(nxt)
            for i,d in dots:
                if d>0:self.deal(i,d,"bleed")
            for i in range(len(self.bl)):self.bl[i]=[b for b in self.bl[i] if b.end>self.t+1e-9]
            while self.queue and self.queue[0][0]<=self.t+1e-9:
                _,_,ep,kind,payload=heapq.heappop(self.queue)
                if ep==self.epoch:self.event(kind,payload)
            if self.sand_next<=self.t+1e-9 and self.sand_next<self.sand_end-1e-9:
                for i in self.live():
                    for _ in range(self.c.extra_hands):
                        if self.rng.random()<self.c.sand_overlap:self.contact_hit(i,.36*self.c.rare_hit,"sandblast")
                self.sand_next+=.15
    def end_channel(self):
        if self.channel:
            self.channel=False;self.empower_end=0.;self.advance(self.c.stop_time)
    def mark(self):
        self.end_channel();return super().mark()
    def engage(self):
        self.end_channel();return super().engage()
    def gladiator(self):
        self.end_channel()
        c=self.c
        if self.mana<62*c.mana_cost_factor:return False
        charged=self.frenzy>0
        dt=1/c.aps+.45+c.stance_hold
        if self.t+dt>c.duration:return False
        if charged:
            self.frenzy-=1;self.spent+=1;self.stance_spends+=1
        if not self.pay(62*c.mana_cost_factor,dt):return False
        self.stance_uses+=1;self.ready=True;self.paired=charged
        targets=self.live()
        for i in targets:
            for _ in range(2):self.contact_hit(i,1.56*self.hand_damage(),"glad")
            if charged:self.contact_hit(i,2.45*self.hand_damage(),"glad_explosion",bleed_mag=1.1)
        if charged:self.create_disk(.47,1.4,.7,4 if c.quality==20 else 3)
        return True
    def sandblast(self):
        self.end_channel()
        if self.glory<100-1e-6 or self.t<self.sand_end or not self.pay(60,.35):return False
        self.glory=0.;self.sand_start=self.t;self.sand_end=self.t+self.c.sandblast_duration
        self.sand_next=self.t+.15;self.sand_uses+=1;return True
    def cyclone(self):
        c=self.c
        if not self.channel:
            if self.t+c.startup>=c.duration:return False
            self.advance(c.startup);self.channel=True
            self.empower_end=self.t+6 if self.paired else 0
            self.paired=False;self.ready=False;self.next_wave=self.t+.62;self.next_disk=self.t+.333
        dt=1/(c.aps*3.3*.65)
        if not self.pay(49.28*dt*c.mana_cost_factor,dt):
            self.end_channel();return False
        for i in self.live():
            for _ in range(2):self.contact_hit(i,.56*self.hand_damage(),"cyclone")
        if self.t<=self.empower_end+1e-9:
            # Emit at each due interval, one conservative equivalent hand or
            # two independent hits in sensitivity case; overlap not guaranteed.
            while self.next_disk<=self.t+1e-9:
                self.create_disk(.31,1.2,.9);self.next_disk+=.333
            while self.next_wave<=self.t+1e-9:
                for i in self.live():
                    for _ in range(c.extra_hands):
                        if self.rng.random()<c.wave_overlap:self.contact_hit(i,2.18*self.hand_damage(),"bloodwave",bleed_mag=1)
                self.next_wave+=.62
        return True
    def perforate(self):
        c=self.c
        if not self.ready:return False
        dt=1/(c.aps*1.3*.85)
        if not self.pay(29*c.mana_cost_factor*(1.2 if c.open_wound else 1),dt):return False
        self.ready=False;paired=self.paired;self.paired=False
        scale=1.2 if c.quality==20 else 1
        for i in self.live():
            for _ in range(2):self.contact_hit(i,1.4*.8*scale*self.hand_damage(),"perforate")
        for tick in range(c.drill_ticks):
            if self.t+.15>c.duration:break
            self.advance(.15)
            for i in self.live():
                before=self.hits
                for _ in range(c.drill_hands):self.contact_hit(i,.5*.8*scale*self.hand_damage(),"drill",bleed_mag=5,wound=c.open_wound)
                if paired and tick==0 and self.hits>before:
                    for _ in range(c.extra_hands):self.contact_hit(i,2.65*.8*scale*self.hand_damage(),"nova",bleed_mag=1,wound=c.open_wound)
                    # one disk per target first drill contact; actual geometry varies
                    self.create_disk(1.56*.8*scale,.4,.7)
        return True
    def haemorrhage(self):
        c=self.c
        # Full three-strike combo; 2,1,2 hand contact assumption (last two
        # fixed from data except middle one). Ready variant not used here.
        if self.mana<30*c.mana_cost_factor:return False
        if self.t+(2+1/.75)/(c.aps*1.25)>c.duration:return False
        self.mana-=30*c.mana_cost_factor;self.mana_spent+=30*c.mana_cost_factor
        self.rupture_uses+=1
        for j,hands in enumerate((2,1,2)):
            self.advance(1/(c.aps*1.25*(.75 if j==2 else 1)))
            for i in self.live():
                for _ in range(hands):
                    if self.hp[i]<=0:break
                    was_bleed=bool(self.bl[i]);h=self.hits
                    raw=.81*.8*self.hand_damage()
                    self.contact_hit(i,raw,"haem")
                    if self.hits>h and self.hp[i]>0 and was_bleed:
                        self.rupture_one(i,raw*(4 if j==2 else 2)*self.wound_factor(i,self.t))
                        self.contact_hit(i,.47*.8*self.hand_damage(),"haem_explosion")
        return True
    def run(self):
        c=self.c
        while self.t<c.duration-1e-8:
            if self.target() is None:
                self.end_channel();self.packs+=1;self.advance(c.pack_travel);self.new_pack();continue
            if self.set=="green" and c.source=="green_swap":self.swap("damage")
            if c.use_sandblast and self.glory>=100-1e-6 and self.t>=self.sand_end and self.mana>=60 and self.sandblast():continue
            if c.family=="cyclone":
                expired=self.t>=self.empower_end and not self.paired
                if expired:
                    if self.frenzy and self.gladiator():continue
                    if not self.frenzy and c.source.startswith("green") and self.mana>=69 and self.engage():continue
                    if not self.frenzy and c.source=="mark" and self.t>=self.mark_cd and self.mana>=79 and self.mark():continue
                if self.cyclone():continue
            elif c.family=="bleed":
                i=self.target()
                if c.rupture and not self.ready and max((b.rate*(b.end-self.t) for b in self.bl[i]),default=0)>200 and self.haemorrhage():continue
                if self.ready and self.perforate():continue
                if not self.frenzy and c.source.startswith("green") and self.mana>=69 and self.engage():continue
                if not self.frenzy and c.source=="mark" and self.t>=self.mark_cd and self.mana>=79 and self.mark():continue
                if self.gladiator():continue
            self.end_channel()
            if self.filler():continue
            self.advance(c.duration-self.t)
        return dict(normalized_dps=self.dmg/c.duration,kills_per_min=self.kills*60/c.duration,
          bleed_dps=self.bleed_dmg/c.duration,rupture_dps=self.rupture_dmg/c.duration,
          herald_dps=self.herald_dmg/c.duration,sand_dps=self.sand_dmg/c.duration,
          cyclone_dps=self.cyclone_dmg/c.duration,stance_uses=self.stance_uses,
          stance_spends=self.stance_spends,sand_uses=self.sand_uses,rupture_uses=self.rupture_uses,
          sand_uptime=self.sand_time/c.duration,enhanced_uptime=self.enhanced_time/c.duration,cyclone_uptime=self.cyclone_time/c.duration,
          bleed_applied=self.bleed_applied,mana_per_sec=self.mana_spent/c.duration,
          generated=self.generated,spent=self.spent,expired=self.expired,wasted=self.wasted,remaining=self.frenzy,swaps=self.swaps,
          max_spirit=30*(c.use_herald+(c.source=="combat")),disk_count=self.disk_count)

def average(c,seeds=8):
    rows=[StanceSim(c,i).run() for i in range(seeds)]
    return {k:round(statistics.mean(r[k] for r in rows),4) for k in rows[0]}

def run():
    rows=[]
    for role,source,mana,coverage,overlap in product(("boss","map"),("none","mark","green_swap"),(30,60,120),(.75,1.),(.25,.75)):
        for f,herald,rupture,sand in (("cyclone",False,False,False),("cyclone",True,False,False),
                                     ("cyclone",True,False,True),("bleed",True,False,False),("bleed",True,True,False)):
            c=StanceConfig(family=f,role=role,source=source,mana_recovery=mana,contact=coverage,sand_overlap=overlap,wave_overlap=overlap,
              use_herald=herald,rupture=rupture,use_sandblast=sand,aoe_targets=1 if role=="boss" else 3)
            rows.append({"config":asdict(c),"result":average(c)})
    sensitivity=[]
    for role,aggr,wound,rupture,drill,hands in product(("boss","map"),(False,True),(False,True),(False,True),(2,6),(1,2)):
        c=StanceConfig(family="bleed",role=role,aggravated=aggr,open_wound=wound,rupture=rupture,
          drill_ticks=drill,drill_hands=hands,use_herald=True,aoe_targets=1 if role=="boss" else 3)
        sensitivity.append({"config":asdict(c),"result":average(c)})
    for role,overlap,hands,sand,mana in product(("boss","map"),(0.,.5,1.),(1,2),(False,True),(60,120)):
        c=StanceConfig(role=role,sand_overlap=overlap,wave_overlap=overlap,extra_hands=hands,use_sandblast=sand,
          use_herald=True,mana_recovery=mana,aoe_targets=1 if role=="boss" else 3)
        sensitivity.append({"config":asdict(c),"result":average(c)})
    controls=[{"config":asdict(c),"result":old_average(c,8)} for c in (
        Config(family="evis",source="green_swap",role=role,aoe_targets=1 if role=="boss" else 3) for role in ("boss","map"))]
    d={"scope":"normalized partial mechanics; no global build rank","rows":rows,"sensitivity":sensitivity,"controls":controls,"seeds":8}
    (ROOT/"dual_sword_stances_DEV0.21.json").write_text(json.dumps(d,indent=2)+"\n")
    print("Rows",len(rows),"sensitivity",len(sensitivity),"controls",len(controls),"runs",8*(len(rows)+len(sensitivity)+len(controls)))
    for r in rows:
        c,z=r["config"],r["result"]
        if c["mana_recovery"]==60 and c["contact"]==1 and c["sand_overlap"]==.75 and c["source"]=="green_swap":
            print(c["role"],c["family"],c["use_herald"],c["use_sandblast"],c["rupture"],z["normalized_dps"],z["kills_per_min"],z["sand_uptime"])
if __name__=="__main__":run()
