"""DEV0.34 single target: direct Impale payoff, projectile/bv comparison, exact costs.
Explicit uncertain contribution of unscalable extracted damage to new poison.
"""
import itertools,math,json,statistics
from dataclasses import replace
from dev33_dagger_ramp import RampTrial,route,gear,merit
from dev32_dagger_gear_sets import ROOT,config,pair,GEAR
from dev29_dagger_cycles import DATA,mm,gem
# verified level table (Viper's Bite missing in pinned numeric export)
BITE_COST={20:63,22:73,24:85,26:98}
def mana(id,level,per_second=False):
    v=mm.evaluate(DATA[id],1,level,20)['fields']['cost']
    return v['ManaPerMinute']/60 if per_second else v['Mana']

class Payoff(RampTrial):
    def __init__(self,a,b,seed,hands,policy,threshold,target,delay,link,area,ambush,channel_overlap,blade_level,generator="ek",jagged=False):
        self.payoff=policy;self.link=link;self.area=area;self.ambush=ambush;self.overlap_shoot=channel_overlap
        self.gen_kind=generator;self.jagged=jagged;self.shards=[];self.nova_left=0;self.ambush_used=False;self.blade_level=blade_level
        self.mana_blocked=0;self.shoot_count=0;self.shoot_hits=0;self.shoot_blades=0;self.extract_poison_raw=0.
        super().__init__(a,b,seed,True,hands,'frontload',threshold,target,delay)
        self.co['nova']=gem('TriggeredViperStrikeNovaPlayer',1,a.level)
        self.co['shoot']=gem('MaligarosPerfectionPlayer',2,blade_level)
        self.co['pull']=gem('MaligarosPerfectionPlayer',1,blade_level)
    def change_set(self,k):
        if k=='strike' and self.payoff in ('direct','directshoot'):
            return super().change_set('extract')
        return super().change_set(k)
    def spend_action(self,dt,cost,chan=False):
        if self.t+dt>self.c.duration+1e-8 or self.mana+1e-8<cost:
            self.mana_blocked+=int(self.mana<cost);self.advance(.1);self.chan=False;return False
        self.mana-=cost;self.mana_used+=cost;self.advance(dt);self.chan=chan;return True
    def dmg_extract(self,n,base=0,kind='impale'):
        self.imp.sort(reverse=True);g=self.imp[:n];del self.imp[:n]
        p=chaos=0.;poisoned=bool(self.reg or self.nec)
        for val,_,spec in g:
            if spec:
                chaos+=val
                self.hit(0,.6*val,'impale_explosion')
                # Black Venom text inconsistent (Neurotoxin vs Necrotic Poison);
                # only separate sensitivity. No direct source skill multiplier.
                if self.area:self.poison(.6*val,1.,'blackvenom',True)
            else:
                p+=val
                if poisoned:
                    self.hit(.2*val,0,'impale_explosion');self.wounds.append(self.t+8)
        self.wounds=self.wounds[-20:]
        self.stat['impale_extracted']+=len(g)
        if self.jagged:
            self.shards=([x for x in self.shards if x>self.t]+[self.t+12]*len(g))[-21:]
        # single actual hit with appended stored damage; never amplify stored with hit multipliers
        if base or p or chaos:self.hit(base+p,chaos,kind)
        return g,p+chaos
    def strike_hit(self,w,raw,kind,mag,n,nec=False):
        if not self.landed():return False
        g,extra=self.dmg_extract(n,raw,kind)
        self.extract_poison_raw+=extra*self.link
        self.poison(raw+extra*self.link,mag,kind,nec)
        self.withering();return True
    def action(self,k):
        self.change_set(k);c=self.c;rate=c.aps*(1+c.speed);self.stat[k]+=1
        if k=='curse':
            if self.spend_action(1.1,178*.6):
                self.curse_from=self.t+1.5;self.curse_until=self.curse_from+9;self.curse_next=self.t+9
        elif k=='knives':
            wb=self.gen_kind=='wb';id='WhirlingBladesPlayer' if wb else 'EtherealKnivesPlayer'
            dt=1/rate+.6 if wb else 1/(rate*.75)
            if self.spend_action(dt,mana(id,c.level)*1.2*.6):
                # Q20: EK 12+3 projectiles, WB 20+5; quality multiplies Impale magnitude.
                for i in range(math.floor((25 if wb else 15)*1.35)):
                    if not self.landed(c.projectile_overlap):continue
                    w=self.hands[i%2];raw=self.get_raw(self.co['wb' if wb else 'ek'])*w['raw']/c.raw
                    self.hit(raw,0,'generator')
                    if self.rng.random()<c.generator_poison:self.poison(raw,1,'generator')
                    self.add_imp(raw*(6 if wb else 3))
        elif k=='strike':
            # support profile: Deadly Poison II and Excision for direct route.
            direct=self.payoff in ('direct','directshoot')
            if self.ambush and not self.ambush_used:
                if not self.spend_action(.6,81*.6):return
                self.nova_left=7;self.ambush_used=True
            if self.spend_action(1/(rate*.85),mana('ViperStrikePlayer',c.level)*(.6 if not direct else 1.1)):
                for w in self.hands:
                    raw=self.get_raw(self.co['strike'])*(w['raw']+self.jagged*3.5*sum(t>self.t for t in self.shards))/c.raw*.7*.7
                    # 120% more base, 50% more quality, 100% more Deadly II.
                    n=self.group_size()+int(c.arm and not c.arm_applies) if direct else 1+int(c.arm)
                    landed=self.strike_hit(w,raw,'strike',2.2*1.5*2,n)
                    if self.nova_left and landed:
                        # bounded one burst per hand during empowered attack,
                        # no permanent auto ambush; 200% more base.
                        nr=self.get_raw(self.co['nova'])*w['raw']/c.raw*.7
                        self.strike_hit(w,nr,'nova',3*2,n)
                self.nova_left=max(0,self.nova_left-1)
        elif k=='bite':
            if self.spend_action(1/(rate*.7),BITE_COST[c.level]*.6*1.2):
                if self.landed():
                    predicted=self.convert();self.nova_left=max(0,self.nova_left-1)
                    for w in self.hands:
                        if not self.landed():continue
                        raw=self.get_raw(self.co['bite'])*(w['raw']+self.jagged*3.5*sum(t>self.t for t in self.shards))/c.raw*.65*.7
                        self.hit(raw,0,'bite');self.add_imp(raw)
                        if self.t-self.last_rage>=.5:
                            self.rage=min(30,self.rage+c.rage_per_hit);self.last_rage=self.t
                        self.withering()
                    if predicted>=.1*c.threshold:
                        for w in self.hands*2:
                            if not self.landed():continue
                            raw=self.get_raw(self.co['serpent'])*w['raw']/c.raw*.65*.7
                            _,ext=self.dmg_extract(1+int(c.arm),raw,'serpent')
                            self.poison(raw+ext*self.link,1.5*1.2*2,'serpent',True);self.withering()
        elif k=='extract':
            tick=1/(rate*2*1.3);dt=tick+(0 if self.chan else tick*2.50)
            cost=mana('BladeVortexPlayer',c.level,True)*dt*(1+c.speed)*1.3*1.1
            if self.spend_action(dt,cost,True) and self.imp and self.landed():
                poisoned=bool(self.reg or self.nec)
                a,_=self.dmg_extract(self.group_size(),self.get_raw(self.co['bv']),'extraction_hit')
                if a:
                    self.blades.append(self.make_blade(a,poisoned,'vortex'));self.blades=self.blades[-50:]
                    self.stat['blades_created']+=1;self.last_blade=self.t
        elif k=='shoot':
            tick=1/(rate*1.3);count=0;blades=[];self.chan=False
            self.advance(.5*tick)
            for _ in range(12):
                if not self.imp or count>=50 or self.t+tick+.3*tick+.15>c.duration:break
                cost=mana('MaligarosPerfectionPlayer',self.blade_level,True)*tick*(1+c.speed)*1.1
                if not self.spend_action(tick,cost):break
                if not self.landed():continue
                poisoned=bool(self.reg or self.nec)
                a,_=self.dmg_extract(min(50-count,self.group_size()),self.get_raw(self.co['pull']),'pull_hit')
                if a:
                    count+=len(a);blades.append(self.make_blade(a,poisoned,'shooter'))
            self.advance(.3*tick+.15)
            self.shoot_count+=1;self.shoot_blades+=len(blades)
            if self.t<c.duration-1e-8:
                for raw,chaos,_,poisoned,_,_ in blades:
                    if self.landed(self.overlap_shoot):
                        self.hit(raw,chaos,'shooter_hit');self.shoot_hits+=1
                        if poisoned:self.blade_poison(raw,chaos,'shooter')
                        self.withering()
        else:raise ValueError(k)
        if self.blades and self.first_blade is None:self.first_blade=self.t
        if self.nec and self.first_nec is None:self.first_nec=self.t
        self.peak_imp=max(self.peak_imp,len(self.imp))
    def choose(self):
        c=self.c
        if c.despair and self.t>=self.curse_next and self.t>=self.delay and self.mana>=178*.6:return 'curse'
        regular=self.active_poison()
        if self.payoff=='vortex':
            if not (self.reg or self.nec):return 'strike'
            if len(self.blades)<self.target and len(self.imp)>=self.want:return 'extract'
            if not self.blades and self.t<3:return 'knives'
            return 'bite'
        if self.payoff=='shoot':
            if any(x[3]=='shooter' for x in regular):return 'bite'
            if not (self.reg or self.nec):return 'strike'
            if len(self.imp)>=self.want:return 'shoot'
            return 'knives' if len(self.imp)<self.want else 'bite'
        if self.payoff=='hybrid':
            if not (self.reg or self.nec):return 'strike'
            if any(x[3]=='shooter' for x in regular):return 'bite'
            if self.shoot_count==0 and len(self.imp)>=self.want:return 'shoot'
            if len(self.blades)<self.target and len(self.imp)>=3:return 'extract'
            return 'knives' if not self.blades and self.t<3 else 'bite'
        if self.payoff in ('direct','directshoot'):
            if self.payoff=='directshoot' and not self.shoot_count and len(self.imp)>=self.want and (self.reg or self.nec):return 'shoot'
            # only convert when enough regular poisons (avoid consuming tiny minion poisons).
            if sum(x[3] in ('strike','nova','shooter') for x in regular)>=2:return 'bite'
            if len(self.imp)>=self.want:return 'strike'
            if not (self.reg or self.nec) and not self.stat['strike']:return 'strike'
            return 'knives'
        raise ValueError(self.payoff)
    def run(self):
        r=super().run()
        return dict(r,shoot_count=self.shoot_count,shoot_blades=self.shoot_blades,shoot_hits=self.shoot_hits,
                    mana_used=self.mana_used,mana_end=self.mana,mana_blocked=self.mana_blocked,
                    nec_dps=self.dmg['necrotic_poison']/self.c.duration,extracted_to_poison=self.extract_poison_raw)

