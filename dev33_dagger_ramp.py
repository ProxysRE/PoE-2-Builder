"""DEV0.33: actual two-hand generator split and cold-start scheduler.
No change to the inherited uncertain BV/necrotic/automation mechanics.
"""
import json,itertools,statistics,math
from dataclasses import replace
from dev32_dagger_gear_sets import ROOT,SetTrial,config,weapon,pair,GEAR
from dev30_dagger_automation import Trial

def belmund(roll=250):
    # 23–69 before explicits, 1.4 APS; 20-quality.
    return dict(base='Belmund',raw=46*(1+roll/100)*1.2,aps=1.4)

def gear(mode,tier='mid',roll=250):
    c=weapon('Cinquedea',tier);p=weapon('Parrying Dagger',tier);b=belmund(roll)
    # lock neither weapon when using double Belmund; one shared Cin in single variant
    return {'rare':(c,p),'one':(c,b),'two':(b,b)}[mode],(c,p)

def route():
    return next(x for x in json.loads((ROOT/'dagger_gear_sets_DEV0.32.json').read_text())['routes'] if x['id']=='89-extract-extract')

class RampTrial(SetTrial):
    def __init__(self,a,b,seed,snapshot,hands,policy,threshold,target,delay,local='replace',extra='none',swap=.15):
        self.hands=hands;self.policy=policy;self.want=threshold;self.target=target;self.delay=delay
        self.local=local;self.extra=extra;self.ix=0;self.first_blade=None;self.first_nec=None
        self.peak_imp=0;self.swap_duration=swap
        super().__init__(a,b,seed,snapshot)
    def action(self,k):
        self.ix=0
        if k not in ('knives','whirling'):
            super().action(k)
        else:
            self.change_set(k);c=self.c
            self.stat[k]+=1;rate=c.aps*(1+c.speed)
            dt=1/(rate*.75) if k=='knives' else 1/rate+.6
            cost=(35 if k=='knives' else 71)*1.2*.6
            if self.mana<cost or self.t+dt>c.duration:
                self.advance(.1);self.chan=False;return
            self.mana-=cost;self.mana_used+=cost;self.advance(dt);self.chan=False
            spectral=k=='knives' and self.stealth
            # 12 projectiles at L20, dual wield 35% more. No unallocated projectile supports.
            count=math.floor((12 if k=='knives' else 25)*1.35)
            for i in range(count):
                w=self.hands[i%2]
                if not self.landed(c.projectile_overlap):continue
                raw=self.get_raw(self.co['spectral' if spectral else 'ek' if k=='knives' else 'wb'])*w['raw']/c.raw
                if not spectral:
                    self.hit(raw,0,'generator')
                    if self.rng.random()<c.generator_poison:self.poison(raw,1,'generator')
                n=1 if spectral else self.imp_count(w,True)
                for _ in range(n):
                    self.add_imp(raw*(1 if spectral else 2 if k=='knives' else 3),spectral)
            if not spectral:self.stealth=False
        if self.blades and self.first_blade is None:self.first_blade=self.t
        if self.nec and self.first_nec is None:self.first_nec=self.t
        self.peak_imp=max(self.peak_imp,len(self.imp))
    def imp_count(self,w,inherent):
        if w['base']!='Belmund':return int(inherent)
        if self.local=='off':return int(inherent)
        return 5+(int(inherent) if self.local=='add' else 0)
    def regular_hit(self,raw,kind,mag=0,nec=False):
        w=self.hands[self.ix%2];self.ix+=1
        raw*=w['raw']/self.c.raw
        if not self.landed():return
        c=self.c
        if kind in ('bite','serpent'):raw*=.7;mag*=2
        self.hit(raw,0,kind)
        inherent=(kind=='bite' and c.bite_impale) or (kind=='serpent' and c.bite_impale and c.serpent_impale)
        # Serpent ownership unverified; do NOT give local weapon Impale to it by default.
        n=int(inherent) if kind=='serpent' else self.imp_count(w,inherent)
        if n:
            for _ in range(n):self.add_imp(raw)
        elif self.imp:self.extraction(1+int(c.arm))
        if kind=='bite' and c.bite_poison and self.rng.random()<.6:self.poison(raw,1.2,'bite')
        if mag:self.poison(raw,mag,kind,nec)
        if kind=='bite' and self.t-self.last_rage>=.5:
            self.rage=min(30,self.rage+c.rage_per_hit);self.last_rage=self.t
        self.withering()
    def choose(self):
        c=self.c
        if c.despair and self.t>=self.curse_next and self.t>=self.delay and self.mana>=178*.6:return 'curse'
        if self.policy=='legacy':
            if not (self.reg or self.nec):return 'strike'
            if len(self.blades)<self.target and len(self.imp)>=min(self.want,c.impale_cap):return 'extract'
            if not self.blades and self.t<6 and len(self.imp)<self.want:return 'knives'
            return 'bite'
        if not (self.reg or self.nec):return 'strike'
        # avoid filling weak blades if next bite can rapidly replenish stacks.
        # when 2+ BV poisons are active, convert early if selected.
        active=sum(x[3]=='vortex' for x in self.active_poison())
        if self.policy=='convert' and active>=2:return 'bite'
        if len(self.blades)<self.target and len(self.imp)>=min(self.want,c.impale_cap):return 'extract'
        if self.policy=='knives' and len(self.blades)<self.target and len(self.imp)<self.want:return 'knives'
        if self.policy=='frontload' and self.t<3 and not self.blades:return 'knives'
        return 'bite'
    def run(self):
        c=self.c
        while self.t<c.duration-1e-8:self.action(self.choose())
        assert self.stat['impale_added']==self.stat['impale_extracted']+self.stat['impale_overflow']+self.stat['impale_expired']+len(self.imp)
        assert abs(self.ward-self.c.ward_max-self.ward_recovered+self.ward_spent)<1e-5
        return dict(dps=sum(self.dmg.values())/c.duration,**{f'dps{w}':v for w,v in self.checkpoint.items()},
             first_blade=self.first_blade if self.first_blade is not None else c.duration,
             first_nec=self.first_nec if self.first_nec is not None else c.duration,
             blades=self.stat['blades_created'],extracts=self.stat['impale_extracted'],overflow=self.stat['impale_overflow'],
             swaps=self.stat['swaps'],converted=self.stat['converted'],ward=self.ward,peak_imp=self.peak_imp,
             knives=self.stat['knives'],bite=self.stat['bite'],strike=self.stat['strike'],curse=self.stat['curse'])

