"""DEV0.36 isolated conservation model of hit-only Spectral Impale.
No poison, no free Eclipse, no extrapolated real-game DPS.
"""
import math, random, itertools, statistics, json
from dataclasses import dataclass, replace, asdict
from dev33_dagger_ramp import route, gear
from dev32_dagger_gear_sets import pair, ROOT

@dataclass(frozen=True)
class Case:
    generator: str = 'wb'
    extractor: str = 'night'
    overlap: float = .35
    threshold: int = 8
    crit: float = .25
    crit_mult: float = 2.
    wither: bool = True
    wither_applies: bool = True
    shroud: bool = True
    recovery: float = 100.
    matched: bool = True
    level: int = 24
    contact: float = .8
    reserve: int = 0 # starting Darkness only, not free Eclipse
    extraction_extra: int = 3 # Excision, Maligaro arm, conditional Cinquedea
    gen_support: float = 1.30 # Brutality II (pure phys producer)
    payload_support: float = 1.30 # same available support on extractor
    stealth_limit: float = 1.0 # detection sensitivity, not measured
    duration: float = 30.

LEVEL = {20:dict(wb=.87,ek=.79,spectral=3.05,night=1.72,strike=2.17,wb_cost=71,ek_cost=35,night_cost=42,strike_cost=40),
         24:dict(wb=1.03,ek=.93,spectral=3.61,night=2.03,strike=2.57,wb_cost=96,ek_cost=49,night_cost=57,strike_cost=55)}
# L24 non-WB coefficients/costs read from pinned numeric gem model instead
from dev34_dagger_payoff import mana
from dev29_dagger_cycles import gem
for lv in LEVEL:
    d=LEVEL[lv]
    for k,i,j in [('ek','EtherealKnivesPlayer',1),('spectral','EtherealKnivesPlayer',2),('strike','ViperStrikePlayer',1),('night','BladeOfNightPlayer',1)]:
        try:
            d[k]=gem(i,j,lv)
            if k!='spectral':d[k+'_cost']=mana(i,lv)
        except KeyError:
            raise RuntimeError(f'missing exact gem data {i}')

