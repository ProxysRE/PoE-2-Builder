"""DEV0.38, conditional boss rotation model, frozen Screamheart Maps snapshot.
No claims of actual character DPS. All unknown tree, target and weapon overlap
parameters are explicit. Run: python dev38_screamheart_fight.py.
"""
from dataclasses import dataclass, replace, asdict
from pathlib import Path
import json, math, random, statistics
from collections import defaultdict
import mode_math as mm
ROOT=Path(__file__).parent
SNAP=json.loads((ROOT/'screamheart_maps_DEV0.37.json').read_text())
_,ROWS=mm.read_data()
def gem(id,lvl,q=20):
    return mm.evaluate(ROWS[id],1,lvl,q)
def cost(ev,supports):
    return math.ceil(ev['fields']['cost']['Mana']*math.prod(1+x/100 for x in supports))
@dataclass(frozen=True)
class Weapon:
    name:str; low:float; high:float; aps:float; crit:float; inc:float; flatlo:float; flathi:float
    ias:float=0; localcrit:float=0; critbonus:float=0; levels:int=0; ailment:float=0
    def physical(self):
        return ((self.low+self.flatlo)*(1+self.inc)+10,(self.high+self.flathi)*(1+self.inc)+18)
    def rate(self):return self.aps*(1+self.ias)
MID=Weapon('Midnight Dirk',16,49,1.8,.17,1.2,10,18,localcrit=.17,critbonus=.12,levels=2)
ORN=replace(MID,name='Ornate Knife (assumed copied mods)',low=17,high=68,aps=1.6,crit=.15)
CIN=Weapon('Cinquedea',15,45,1.75,.15,2.45,26,44,ias=.26,ailment=.31)
@dataclass(frozen=True)
class Scenario:
    name:str='central'; pair:str='set1'; base_level:int=20; quality:int=20
    # Totals are NOT decoded from the exported tree. Only extra unknown modifiers.
    gen_inc:float=2.0; pay_inc:float=1.5; tree_ias:float=.40; crit_inc:float=1.0; crit_bonus:float=.6
    impale_inc:float=1.0; poison_inc:float=1.5; poison_duration:float=.25
    base_cap:int=25; extra_extract:int=1; surpass_chance:float=.50; extra_poison:int=1
    overlap:float=.25; accuracy:float=.95; armor:float=.30; chaos_res:float=.20; lightning_res:float=.40
    threshold:float=20000; mana_max:float=700; mana_regen:float=45; leech:float=.06; leech_cap:float=150
    flask_total:float=400; flask_rate:float=100; warm_dark:float=0; warm_glory:float=0
    shroud_level:int=1; eclipse_level:int=20; retreat_distance_time:float=.35
    extract_poison:bool=True; nova_extract:bool=True; nova_ambush:bool=False
    spectral_festering:bool=False; deadly_reduces_poison:bool=True; maligaro:bool=True
    damage_uptime:float=.9; support:str='Magnified Area II'; repeat:bool=True
    first_melee:bool=False

