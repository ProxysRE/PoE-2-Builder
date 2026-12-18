"""DEV0.30 controlled experiment: finite Ward, projectile extraction, Rage.
Uses DEV0.29 common sparse tree scenario; not calibrated live DPS or item pricing.
"""
from dataclasses import dataclass, replace, asdict
from collections import Counter
import itertools, math, json, statistics
from dev29_dagger_cycles import Config,Sim,gem,ROOT
from dev29_dagger_refine import base

@dataclass(frozen=True)
class Experiment(Config):
    strategy:str='vortex' # vortex, shooter, strike
    automation:str='none' # none, swarm, repulsion, manifest, both
    ward_max:float=600
    ward_regen_bonus:float=0
    ward_floor:float=0 # reserved for defense
    rep_cost:float=15 # wave; 47 pessimistic both curse & wave charged
    manifest_cost:float=22 # lvl 16 proxy (7-30 range)
    manifest_rate:float=1.0 # per active minion landed hits/s scenario
    remnant_interval:float=0 # no kill/immobilise assumed on boss by default
    support_profile:str='old' # old, brutal, rage
    group_threshold:int=8 # extraction starts after >= this many stacks
    projectile_hit:float=.5 # per generated blade, no free duplicate
    cin_extra:int=0 # scenario, not verified stacking dual bases
    swap_time:float=.15
    generator_poison:float=.6 # explicit Poison support chance assumption
    rage_per_hit:int=3 # sensitivity; not claimed exact Rage III
    opener:str='auto' # auto, knives, stealth_knives
    path_double:bool=True
    arm_applies:bool=True # uncertain bonus on channel, vary separately
    def __post_init__(self):
        super().__post_init__()
        if self.strategy=='shooter' and not self.arm:raise ValueError('requires arm')
        if self.support_profile not in ('old','brutal','rage'):raise ValueError('support profile')
        if not 0<=self.ward_floor<=self.ward_max:raise ValueError('Ward floor')
        if self.automation not in ('none','swarm','repulsion','manifest','both'):raise ValueError('automation')
        if self.strategy not in ('vortex','shooter','strike'):raise ValueError('strategy')

