"""DEV0.31 illustrative multi-enemy pack model and transfer to fresh boss.
No measured T15 monster HP, density, travel, or real pathing. Compare within scenarios.
"""
from dataclasses import dataclass,field,replace,asdict
import math,random,json,itertools,statistics
from collections import Counter
from dev30_dagger_automation import scenario,Trial,meanrun,ROOT
from dev29_dagger_cycles import gem
@dataclass(frozen=True)
class MapConfig:
    profile:str='auto' # auto / herald / swarmherald / strike / autoherald / all
    life:float=20000
    density:int=12
    gap:float=2
    coverage:float=.65
    orbit_opportunities:float=2 # max mean target contact opportunities per revolution
    packs:int=8
    rare_every:int=4
    whispers:bool=False
    cap_time:float=25.
    conservative:bool=False
    harvest_seconds:float=0. # after last pack only, no enhancement from corpses assumed
    @property
    def spirit(self):
        return {'auto':150,'herald':120,'swarmherald':60,'strike':60,'autoherald':150,'all':180}[self.profile]
@dataclass
class Poison:
    dps:float
    expiry:float
    duration:float
    lineage:int
@dataclass
class Mob:
    id:int
    x:float
    y:float
    hp:float
    rare:bool=False
    magic:bool=False
    regular:list=field(default_factory=list)
    nec:list=field(default_factory=list)
    imp:list=field(default_factory=list)
    bleed:float=0.
    bleed_until:float=0.
    bloodloss:float=0.
    linked:bool=False
    dead:bool=False
