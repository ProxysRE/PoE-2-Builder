"""Finite link/Spirit ablations extending DEV0.25 (not real PoB DPS).
Costs, support family and source gating are explicit. Lunar cold uses existing
elemental resistance proxy. No unverified proc chains on generated beams.
"""
from dataclasses import dataclass,asdict
from itertools import product
from pathlib import Path
import json,statistics,heapq
from dev25_sources import MultiConfig,MultiSim,make
ROOT=Path(__file__).parent
@dataclass(frozen=True)
class LinkConfig(MultiConfig):
    eternal_mark:bool=False
    mark_cdr:bool=False
    blood_cdr:bool=False
    lunar:bool=False
    rage_link:bool=False
    eternal_rage:bool=False
    attrition:bool=False
    clarity:bool=False
    deadly_herald:bool=False
    rigwald:bool=False
    main_set:int=2
    def reservation(self):
        return 30*(self.use_herald+("pin" in self.sources)+self.attrition)+20*(self.clarity+self.deadly_herald)+100*self.eternal_rage
    def __post_init__(self):
        super().__post_init__()
        if self.reservation()>self.spirit_budget:raise ValueError("Spirit exceeded")
        if self.clarity and not (self.use_herald or "pin" in self.sources or self.attrition or self.eternal_rage):raise ValueError("no Clarity host")
        if self.deadly_herald and not self.use_herald:raise ValueError("no Herald")
        if (self.eternal_mark or self.mark_cdr or self.lunar) and "mark" not in self.sources:raise ValueError("no Mark host")
        if self.blood_cdr and "blood" not in self.sources:raise ValueError("no Blood Rage")
        if self.rigwald and (self.main_set not in (1,2) or "rapid" in self.evis_links or "bloodlust" in self.evis_links):raise ValueError("Rigwald needs actual slot")
        # Mark: Efficiency, Profusion, Eternal, CDR, Lunar = 5 at most.
class LinkSim(MultiSim):
    def __init__(self,c,seed):
        self.mark_extra=0;self.mark_procs=0;self.moon_ready=False;self.moon_cd=0.;self.moons=0
        self.lunar_dmg=0.;self.spirit_reserved=c.reservation()
        super().__init__(c,seed)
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
            self._clock(nxt)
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
    def _clock(self,t):
        old=self.t
        if self.c.eternal_rage:self.rage_decay=float("inf")
        super()._clock(t)
        if self.c.eternal_rage:self.rage=min(30,self.rage+5*(t-old))
        # Base mana recovery contains 30 external recovery; Clarity boosts only regen.
        if self.c.clarity:self.mana=min(self.c.mana_max,self.mana+.5*self.c.regen_base*(t-old))
    def mark(self):
        c=self.c;self.end_channel()
        cost=79*.6*(1.2 if c.profusion else 1)*(1.1 if c.eternal_mark else 1)*(1.3 if c.mark_cdr else 1)/(1+(self.fs("eff")+self.fs("mark_eff"))/100)
        if not self.pay(cost,.5):return False
        self.action_count+=1;self.mark_uses+=1;self.mark_target=self.target();self.mark_end=self.t+8;self.mark_cd=self.t+6/(1+.4*c.mark_cdr);self.mark_extra=int(c.eternal_mark)
        return True
    def gain(self,n,source=None):
        old=self.frenzy
        super().gain(n,source)
        if self.c.lunar and (source is None or source=="mark") and self.frenzy>old:self.moon_ready=True
    def blood(self):
        if not super().blood():return False
        # Apply multipliers to life as well; DEV0.25 omitted Profusion here.
        self.life_spent+=33*((1.2 if self.c.profusion else 1)*(1.3 if self.c.blood_cdr else 1)-1)
        if self.c.blood_cdr:self.blood_cd=self.t+8/1.4
        return True
    def speed(self,skill):
        v=super().speed(skill)
        if self.c.rigwald and skill=="evis":v+=self.c.aps*(.30 if self.c.main_set==1 else -.10)
        if self.c.rage_link and skill=="cyclone" and self.rage<30:v+=self.c.aps*.1
        return max(.1,v)
    def contact_hit(self,i,raw,kind,wind=True,bleed_mag=0.,wound=False):
        if i is None or self.hp[i]<=0:return False
        c=self.c;mark=self.mark_target==i and self.mark_end>self.t
        end=self.mark_end;old=self.hits;moon=self.moon_ready
        if c.rigwald and kind=="evis":raw*=.85 if c.main_set==1 else 1.30
        result=super().contact_hit(i,raw,kind,wind,bleed_mag,wound)
        if self.hits==old:return result
        if mark and self.mark_end==0:
            self.mark_procs+=1
            if self.mark_extra and self.hp[i]>0:
                self.mark_target=i;self.mark_end=end;self.mark_extra-=1
        if c.rage_link and kind in ("slash","cyclone") and self.t>=self.rage_gain_cd:
            self.rage=min(30,self.rage+5);self.rage_gain_cd=self.t+.5;self.rage_decay=self.t+4.2
        # Single proc on next eligible landed weapon attack (not every contact).
        if moon and self.t>=self.moon_cd and kind not in ("disk","sandblast","bloodwave"):
            self.moon_ready=False;self.moon_cd=self.t+2;self.moons+=1
            before=self.dmg
            for j in self.live()[:6]:
                # 217% base, one equivalent weapon. No additional cold ailment
                # or further charge credit. Conservative no attack scaling.
                self.deal(j,2.17*self.hand_damage(),"lightning")
            self.lunar_dmg+=self.dmg-before
        return result
    def deal(self,i,raw,kind):
        if self.c.attrition and self.c.role=="boss" and kind not in ("bleed","rupture"):
            raw*=1+min(.59,.005*self.t) # presence assumed throughout; no cull on immortal boss
        if self.c.deadly_herald and kind=="herald":raw+=133.5*.30 # unscalable blood loss unaffected
        return super().deal(i,raw,kind)
    def run(self):
        z=super().run();z.update(spirit=self.spirit_reserved,mark_procs=self.mark_procs,moon_procs=self.moons,lunar_dps=self.lunar_dmg/self.c.duration)
        return z

