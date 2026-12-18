"""Finite resource experiment for dagger poison/Impale/BV. NOT real character DPS.
Nominal raw throughput matches DEV0.28. No complete tree or item budget yet.
1.0 poison lasts 4s; spectral impale unscalable, no double scaling.
"""
from dataclasses import dataclass,asdict,replace
from collections import Counter
import math,random,statistics,json,itertools
from pathlib import Path
import mode_math as mm
ROOT=Path(__file__).parent
_,DATA=mm.read_data()
def gem(id,mode=1,lvl=20):
    return mm.evaluate(DATA[id],mode,lvl,20)['fields']['baseMultiplier']
@dataclass(frozen=True)
class Config:
    family:str='vortex'
    asc:str='neutral'
    generator:str='knives'
    level:int=20
    duration:float=30
    raw:float=152.061625
    aps:float=2.
    inc:float=4. # generic increased damage (scenario, not a tree)
    speed:float=.80
    poison_inc:float=1.
    impale_inc:float=.5
    poison_duration:float=4.
    poison_fast:float=0.
    impale_cap:int=20
    poison_cap:int=3 # synthetic passive budget, separate from Viper Strike local cap
    contact:float=.8
    projectile_overlap:float=.35
    orbit_contact:float=.65
    extra_extract:float=.55 # scenario for attainable nodes; tree route not solved
    durability:bool=True
    excision:bool=True
    deadly:bool=True
    swift:bool=True
    spectral_combo:bool=True # whether spectral AND poisoned enhancement on same blade
    quality_extract:float=.30 # text quality bonus missing in pinned numeric snapshot; sensitivity
    mana_recovery:float=160.
    threshold:float=200000. # illustration, not T15 measured
    target_armour:float=9000.
    chaos_res:float=.30
    impale_expiry:float=8. # assumption; sensitivity needed
    swarm:bool=False # 30 Spirit; no player damage modifiers on minion
    swarm_hits:float=2. # assumed landed minion hits/s, NOT gem attack rate
    bite_impale:bool=False # Impale support, occupies one socket
    bite_poison:bool=False # Poison III, 60% chance on direct hit
    target_blades:int=5
    arm:bool=False # Maligaro's Perfection from Infiltrator, not purchased
    instilled:bool=False # Instilled Venom anoint (one slot)
    despair:float=0. # effective resistance reduction, explicit boss scenario
    serpent_impale:bool=False # sensitivity only: support propagates to serpent
    swarm_impale:bool=False
    def __post_init__(self):
        if self.family not in ('strike','vortex','impale'):raise ValueError('family')
        if self.asc not in ('neutral','Pathfinder','Infiltrator'):raise ValueError('asc')
        if min(self.duration,self.threshold)<=0 or not 0<=self.projectile_overlap<=1:raise ValueError('scenario')
        if self.arm and self.asc!='Infiltrator':raise ValueError('arm requires Infiltrator')
        if self.swarm_impale and not self.swarm:raise ValueError('spirit source required')