class Fight:
    def __init__(self,s,seed):
        self.s=s; self.r=random.Random(seed); self.t=0.; self.damage=defaultdict(float)
        self.mana=s.mana_max; self.dark=s.warm_dark; self.glory=s.warm_glory
        self.lastcrit=-100.; self.lastmelee=-100.; self.imp=[];self.poisons=[];self.fest=[]
        self.toxin=0.;self.toxin_last=-100.;self.toxin_end=-100.;self.toxin_immune=-100.
        self.extracted=[];self.shroud_avail=[0.,0.];self.emp=0;self.stealth=False;self.eclipse=-100.
        self.mana_spent=0.;self.mana_leech=0.;self.leech_balance=0.;self.flask=s.flask_total;self.flask_active=False
        self.history={};self.count=defaultdict(int);self.wait=0.;self.first_burst=None;self.first_extract=None;self.max_imp=0;self.peak_poison=0.
        self.wb,self.vs=self.pairs(); self.g=gem('WhirlingBladesPlayer',s.base_level+sum(w.levels for w in self.wb)+2,s.quality)
        self.v=gem('ViperStrikePlayer',s.base_level+sum(w.levels for w in self.vs),s.quality)
        self.n=gem('TriggeredViperStrikeNovaPlayer',self.v['level'],s.quality)
        self.sh=gem('ShroudPlayer',s.shroud_level,s.quality)
        self.ec=gem('EclipsePlayer',s.eclipse_level,s.quality)
        self.gb=gem('GrimBargainPlayer',s.base_level,s.quality)
        self.wb_cost=cost(self.g,[20,10,20,20,20])
        self.v_cost=cost(self.v,[10,30 if s.support=='Magnified Area II' else 20])
        self.sh_cost=cost(self.sh,[20,50,10,20]);self.ec_cost=cost(self.ec,[])
        self.max_poison=3+s.extra_poison # shared cap proxy for strike and nova
        self.poison_dur=4*.8*.9*(1+s.poison_duration)
    def pairs(self):
        if self.s.pair=='set1':return (MID,ORN),(MID,ORN)
        if self.s.pair=='set2':return (CIN,CIN),(CIN,CIN)
        if self.s.pair=='split':return (MID,ORN),(CIN,CIN)
        raise ValueError(self.s.pair)
    def aps(self,pair):
        # No intrinsic dual-wield bonus in PoE2 1.0; harmonic mean of local APS.
        return 2/sum(1/w.rate() for w in pair)*(1+self.s.tree_ias+.08)
    def total(self):return sum(self.damage.values())
    def snap(self):
        return {'total':self.total(),'damage':dict(self.damage),'mana':self.mana,'impales':len(self.imp),'darkness':self.dark}
    def tick(self,dt):
        end=min(30,self.t+dt)
        while self.t<end-1e-8:
            h=min(.025,end-self.t)
            for x in (5,10,15,30):
                if self.t<x<self.t+h:h=x-self.t
            self.poisons=[p for p in self.poisons if p[1]>self.t+1e-8]
            if self.poisons:
                h=min(h,min(p[1]-self.t for p in self.poisons))
            rates=sorted((p[0] for p in self.poisons),reverse=True)[:self.max_poison]
            fest=1+.02*min(20,sum(x>self.t for x in self.fest))
            rate=sum(rates)*self.chaos_mult()*fest
            self.damage['poison']+=rate*h;self.peak_poison=max(self.peak_poison,rate)
            if self.t-self.lastcrit<4:self.gain_dark(3*h)
            if self.t-self.eclipse>3 and self.eclipse>=0:
                self.dark=max(0,self.dark-self.ec['stats']['eclipse_base_darkness_drain_per_minute']/60*2**math.floor(self.t-self.eclipse-3)*h)
                if self.dark<=1e-9:self.eclipse=-100
            regen=self.s.mana_regen*h
            leech=min(self.leech_balance,self.s.leech_cap*h)
            self.leech_balance-=leech
            self.mana_leech+=min(leech,max(0,self.s.mana_max-self.mana-regen))
            self.mana=min(self.s.mana_max,self.mana+regen+leech)
            if self.flask>0 and (self.mana<self.s.mana_max*.45 or self.flask_active):
                self.flask_active=True
                amt=min(self.flask,self.s.flask_rate*h)
                self.flask-=amt; self.mana=min(self.s.mana_max,self.mana+amt)
                if self.mana>=self.s.mana_max:self.flask_active=False
            self.t+=h
            for x in (5,10,15,30):
                if abs(self.t-x)<1e-7:self.history[x]=self.snap()
        self.t=end
    def gain_dark(self,x):
        if self.eclipse>=0:x*=.2
        gained=min(30-self.dark,x)
        self.dark+=gained
        self.glory=min(100,self.glory+gained)
    def ambush(self):
        if not self.stealth and self.eclipse<0:return 1.
        spent=(30 if self.eclipse>=0 else self.dark)*(1+self.gb['stats']['skill_buff_grants_skills_count_as_consuming_darkness_amount_+%']/100)
        if self.eclipse<0:self.dark=0.
        self.stealth=False
        return 1+.02*spent
    def action(self,name,cost,time):
        if self.t>=30:return False
        if cost>self.s.mana_max:
            self.wait+=30-self.t;self.tick(30-self.t);return False
        while self.mana+1e-7<cost and self.t<30:
            self.tick(.05);self.wait+=.05
        if self.t>=30:return False
        self.mana-=cost;self.mana_spent+=cost;self.count[name]+=1
        self.tick(time/max(.05,self.s.damage_uptime))
        return self.t<30-1e-8
    def chaos_mult(self):return (1-self.s.chaos_res)*(1.2 if self.t<self.toxin_end else 1)
    def hit(self,w,coef,inc,amb,kind,heft=False,brutal=False):
        if self.r.random()>self.s.accuracy:return None
        a,b=w.physical()
        if heft:b*=1.3
        phys=self.r.uniform(a,b)*coef
        light=self.r.uniform(2,56)*coef
        if brutal:phys+=(phys+light)*.30;light*=.50
        crit=self.r.random()<min(1,w.crit*(1+w.localcrit)*(1+self.s.crit_inc+.32))
        c=1+(1+sum(x.critbonus for x in (self.wb if kind=='wb' else self.vs)))*(1+self.s.crit_bonus+.30) if crit else 1
        if crit:self.lastcrit=self.t
        return phys*(1+inc)*amb*c,light*(1+inc)*amb*c
    def direct(self,kind,p,l,chaos=0):
        ph=p*(1-self.s.armor);self.damage[kind]+=ph+l*(1-self.s.lightning_res)+chaos*self.chaos_mult()
        self.leech_balance+=ph*self.s.leech
    def add_imp(self,x):
        self.imp.append(x);self.imp=sorted(self.imp,reverse=True)[:self.s.base_cap]
        self.max_imp=max(self.max_imp,len(self.imp))
    def extract(self):
        n=2+int(self.s.maligaro)+self.s.extra_extract
        if self.r.random()<self.s.surpass_chance:n+=1
        n=min(n,len(self.imp)); x=sum(self.imp[:n]);self.imp=self.imp[n:]
        if n:
            self.count['extracted']+=n; self.extracted.extend([self.t]*n)
            if self.first_extract is None:self.first_extract=self.t
            self.damage['spectral_explosion']+=.6*x*self.chaos_mult()
            if self.s.spectral_festering and self.poisons:self.fest.extend([self.t+8]*n)
            if self.t-self.toxin_last>8:self.toxin=0
            if self.t>=self.toxin_immune:
                self.toxin+=.6*x*self.chaos_mult()/(5*self.s.threshold)
                self.toxin_last=self.t
                if self.toxin>=1:
                    self.toxin_end=self.t+5;self.toxin_immune=self.t+17;self.toxin=0
        return x
    def generator(self):
        if not self.action('wb',self.wb_cost,1/self.aps(self.wb)+.6):return
        amb=self.ambush();extra=0 if amb==1 else (amb-1)/.02
        attempts=math.floor((self.g['stats']['base_number_of_projectiles']+extra)*1.35)
        coef=self.g['fields']['baseMultiplier']*(1.35 if self.t-self.lastmelee<4 else 1)
        ramp=.04*min(10,sum(self.t-x<8 for x in self.extracted))
        for i in range(attempts):
            if self.r.random()>self.s.overlap:continue
            val=self.hit(self.wb[i%2],coef,self.s.gen_inc,amb,'wb',True,True)
            if val is None:continue
            p,l=val;self.direct('wb_hit',p,l)
            self.add_imp(p*.3*3*(1+.30+self.s.impale_inc+ramp))
            self.count['wb_hits']+=1
    def shroud(self):
        k=min(range(len(self.shroud_avail)),key=self.shroud_avail.__getitem__)
        if self.shroud_avail[k]>self.t:return False
        self.tick(self.s.retreat_distance_time)
        if not self.action('shroud',self.sh_cost,1/(self.aps(self.vs)*.8)):return False
        self.shroud_avail[k]=max(self.t,max(self.shroud_avail))+9/.6 # sequential recharge
        self.stealth=True;self.gain_dark(10);return True
    def eclipse_use(self):
        if self.glory<100 or self.eclipse>=0:return
        if self.action('eclipse',self.ec_cost,.75):
            self.glory=40 if self.r.random()<.25 else 0;self.eclipse=self.t
    def payoff_hit(self,w,coef,amb,kind):
        new=self.s.support
        mul=1.3 if new=='Close Combat II' else 1.
        val=self.hit(w,coef*mul,self.s.pay_inc,amb,kind)
        if val is None:return
        p,l=val
        chaos=(p+l)*.2 if new=='Chaos Attunement' else 0
        x=self.extract() if kind=='viper_hit' or self.s.nova_extract else 0.
        self.direct(kind,p*.7,l*.7,chaos*.7)
        self.damage['spectral_added']+=x*self.chaos_mult()
        stat=self.v['stats'] if kind=='viper_hit' else self.n['stats']
        base=(p+chaos)*(.7 if self.s.deadly_reduces_poison else 1)+(x if self.s.extract_poison else 0)
        poison=.2*base*(1+stat['active_skill_poison_effect_+%_final']/100)*2*1.3*(1+self.s.poison_inc+sum(w.ailment for w in self.vs))
        self.poisons.append((poison,self.t+self.poison_dur))
        if kind=='viper_hit':self.lastmelee=self.t
    def viper(self):
        if not self.action('viper',self.v_cost,1/(self.aps(self.vs)*.85)):return
        was_ambush=self.stealth or self.eclipse>=0
        amb=self.ambush()
        if self.imp and self.first_burst is None:self.first_burst=self.t
        if was_ambush:self.emp=int(self.v['stats']['viper_strike_on_first_hit_from_stealth_empower_the_next_X_melee_attacks_to_trigger_poison_nova'])
        for w in self.vs:self.payoff_hit(w,self.v['fields']['baseMultiplier']*.7,amb,'viper_hit')
        if self.emp>0:
            w=self.vs[self.count['viper']%2]
            self.payoff_hit(w,self.n['fields']['baseMultiplier'],amb if self.s.nova_ambush else 1,'nova_hit');self.emp-=1
    def run(self):
        if self.s.first_melee:self.viper()
        while self.t<30:
            if len(self.imp)<self.s.base_cap and (self.first_burst is None or self.s.repeat):
                self.generator();continue
            self.eclipse_use()
            self.shroud()
            self.viper()
            # Spend remaining impales; don't throw more until existing burst is extracted.
            while self.imp and self.t<30:self.viper()
            if not self.s.repeat:
                self.tick(30-self.t);break
        return {'damage':{str(k):self.history[k]['total'] for k in (5,10,15,30)},'components':dict(self.damage),'peak_poison_dps':self.peak_poison,
                'first_burst_s':self.first_burst,'first_extract_s':self.first_extract,'max_impales':self.max_imp,'mana_spent':self.mana_spent,
                'mana_wait_s':self.wait,'mana_leech':self.mana_leech,'flask_used':self.s.flask_total-self.flask,'actions':dict(self.count),'mana_end':self.mana,
                'wb_cost':self.wb_cost,'viper_cost':self.v_cost,'levels':[self.g['level'],self.v['level']]}