def run_one(seed,mode='rare',policy='legacy',threshold=3,target=8,delay=0,local='replace',tier='mid',roll=250,
            snapshot=True,optimistic=False,overlap=.35,swap=.15,contact=.8,orbit=.65,cin=1,matched=False,cap_bonus=0,augment='none'):
    hands,extract=gear(mode,tier,roll)
    if augment!='none':
        if mode!='rare':raise ValueError('rune comparison: rare pair only')
        pct,flat,hybrid,spd=GEAR[tier]
        def iron(w):return dict(w,raw=w['raw']*(1+(pct+hybrid+18)/100)/(1+(pct+hybrid)/100))
        hands=extract=(iron(hands[0]) if augment=='iron' else hands[0],iron(hands[1]))
    if matched:
        # identical *extractor* benchmark 608 raw/s, generator normalized to same raw/s too;
        # preserves each hand's relative raw and actual attack speed.
        def norm(ws):
            p=pair(*ws);scale=608.2465/(2*p['raw']*p['aps'])
            return tuple(dict(w,raw=w['raw']*scale) for w in ws)
        hands,extract=norm(hands),norm(extract)
    r=route()
    opts=dict(arm_applies=optimistic,spectral_combo=optimistic,manifest_rate=1. if optimistic else .4,
              projectile_overlap=overlap,swap_time=swap,contact=contact,orbit_contact=orbit)
    a=config(r['gen_stats'],**opts,**pair(*hands));b=config(r['extract_stats'],**opts,**pair(*extract),cin_extra=cin)
    # One shared rare Cinquedea suffix; not active on double-unique set.
    a=replace(a,impale_cap=a.impale_cap+(cap_bonus if mode!='two' else 0))
    b=replace(b,impale_cap=b.impale_cap+cap_bonus,extra_extract=b.extra_extract+(.3 if augment=='extract' else 0))
    return RampTrial(a,b,seed,snapshot,hands,policy,threshold,target,delay,local,swap=swap).run()

def mean(seeds,**kw):
    z=[run_one(s,**kw) for s in seeds]
    return {k:round(statistics.mean(x.get(k,0) for x in z),3) for k in set().union(*z)}

def merit(x):
    return .4*x['dps5']/325650+.35*x['dps15']/346737+.25*x['dps']/371193

def main():
    screen=[]
    for mode,policy,th,target,delay in itertools.product(('rare','one','two'),('legacy','bite','knives','convert','frontload'),(3,5,8),(8,14),(0,3,6)):
        if policy=='legacy' and (th,target,delay)!=(3,8,0):continue
        p=dict(mode=mode,policy=policy,threshold=th,target=target,delay=delay)
        screen.append(dict(p=p,result=mean(range(1100,1104),**p)))
    # independent holdout on top short-window and balanced policy per gear,
    # including baseline regardless of score.
    selected=[]
    for mode in ('rare','one','two'):
        s=[x for x in screen if x['p']['mode']==mode]
        for x in [next(x for x in s if x['p']['policy']=='legacy'),max(s,key=lambda x:merit(x['result'])),max(s,key=lambda x:x['result']['dps5']),max(s,key=lambda x:x['result']['dps15'])]:
            if x['p'] not in selected:selected.append(x['p'])
    hold=[]
    for p,snapshot,opt,matched in itertools.product(selected,(True,False),(False,True),(False,True)):
        hold.append(dict(p=p,snapshot=snapshot,optimistic=opt,matched=matched,result=mean(range(1200,1212),**p,snapshot=snapshot,optimistic=opt,matched=matched)))
    # Sensitivity for one candidate per type, selected on training only
    sens=[]
    for mode in ('rare','one','two'):
        p=max((x for x in screen if x['p']['mode']==mode),key=lambda x:merit(x['result']))['p']
        for local,overlap,swap,contact in itertools.product(('replace','off','add') if mode!='rare' else ('replace',),(.2,.35,.55),(.15,.35),(.65,.8)):
            sens.append(dict(p=p,local=local,overlap=overlap,swap=swap,contact=contact,result=mean(range(1300,1308),**p,local=local,overlap=overlap,swap=swap,contact=contact,orbit=.5 if contact==.65 else .65)))
    (ROOT/'dagger_ramp_DEV0.33.json').write_text(json.dumps(dict(screen=screen,hold=hold,sens=sens),separators=(',',':'))+'\n')
    print('runs',len(screen)*4+len(hold)*12+len(sens)*8)
    for x in hold:
        if x['snapshot'] and not x['matched'] and not x['optimistic']:
            print(x['p'],{k:round(x['result'][k],2) for k in ('dps5','dps15','dps','first_blade','first_nec','swaps','overflow')})
if __name__=='__main__':main()