class Trial(Sim):
    def __init__(self,c,seed):
        # parent swarm automation remains 30 spirit; other sources separately
        super().__init__(c,seed)
        if c.asc=='Pathfinder' and not c.path_double:
            self.poison_duration*=2;self.poison_cap//=2
        if c.instilled:
            # +15% increased duration, additive to tree, before faster
            self.poison_duration+=.6*(.5 if c.asc=='Pathfinder' and c.path_double else 1)/(1+c.poison_fast)
        self.ward=c.ward_max;self.ward_spent=0.;self.ward_overflow=0.;self.ward_recovered=0.
        self.rep_next=1.5;self.minions=[];self.man_tokens=5.;self.rage=0.;self.last_rage=-100.
        self.last_attack=-100.;self.current_set=1;self.action_kind='';self.checkpoint={}
        self.next_remnant=c.remnant_interval or math.inf
        self.co['shoot']=gem('MaligarosPerfectionPlayer',2,c.level)
        self.co['pull']=gem('MaligarosPerfectionPlayer',1,c.level)
        self.last_rep=0.
    def pay(self,n):
        if self.ward-n<self.c.ward_floor-1e-8:
            self.stat['ward_blocked']+=1;return False
        self.ward-=n;self.ward_spent+=n;return True
    def ward_add(self,n):
        actual=min(n,self.c.ward_max-self.ward)
        self.ward+=actual;self.ward_recovered+=actual;self.ward_overflow+=n-actual
    def minion_imp(self):
        # No player multipliers or spectral inheritance. Stored damage small,
        # only count used to create blades is the reason for this source.
        self.imp.append((15.,self.t+self.c.impale_expiry,False));self.stat['impale_added']+=1
        self.stat['manifest_impale']+=1
        if len(self.imp)>self.c.impale_cap:
            self.imp.sort(reverse=True);self.imp.pop();self.stat['impale_overflow']+=1
    def hit(self,phys,chaos,kind):
        super().hit(phys,chaos,kind)
        if kind in ('bite','strike','generator','extraction_hit','vortex_hit','shooter_hit','serpent','pull_hit'):
            self.last_attack=self.t
            c=self.c
            if c.automation in ('manifest','both') and self.man_tokens>=1 and len(self.minions)<12:
                if self.pay(c.manifest_cost):
                    self.man_tokens-=1;self.minions.append(self.t+10);self.stat['manifest_summons']+=1
            if c.automation in ('repulsion','both') and self.t>=self.rep_next:
                if self.pay(c.rep_cost):
                    # Repulsion Wave deals own weapon-independent damage. Exclude
                    # own direct DPS in this pass; track only Impale generation.
                    self.add_imp(160*2.04*self.globals);self.stat['repulsion_impale']+=1
                    self.rep_next=self.t+2.5 # 1.5 delay + 1s lockout conservative
                else:self.rep_next=self.t+.25
    def get_raw(self,coef,m=1):
        return super().get_raw(coef,m)*(1+self.rage/100)
    def regular_hit(self,raw,kind,mag=0,nec=False):
        # preserve RNG and exact base behavior when rage profile disabled
        if self.c.support_profile!='rage':
            return super().regular_hit(raw,kind,mag,nec)
        if not self.landed():return
        if kind=='bite' or kind=='serpent':raw*=.7;mag*=2.
        self.hit(raw,0,kind)
        can_impale=(kind=='bite' and self.c.bite_impale) or (kind=='serpent' and self.c.bite_impale and self.c.serpent_impale)
        if can_impale:self.add_imp(raw)
        elif self.imp:self.extraction(1+int(self.c.arm))
        if kind=='bite' and self.c.bite_poison and self.rng.random()<.6:self.poison(raw,1.2,'bite')
        if mag:self.poison(raw,mag,kind,nec)
        if kind=='bite' and self.t-self.last_rage>=.5:
            self.rage=min(30,self.rage+self.c.rage_per_hit);self.last_rage=self.t
        self.withering()
    def blade_poison(self,raw,chaos,kind):
        c=self.c
        fast=1+c.poison_fast
        extra=.02*self.rage if c.support_profile=='rage' else 0
        # Tacati's Ire replaces Swift and Efficiency only in rage profile.
        swift=c.swift and c.support_profile=='old'
        d=self.poison_duration*(.9 if swift else 1)*fast/(fast+extra)
        mag=6*(2 if c.deadly else 1)*(1.3 if swift else 1)*(fast+extra)/fast
        self.poison(raw+chaos,mag,kind,duration=d)
    def blade_hit(self,b):
        raw,chaos,hits,poisoned=b
        self.hit(raw,chaos,'vortex_hit')
        if poisoned:self.blade_poison(raw,chaos,'vortex')
        self.stat['blade_hits']+=1;self.withering()
    def advance(self,dt):
        end=min(self.t+dt,self.c.duration)
        while self.t<end-1e-8:
            h=min(.1,end-self.t);c=self.c
            self.ward_add(c.ward_max*.05*(1+c.ward_regen_bonus)*h)
            self.man_tokens=min(5.,self.man_tokens+2*h)
            if self.t-self.last_rage>4:self.rage=max(0,self.rage-5*h)
            super().advance(h)
            self.minions=[x for x in self.minions if x>self.t]
            for _ in self.minions:
                if self.rng.random()<min(1.,c.manifest_rate*h):self.minion_imp()
            if self.t>=self.next_remnant:
                # only a clearly labelled effective recovery sensitivity
                self.ward_add(131.);self.next_remnant+=c.remnant_interval
            for window in (5,15,30,120):
                if window not in self.checkpoint and self.t>=window-1e-8:
                    self.checkpoint[window]=sum(self.dmg.values())/window
    def change_set(self,k):
        required=1 if k in ('knives','whirling','bite','strike','shroud') else 2 if k in ('extract','shoot') else self.current_set
        if required!=self.current_set:
            self.advance(self.c.swap_time);self.stat['swaps']+=1;self.current_set=required;self.chan=False
    def make_blade(self,group,poisoned,kind):
        c=self.c;spec=any(x[2] for x in group)
        if spec and poisoned and not c.spectral_combo:spec=False
        raw=self.get_raw(self.co['bv' if kind=='vortex' else 'shoot'],1+(1+(c.quality_extract if kind=='vortex' else 0))*(len(group)-1))
        if c.deadly:raw*=.7
        chaos=raw*.5*spec
        if c.support_profile!='old':
            # 1.0 Brutality II, gain 30% damage as phys (no chaos prohibition);
            # do not chain gain-as into additional chaos gain.
            raw+=(raw+chaos)*.3
        return [raw,chaos,10+3*c.durability,poisoned]
    def group_size(self):
        c=self.c
        return 1+int(c.excision)+int(c.arm and c.arm_applies)+c.cin_extra+int(c.extra_extract)+int(self.rng.random()<c.extra_extract%1)
    def action(self,k):
        c=self.c
        self.change_set(k)
        if self.t>=c.duration-1e-8:return
        if k not in ('extract','shoot','knives','whirling'):
            return super().action(k)
        self.stat[k]+=1;rate=c.aps*(1+c.speed)
        if k in ('knives','whirling'):
            dt=1/(rate*.75) if k=='knives' else 1/rate+.6
            cost=(35 if k=='knives' else 71)*1.2*.6
            if self.mana<cost or self.t+dt>c.duration:
                self.advance(.1);self.chan=False;return
            self.mana-=cost;self.mana_used+=cost;self.advance(dt);self.chan=False
            spectral=k=='knives' and self.stealth
            for _ in range(math.floor((15 if k=='knives' else 25)*1.35)):
                if not self.landed(c.projectile_overlap):continue
                raw=self.get_raw(self.co['spectral' if spectral else 'ek' if k=='knives' else 'wb'])
                if not spectral:
                    self.hit(raw,0,'generator')
                    if self.rng.random()<c.generator_poison:self.poison(raw,1,'generator')
                # corrected from DEV0.29 +100/+200% more => 2x/3x, not 2.5/4
                self.add_imp(raw*(1 if spectral else 2 if k=='knives' else 3),spectral)
            if not spectral:self.stealth=False
            return
        if k=='extract':
            tick=1/(rate*2*1.3);dt=tick+(0 if self.chan else tick*2.50)
            cost=27.23*dt*(1+c.speed)*1.3*(1.1 if c.excision else 1)*(.6 if c.support_profile!='rage' else 1)
            if self.mana<cost or self.t+dt>c.duration:
                self.advance(.1);self.chan=False;return
            self.mana-=cost;self.mana_used+=cost;self.advance(dt);self.chan=True
            if self.imp and self.landed():
                poisoned=bool(self.reg or self.nec)
                a=self.extraction(self.group_size())
                if a:
                    self.hit(self.get_raw(self.co['bv']),0,'extraction_hit')
                    self.blades.append(self.make_blade(a,poisoned,'vortex'));self.blades=self.blades[-50:]
                    self.stat['blades_created']+=1;self.peak_blades=max(self.peak_blades,len(self.blades));self.last_blade=self.t
            return
        # Maligaro channels sequentially, groups each extraction event;
        # max 50 stacks/use, not 50 pre-made projectiles.
        tick=1/(rate*1.3);count=0;blades=[];self.chan=False
        self.advance(.5*tick)
        # bounded loop prevents continuing indefinitely with automated source
        for _ in range(12):
            if not self.imp or count>=50 or self.t+tick+.3*tick>c.duration:break
            cost=31.5*tick*(1+c.speed)*1.3*(.6 if c.support_profile!='rage' else 1)
            if self.mana<cost:break
            self.mana-=cost;self.mana_used+=cost;self.advance(tick)
            if not self.landed():continue
            poisoned=bool(self.reg or self.nec)
            a=self.extraction(min(50-count,self.group_size()))
            if a:
                count+=len(a);blades.append(self.make_blade(a,poisoned,'shooter'))
                self.hit(self.get_raw(self.co['pull']),0,'pull_hit')
        self.advance(.3*tick+.15) # release/travel proxy
        if self.t>=c.duration-1e-8:return
        for raw,chaos,_,poisoned in blades:
            if self.landed(c.projectile_hit):
                self.hit(raw,chaos,'shooter_hit')
                if poisoned:self.blade_poison(raw,chaos,'shooter')
                self.stat['shooter_hits']+=1;self.withering()
        self.stat['shooter_blades']+=len(blades)
        self.stat['max_shoot_extracted']=max(self.stat['max_shoot_extracted'],count)
    def run(self):
        c=self.c
        while self.t<c.duration-1e-8:
            if c.despair and self.t>=self.curse_next and self.mana>=178*.6:k='curse'
            elif c.strategy=='strike':
                k='bite' if len(self.active_poison())>=2 else 'strike'
            elif c.strategy=='shooter':
                if self.active_poison() and self.stat['shooter_hits'] and (any(x[3]=='shooter' for x in self.active_poison())): k='bite'
                elif not (self.reg or self.nec):k='strike'
                elif len(self.imp)>=c.group_threshold:k='shoot'
                elif self.active_poison() and len(self.active_poison())>=c.poison_cap:k='bite'
                else:k=c.generator
            else:
                if not (self.reg or self.nec):k='strike'
                elif len(self.blades)<c.target_blades and len(self.imp)>=min(c.group_threshold,c.impale_cap):k='extract'
                elif c.opener!='auto' and not self.blades and self.t<6 and len(self.imp)<c.group_threshold:
                    k='shroud' if c.opener=='stealth_knives' and not self.stealth and self.t>=self.shroud_next else 'knives'
                elif c.bite_impale:k='bite'
                else:k=c.generator
            self.action(k)
        assert self.stat['impale_added']==self.stat['impale_extracted']+self.stat['impale_overflow']+self.stat['impale_expired']+len(self.imp)
        assert abs(self.ward-self.c.ward_max-self.ward_recovered+self.ward_spent)<1e-5
        return dict(dps=sum(self.dmg.values())/c.duration, nec=self.dmg['necrotic_poison']/c.duration,
                    **{f'dps{w}':v for w,v in self.checkpoint.items()}, ward_end=self.ward,ward_spent=self.ward_spent,
                    rep=self.stat['repulsion_impale'],manifest=self.stat['manifest_impale'],summons=self.stat['manifest_summons'],
                    extracts=self.stat['impale_extracted'],blades=self.stat['blades_created']+self.stat['shooter_blades'],
                    hits=self.stat['blade_hits']+self.stat['shooter_hits'],swaps=self.stat['swaps'],converted=self.stat['converted'],
                    max_shoot=self.stat['max_shoot_extracted'],mana=self.mana_used/c.duration)