def aggregate(s,n=180):
    rs=[Fight(s,seed).run() for seed in range(n)]
    def stats(x):
        a=sorted(x);return {'p10':round(a[int(.1*(len(a)-1))],2),'median':round(statistics.median(a),2),'p90':round(a[int(.9*(len(a)-1))],2)}
    keys=('peak_poison_dps','first_burst_s','max_impales','mana_spent','mana_wait_s','mana_leech','flask_used','mana_end')
    out={k:stats([r[k] for r in rs if r[k] is not None]) if any(r[k] is not None for r in rs) else None for k in keys}
    out['damage']={k:stats([r['damage'][k] for r in rs]) for k in ('5','10','15','30')}
    out['components_mean']={k:round(sum(r['components'].get(k,0) for r in rs)/n,2) for k in set().union(*(r['components'] for r in rs))}
    out['actions_mean']={k:round(sum(r['actions'].get(k,0) for r in rs)/n,2) for k in set().union(*(r['actions'] for r in rs))}
    out['burst_completion']=round(sum(r['first_burst_s'] is not None for r in rs)/n,3)
    out['wb_cost']=rs[0]['wb_cost'];out['viper_cost']=rs[0]['viper_cost'];out['levels']=rs[0]['levels']
    return {'inputs':asdict(s),'outputs':out}