class Sim:
    def __init__(self,c,seed):
        self.c=c;self.rng=random.Random(seed);self.t=0.;self.mana=600.
        self.imp=[];self.reg=[];self.nec=[];self.wounds=[];self.blades=[]
        self.wither=[];self.curse_from=1e9;self.curse_until=0.;self.curse_next=0.
        self.last_blade=-100.;self.shroud_next=0.;self.stealth=False;self.chan=False
        self.stat=Counter();self.dmg=Counter();self.globals=1+c.inc
        self.poison_duration=c.poison_duration*(.5 if c.asc=='Pathfinder' else 1.)/(1+c.poison_fast)
        self.poison_cap=c.poison_cap*(2 if c.asc=='Pathfinder' else 1)
        self.spectral=c.asc=='Infiltrator';self.impale_mult=1+c.impale_inc+(.30 if self.spectral else 0)
        self.swarm_next=.5;self.mana_used=0.;self.max_nec=0;self.peak_blades=0
        self.co={k:gem(i,m,c.level) for k,i,m in [('ek','EtherealKnivesPlayer',1),('spectral','EtherealKnivesPlayer',2),('wb','WhirlingBladesPlayer',1),('strike','ViperStrikePlayer',1),('bite','VipersBitePlayer',1),('serpent','VipersBitePlayer',2),('bv','BladeVortexPlayer',1)]}
    def resistance(self):return self.c.chaos_res-(self.c.despair if self.curse_from<=self.t<self.curse_until else 0)
    def withering(self):
        if self.c.instilled and self.rng.random()<min(1.,.10*len(self.nec)):
            self.wither=(self.wither+[self.t+4])[-10:]
    def hit(self,phys,chaos,kind):
        a=self.c.target_armour
        self.dmg[kind]+=phys*(1-min(.9,a/(a+10*phys)))+chaos*(1-self.resistance()) if phys else chaos*(1-self.resistance())
    def poison(self,raw,mag,kind,nec=False,duration=None):
        d=self.poison_duration if duration is None else duration
        p=(raw*.2*mag*(1+self.c.poison_inc)*(1+self.c.poison_fast),self.t+d,d,kind)
        (self.nec if nec else self.reg).append(p)
        self.stat['poison_added']+=1
        self.max_nec=max(self.max_nec,len(self.nec))
    def active_poison(self):
        # Only strongest currently effective ordinary poisons convert; do not
        # harvest suppressed instances. Viper Strike's extra local stack.
        base=sorted(self.reg,reverse=True)[:self.poison_cap]
        extra=[x for x in self.reg if x[3]=='strike']
        # choose one remaining instance from Viper Strike only, when available.
        for p in base:
            if p in extra:extra.remove(p)
        return base+sorted(extra,reverse=True)[:1]
    def convert(self):
        a=self.active_poison()
        self.nec.extend((v,self.t+d,d,k) for v,_,d,k in a)
        self.reg.clear() # conservative: suppressed weaker poisons not harvested
        self.stat['converted']+=len(a);self.max_nec=max(self.max_nec,len(self.nec))
        return sum(v*d for v,_,d,_ in a)
    def add_imp(self,raw,spectral=False):
        self.imp.append((raw*.30*self.impale_mult,self.t+self.c.impale_expiry,spectral or self.spectral))
        self.stat['impale_added']+=1
        if len(self.imp)>self.c.impale_cap:
            self.imp.sort(reverse=True);self.imp.pop();self.stat['impale_overflow']+=1
    def extraction(self,n):
        n=min(len(self.imp),n);self.imp.sort(reverse=True)
        a=self.imp[:n];del self.imp[:n]
        poisoned=bool(self.reg or self.nec)
        for val,_,spec in a:
            if spec:self.hit(0,val*1.6,'impale')
            else:
                self.hit(val,0,'impale')
                if poisoned:self.hit(.2*val,0,'impale_explosion')
            if poisoned and not spec:self.wounds.append(self.t+8) # no spectral double dip claimed
        self.wounds=self.wounds[-20:]
        self.stat['impale_extracted']+=n
        return a
    def landed(self,p=None):return self.rng.random()<(self.c.contact if p is None else p)
    def get_raw(self,coef,m=1):return self.c.raw*self.globals*coef*m
    def regular_hit(self,raw,kind,mag=0,nec=False):
        if not self.landed():return
        self.hit(raw,0,kind)
        # no independent multiplier on stored Impale; extraction can't occur
        # on Impale-inflicting hits.
        can_impale=(kind=='bite' and self.c.bite_impale) or (kind=='serpent' and self.c.bite_impale and self.c.serpent_impale)
        if can_impale:self.add_imp(raw)
        elif self.imp:self.extraction(1+int(self.c.arm))
        if kind=='bite' and self.c.bite_poison and self.rng.random()<.6:self.poison(raw,1.2,'bite')
        if mag:self.poison(raw,mag,kind,nec)
        self.withering()
    def blade_hit(self,b):
        raw,chaos,hits,poisoned=b
        self.hit(raw,chaos,'vortex_hit')
        if poisoned:
            mag=6*(2 if self.c.deadly else 1)*(1.3 if self.c.swift else 1)
            self.poison(raw+chaos,mag,'vortex',duration=self.poison_duration*(.9 if self.c.swift else 1))
        self.stat['blade_hits']+=1;self.withering()
    def advance(self,dt):
        end=min(self.c.duration,self.t+dt)
        while self.t<end-1e-8:
            h=min(.10,end-self.t);self.t+=h
            self.mana=min(600,self.mana+self.c.mana_recovery*h)
            self.reg=[x for x in self.reg if x[1]>self.t];self.nec=[x for x in self.nec if x[1]>self.t]
            a=self.active_poison();buff=(1+.02*len(self.wounds))*(1+.05*len(self.wither))
            self.dmg['normal_poison']+=sum(x[0] for x in a)*buff*(1-self.resistance())*h
            self.dmg['necrotic_poison']+=sum(x[0] for x in self.nec)*buff*(1-self.resistance())*h
            self.wounds=[x for x in self.wounds if x>self.t];self.wither=[x for x in self.wither if x>self.t]
            imp0=len(self.imp);self.imp=[x for x in self.imp if x[1]>self.t];self.stat['impale_expired']+=imp0-len(self.imp)
            if self.t-self.last_blade>30:self.blades.clear()
            for b in self.blades:
                # 540 degrees/s = 1.5 rotations/s. One contact opportunity
                # per rotation on one boss, explicit geometry sensitivity.
                if self.rng.random()<1.5*self.c.orbit_contact*h:
                    self.blade_hit(b);b[2]-=1
            self.blades=[b for b in self.blades if b[2]>0]
            if self.c.swarm and self.t>=self.swarm_next:
                self.swarm_next=self.t+1/self.c.swarm_hits
                # minion poison used as enablement only, deliberately tiny
                # raw hit proxy; no player damage, spectral, or poison scaling.
                d=50.
                self.hit(d,0,'swarm')
                self.reg.append((d*.2,self.t+4,4,'swarm'))
                if self.c.swarm_impale:
                    self.imp.append((d*.3,self.t+self.c.impale_expiry,False));self.stat['impale_added']+=1
                    if len(self.imp)>self.c.impale_cap:
                        self.imp.sort(reverse=True);self.imp.pop();self.stat['impale_overflow']+=1
    def action(self,k):
        c=self.c;rate=c.aps*(1+c.speed);self.stat[k]+=1
        if k=='curse':dt=1.1;cost=178*.6
        elif k=='shroud':
            dt=1/(rate*.8);cost=81*.6
        elif k in ('knives','whirling'):
            dt=1/(rate*.75) if k=='knives' else 1/rate+.6
            cost=(35 if k=='knives' else 71)*1.2*.6
        elif k=='strike':dt=1/(rate*.85);cost=40*.6
        elif k=='bite':dt=1/(rate*.7);cost=63*.6*(1.2 if c.bite_impale else 1)*(1.2 if c.bite_poison else 1)
        elif k=='extract':
            tick=1/(rate*2*1.3);dt=tick+(0 if self.chan else tick*2.50)
            cost=27.23*dt*(1+c.speed)*1.3*(1.1 if c.excision else 1)*.6
        else:self.advance(.1);self.chan=False;return
        if self.mana<cost or self.t+dt>c.duration:
            self.advance(.1);self.chan=False;return
        self.mana-=cost;self.mana_used+=cost
        self.advance(dt)
        self.chan=k=='extract'
        if k=='curse':
            self.curse_from=self.t+1.5;self.curse_until=self.curse_from+9;self.curse_next=self.t+9
        elif k=='shroud':
            self.shroud_next=self.t+9/1.2;self.stealth=True
        elif k in ('knives','whirling'):
            spectral=k=='knives' and self.stealth
            count=math.floor((15 if k=='knives' else 25)*1.35)
            # Impale normal mode does hit; spectral projectile doesn't hit.
            for _ in range(count):
                if not self.landed(c.projectile_overlap):continue
                raw=self.get_raw(self.co['spectral' if spectral else 'ek' if k=='knives' else 'wb'])
                if not spectral:self.hit(raw,0,'generator')
                self.add_imp(raw*(1 if spectral else 2.5 if k=='knives' else 4),spectral)
            if not spectral:self.stealth=False
        elif k=='strike':
            for _ in range(2):self.regular_hit(self.get_raw(self.co['strike'],.7),'strike',2.7*(1.4 if c.deadly else 1))
            self.stealth=False
        elif k=='bite':
            # convert once per action, only the poisons that actually affect target.
            # Serpent threshold uses total predicted converted damage, not life removed.
            if self.landed():
                converted=self.convert()
                for _ in range(2):self.regular_hit(self.get_raw(self.co['bite'],.65),'bite')
                if converted>=.1*c.threshold:
                    self.stat['serpents']+=1
                    for _ in range(4):self.regular_hit(self.get_raw(self.co['serpent'],.65),'serpent',1.7,True)
            self.stealth=False
        elif k=='extract':
            if not self.imp or not self.landed():return
            poisoned=bool(self.reg or self.nec)
            n=1+int(c.excision)+int(c.arm)+int(c.extra_extract)+int(self.rng.random()<c.extra_extract%1)
            a=self.extraction(n)
            if not a:return
            self.hit(self.get_raw(self.co['bv']),0,'extraction_hit')
            spec=any(x[2] for x in a)
            if spec and poisoned and not c.spectral_combo: spec=False
            raw=self.get_raw(self.co['bv'],1+(1+c.quality_extract)*(len(a)-1))
            if c.deadly:raw*=.7
            self.blades.append([raw,raw*.5*spec,10+3*c.durability,poisoned]);self.blades=self.blades[-50:]
            self.stat['blades_created']+=1;self.peak_blades=max(self.peak_blades,len(self.blades));self.last_blade=self.t
            self.stealth=False
    def run(self):
        c=self.c
        while self.t<c.duration-1e-8:
            if c.despair and self.t>=self.curse_next and self.mana>=178*.6:k='curse'
            elif c.family=='strike':
                k='bite' if len(self.active_poison())>=2 else 'strike'
            elif c.family=='impale':
                k='bite' if len(self.imp)>=6 and self.reg else 'strike' if not self.reg else c.generator
            else:
                if not (self.reg or self.nec):k='strike'
                elif c.bite_impale and len(self.blades)<c.target_blades and len(self.imp)>=2+int(c.excision): k='extract'
                elif c.bite_impale: k='bite'
                elif len(self.blades)<3 and len(self.imp)<(2+int(c.excision)):
                    k='shroud' if c.generator=='knives' and not self.spectral and not self.stealth and self.t>=self.shroud_next else c.generator
                elif self.imp and len(self.blades)<5:k='extract'
                elif self.active_poison() and (len(self.active_poison())>=self.poison_cap or len(self.blades)>=3):k='bite'
                elif len(self.imp)<6:k=c.generator
                elif len(self.blades)<10:k='extract'
                else:k='bite' if self.reg else 'strike'
            self.action(k)
        assert self.stat['impale_added']==self.stat['impale_extracted']+self.stat['impale_overflow']+self.stat['impale_expired']+len(self.imp)
        return dict(dps=sum(self.dmg.values())/c.duration,**{k:v/c.duration for k,v in self.dmg.items()},
                    blade_gen=self.stat['blades_created'],blade_hits=self.stat['blade_hits'],peak_blades=self.peak_blades,
                    nec_peak=self.max_nec,converted=self.stat['converted'],serpents=self.stat['serpents'],
                    mana=self.mana_used/c.duration,impale_extracted=self.stat['impale_extracted'])
