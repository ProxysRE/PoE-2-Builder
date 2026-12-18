"""DEV0.36 paid stealth opener added to DEV0.34 poison payoff.
No assumed permanent stealth, no free Glory or Darkness.
"""
import math,json,itertools
from dataclasses import replace
from dev34_dagger_payoff import Payoff, mana
from dev32_dagger_gear_sets import ROOT,config,pair,GEAR
from dev33_dagger_ramp import route,gear
import statistics

class StealthPayoff(Payoff):
    def __init__(self,*args,opening='none',repeat=False,detect=1.,**kw):
        self.opening=opening;self.repeat=repeat;self.detect=detect
        self.darkness=0;self.stealth_until=0.;self.opened=False;self.next_shroud=0.
        super().__init__(*args,**kw)
    def action(self,k):
        if k=='shroud':
            self.change_set(k);c=self.c
            if self.spend_action(1/(c.aps*(1+c.speed)*.8),12*1.2*1.1):
                self.darkness=min(30,self.darkness+10)
                # Rage and Darkness share capacity; no free Rage.
                self.rage=min(self.rage,30-self.darkness)
                self.stealth_until=self.t+self.detect;self.next_shroud=self.t+9/1.2
                self.opened=True;self.stat['shroud']+=1
            return
        if k=='knives' and self.stealth_until>self.t:
            self.change_set(k);c=self.c;rate=c.aps*(1+c.speed);self.stat[k]+=1
            wb=self.opening=='wb'
            dt=1/rate+.6 if wb else 1/(rate*.75)
            if not self.spend_action(dt,mana('WhirlingBladesPlayer' if wb else 'EtherealKnivesPlayer',c.level)*1.2*.6):return
            self.next_shroud+=dt # cooldown paused from stealth at start (upper cost, conservative)
            dark=self.darkness if wb else 0
            for i in range(math.floor((25+dark if wb else 15)*1.35)):
                if not self.landed(c.projectile_overlap):continue
                w=self.hands[i%2];raw=self.get_raw(self.co['wb' if wb else 'spectral'])*w['raw']/c.raw*(1+.02*dark)
                if wb:
                    self.hit(raw,0,'generator')
                    if self.rng.random()<c.generator_poison:self.poison(raw,1,'generator')
                self.add_imp(raw*(6 if wb else 1.5),not wb)
            if wb:self.darkness=0;self.stealth_until=0
            self.peak_imp=max(self.peak_imp,len(self.imp))
            return
        # The next melee attack consumes remaining Darkness when still in Stealth.
        if k in ('strike','bite') and self.stealth_until>self.t:
            self.stealth_until=0
            # no unsupported global multiplier on already stored Impale; simply consume Darkness
            self.darkness=0
            if k=='strike':
                self.nova_left=7;self.ambush_used=True
        super().action(k)
    def choose(self):
        if self.opening!='none':
            if not self.opened or (self.repeat and self.t>=self.next_shroud and len(self.imp)<self.want):
                return 'shroud'
            if self.stealth_until>self.t and len(self.imp)<self.want:
                return 'knives'
        return super().choose()
def one(seed,policy,opening,repeat=False,link=0.,matched=True,detect=1.,recovery=160,overlap=.35):
    h,_=gear('rare','mid')
    pct,flat,hybrid,spd=GEAR['mid']
    h=(h[0],dict(h[1],raw=h[1]['raw']*(1+(pct+hybrid+18)/100)/(1+(pct+hybrid)/100)))
    if matched:
        p=pair(*h);s=608.2465/(2*p['raw']*p['aps']);h=tuple(dict(w,raw=w['raw']*s) for w in h)
    p=pair(*h);r=route();opts=dict(level=24,manifest_rate=.4,arm_applies=False,spectral_combo=False,mana_recovery=recovery,projectile_overlap=overlap)
    a=config(r['gen_stats'],**opts,**p);b=config(r['extract_stats'],**opts,**p,cin_extra=1)
    b=replace(b,extra_extract=b.extra_extract+.30)
    return StealthPayoff(a,b,seed,h,policy,8,8,6,link,False,False,.5,20,'wb',False,opening=opening,repeat=repeat,detect=detect).run()
def avg(seeds,**kw):
    rr=[one(s,**kw) for s in seeds]
    return {k:round(statistics.mean(r[k] for r in rr),3) for k in ('dps5','dps15','dps','mana_blocked','swaps','knives','converted')}
def main():
    out=[]
    for policy,opening,link,matched,repeat in itertools.product(('direct','vortex'),('none','ek','wb'),(0.,1.),(True,False),(False,True)):
        if opening=='none' and repeat:continue
        p=dict(policy=policy,opening=opening,link=link,matched=matched,repeat=repeat)
        r=avg(range(2850,2866),**p);out.append(dict(case=p,result=r))
        if matched and (policy=='direct' or link==0) and not repeat:print(p,r)
    (ROOT/'dagger_stealth_DEV0.36.json').write_text(json.dumps(out,indent=2))
    print('runs',16*len(out))
if __name__=='__main__':main()