def one(seed,policy='vortex',threshold=5,delay=3,level=20,link=0.,area=False,ambush=False,overlap=.5,arm_level=False,
        recovery=160,matched=False,optimistic=False,target=8,generator='ek',jagged=False,gen_overlap=.35):
    h,_=gear('rare','mid');pct,flat,hybrid,spd=GEAR['mid']
    h=(h[0],dict(h[1],raw=h[1]['raw']*(1+(pct+hybrid+18)/100)/(1+(pct+hybrid)/100)))
    if matched:
        p=pair(*h);s=608.2465/(2*p['raw']*p['aps']);h=tuple(dict(w,raw=w['raw']*s) for w in h)
    p=pair(*h);r=route();opts=dict(level=level,manifest_rate=1. if optimistic else .4,arm_applies=optimistic,
                spectral_combo=optimistic,mana_recovery=recovery,projectile_overlap=gen_overlap)
    a=config(r['gen_stats'],**opts,**p);b=config(r['extract_stats'],**opts,**p,cin_extra=1)
    b=replace(b,extra_extract=b.extra_extract+.30)
    # granted skill levels are separate sensitivity, not automatically assume +4.
    return Payoff(a,b,seed,h,policy,threshold,target,delay,link,area,ambush,overlap,level if arm_level else 20,generator,jagged).run()