def scenario(**kw):
    d=asdict(base())
    if kw.get('asc')=='Pathfinder':
        rows=json.loads((ROOT/'dagger_trees_DEV0.29.json').read_text())
        f=Counter(next(x['stats'] for x in rows if x['cls']=='Ranger' and x['mode']=='vortex'))
        d.update(inc=.25+f['inc']/100,speed=.35+f['speed']/100,poison_inc=f['poison']/100,
                 impale_inc=f['impale']/100,poison_duration=4*(1+f['duration']/100),poison_fast=f['fast']/100,
                 poison_cap=1+int(f['cap']),impale_cap=20+int(f['impale_cap']),extra_extract=f['extract']/100)
    d.update(level=20,arm=True,instilled=True,despair=.245,swarm=True,swarm_impale=True,
                            duration=30,quality_extract=.30,serpent_impale=False)
    d.update(automation='none',support_profile='old');d.update(kw)
    if d['automation']=='none':d.update(swarm=False,swarm_impale=False)
    else:d.update(swarm=True,swarm_impale=True)
    if d['support_profile']=='rage':d.update(bite_poison=False)
    return Experiment(**d)
def meanrun(c,seeds):
    a=[Trial(c,s).run() for s in seeds]
    return {k:round(statistics.mean(z.get(k,0) for z in a),3) for k in set().union(*a)}