def avg(c,seeds=3):
    a=[Sim(c,s).run() for s in range(seeds)];return {k:round(statistics.mean(z.get(k,0) for z in a),3) for k in set().union(*a)}
def run():
    rows=[]
    for asc,fam,gen,overlap,orbit,extract,swarm in itertools.product(('neutral','Pathfinder','Infiltrator'),('strike','vortex','impale'),('knives','whirling'),(.20,.35,.60),(.4,.8),(0.,.55,1.1),(False,True)):
        if fam=='strike' and (gen!='knives' or overlap!=.35 or orbit!=.8 or extract!=0 or swarm):continue
        if fam=='impale' and (orbit!=.8 or extract!=0 or swarm):continue
        c=Config(asc=asc,family=fam,generator=gen,projectile_overlap=overlap,orbit_contact=orbit,extra_extract=extract,swarm=swarm,swarm_impale=swarm)
        rows.append(dict(config=asdict(c),result=avg(c)))
    for asc,swarm,extra,bp,target,serp,contact in itertools.product(('neutral','Pathfinder','Infiltrator'),(False,True),(.55,1.1),(False,True),(3,6,12),(False,True),(.65,1.)):
        c=Config(asc=asc,bite_impale=True,bite_poison=bp,swarm=swarm,swarm_impale=swarm,extra_extract=extra,target_blades=target,serpent_impale=serp,contact=contact)
        rows.append(dict(config=asdict(c),result=avg(c)))
    rows.sort(key=lambda x:x['result']['dps'],reverse=True)
    (ROOT/'dagger_cycles_DEV0.29.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
    print('CONFIGS',len(rows),'RUNS',len(rows)*3)
    for x in rows[:8]:print(x['config']['asc'],x['config']['family'],x['config']['generator'],x['config']['projectile_overlap'],x['config']['orbit_contact'],x['config']['extra_extract'],x['config']['swarm'],x['result'])
    # Matched conservative scenario; intentional tests without spectral/poison combined
    # and without optional swarm support.
    for asc in ('neutral','Pathfinder','Infiltrator'):
        for family in ('strike','vortex','impale'):
            c=Config(asc=asc,family=family)
            print('BASE',asc,family,avg(c,8))
    for asc,swarm,serp in itertools.product(('neutral','Pathfinder','Infiltrator'),(False,True),(False,True)):
        c=Config(asc=asc,bite_impale=True,bite_poison=True,swarm=swarm,swarm_impale=swarm,serpent_impale=serp)
        print('BITE',asc,swarm,serp,avg(c,8))
    for combo,support,dur in itertools.product((False,True),(False,True),(False,True)):
        c=Config(asc='Infiltrator',spectral_combo=combo,excision=support,durability=dur)
        print('ABLATION',combo,support,dur,avg(c,8))
if __name__=='__main__':run()