class Burst:
    def __init__(self,c,seed):
        self.c=c;self.rng=random.Random(seed);self.hands=gear('rare','mid')[0]
        self.pair=pair(*self.hands)
        if c.matched:
            s=608.2465/(2*self.pair['raw']*self.pair['aps'])
            self.hands=tuple(dict(w,raw=w['raw']*s) for w in self.hands)
        r=route(); self.a=r['gen_stats'];self.b=r['extract_stats'];self.set=1
        self.t=0.;self.mana=600.;self.cost=0.;self.queue=[];self.wither=[]
        self.darkness=c.reserve;self.stealth_until=0.;self.shroud_cd=0.
        self.dmg=0.;self.direct=0.;self.derived=0.;self.added=0;self.removed=0;self.lost=0;self.actions=0;self.blocks=0;self.swaps=0
        self.events=[];self.d=LEVEL[c.level]
    def advance(self,dt,stealth=False):
        self.t+=dt;self.mana=min(600,self.mana+self.c.recovery*dt)
        old=len(self.queue);self.queue=[q for q in self.queue if q[1]>self.t];self.lost+=old-len(self.queue)
        self.wither=[x for x in self.wither if x>self.t]
        if stealth:self.shroud_cd+=dt # skill cooldown paused in Stealth
    def spend(self,dt,cost,set_id):
        # weapon swapping is paid, including when a subsequent skill cannot be used
        if set_id!=self.set:self.advance(.15);self.set=set_id;self.swaps+=1
        if self.t+dt>self.c.duration+1e-8:return False
        if self.mana<cost:
            self.advance(.1);self.blocks+=1;return False
        self.mana-=cost;self.cost+=cost;self.advance(dt,stealth=self.stealth_until>self.t);self.actions+=1
        return True
    def rate(self,f):return self.pair['aps']*(1+.35+f.get('speed',0)/100)
    def raw(self,hand,f,coef,support,ambush=0,cancrit=True):
        return hand['raw']*(1.25+f.get('inc',0)/100)*coef*support*(1+.02*ambush)*(self.c.crit_mult if cancrit and self.rng.random()<self.c.crit else 1.)
    def add(self,value):
        self.queue.append((value,self.t+8));self.added+=1
        cap=20+int(self.a.get('impale_cap',0))
        if len(self.queue)>cap:
            self.queue.sort(reverse=True);self.queue.pop();self.lost+=1
    def damage(self,p,ch,derived=0):
        phys=p*(1-min(.9,9000/(9000+10*p))) if p else 0
        m=1+.05*len(self.wither) if self.c.wither and self.c.wither_applies else 1.
        # Wither affects enemy damage taken, not base Impale magnitude. No double scaling.
        v=phys+ch*.7*m+derived*.7*m
        self.dmg+=v;self.direct+=phys+ch*.7*m;self.derived+=derived*.7*m
        self.events.append((self.t,v))
    def proc_wither(self,ambush):
        if self.c.wither and ambush and self.rng.random()<.5:self.wither=(self.wither+[self.t+4])[-10:]
    def shroud(self):
        if self.spend(1/(self.rate(self.a)*.8),12*1.2*1.1,1):
            self.darkness=min(30,self.darkness+10)
            self.stealth_until=self.t+self.c.stealth_limit
            self.shroud_cd=self.t+9/1.2
    def generate(self):
        stealth=self.stealth_until>self.t
        wb=self.c.generator=='wb'
        amb=self.darkness if stealth and wb else 0
        dt=1/self.rate(self.a)+.6 if wb else 1/(self.rate(self.a)*.75)
        if not self.spend(dt,self.d['wb_cost' if wb else 'ek_cost']*1.2,1):return
        if wb:
            n=int((25+amb)*1.35);coef=self.d['wb'];mag=6.
            self.stealth_until=0
            if stealth:self.darkness=0
        else:
            n=int(15*1.35);coef=self.d['spectral' if stealth else 'ek'];mag=1.5 if stealth else 3.
        for i in range(n):
            if self.rng.random()>=self.c.overlap:continue
            val=self.raw(self.hands[i%2],self.a,coef,self.c.gen_support,amb,not(stealth and not wb))
            self.add(val*.3*(1.30+self.a.get('impale',0)/100)*mag)
            if wb or not stealth:self.damage(val,0);self.proc_wither(stealth and wb)
    def extract(self):
        stealth=self.stealth_until>self.t
        amb=self.darkness if stealth else 0
        night=self.c.extractor=='night'; rate=self.rate(self.b)*(.8 if night else .85)
        if night and stealth:rate*=1.4
        elif night:rate*=1.3
        if not self.spend(1/rate,self.d['night_cost' if night else 'strike_cost']*1.2,2):return
        if stealth:self.darkness=0;self.stealth_until=0
        hands=self.hands if not night or stealth else (self.hands[self.actions%2],)
        for hand in hands:
            if self.rng.random()>=self.c.contact:continue
            v=self.raw(hand,self.b,self.d['night' if night else 'strike'],self.c.payload_support,amb)
            v*=.65 if night and stealth else .7 if not night else 1.
            self.queue.sort(reverse=True)
            n=1+self.c.extraction_extra+int(self.b.get('extract',0)/100)+int(self.rng.random()<self.b.get('extract',0)%100/100)
            g=self.queue[:n];del self.queue[:n];self.removed+=len(g)
            self.damage(v,.2*v if night else 0,1.6*sum(x[0] for x in g))
            self.proc_wither(stealth)
    def run(self):
        while self.t<self.c.duration-.05:
            old=self.t
            if self.c.shroud and self.t>=self.shroud_cd and not self.stealth_until>self.t:
                self.shroud()
            elif len(self.queue)>=self.c.threshold:self.extract()
            else:self.generate()
            if self.t==old:break
        assert self.added==self.removed+self.lost+len(self.queue)
        return dict(**{f'dps{w}':sum(v for t,v in self.events if t<=w+1e-8)/w for w in (5,10,15,30)},direct=self.direct,derived=self.derived,actions=self.actions,swaps=self.swaps,blocks=self.blocks,added=self.added,removed=self.removed,lost=self.lost)

def avg(c,seeds):
    rr=[Burst(c,s).run() for s in seeds]
    return {k:round(statistics.mean(r[k] for r in rr),3) for k in rr[0]}
def main():
    grid=[]
    for g,e,th,shroud in itertools.product(('wb','ek'),('night','strike'),(4,8,12),(False,True)):
        c=Case(generator=g,extractor=e,threshold=th,shroud=shroud)
        grid.append((c,avg(c,range(2600,2608))))
    selected=[]
    for g in ('wb','ek'):
        best=max((x for x in grid if x[0].generator==g),key=lambda x:x[1]['dps5']+x[1]['dps15'])
        selected.append(best[0])
    hold=[]
    for c in selected:
        for overlap,matched,wither,crit in itertools.product((.2,.35,.55),(True,False),(False,True),(.15,.35)):
            x=replace(c,overlap=overlap,matched=matched,wither_applies=wither,crit=crit)
            hold.append(dict(case=asdict(x),result=avg(x,range(2700,2716))))
    (ROOT/'dagger_burst_DEV0.36.json').write_text(json.dumps(dict(screen=[dict(case=asdict(c),result=r) for c,r in grid],hold=hold),indent=2))
    print('runs',len(grid)*8+len(hold)*16)
    for c in selected:print('selected',c,avg(c,range(2800,2832)))
    for x in hold:
        if x['case']['overlap']==.35 and x['case']['crit']==.35 and x['case']['wither_applies']:print(x)
if __name__=='__main__':main()