def run():
    rows=[]
    for strat,asc,auto,support,th in itertools.product(('vortex','shooter','strike'),('Infiltrator','Pathfinder'),('none','swarm','repulsion','manifest','both'),('old','brutal','rage'),(3,8,16)):
        if strat=='shooter' and asc!='Infiltrator':continue
        if strat=='strike' and (th!=3 or auto not in ('none','swarm') or support!='old'):continue
        c=scenario(strategy=strat,asc=asc,arm=asc=='Infiltrator',automation=auto,support_profile=support,group_threshold=th)
        rows.append(dict(config=asdict(c),result=meanrun(c,range(4))))
    rows.sort(key=lambda x:x['result']['dps'],reverse=True)
    selected=[]
    for strat,asc in [('vortex','Infiltrator'),('vortex','Pathfinder'),('shooter','Infiltrator'),('strike','Infiltrator'),('strike','Pathfinder')]:
        for auto in ('none','swarm','both'):
            matches=[x for x in rows if x['config']['strategy']==strat and x['config']['asc']==asc and x['config']['automation']==auto]
            if matches:selected.append(matches[0])
    hold=[]
    for row in selected:
        b=Experiment(**row['config'])
        for duration,contact,ward,cost in itertools.product((30,120),(.65,.8),(600,), (15,47)):
            if b.automation!='both' and cost==47:continue
            c=replace(b,duration=duration,contact=contact,rep_cost=cost,orbit_contact=.50 if contact==.65 else .65)
            hold.append(dict(config=asdict(c),result=meanrun(c,range(100,108))))
    (ROOT/'dagger_automation_DEV0.30.json').write_text(json.dumps(dict(screen=rows,hold=hold),separators=(',',':'))+'\n')
    print('screen',len(rows),'hold',len(hold),'runs',len(rows)*4+len(hold)*8)
    for x in selected:
        c=x['config'];r=x['result']
        print('SCREEN',c['strategy'],c['asc'],c['automation'],c['support_profile'],c['group_threshold'],r['dps'])
    for x in hold:
        c=x['config'];r=x['result']
        if c['contact']==.8 and c['rep_cost']==15:
            print('HOLD',c['strategy'],c['asc'],c['automation'],c['duration'],round(r['dps']),round(r.get('dps5',0)),round(r.get('dps15',0)),round(r['ward_end']),round(r['rep']),round(r['manifest']),round(r['swaps']),round(r['converted']))
if __name__=='__main__':run()