class MapRun:
    def __init__(self,m,seed):
        self.m=m;self.r=random.Random(seed);self.seed=seed
        self.c=scenario(automation={'auto':'both','herald':'manifest','swarmherald':'swarm','strike':'none','autoherald':'both','all':'both'}[m.profile],
                        support_profile='rage',arm_applies=not m.conservative,spectral_combo=not m.conservative,
                        manifest_rate=.4 if m.conservative else 1.,rep_cost=47,ward_floor=100,group_threshold=3)
        self.a=Trial(self.c,seed+10000) # blade raw formulas & resource accounting reused, not single-target actions
        self.t=0.;self.mobs=[];self.next_id=0;self.lineage=0;self.visited={};self.kills=0;self.stat=Counter()
        self.shroud_next=0.;self.shrouded=False;self.virulent=0;self.whisper_until=0.;self.whisper_next=0.;self.empowered=0
        self.dead_queue=[];self.swarm_next=.25;self.remnants=0;self.pack_times=[]
        self.co={k:gem(i,mode,20) for k,i,mode in [('strike','ViperStrikePlayer',1),('bite','VipersBitePlayer',1),('serpent','VipersBitePlayer',2),('knives','EtherealKnivesPlayer',1),('whirling','WhirlingBladesPlayer',1),('nova','TriggeredViperStrikeNovaPlayer',1)]}
    def alive(self):return [e for e in self.mobs if not e.dead]
    def nearby(self,e,r):return [x for x in self.alive() if x is not e and math.hypot(x.x-e.x,x.y-e.y)<=r]
    def active(self,e):return sorted(e.regular,key=lambda x:x.dps,reverse=True)[:self.c.poison_cap]
    def poison(self,e,raw,mag=1,nec=False,duration=None,fast=None):
        if e.dead:return
        d=self.a.poison_duration if duration is None else duration
        f=1+self.c.poison_fast if fast is None else fast
        self.lineage+=1
        p=Poison(raw*.2*mag*(1+self.c.poison_inc)*f,self.t+d,d,self.lineage)
        self.visited[p.lineage]={e.id}
        (e.nec if nec else e.regular).append(p)
    def spread(self,e):
        if self.m.profile=='auto':return
        for p in self.active(e):
            targets=[x for x in self.nearby(e,2.05) if x.id not in self.visited[p.lineage]]
            if targets:
                x=self.r.choice(targets);self.visited[p.lineage].add(x.id)
                # Full duration is scenario; no echo to previously affected target.
                x.regular.append(Poison(p.dps,self.t+p.duration,p.duration,p.lineage));self.stat['spreads']+=1
    def damage(self,e,amount,chaos=False,linked=True):
        if e.dead or amount<=0:return
        dealt=min(e.hp,amount)
        e.hp-=amount
        if e.hp<=0:
            e.dead=True;self.kills+=1;self.dead_queue.append(e)
        if chaos and linked and e.linked and self.t<self.whisper_until:
            others=[x for x in self.alive() if x.linked and x is not e]
            n=len(others)+1
            for x in others:self.damage(x,dealt*.25*(1-min(.5,n*.1)),False,False)
    def hit(self,e,phys,chaos=0,kind=''):
        armour=4000 if e.rare else 1800
        self.damage(e,phys*(1-armour/(armour+10*phys)) if phys else 0)
        self.damage(e,chaos*.7,True)
        if self.m.profile!='strike' and kind not in ('impale','minion'):
            if self.m.profile in ('auto','herald','autoherald','all') and self.a.man_tokens>=1 and len(self.a.minions)<12 and self.a.pay(self.c.manifest_cost):
                self.a.man_tokens-=1;self.a.minions.append(self.t+10);self.stat['summons']+=1
            if self.m.profile in ('auto','autoherald','all') and self.t>=self.a.rep_next and self.a.pay(self.c.rep_cost):
                if not e.dead:self.impale(e,300,True)
                self.a.rep_next=self.t+2.5
    def impale(self,e,raw,spectral):
        if e.dead:return
        e.imp.append((raw*.3*(1+self.c.impale_inc),self.t+8,spectral))
        e.imp=sorted(e.imp,reverse=True)[:self.c.impale_cap]
    def death_events(self):
        while self.dead_queue:
            e=self.dead_queue.pop(0);self.spread(e)
            if self.m.profile=='strike' and e.bloodloss>0:
                for x in self.nearby(e,1.7):self.damage(x,(133.5*(1+self.c.inc)+.19*e.bloodloss)*.85)
                self.stat['blood_bursts']+=1
            if self.m.profile in ('auto','herald','all') and self.r.random()<.30:
                self.a.ward_add(131);self.remnants+=1 # instant pickup assumed, capped storage
    def tick(self,h,combat):
        self.t+=h;self.a.t=self.t
        a=self.a;c=self.c
        a.mana=min(600,a.mana+c.mana_recovery*h);a.ward_add(c.ward_max*.05*h);a.man_tokens=min(5,a.man_tokens+2*h)
        if self.t-a.last_rage>4:a.rage=max(0,a.rage-5*h)
        a.minions=[x for x in a.minions if x>self.t]
        if self.t-a.last_blade>=30:a.blades.clear()
        if not combat:return
        for e in self.alive():
            e.regular=[p for p in e.regular if p.expiry>self.t];e.nec=[p for p in e.nec if p.expiry>self.t]
            e.imp=[i for i in e.imp if i[1]>self.t]
            self.damage(e,sum(p.dps for p in self.active(e)+e.nec)*.7*h,True)
            if e.bleed_until>self.t and not e.dead:
                dealt=min(e.hp,e.bleed*h);e.bloodloss+=dealt;self.damage(e,dealt)
        self.death_events()
        for b in a.blades:
            if not self.alive():break
            # Poisson-like opportunities: 1.5 rotations/s, bounded by alive population;
            # each opportunity consumes durability separately.
            if self.r.random()<1.5*self.m.coverage*self.m.orbit_opportunities*h:
                e=self.r.choice(self.alive());raw,chaos,_,enh=b
                self.hit(e,raw,chaos,'vortex')
                if enh and not e.dead:
                    f=1+c.poison_fast+.02*a.rage
                    d=a.poison_duration*(1+c.poison_fast)/f
                    self.poison(e,raw+chaos,12,duration=d,fast=f)
                b[2]-=1 if e.rare else .35;self.stat['orbit_hits']+=1
        a.blades=[b for b in a.blades if b[2]>1e-8]
        if self.m.profile!='strike' and self.t>=self.swarm_next and self.alive():
            self.swarm_next=self.t+.5;e=self.r.choice(self.alive());self.poison(e,50,1);self.impale(e,50,False)
        for _ in a.minions:
            if self.alive() and self.r.random()<c.manifest_rate*h:self.impale(self.r.choice(self.alive()),50,False)
        self.death_events()
    def advance(self,dt,combat=True):
        n=max(1,math.ceil(dt/.1));h=dt/n
        for _ in range(n):self.tick(h,combat)
    def raw(self,k,m=1):return self.a.get_raw(self.co[k],m)
    def action(self,k):
        a=self.a;c=self.c;rate=c.aps*(1+c.speed);self.stat[k]+=1
        targetset=2 if k=='extract' else 1
        if targetset!=a.current_set:self.advance(c.swap_time);a.current_set=targetset;a.chan=False
        if k=='extract':
            tick=1/(rate*2*1.3);dt=tick*(1 if a.chan else 3.5);cost=27.23*dt*(1+c.speed)*1.3*1.1
        elif k=='strike':dt=1/(rate*.85);cost=24
        elif k=='bite':dt=1/(rate*.7);cost=55
        elif k=='knives':dt=1/(rate*.75);cost=26
        elif k=='shroud':dt=1/(rate*.8);cost=48
        elif k=='whispers':dt=.8;cost=85
        else:raise ValueError(k)
        if a.mana<cost:self.advance(.1);a.chan=False;return
        a.mana-=cost;self.advance(dt);a.chan=k=='extract'
        live=self.alive()
        if not live and k!='extract':return
        if k=='whispers':
            self.whisper_until=self.t+10;self.whisper_next=self.t+6;self.empowered=min(5,max(1,len(live)//10))
            for e in live:e.linked=True
            return
        if k=='shroud':self.shrouded=True;self.shroud_next=self.t+9;return
        extra=.59 if self.empowered else 0
        if self.empowered:self.empowered-=1
        if k=='extract':
            targets=[e for e in live if e.imp]
            corpse=[e for e in self.mobs if e.dead and e.imp]
            if not targets and not corpse:return
            e=max(targets or corpse,key=lambda x:len(x.imp));poisoned=bool(e.regular or e.nec) and not e.dead
            n=min(len(e.imp),a.group_size());g=e.imp[:n];e.imp=e.imp[n:]
            b=a.make_blade(g,poisoned,'vortex')
            if extra:b[1]+=(b[0]+b[1])*extra
            a.blades=(a.blades+[b])[-50:];a.last_blade=self.t;self.stat['blades']+=1
            if not e.dead:
                for val,_,spec in g:
                    self.damage(e,val*(1.6*.7 if spec else .8),spec)
                    if spec:
                        for x in self.nearby(e,1.5):self.damage(x,val*.6*.7,True)
            self.death_events();return
        if k=='knives':
            for _ in range(20):
                live=self.alive()
                if not live or self.r.random()>self.m.coverage:continue
                e=self.r.choice(live);raw=self.raw('knives')
                self.impale(e,raw*2,True)
                if self.r.random()<.6:self.poison(e,raw*(1+extra))
                self.hit(e,raw,raw*extra,'generator')
        elif k in ('strike','bite'):
            # Strike has 2 Ancestral Call shadows only in strike-clear profile;
            # approximate their targeting on nearby enemies, no duplicate boss hit.
            e=max(live,key=lambda e:e.hp) if k=='bite' else self.r.choice(live)
            targets=[e]+(self.nearby(e,2.5)[:2] if k=='strike' and self.m.profile=='strike' else [])
            for x in targets:
                if x.dead:continue
                if k=='bite':
                    if self.t-a.last_rage>=.5:a.rage=min(30,a.rage+3);a.last_rage=self.t
                    active=self.active(x);pred=sum(p.dps*p.duration for p in active)
                    x.nec.extend(Poison(p.dps,self.t+p.duration,p.duration,p.lineage) for p in active);x.regular.clear()
                    for _ in range(2):
                        raw=self.raw('bite',.65*.7);self.impale(x,raw,True);self.hit(x,raw,raw*extra,'bite')
                    if pred>=.1*(self.m.life*(8 if x.rare else 1)):
                        for _ in range(4):
                            raw=self.raw('serpent',.65*.7);self.poison(x,raw*(1+extra),3.4,True);self.hit(x,raw,raw*extra,'bite')
                else:
                    for _ in range(2):
                        raw=self.raw('strike',.7*.7);self.poison(x,raw*(1+extra),5.4)
                        if self.shrouded and self.m.profile=='strike':
                            x.bleed=max(x.bleed,raw*.3*1.26);x.bleed_until=self.t+5
                        self.hit(x,raw,raw*extra,'strike')
                    if self.shrouded:self.virulent=5
                    if self.virulent:
                        for y in self.nearby(x,1.8):
                            raw=self.raw('nova');self.poison(y,raw,1);self.hit(y,raw,raw*extra,'strike')
            self.virulent=max(0,self.virulent-1)
        self.shrouded=False;self.death_events()
    def pack(self,i):
        m=self.m;self.mobs=[];self.visited={};self.dead_queue=[]
        for j in range(m.density):
            self.next_id+=1;radius=(2.0 if m.coverage>=.65 else 3.2)*math.sqrt(self.r.random());ang=self.r.random()*math.tau
            rare=j==0 and (i+1)%m.rare_every==0;magic=(j%5==1)
            hp=m.life*(8 if rare else 1.75 if magic else 1)*self.r.uniform(.8,1.2)
            self.mobs.append(Mob(self.next_id,radius*math.cos(ang),radius*math.sin(ang),hp,rare,magic))
        start=self.t
        while self.alive() and self.t-start<m.cap_time:
            a=self.a; live=self.alive();imp=max((len(e.imp) for e in self.mobs),default=0)
            if m.whispers and self.t>=self.whisper_next and len(live)>=4:k='whispers'
            elif m.profile=='strike':
                k='shroud' if self.t>=self.shroud_next and not self.shrouded else 'bite' if any(e.rare and len(self.active(e))>=2 for e in live) else 'strike'
            elif len(a.blades)<8 and imp>=3:k='extract'
            elif not a.blades and imp<3:k='knives'
            else:k='bite'
            self.action(k)
        self.pack_times.append(self.t-start);self.stat['unresolved']+=len(self.alive())
        if i==m.packs-1 and m.profile!='strike' and not self.alive() and m.harvest_seconds:
            before=self.t
            while self.t-before<m.harvest_seconds and any(e.imp for e in self.mobs if e.dead) and len(self.a.blades)<50:
                self.action('extract')
            self.stat['harvest_time']+=self.t-before
        # Leave remaining monsters, corpses and target-specific debuffs behind.
        self.mobs=[];self.dead_queue=[]
        # no target or corpse between packs/after final pack, no damage in transit
    def run(self):
        for i in range(self.m.packs):
            if i:self.advance(self.m.gap,False)
            self.pack(i)
        return {'kills':self.kills,'elapsed':self.t,'kpm':60*self.kills/self.t,'unresolved':self.stat['unresolved'],
                'last_blades':len(self.a.blades),'hits_budget':sum(b[2] for b in self.a.blades),'rage':self.a.rage,
                'spreads':self.stat['spreads'],'blood_bursts':self.stat['blood_bursts'],'remnants':self.remnants,
                'pack_mean':statistics.mean(self.pack_times),'ward':self.a.ward,'harvest_time':self.stat['harvest_time']}
    def boss(self,gap,seed,duration=30):
        self.advance(gap,False)
        c=replace(self.c,duration=duration,automation='both',swarm=True,swarm_impale=True,opener='knives',group_threshold=3)
        b=Trial(c,seed);a=self.a
        # only player state crosses boundary; no old-target ailments or Impales.
        b.blades=[x.copy() for x in a.blades];b.last_blade=a.last_blade-self.t;b.peak_blades=len(b.blades)
        b.mana=a.mana;b.ward=a.ward;b.ward_spent=c.ward_max-a.ward # balance baseline for inherited state
        b.rage=a.rage;b.last_rage=a.last_rage-self.t;b.minions=[x-self.t for x in a.minions];b.man_tokens=a.man_tokens
        b.current_set=a.current_set;b.rep_next=max(0,a.rep_next-self.t)
        carried=len(b.blades);r=b.run();return dict(r,carried=carried,carry_hits=sum(x[2] for x in a.blades))
def mean(a):return {k:round(statistics.mean(z.get(k,0) for z in a),3) for k in set().union(*a)}
def run():
    rows=[]
    for p,hp,gap,coverage,whispers,cons in itertools.product(('auto','herald','swarmherald','strike'),(12000,36000),(1.2,3.5),(.45,.75),(False,True),(False,True)):
        m=MapConfig(profile=p,life=hp,gap=gap,coverage=coverage,whispers=whispers,conservative=cons)
        rr=[MapRun(m,s).run() for s in range(4)]
        rows.append(dict(config=asdict(m),result=mean(rr)))
    # independent holdout of each profile using central hp and gap, selected on avg KPM across all screen conditions
    hold=[];warm=[]
    for p in ('auto','herald','swarmherald','strike'):
        use=max((False,True),key=lambda w:statistics.mean(x['result']['kpm'] for x in rows if x['config']['profile']==p and x['config']['whispers']==w))
        for hp,gap,cons in itertools.product((12000,36000),(1.2,3.5),(False,True)):
            m=MapConfig(profile=p,life=hp,gap=gap,coverage=.65,whispers=use,conservative=cons)
            hold.append(dict(config=asdict(m),result=mean([MapRun(m,s).run() for s in range(100,108)])))
        if p!='auto':continue # no free switch from herald to all automation at boss
        for transit,cons in itertools.product((1,5,15,31),(False,True)):
            m=MapConfig(profile=p,life=20000,gap=2,coverage=.65,whispers=use,conservative=cons)
            rr=[];cold=[]
            for s in range(200,208):
                a=MapRun(m,s);a.run();rr.append(a.boss(transit,s+1000))
                cold.append(Trial(replace(a.c,duration=30,opener='knives',group_threshold=3),s+1000).run())
            warm.append(dict(transit=transit,conservative=cons,warm=mean(rr),cold=mean(cold)))
    (ROOT/'mapping_DEV0.31.json').write_text(json.dumps(dict(screen=rows,hold=hold,warm=warm),separators=(',',':'))+'\n')
    print('screen',len(rows),'hold',len(hold),'warm',len(warm),'runs',len(rows)*4+len(hold)*8+len(warm)*8*3)
    for p in ('auto','herald','swarmherald','strike'):
        h=[x for x in hold if x['config']['profile']==p];print('MAP',p,'whispers',h[0]['config']['whispers'],'kpm',statistics.mean(x['result']['kpm'] for x in h),'min',min(x['result']['kpm'] for x in h),'max',max(x['result']['kpm'] for x in h),'unresolved',statistics.mean(x['result']['unresolved'] for x in h))
    for x in warm:
        a=x['warm'];b=x['cold'];print('WARM',x['transit'],x['conservative'],round(a['carried'],1),round(a['carry_hits']),round(a['dps5']),round(b['dps5']),round(a['dps15']),round(b['dps15']),round(a['dps']),round(b['dps']))
if __name__=='__main__':run()
