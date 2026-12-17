"""Finite resource kernels for four previously open families. No free rage,
charges, impales, overlap or ignites. Common DEV0.10 scenario units."""
import collections,itertools,math,statistics,json,copy
from functools import lru_cache
import dev13_melee as d
b,common,cat=d.b,d.common,d.cat
DT=common.DT
PROFILES={'viper':'dagger_impale','whirl':'dagger_impale','bear':'talisman_bear','wolf':'talisman_wolf','wyvern':'talisman_wyvern'}
SPEC={
 'viper':(['ViperStrikePlayer'],['Impale','Heavy Swing','Rapid Attacks II','Efficiency II','Deadly Poison II']),
 'whirl':(['WhirlingBladesPlayer'],['Brutality II','Rapid Attacks II','Efficiency II','Physical Mastery']),
 'vortex':(['BladeVortexPlayer'],['Brutality II','Rapid Attacks II','Efficiency II','Magnified Area II','Physical Mastery']),
 'bear':(['BearMaulPlayer'],['Rage II','Heavy Swing','Rapid Attacks II','Brutality II','Magnified Area II']),
 'calamity':(['WalkingCalamityPlayer','WalkingCalamityMeteorPlayer'],['Fire Attunement','Elemental Armament II','Efficiency II','Prolonged Duration II','Magnified Area II']),
 'wolf':(['WolfShredPlayer'],['Rage II','Heavy Swing','Rapid Attacks II','Cold Attunement','Elemental Armament II']),
 'lunar':(['WolfLunarBlessingPlayer','WolfLunarBlessingBeamAttackPlayer'],['Cold Attunement','Elemental Armament II','Efficiency II','Prolonged Duration II','Cooldown Recovery II']),
 'wyvern':(['WyvernRendPlayer'],['Rage II','Heavy Swing','Rapid Attacks II','Brutality II','Magnified Area II']),
 'breath':(['WyvernFlameBreathPlayer'],['Fire Attunement','Elemental Armament II','Efficiency II','Rapid Attacks II','Cooldown Recovery II']),
 'devour':(['WyvernDevourPlayer'],['Efficiency II','Rapid Attacks II'])}
@lru_cache(None)
def groups(policy,st):
    keys={'viper':['viper','vortex'],'whirl':['whirl','vortex'],'bear':['bear','calamity'],'wolf':['wolf','lunar'],'wyvern':['wyvern','breath','devour']}[policy]
    return {k:b.group(k,SPEC[k][0],SPEC[k][1][:d.ST[st][4]]) for k in keys}
@lru_cache(None)
def gears(st,fam):
    out=list(d.gears(st))
    if fam=="talisman":
        row=next(x for x in d.read("oracle_refinement_DEV0.8.json") if x["character"]["stage"]==("maps" if st=="maps" else "endgame"))
        it=copy.deepcopy(row["gear"])
        for x in it.values():x["mods"]=[a for a in x["mods"] if d.g.eligible(a,d.caster.ordinary_base(d.g.B[x["base"]]))]
        out.append(("intelligence",it,d.g.nonweapon_stat(it)))
    return out