def mean(seeds,**kw):
    z=[one(i,**kw) for i in seeds]
    return {k:round(statistics.mean(x.get(k,0) for x in z),3) for k in set().union(*z)}
def main():
    screen=[]
    for policy,th,delay,link in itertools.product(('vortex','shoot','hybrid','direct','directshoot'),(3,8,16),(0,3,6),(0.,1.)):
        p=dict(policy=policy,threshold=th,delay=delay,link=link)
        screen.append(dict(p=p,result=mean(range(1700,1706),**p)))
    selected=[]
    for policy,link in itertools.product(('vortex','shoot','hybrid','direct','directshoot'),(0.,1.)):
        a=[x for x in screen if x['p']['policy']==policy and x['p']['link']==link]
        selected.append(max(a,key=lambda x:merit(x['result']))['p'])
    hold=[]
    for p,level,matched in itertools.product(selected,(20,22,24),(False,True)):
        hold.append(dict(p=p,level=level,matched=matched,result=mean(range(1800,1812),**p,level=level,matched=matched)))
    sens=[]
    for p in selected:
        for area,ambush,overlap,recovery in itertools.product((False,True),(False,True),(.35,.8),(40,160)):
            sens.append(dict(p=p,area=area,ambush=ambush,overlap=overlap,recovery=recovery,
                       result=mean(range(1900,1908),**p,level=24,area=area,ambush=ambush,overlap=overlap,recovery=recovery)))
    # isolate granted skill level and overlap effects in same seeds
    levels=[]
    for p,arm,rec in itertools.product([p for p in selected if p['policy'] in ('shoot','hybrid')],(False,True),(40,80,160)):
        levels.append(dict(p=p,arm_level=arm,recovery=rec,result=mean(range(2000,2012),**p,level=24,arm_level=arm,recovery=rec)))
    (ROOT/'dagger_payoff_DEV0.34.json').write_text(json.dumps(dict(screen=screen,hold=hold,sens=sens,levels=levels),separators=(',',':'))+'\n')
    print('runs',len(screen)*6+len(hold)*12+len(sens)*8+len(levels)*12)
    for x in hold:
        if not x['matched']:
            print(x['p'],x['level'],*[round(x['result'][k]) for k in ('dps5','dps15','dps','mana_used','mana_blocked')])
if __name__=='__main__':main()
