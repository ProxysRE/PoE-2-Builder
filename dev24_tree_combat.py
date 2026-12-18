"""Re-run the finite encounter using graph-allocated passive stats, not fake tree multipliers.
Tree role changes between encounters; utility set changes during the encounter.
"""
from dataclasses import dataclass,asdict
from itertools import product
from pathlib import Path
import json,statistics
from dev23_ascendancies import AscConfig,AscSim,HybridSim,LOAD,ROUTES,RED,GREEN,BLUE
from dev24_sword_tree import class_tree,parse_node
ROOT=Path(__file__).parent

@dataclass(frozen=True)
class TreeConfig(AscConfig):
    tree:dict=None
    aux_tree:dict=None
    # weapon crit + generic gear crit increase is an input, not a crafted item.
    weapon_crit:float=.08
    gear_inc_crit:float=.50
    gear_inc_damage:float=.25
    gear_inc_speed:float=.15
    regen_base:float=30.
    external_recovery:float=30.
    boot_cap:int=0
    def cost(self,skill,base):
        f=self.tree or {}
        eff=f.get("eff",0)+(f.get("channel_eff",0) if skill=="cyclone" else 0)
        return super().cost(skill,base)*(1+f.get("mana_cost_inc",0)/100)/(1+eff/100)

class TreeSim(AscSim):
    def __init__(self,c,seed):
        self.last_spent=-100.;self.last_consumed=-100.;self.rage_gain_cd=0.
        self.rage_damage_samples=0;self.rage_samples=0;self.max_rage=0
        super().__init__(c,seed)
    def f(self):
        return (self.c.aux_tree or self.c.tree or {}) if self.set=="green" else (self.c.tree or {})
    def fs(self,k):return self.f().get(k,0.)
    def gain(self,n):
        if self.block_gain:return
        extra=min(1.,self.fs("extra_charge")/100+(.5 if self.c.asc=="Deadeye" else 0))
        actual=n+sum(self.rng.random()<extra for _ in range(n));self.generated+=actual
        n=min(actual,self.c.cap-self.frenzy);self.wasted+=actual-n;self.frenzy+=n
        if actual:self.charge_end=self.t+15*(1+self.fs("charge_duration")/100)
    def consume(self,preserve=None,double=None):
        before=self.spent
        p=min(1.,(preserve if preserve is not None else self.c.preserve)+self.fs("preserve")/100)
        n=super().consume(p,double)
        if n:self.last_consumed=self.t
        if self.spent>before:self.last_spent=self.t
        return n
    def speed(self,skill):
        c=self.c;inc=c.gear_inc_speed+self.fs("speed")/100+.2*("rapid" in self.links(skill))
        if self.t-self.last_consumed<8:inc+=self.fs("frenzy_speed")/100
        if c.asc=="Deadeye":inc+=.02*c.tailwind_stacks
        if c.asc=="Amazon" and self.weak():inc+=.4
        if c.asc=="Gemling Legionnaire":inc+=.06*len(set(self.links(skill))&GREEN)
        if c.asc=="Titan":inc+=.5*c.small_passive_speed
        return c.aps*(1+inc)
    def crit_chance(self,skill):
        c=self.c;inc=c.gear_inc_crit+self.fs("crit")/100
        if c.asc=="Gemling Legionnaire":inc+=.2*len(set(self.links(skill))&BLUE)
        p=c.weapon_crit*(1+inc)
        if c.asc=="Amazon":p+=.25*c.excess_hit_chance
        return min(1.,p)
    def contact_hit(self,i,raw,kind,wind=True,bleed_mag=0.,wound=False):
        if i is None or self.hp[i]<=0:return False
        c=self.c;skill=self.skill_for(kind)
        inc=c.gear_inc_damage+self.fs("inc")/100
        if self.t-self.last_consumed<8:inc+=self.fs("frenzy_inc")/100
        if self.bl[i]:inc+=self.fs("bleed_inc")/100
        if c.asc=="Titan":inc+=.5*c.small_passive_damage
        if c.asc=="Gemling Legionnaire":inc+=.2*len(set(self.links(skill))&RED)
        inc+=self.fs("rage_phys")/100*(self.rage//10)
        raw*=1+inc
        raw*=1+.01*self.rage
        if c.asc=="Assassin" and c.role=="boss":raw*=1.15
        if c.asc=="Amazon" and self.weak():raw*=1.25
        if c.asc=="Witchhunter":
            cap=.3*(c.boss_concentration_life if c.role=="boss" else c.pack_hp)
            elapsed=max(0,self.t-self.last_concentration_hit[i]-5)
            if elapsed>0:self.concentration[i]=min(cap,self.concentration[i]+cap*.1*elapsed)
            raw*=1+.4*(1-self.concentration[i]/cap)
        crit=self.rng.random()<self.crit_chance(skill)
        marked=self.mark_target==i and self.mark_end>self.t
        crit_bonus=self.fs("crit_bonus")/100
        if self.broken_until[i]>self.t:crit_bonus+=self.fs("broken_crit")/100
        if self.bl[i]:crit_bonus+=self.fs("bleed_crit")/100
        if c.role=="boss":crit_bonus+=self.fs("boss_crit")/100
        if crit:raw*=1+(c.crit_multiplier-1)*(1+crit_bonus+(.77+.15*(c.quality==20) if marked else 0))
        mark_end=self.mark_end
        if marked:self.mark_target=None
        h=self.hits
        result=HybridSim.contact_hit(self,i,raw,kind,wind,bleed_mag,wound)
        landed=self.hits>h
        if landed:
            self.rage_damage_samples+=self.rage;self.rage_samples+=1
            if crit:self.crit_hits+=1
            # Rage on melee hit: not automatically credited to ranged disks.
            if kind not in ("disk","sandblast","bloodwave") and self.t>=self.rage_gain_cd:
                gain=self.fs("rage_generic")+(self.fs("rage_on_hit") if self.t-self.last_spent<4 else 0)
                if gain>0:
                    self.rage=min(30,self.rage+gain);self.rage_cd=self.t+.5;self.rage_gain_cd=self.t+.5
                    self.rage_decay=self.t+4.2;self.max_rage=max(self.max_rage,self.rage)
        if marked:
            if landed and crit:self.mark_end=0;self.mark_target=None;self.gain(3 if c.role=="boss" else 1)
            elif self.hp[i]>0:self.mark_target=i;self.mark_end=mark_end
        return result
    def gladiator(self):
        self.end_channel();c=self.c;cost=c.cost("glad",62);dt=1/self.speed("glad")+.45+c.stance_hold
        if self.mana<cost or self.t+dt>c.duration:return False
        charged=self.frenzy>0
        if charged:
            self.last_consumed=self.t
            p=min(1.,self.fs("preserve")/100+.25*("perpetual" in c.glad_links))
            if self.rng.random()<p:self.gladiator_kept+=1
            else:
                self.frenzy-=1;self.spent+=1;self.stance_spends+=1;self.last_spent=self.t
        if not self.pay(cost,dt):return False
        self.action_count+=1;self.stance_uses+=1;self.ready=True;self.paired=charged
        for i in self.live():
            for _ in range(2):self.contact_hit(i,1.56*self.hand_damage(),"glad")
            if charged:self.contact_hit(i,2.45*self.hand_damage(),"glad_explosion",bleed_mag=1.1)
        if charged:
            self.origin="glad";self.create_disk(.47,1.4,.7,4 if c.quality==20 else 3);self.origin="none"
        return True
    def engage(self):
        self.end_channel();c=self.c
        if self.mana<69:return False # conservative inherited guard
        if c.source=="green_swap" and not self.swap("green"):return False
        cost=69*(1+self.fs("mana_cost_inc")/100)/(1+self.fs("eff")/100)
        if not self.pay(cost,1/self.speed("engage")):return False
        self.charge_actions+=1;i=self.target();h=self.hits
        for _ in range(2):self.contact_hit(i,1.87*.65*self.hand_damage(),"engage")
        if self.hits>h:self.gain(c.green_yield)
        if c.source=="green_swap":self.swap("damage")
        return True
    def mark(self):
        self.end_channel()
        # Efficiency II on utility Sniper's Mark; no cooldown support or free
        # source of charges beyond actual critical hit.
        cost=79*.6/(1+(self.fs("eff")+self.fs("mark_eff"))/100)
        if not self.pay(cost,.5):return False
        self.mark_uses+=1;self.mark_target=self.target();self.mark_end=self.t+8;self.mark_cd=self.t+6
        return True
    def run(self):
        z=super().run()
        z.update(avg_rage_at_hit=self.rage_damage_samples/max(1,self.rage_samples),max_rage=self.max_rage,
            crit_fraction=self.crit_hits/max(1,self.hits))
        return z

CLASS_ASC={"Ranger":"Deadeye","Huntress":"Amazon","Duelist":"neutral","Mercenary":"Witchhunter",
           "Warrior":"Warbringer","Shadow":"Assassin","Monk":"neutral","Druid":"neutral","Witch":"neutral","Sorceress":"neutral"}
def config(plan,role,hit,armour,boot_cap,regen,source=None):
    main=next(s for s in plan["sets"] if role in s["roles"])
    aux=next((s for s in plan["sets"] if "aux" in s["roles"]),main)
    f=main["features"];af=aux["features"];class_=plan["class_"];layout=plan["layout"]
    if source is None:source="mark" if layout in ("mark_split","witchhunter") else "green_swap"
    small={}
    if class_=="Warrior":
        _,nodes,_=class_tree(class_)
        for k in plan["common"]+main["ids"]:
            if not nodes[k]["notable"]:
                for a,v in parse_node(nodes[k]).items():small[a]=small.get(a,0)+v
    return TreeConfig(asc=CLASS_ASC[class_],family="prep" if role=="boss" else "cyclone",role=role,
        tree=f,aux_tree=af,rare_hit=hit,armour=armour,source=source,cap=3+int(f.get("cap",0))+boot_cap,
        boot_cap=boot_cap,pack_hp=2200,aoe_targets=1 if role=="boss" else 3,
        use_sandblast=role=="map",sand_overlap=.75,wave_overlap=.75,
        mana_max=(600+f.get("mana",0))*(1+f.get("mana_pct",0)/100),
        mana_recovery=regen*(1+f.get("regen",0)/100)+30.,regen_base=regen,
        small_passive_damage=small.get("inc",0)/100,small_passive_speed=small.get("speed",0)/100,**LOAD)
def avg(c,seeds=6):
    rows=[TreeSim(c,i).run() for i in range(seeds)]
    return {k:round(statistics.mean(z[k] for z in rows),4) for k in rows[0]}
def run():
    plans=json.loads((ROOT/"sword_trees_DEV0.24.json").read_text())
    rows=[]
    for p,role,boot,armour in product(plans,("boss","map"),(0,1),(3000.,9000.)):
        c=config(p,role,250.,armour,boot,30.)
        rows.append(dict(class_=p["class_"],layout=p["layout"],config=asdict(c),result=avg(c)))
    # Repeat Warrior optimised for Titan, replacing only class effect; legal
    # Titan tree still not specialised differently from Warbringer.
    from dataclasses import replace
    p=next(x for x in plans if x["class_"]=="Warrior")
    for role,boot,armour in product(("boss","map"),(0,1),(3000.,9000.)):
        c=replace(config(p,role,250.,armour,boot,30.),asc="Titan")
        rows.append(dict(class_=p["class_"],layout="Titan_partial",config=asdict(c),result=avg(c)))
    (ROOT/"tree_combat_DEV0.24.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("ROWS",len(rows),"RUNS",len(rows)*6)
    for r in rows:
        c=r["config"];z=r["result"]
        if c["armour"]==9000 and c["boot_cap"]==0:print(r["class_"],r["layout"],c["asc"],c["role"],z["normalized_dps"],z["kills_per_min"],z["avg_rage_at_hit"],z["mana_per_sec"])
if __name__=="__main__":run()