@lru_cache(None)
def mode(e,m,l):return b.statrow(e,m,l)
def skill(q,k,m=1,extra=None):
    e=SPEC[k][0][int(k in ('calamity','lunar') and m>0)]
    md=m if k!='lunar' else 1
    if k=='calamity' and m==0:md=1
    sup=d.names(q,k);ss=q['weapon']['stats']
    l=q['gem'] # granted skill levels deliberately unmodified
    if k not in ('bear','wolf','wyvern'):
        l+=ss['melee_levels'] if k in ('viper','devour') else 0
        l+=int('Physical Mastery' in sup)
    l=int(l);r=mode(e,md,l);f,s=r['fields'],r['stats']
    melee=k in ('viper','bear','wolf','wyvern','devour')
    proj=k=='whirl'
    area=k not in ('whirl',)
    rate=ss['aps']*(1+(q['speed_inc']+20*('Rapid Attacks II' in sup))/100)*(1+f.get('attackSpeedMultiplier',0)/100)*(1+s.get('supplementary_stat_container_attack_speed_+%_final',0)/100)
    duration=1/max(.1,rate)/(.9 if 'Heavy Swing' in sup else 1)+f.get('additionalAttackTime',0)
    # costs from parent skill instead of triggered child
    cost=f.get('cost',{}).get('Mana',0)*math.prod(1+x['manaMultiplier']/100 for x in q['groups'][k]['supports'])*(.6 if 'Efficiency II' in sup else 1)/(1+q['mana_eff']/100)
    if k=='vortex':
        # Paid startup + extraction + recovery each time; no continuous-channel discount.
        cost=f['cost']['ManaPerMinute']/60*(1+q['speed_inc']/100+.2)*duration*3.5*math.prod(1+x['manaMultiplier']/100 for x in q['groups'][k]['supports'])*.6/(1+q['mana_eff']/100)
        duration*=3.5
    p=q['parts'].copy();total=sum(p.values())
    for name,typ,frac in [('Brutality II','physical',.3),('Fire Attunement','fire',.25),('Cold Attunement','cold',.25)]:
        if name in sup:p[typ]+=total*frac
    if extra:p[extra[0]]+=total*extra[1]
    converted={}
    for typ in ('fire','cold','lightning'):
        ratio=s.get('active_skill_base_physical_damage_%_to_convert_to_'+typ,0)/100
        if ratio:converted[typ]=p['physical']*ratio
    p['physical']-=sum(converted.values())
    raw={}
    for typ,amt in p.items():
        mult=1+q['inc'][f'{typ}|{proj}|{melee}|{area}']/100
        if typ in ('fire','cold','lightning'):mult+=q['ele_inc']/100
        if typ in ('fire','cold','lightning') and 'Elemental Armament II' in sup:mult*=1.25
        if typ in ('fire','cold','lightning') and 'Brutality II' in sup:mult*=.5
        if typ in ('cold','lightning') and 'Fire Attunement' in sup:mult*=.5
        if typ in ('fire','lightning') and 'Cold Attunement' in sup:mult*=.5
        if typ=='physical' and 'Heavy Swing' in sup:mult*=1.35
        # PoE2 conversion scales destination, not origin.
        raw[typ]=(amt+converted.get(typ,0))*f.get('baseMultiplier',0)*mult
    dmg=sum(x*(.75 if typ=='physical' else .7 if typ=='chaos' else .5) for typ,x in raw.items())*(.7 if 'Deadly Poison II' in sup else 1)
    return dict(raw=raw,damage=dmg,duration=duration,cost=cost,level=l,stat=s,fields=f)
def kernel(q):
    p=q['policy'];out={p:skill(q,p)}
    if p in ('viper','whirl'):out.update(vortex=skill(q,'vortex'),blade=skill(q,'vortex',2))
    if p=='bear':out.update(calamity=skill(q,'calamity',0),small=skill(q,'calamity',1,('fire',.30)),large=skill(q,'calamity',2,('fire',.30)),emp=skill(q,p,1,('fire',.30)))
    if p=='wolf':
        cold=skill(q,'lunar',0)['stat']['wolf_lunar_blessing_all_damage_%_to_gain_as_cold_damage']/100
        out.update(lunar=skill(q,'lunar',0),beam=skill(q,'lunar',1,('cold',cold)))
        for m in (1,2,3):
            out['wolf'+str(m)]=skill(q,p,m);out['emp'+str(m)]=skill(q,p,m,('cold',cold))
    if p=='wyvern':out.update(breath=skill(q,'breath'),breath_emp=skill(q,'breath',1,('lightning',.5)),devour=skill(q,'devour'),emp=skill(q,p,2,('lightning',.5)))
    return out
def quick(q,k):
    p=q['policy'];s=k[p]
    # Proxy to shortlist equipment, not estimate sustained DPS.
    x=s['damage']/s['duration']
    if p in ('viper','whirl'):x+=k['blade']['damage']*8/(s['duration']+k['vortex']['duration'])
    elif p=='bear':x+=k['small']['damage']*1.5
    elif p=='wolf':x+=k['beam']['damage']*.4
    else:x+=k['breath']['damage']/k['breath']['duration']*.3
    return x*q['hit']*(1+q['crit']*q['crit_bonus'])