def main():
    c=Scenario()
    cases=[c,replace(c,name='low_overlap',overlap=.10),replace(c,name='high_overlap',overlap=.45),
           replace(c,name='no_extracted_poison',extract_poison=False),replace(c,name='split_pair',pair='split'),replace(c,name='cinquedea_pair',pair='set2'),
           replace(c,name='warm',warm_dark=30,warm_glory=100),replace(c,name='low_mana',mana_max=500,mana_regen=25,leech=.03,flask_total=0),
           replace(c,name='low_tree',gen_inc=1,pay_inc=.8,impale_inc=.5,poison_inc=.6,crit_inc=.5,crit_bonus=.3,extra_extract=0,base_cap=20,extra_poison=0),
           replace(c,name='high_tree',gen_inc=3,pay_inc=2.5,impale_inc=1.8,poison_inc=2.5,crit_inc=1.5,crit_bonus=.9,extra_extract=2,base_cap=30,extra_poison=2),
           replace(c,name='ab_close_combat',support='Close Combat II'),replace(c,name='ab_chaos_attunement',support='Chaos Attunement'),
           replace(c,name='no_nova_extract',nova_extract=False),replace(c,name='retreat_setup',first_melee=True),
           replace(c,name='single_cycle',repeat=False),replace(c,name='deadly_hit_only',deadly_reduces_poison=False),
           replace(c,name='no_maligaro',maligaro=False),replace(c,name='baseline_gems18',base_level=18)]
    out={'source':SNAP['link'],'version':'DEV0.38','runs_per_case':180,'warning':'Conditional damage; tree multipliers, overlap, mana, enemy mitigation and missing gear unverified. Not actual DPS. No BV boss rotation.', 'cases':[aggregate(s) for s in cases]}
    (ROOT/'screamheart_fight_DEV0.38.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    for r in out['cases']:
        x=r['outputs'];print(r['inputs']['name'],*[round(x['damage'][str(t)]['median']/t) for t in (5,10,15,30)],x['first_burst_s'],x['mana_wait_s']['median'],x['burst_completion'])
if __name__=='__main__':main()