def config(p,role,ss,**kwargs):
    c=make(p,role,ss)
    d=asdict(c);d.update(kwargs)
    if d.get("rage_link"):d["cyclone_links"]=tuple(x for x in d["cyclone_links"] if x!="rapid")
    if d.get("rigwald"):
        d["evis_links"]=tuple(x for x in d["evis_links"] if x not in ("bloodlust","rapid"))
    if d.get("eternal_rage"):d["use_herald"]=False
    return LinkConfig(**d)
def avg(c,seeds=4):
    a=[LinkSim(c,s).run() for s in range(seeds)]
    return {k:round(statistics.mean(z[k] for z in a),4) for k in a[0]}
def run():
    pp=[p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"] in ("Ranger","Huntress") and p["layout"]=="normal"]
    rows=[]
    for p,role,ss in product(pp,("boss","map"),(("mark",),("mark","blood"),("mark","blood","jewel"),("mark","blood","pin"),("green","mark"),("jewel",),("blood",))):
        for em,cd,lu,rg in product((False,True),repeat=4):
            if (em or cd or lu) and "mark" not in ss:continue
            for aura in ("base","attrition","clarity","deadly","rage","attrition_clarity"):
                if aura not in ("base","attrition") and (em,cd,lu) not in ((False,False,False),(True,True,True)):continue
                if aura=="rage" and (("pin" in ss) or "blood" not in ss):continue
                if aura=="attrition" and role=="map":continue
                if aura=="attrition_clarity" and role=="map":continue
                kw=dict(eternal_mark=em,mark_cdr=cd,blood_cdr=cd and "blood" in ss,lunar=lu,rage_link=rg,
                        attrition=aura in ("attrition","attrition_clarity"),clarity=aura in ("clarity","attrition_clarity"),
                        deadly_herald=aura=="deadly",eternal_rage=aura=="rage")
                try:c=config(p,role,ss,**kw)
                except ValueError:continue
                rows.append(dict(asc=c.asc,role=role,sources=ss,tag=aura,settings=kw,seeds=4,result=avg(c)))
        # Isolate Rigwald's Lineage: swap one damage support for it.
        for setid in (1,2):
            c=config(p,role,ss,rigwald=True,main_set=setid)
            rows.append(dict(asc=c.asc,role=role,sources=ss,tag="rigwald",settings={"main_set":setid},seeds=4,result=avg(c)))
    (ROOT/"support_sim_DEV0.26.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("ROWS",len(rows),"RUNS",4*len(rows))
    for asc,role in product(("Amazon","Deadeye"),("boss","map")):
        rr=[r for r in rows if r["asc"]==asc and r["role"]==role]
        key="dps" if role=="boss" else "kpm"
        for a in (rr,[x for x in rr if "green" not in x["sources"]]):
            x=max(a,key=lambda v:v["result"][key]);print(asc,role,x["sources"],x["tag"],x["settings"],x["result"][key])
if __name__=="__main__":run()