class Encounter(common.Encounter):
    def prepare(self):
        self.k=self.r['kernel'];self.p=self.q['policy'];self.an=set(self.q['asc']['notable_ids'])
        self.rage=0.;self.glory=0.;self.last_gain=-100.;self.last_hit_gain=-100.;self.last_update=0.;self.buff=0.;self.next_buff=0.;self.next_meteor=0.;self.meteor_count=0;self.large_last=-100.;self.next_beam=0.;self.beams=[]
        self.impales=[[] for _ in self.hp];self.poison=[[] for _ in self.hp];self.blades=[];self.last_blade=-100.;self.combo=0;self.charges=0;self.charge_exp=0.;self.corpses=0
        self.metrics=collections.Counter()
    def dealt(self,i,amount,hit=True):
        if self.hp[i]<=0 or amount<=0:return
        if '12799' in self.an and (not self.pack or self.sc.get('rare')):amount*=1.15
        if '46535' in self.an:amount*=1+.4*(1-self.concentration[i]/(.3*self.initial))
        if hit and '3704' in self.an:self.concentration[i]=max(0,self.concentration[i]-amount)
        if hit and '61973' in self.an and self.hp[i]<=self.initial*(.05 if not self.pack else .10 if self.sc.get('rare') else .35):amount=max(amount,self.hp[i])
        actual=min(amount,self.hp[i]);self.hp[i]-=actual;self.total+=actual;self.waste+=amount-actual
        if self.hp[i]<1e-7:
            self.hp[i]=0;self.kills+=1;self.corpses+=1;self.mana=min(self.q['mana'],self.mana+self.q['mana_kill'])
    def resources(self):
        start=self.last_update;self.last_update=self.time
        self.rage=max(0,self.rage-5*max(0,self.time-max(start,self.last_gain+4)))
        if self.time>=self.charge_exp:self.charges=0
        if self.time-self.last_blade>=30:self.blades=[]
    def gain(self,n,limit=True):
        if limit and self.time-self.last_hit_gain<.5-1e-7:return
        if limit:self.last_hit_gain=self.time
        old=self.rage;self.rage=min(30,self.rage+n);self.last_gain=self.time
        if self.p=='bear' and self.time>=self.buff:self.glory=min(50,self.glory+max(0,old+n-30))
    def hit(self,i,k,cover=1,stored=0):
        s=self.k[k]
        if self.hp[i]<=0 or self.rng.random()>self.q['hit']*cover:return None
        mult=(1+self.rage/100)*(1+self.q['crit_bonus'] if self.rng.random()<self.q['crit'] else 1)
        self.dealt(i,s['damage']*mult+.75*stored)
        leech=min(40000,s['raw']['physical']*mult*.75)*self.q['mana_leech']/100*.25
        if leech>0 and (self.time>=self.leech_exp or leech>=self.last_leech):self.last_leech=leech;self.leech_exp=self.time+1
        return mult
    def poison_add(self,i,k,m,enhanced=False):
        if self.hp[i]<=0:return
        s=self.k[k];ar=self.q['ailment_rules']
        mag=.2*(s['raw']['physical']+s['raw']['chaos'])*m*(6 if enhanced else 2.2*(2 if 'Deadly Poison II'in d.names(self.q,k) else 1))*(1+self.q['poison_mag']/100)*.7
        faster=1+ar.get('poison_faster',0)/100
        life=4*max(.1,1+ar.get('poison_duration',0)/100)/faster
        if '29074' in self.an:life*=.5
        if '22050' in self.an and self.poison[i]:return
        self.poison[i].append((self.time+life,mag*faster))
    def start_skill(self,k,duration=None,cost=None):
        s=self.k[k];self.start(k,s['duration'] if duration is None else duration,s['cost'] if cost is None else cost)
    def choose(self):
        p=self.p;i=self.live()[0]
        if self.policy=='primary_only':self.start_skill(p if p!='wolf' else 'wolf'+str(self.wolfmode()));return
        if p in ('viper','whirl'):
            if any(self.impales[j] for j in self.live()) and len(self.blades)<50 and self.mana>=self.k['vortex']['cost']:self.start_skill('vortex')
            else:self.start_skill(p)
        elif p=='bear':
            self.start_skill('calamity' if self.glory>=50 and self.time>=self.buff and self.mana>=self.k['calamity']['cost'] else 'emp' if self.time<self.buff else p)
        elif p=='wolf':
            self.start_skill('lunar' if self.rage>=25 and self.time>=max(self.next_buff,self.buff) and self.mana>=self.k['lunar']['cost'] else ('emp' if self.time<self.buff else 'wolf')+str(self.wolfmode()))
        else:
            if self.corpses and self.charges==0 and self.time>=self.buff and self.mana>=self.k['devour']['cost']:self.start_skill('devour',self.k['devour']['duration']/.85)
            elif self.time>=self.next_buff and self.mana>=self.k['breath']['cost']:
                self.start_skill('breath',4+self.k['breath']['duration']*4);self.breath_start=self.time+4*self.k['breath']['duration'];self.breath_next=self.breath_start
                self.breath_key='breath_emp' if self.charges else 'breath'
                if self.charges:self.charges-=1;self.metrics['charges_spent']+=1
                self.next_buff=self.time+6/(1+(self.q['cdr']+40*('Cooldown Recovery II'in d.names(self.q,'breath')))/100)
            elif self.charges and self.time>=self.buff:
                self.charges-=1;self.metrics['charges_spent']+=1;self.buff=self.time+10;self.start_skill('emp')
            else:self.start_skill('emp' if self.time<self.buff else p)
    def wolfmode(self):return 1 if self.combo<2 else 2 if self.combo<5 else 3
    def finish(self,k):
        p=self.p;cov=self.sc['coverage'];live=self.live()
        if not live:return
        if k=='calamity':
            self.glory-=50;self.buff=self.time+10*1.35;self.next_meteor=self.time+.15;self.metrics['buffs']+=1;return
        if k=='lunar':
            self.buff=self.time+(5+.2*self.rage)*1.35;self.rage=0;self.next_buff=self.time+22/(1+(self.q['cdr']+40*('Cooldown Recovery II'in d.names(self.q,'lunar')))/100);self.metrics['buffs']+=1;return
        if k=='devour':
            used=min(3,self.corpses);self.charges=min(3,self.charges+used);self.charge_exp=self.time+20;self.corpses-=used;self.metrics['charges_created']+=used;return
        if k=='breath':
            self.next_buff=self.time+6/(1+(self.q['cdr']+40*('Cooldown Recovery II'in d.names(self.q,'breath')))/100);return
        if k=='vortex':
            i=next((i for i in live if self.impales[i]),None)
            if i is None:return
            stored=max(self.impales[i]);m=self.hit(i,k,cov,stored)
            if m is not None:
                self.impales[i].remove(stored);self.blades.append([self.k['blade']['stat']['blade_vortex_maximum_number_of_hits_per_blade'],self.time+1/self.sc.get('blade_hz',1.5),bool(self.poison[i])]);self.last_blade=self.time;self.metrics['extracted']+=1
            return
        did=False
        for i in live[:(len(live) if p in ('whirl','viper','bear','wolf','wyvern') else 1)]:
            # Whirling Blades limited to one projectile per enemy; area coverage is a scenario assumption.
            for _ in range(2 if p=='wolf' and k.endswith('3') else 1):
                m=self.hit(i,k,cov)
                if m is None:continue
                did=True
                if k in ('viper','whirl') and self.hp[i]>0:
                    if len(self.impales[i])<20:
                        self.impales[i].append(.3*self.k[k]['raw']['physical']*m*(3 if k=='whirl' else 1));self.metrics['impales']+=1
                    if k=='viper':self.poison_add(i,k,m)
                if p=='wolf' and self.time<self.buff and self.time>=self.next_beam:
                    self.next_beam=self.time+1;self.beams.extend((self.time+.95+j*.2,x) for j,x in enumerate([i]+[x for x in live if x!=i][:5]))
        if did and p in ('bear','wolf','wyvern'):self.gain((5 if p=='bear' else 0)+5)
        if p=='wolf':self.combo=(self.combo+1)%6
    def ongoing(self):
        self.resources();cov=self.sc['coverage'];live=self.live()
        for i in live:
            self.poison[i]=[x for x in self.poison[i] if x[0]>self.time]
            n=1+self.q['ailment_rules'].get('poison_stacks',0)+(1 if '29074' in self.an else 0)
            self.dealt(i,sum(sorted((x[1] for x in self.poison[i]),reverse=True)[:n])*DT,False)
        for blade in self.blades:
            if blade[1]>self.time or blade[0]<=0:continue
            blade[1]+=1/self.sc.get('blade_hz',1.5)
            if live:
                i=live[0];m=self.hit(i,'blade',cov*self.sc.get('blade_contact',.75))
                if m is not None:
                    blade[0]-=.35 if self.pack and not self.sc.get('rare') else 1;self.metrics['blade_hits']+=1
                    if blade[2]:self.poison_add(i,'blade',m,True)
        self.blades=[x for x in self.blades if x[0]>1e-8]
        if self.p=='bear' and self.time<self.buff:
            self.gain(5*DT,False)
            if live and self.time>=self.next_meteor:
                self.next_meteor+=.15/(1+min(2,.5*(len(live)-1)));self.meteor_count+=1
                large=self.meteor_count%15==0
                if not large or self.time-self.large_last>=2:
                    if large:self.large_last=self.time
                    for i in live:self.hit(i,'large' if large else 'small',cov*self.sc.get('meteor_contact',.3))
        for due,i in self.beams:
            if due<=self.time:self.hit(i,'beam',cov)
        self.beams=[x for x in self.beams if x[0]>self.time]
        if self.action=='breath' and self.time>=self.breath_next:
            self.breath_next+=self.k[self.breath_key]['duration']
            if self.pack or not self.sc.get('period') or self.time%self.sc['period']<self.sc['period']-self.sc['dodge']:
                for i in live:self.hit(i,self.breath_key,cov)
        self.metrics['rage_integral']+=self.rage*DT
        self.metrics['buff_time']+=DT*(self.time<self.buff)
    def new_pack(self):
        super().new_pack();self.resources()
        self.impales=[[] for _ in self.hp];self.poison=[[] for _ in self.hp];self.beams=[];self.combo=0;self.corpses=0
        # Previous pack's corpses unavailable; carried charges/blades allowed.
    def run(self):
        res=super().run()
        return res|{k:self.metrics[k] for k in ('impales','extracted','blade_hits','buffs','charges_created','charges_spent','rage_integral','buff_time')}
def avg(q,sc,policy='default',seeds=8,seed0=31019):
    row={'q':q,'kind':'dev14','kernel':kernel(q)}
    xs=[Encounter(row,sc,seed0+i,policy).run() for i in range(seeds)]
    return {k:statistics.mean(x[k] for x in xs) for k in xs[0]}
def main():
    counts=collections.Counter();short={};final=[]
    for st in d.ST:
        for p,prof in PROFILES.items():
            fam='dagger' if p in ('viper','whirl') else 'talisman'
            gp=groups(p,st)
            for a in cat.ASC:
                key=st,p,a['name']
                for plan in d.asc_options(prof,a):
                    for w,g in itertools.product(d.weapons(fam,st),gears(st,fam)):
                        counts['attempted']+=1
                        q=d.derive(fam,st,prof,a,plan,w,g,p,custom_groups=gp)
                        if not q:continue
                        counts['legal']+=1
                        s=quick(q,kernel(q))
                        if key not in short or s>short[key][0]:short[key]=(s,q)
            print(st,p,dict(counts),flush=True)
    by=collections.defaultdict(list)
    for (st,p,a),(s,q) in short.items():
        rs={k:avg(q,common.SCENARIOS[k],seeds=3,seed0=5371) for k in ('boss_mobile','pack_dense')};counts['screen']+=6
        by[st,p].append((s,q,rs))
    for key,rows in by.items():
        picks={}
        for metric,col in [('boss_mobile','dps'),('pack_dense','kills')]:
            for s,q,r in sorted(rows,key=lambda x:-x[2][metric][col])[:3]:picks[q['name']]=(s,q)
        for s,q in picks.values():
            res={k:avg(q,sc) for k,sc in common.SCENARIOS.items()};counts['final']+=8*len(res)
            ab={k:avg(q,common.SCENARIOS[k],'primary_only') for k in ('boss_mobile','boss_hard','pack_dense')};counts['ablation']+=24
            sens={str(n):avg(q,common.SCENARIOS['boss_mobile']|dict(blade_hz=(1,1.5,3)[n],blade_contact=(.4,.75,1)[n],meteor_contact=(.15,.3,.5)[n])) for n in range(3)} if q['policy'] in ('viper','whirl','bear') else {}
            counts['sensitivity']+=len(sens)*8
            final.append(dict(character=q,proxy=s,results=res,primary_only=ab,sensitivity=sens))
        print('finalists',key,len(picks),flush=True)
    (d.ROOT/'comparison_DEV0.14.json').write_text(json.dumps(dict(counts=dict(counts),represented=[list(k) for k in short],rows=final),separators=(',',':'),ensure_ascii=False)+'\n')
    print(dict(counts),len(final),flush=True)
if __name__=='__main__':main()
