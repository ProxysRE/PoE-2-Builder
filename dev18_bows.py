"""Finite bow charge spender and rod screen; synthetic geometry and repeat timing.
No multi-hit Spiral Volley, infinite rain overlap, or free charges."""
import json,math,collections,itertools,statistics,re,copy
from functools import lru_cache
import dev17_spenders as prev
u,w,d,x,g,c=prev.u,prev.w,prev.d,prev.x,prev.g,prev.c
ROOT=d.ROOT
IDS={'arrow':'LightningArrowPlayer','rod':'LightningRodPlayer','rain':'RainOfArrowsPlayer','spiral':'SpiralVolleyPlayer','barrage':'BarragePlayer'}
SC=('boss_mobile','boss_hard','pack_dense','pack_rare')
POL=('arrow','rod','barrage','rain','spiral')
NAMES=('Deadeye','Amazon','Witchhunter','Assassin','Master at Arms')
@lru_cache(None)
def groups(st,style,policy):
    n=d.ST[st][4]
    offense=['Elemental Armament II','Lightning Attunement','Rapid Attacks II','Efficiency II','Elemental Penetration']
    if style=='pen':offense=['Elemental Armament II','Lightning Attunement','Elemental Penetration','Efficiency II','Rapid Attacks II']
    main={k:d.b.group(k,[IDS[k]],(offense if k in ('arrow','rod') else ['Elemental Armament II','Lightning Attunement','Efficiency II','Heightened Charges','Elemental Penetration'])[:n]) for k in ('arrow','rod','rain','spiral') if k=='arrow' or k==policy or (k=='rod' and policy=='barrage')}
    if policy=='barrage':main['barrage']=d.b.group('barrage',[IDS['barrage']],['Efficiency II','Cooldown Recovery II','Heightened Charges','Perpetual Charge','Rapid Casting II'][:n])
    if policy!='arrow':main['mark']=w.mark_group(st)
    return main
def asc_plans(a,prof):
    plans=d.asc_options(prof,a);name=a['name']
    if name=='Deadeye':
        plans=[p for p in a['plans'] if p['points']==8 and {'23508','37336','30'}<=set(p['notable_ids'])]
    if name=='Witchhunter':plans=[p for p in a['plans'] if p['points']==8 and {'3704','37078','46535','61973'}<=set(p['notable_ids'])]
    if name=='Amazon':plans=[p for p in a['plans'] if p['points']==8 and {'9294','35187','41008','55796'}<=set(p['notable_ids'])]
    if name=='Assassin':plans=[p for p in plans if '12799' in p['notable_ids']]
    return plans[:2]
def bow_gear(gear,st,premium=False):
    # White quiver with its actual implicit, no speculative rare mods.
    stage=next(s for s in g.STAGES if s['name']==('maps' if st=='maps' else 'endgame'))
    it=g.item('Broadhead Quiver',stage)
    if premium:
        for k in ('DamageWithBowSkills','PhysicalDamage','GlobalIncreaseProjectileSkillGemLevel','Dexterity'):
            assert d.caster.ordinary_add(it,k,stage)
    return dict(gear,Quiver=it)
def extra_bow(q,lines):
    def val(pattern):
        return sum(int(m[1]) for raw in lines for l in d.t.plain(raw).splitlines() if (m:=re.fullmatch(pattern,l)))
    q['speed_inc']+=val(r'(\d+)% increased attack speed with bows')
    q['crit']=min(1,q['crit']+q['weapon']['stats']['crit_probability']*val(r'(\d+)% increased critical hit chance with bows')/100)
    q['pen']={k:val(fr'damage penetrates (\d+)% (?:{k}|elemental) resistances?') for k in ('fire','cold','lightning')}
    q['proj_speed']=val(r'(\d+)% increased projectile speed')
    q['extra_arrows']=val(r'(\d+) additional arrows')
    q['charge_stats']=dict(u.charge_stats(lines))
    return q
def derive(st,prof,a,plan,weapon,gear,style,policy,route=None,attrs=None,mark_tree=None,extra_req=None,premium=False,mark_l=16,groups_override=None):
    gp=groups_override or groups(st,style,policy);it=bow_gear(gear,st,premium);gs=g.nonweapon_stat(it)
    q=d.derive('bow',st,prof,a,plan,weapon,('bow',it,gs),policy,custom_groups=gp,custom_route=route,custom_attrs=attrs,extra_req=extra_req)
    if not q:return None
    lines=w.lines(a['class'],q['passive_ids'],plan)+[z for i in it.values() for z in g.lines(i)]
    extra_bow(q,lines);q['proj_levels']=gs['projectile_levels'];q['mark']=None
    if 'mark' in gp:
        m=mark_tree or dict(shared=q['passive_ids'],set1=[],set2=[])
        q['mark']=w.mark_params(a['class'],m,plan,st,gp['mark'],q,q,mark_l)
    q['skill_data']={k:skill(q,k) for k in gp if k!='mark'}
    return q
def skill(q,k):
    sup=u.supstats(q['groups'][k]);ss=q['weapon']['stats'];lev=q['gem'] if k=='barrage' else int(q['gem']+ss['projectile_levels']+q['proj_levels'])
    lev=min(40,lev);r=d.b.statrow(IDS[k],1,lev,20);f,s=r['fields'],r['stats']
    cost=f['cost']['Mana']*math.prod(1+x['manaMultiplier']/100 for x in q['groups'][k]['supports'])*(1+sup['support_inspiration_cost_+%_final']/100)/(1+q['mana_eff']/100)
    rate=ss['aps']*(1+(q['speed_inc']+sup['attack_speed_+%'])/100)*(1+f.get('attackSpeedMultiplier',0)/100)
    duration=1/rate/(1+sup['support_scattershot_skill_speed_+%_final']/100)+f.get('additionalAttackTime',0)
    if k=='barrage':
        return dict(cost=cost,duration=.7/(1+sup['base_cast_speed_+%']/100),cdr=sup['support_cooldown_reduction_cooldown_recovery_+%']+q['cdr'],cooldown=f['cooldown'],added_cd=s['empower_barrage_cooldown_%_of_attack_time']/100,repeats=int(s['empower_barrage_base_number_of_barrage_repeats']),repeat_mult=1-s['empower_barrage_damage_-%_final_with_repeated_projectiles']/100,hold=s['base_osm_duration']/1000,double=sup['chance_%_to_double_effect_of_removing_charges']/100,refund=sup['charge_skip_consume_chance_%']/100)
    p=q['parts'].copy();conv=s.get('active_skill_base_physical_damage_%_to_convert_to_lightning',0)/100;p['lightning']+=p['physical']*conv;p['physical']*=1-conv
    p['lightning']+=sum(p.values())*sup['non_skill_base_all_damage_%_to_gain_as_lightning']/100
    raw={}
    for typ,amt in p.items():
        area=k in ('rod','rain');inc=q['inc'][f'{typ}|True|False|{area}']+(q['ele_inc'] if typ in ('fire','cold','lightning') else 0)
        mult=(1+sup['support_attack_skills_elemental_damage_+%_final']/100) if typ in ('fire','cold','lightning') else 1
        if typ in ('cold','fire'):mult*=1+sup['support_cold_and_fire_damage_+%_final']/100
        raw[typ]=amt*f['baseMultiplier']*(1+inc/100)*mult*(1+sup['support_multiple_damage_+%_final']/100)
    return dict(level=lev,cost=cost,duration=duration,raw=raw,pen={el:q['pen'][el]+sup['base_penetrate_elemental_resistances_%'] for el in q['pen']},stats=s,double=sup['chance_%_to_double_effect_of_removing_charges']/100,arrows=int(max(1,s.get('base_number_of_projectiles',1)+q['extra_arrows']+sup['number_of_additional_projectiles'])),shock=1+s.get('active_skill_shock_chance_+%_final',0)/100)
class Encounter(c.Encounter):
    def prepare(self):
        self.k=self.q['skill_data'];self.an=set(self.q['asc']['notable_ids']);self.charges=0;self.charge_until=0.;self.gain=0;self.spent=0;self.expired=0;self.refund=0;self.tail=0;self.mark_i=-1;self.mark_left=0;self.mark_until=-1.;self.mark_next=0.;self.barrage_next=0.;self.buff=0;self.buff_until=-1.;self.queue=[];self.rods=[];self.rain=[];self.rain_last=[-100.]*self.n;self.shock_until=[-1.]*self.n;self.hits=collections.Counter();self.uses=collections.Counter();self.rod_placed=0;self.rod_spent=0;self.rod_lost=0;self.rain_created=0;self.rain_processed=0;self.rain_lost=0;self.charge_uses=0;self.shock_ticks=0.;self.mark=self.q['mark']
    def cap(self):return 3+self.q['charge_stats'].get('cap',0)
    def expire(self):
        if self.charges and self.time>=self.charge_until:self.expired+=self.charges;self.charges=0
    def add_charge(self,n):
        self.expire()
        if '37336' in self.an:n+=sum(self.rng.random()<.5 for _ in range(n))
        added=min(n,self.cap()-self.charges);self.charges+=added;self.gain+=added;self.charge_until=self.time+15*(1+self.q['charge_stats'].get('duration',0)/100)
    def consume(self,k,n):
        self.expire();n=min(n,self.charges)
        if not n:return 0
        self.charge_uses+=1
        if k=='barrage' and self.rng.random()<self.k[k]['refund']:self.refund+=n
        else:self.charges-=n;self.spent+=n
        chance=self.k[k]['double']+(.5 if '23508' in self.an else 0)+(.1 if k=='spiral' else 0)
        return n*(2 if self.rng.random()<min(1,chance) else 1)
    def start_skill(self,k):
        p=self.k[k];duration=p['duration']
        if '30' in self.an:duration/=1+.02*self.tail/(1+self.q['speed_inc']/100)
        self.start(k,duration,p['cost'])
        if self.action==k and '30' in self.an:self.tail=min(10,self.tail+1)
    def use_mark(self):
        m=self.mark
        if m and self.policy not in ('no_mark','plain') and (not self.pack or self.sc.get('rare') or self.sc.get('mark_packs')) and self.time>=self.mark_next and (self.mark_left==0 or self.time>=self.mark_until or self.hp[self.mark_i]<=0) and self.mana>=m['cost']:
            self.start('mark',m['cast']+self.sc.get('mark_swap',0),m['cost'])
            if self.action=='mark' and '30' in self.an:self.tail=min(10,self.tail+1)
            return True
        return False
    def choose_inner(self):
        self.expire();k=self.q['policy'];enabled=self.policy!='plain'
        if enabled and self.use_mark():return
        if not enabled:k='arrow'
        if self.policy=='no_spend' and k in ('rain','spiral','barrage'):k='rod' if k=='barrage' else 'arrow'
        if k=='barrage' and not self.pack and self.time>=self.barrage_next and self.buff==0 and self.mana>=self.k['barrage']['cost'] and (self.charges or self.sc.get('barrage_without_charge',True)):
            self.start_skill('barrage');return
        if k in ('rod','barrage') and not self.pack:
            # replenish if total remaining activations too low; never unlimited rods.
            k='rod' if len(self.rods)<self.sc.get('rod_target',3) and not self.queue else 'arrow'
        elif k=='rain':
            k='rain' if not self.rain else 'arrow'
        elif k=='spiral':
            k='spiral' if self.pack or self.charges else 'arrow'
        elif k!='arrow':k='arrow'
        self.start_skill(k)
    def damage(self,i,k,mult=1,cover=1):
        if self.hp[i]<=0 or self.rng.random()>=cover*self.q['hit']:return False
        p=self.k[k];crit=self.rng.random()<self.q['crit'];vals={}
        for typ,v in p['raw'].items():
            res=.75 if typ=='physical' else .7 if typ=='chaos' else (1-max(0,self.sc.get('resistance',50)-p['pen'][typ])/100)
            vals[typ]=v*res
        bonus=self.q['crit_bonus'] if crit else 0
        if crit and i==self.mark_i and self.mark_left>0 and self.time<self.mark_until:
            self.mark_left-=1
            bonus+=self.mark['base_bonus']*(1+self.mark['effect_b']/100)
            if self.mark_left==0 or self.sc.get('charge_per_activation'):self.add_charge(3 if not self.pack else 2 if self.sc.get('rare') else 1)
        amount=sum(vals.values())*(1+bonus)*mult
        if '12799' in self.an and (not self.pack or self.sc.get('rare')):amount*=1.15
        if self.shock_until[i]>self.time:amount*=1.2
        # Witchhunter's exact selected plan handled by common deal.
        self.deal(i,amount);self.hits[k]+=1
        if vals['lightning']>0 and self.hp[i]>0 and self.sc.get('ailments',True):
            if self.rng.random()<min(1,.25*vals['lightning']*(1+bonus)*mult*p['shock']/max(1,self.sc.get('threshold',self.sc['hp']*.1))):self.shock_until[i]=self.time+8.
        leech=min(40000,vals['physical']*(1+bonus)*mult)*(self.q['mana_leech']/100)*.25
        if leech>0 and (self.time>=self.leech_exp or leech>=self.last_leech):self.last_leech=leech;self.leech_exp=self.time+1
        return True
    def shot(self,k,mult=1):
        if not self.live():return
        live=self.live();cov=self.sc['coverage'];i=live[0]
        if k=='arrow':
            if self.damage(i,k,mult,cov):
                for j in live[1:1+min(len(live)-1,int(self.k[k]['stats']['lightning_arrow_maximum_number_of_extra_targets']))]:self.damage(j,k,mult,cov)
                if not self.pack:
                    # Each rod independently limited and cooldown-gated; no rod->rod recursion.
                    for rod in self.rods[:int(self.k[k]['stats']['lightning_arrow_maximum_number_of_extra_targets'])]:
                        if rod[1]>0 and rod[2]<=self.time and self.rng.random()<self.sc.get('rod_chain',.6):
                            rod[1]-=1;rod[2]=self.time+.1;self.rod_spent+=1;self.damage(i,'rod',mult,self.sc.get('rod_contact',cov*.7))
        elif k=='rod':
            p=self.k[k];s=p['stats'];maxrod=int(s['number_of_lightning_rods_allowed'])
            for j in range(p['arrows']):
                self.rod_placed+=1
                if len(self.rods)>=maxrod:self.rod_lost+=self.rods.pop(0)[1]
                self.rods.append([self.time+s['base_skill_effect_duration']/1000,int(s['lightning_rod_number_of_chains_allowed']),self.time+.1])
                if self.live():self.damage(self.live()[0],k,mult,cov if j==0 else cov*self.sc.get('rod_landing_overlap',.4))
                if self.live() and self.rng.random()<s.get('lightning_rod_%_chance_for_additional_burst_on_landing',0)/100:self.damage(self.live()[0],k,mult,cov if j==0 else cov*self.sc.get('rod_landing_overlap',.4))
        elif k=='spiral':
            p=self.k[k];n=self.consume(k,self.charges);multi=(1+p['stats']['spiral_volley_damage_+%_final_when_frenzy_charges_consumed']/100)*(1+n*p['stats']['spiral_volley_damage_+%_final_per_frenzy_charge_consumed']/100) if n else 1
            for j in live[:p['arrows']]:self.damage(j,k,multi,cov)
        elif k=='rain':
            p=self.k[k];n=self.consume(k,1);s=p['stats'];arrows=int(p['arrows']*(1+n*s['rain_of_arrows_projectile_count_multiplier_per_frenzy_charge']/100))
            delay=s['rain_of_arrows_delay_per_arrow']/1000/(1+(s.get('rain_of_arrows_arrow_speed_+%',0)+self.q['proj_speed'])/100)
            if n:delay/=self.sc.get('charged_rain_speed',1.25)
            self.rain=[self.time+.1+h*delay for h in range(arrows)];self.rain_created+=arrows
    def finish(self,k):
        if k=='mark':
            if self.live():
                self.mark_i=self.live()[0];self.mark_left=self.mark['uses'];self.mark_until=self.time+self.mark['duration'];self.mark_next=self.time+self.mark['cooldown']
            return
        self.uses[k]+=1
        if k=='barrage':
            n=self.consume(k,self.charges);p=self.k[k];self.buff=p['repeats']+n;self.buff_until=self.time+p['hold'];return
        self.shot(k)
        if self.buff and k in ('arrow','rod') and self.time<self.buff_until:
            p=self.k['barrage'];dt=self.sc.get('repeat_spacing',.16)*self.k[k]['duration']
            for i in range(self.buff):self.queue.append((self.time+(i+1)*dt,k,p['repeat_mult']))
            self.barrage_next=self.time+min(30,p['cooldown']+p['added_cd']*self.k[k]['duration'])/(1+p['cdr']/100);self.buff=0
            # Repeats occupy attack time; cannot start new actions while repeat sequence fires.
    def ongoing(self):
        self.expire()
        if self.buff and self.time>=self.buff_until:self.buff=0;self.barrage_next=self.time+2
        if self.time>=self.mark_until:self.mark_left=0
        for rod in self.rods:
            if rod[0]<=self.time:self.rod_lost+=rod[1]
        self.rods=[r for r in self.rods if r[0]>self.time and r[1]>0]
        for due,k,mu in self.queue:
            if due<=self.time:self.shot(k,mu)
        self.queue=[e for e in self.queue if e[0]>self.time]
        cov=self.sc.get('rain_contact',.22 if not self.pack else .55)
        for due in self.rain:
            if due>self.time:continue
            self.rain_processed+=1
            if self.live() and self.rng.random()<cov*self.sc['coverage']:
                live=[i for i in self.live() if self.time-self.rain_last[i]>=.12-1e-8]
                if live:
                    i=live[0] if not self.pack else self.rng.choice(live)
                    if self.damage(i,'rain'):self.rain_last[i]=self.time
        self.rain=[due for due in self.rain if due>self.time]
        if '3704' in self.an:
            for i in self.live():
                if self.time-self.last_concentration[i]>5:self.concentration[i]=min(.3*self.initial,self.concentration[i]+.03*self.initial*c.DT)
        self.shock_ticks+=sum(self.shock_until[i]>self.time for i in self.live())*c.DT
    def new_pack(self):
        super().new_pack();self.rod_lost+=sum(r[1] for r in self.rods);self.rain_lost+=len(self.rain);self.rods=[];self.rain=[];self.queue=[];self.shock_until=[-1.]*self.n;self.rain_last=[-100.]*self.n;self.mark_left=0;self.expire()
    def choose(self):
        if self.queue:return
        return self.choose_inner()
    # alias populated below
    def run(self):
        z=super().run();return dict(**z,charges_gained=self.gain,charges_spent=self.spent,charges_expired=self.expired,charges_remaining=self.charges,charge_refunded=self.refund,charge_uses=self.charge_uses,rod_placed=self.rod_placed,rod_spent=self.rod_spent,rod_lost=self.rod_lost,rod_left=sum(r[1] for r in self.rods),rain_created=self.rain_created,rain_processed=self.rain_processed,rain_lost=self.rain_lost,rain_left=len(self.rain),hits=sum(self.hits.values()),rain_hits=self.hits['rain'],spiral_hits=self.hits['spiral'],mark_casts=self.actions['mark'],barrage_uses=self.uses['barrage'],shock_target_seconds=self.shock_ticks)
def avg(q,sc,policy='default',seeds=4,seed0=5371):
    return u.avg(Encounter,dict(q=q,kind='bow'),sc,policy,seeds,seed0)
def proxy(q):
    p=q['skill_data']['arrow'];return sum(p['raw'].values())*q['hit']*(1+q['crit']*q['crit_bonus'])/p['duration']
def main():
    report={'solo':[],'pairs':[]};counts=collections.Counter()
    for st in d.ST:
        for name in NAMES:
            a=next(z for z in d.cat.ASC if z['name']==name);cand=[]
            # Reuse actual weapon frontiers, not all six-affix permutations.
            for prof,plan,weapon,gear,style,pol in ((prof,plan,wp,ge,sty,po) for prof in ('bow_lightning','bow_physical') for plan in asc_plans(a,prof) for wp,ge,sty,po in itertools.product(d.weapons('bow',st),d.gears(st),('speed','pen'),POL)):
                counts['attempts']+=1
                q=derive(st,prof,a,plan,weapon,gear[1],style,pol)
                if q:cand.append((proxy(q),q,style,gear[0]));counts['legal']+=1
            for pol in POL:
                rs=sorted((r for r in cand if r[1]['policy']==pol),key=lambda r:r[0],reverse=True)[:6]
                if not rs:continue
                scores=[]
                for _,q,style,gear in rs:
                    z=avg(q,c.SCENARIOS['boss_mobile'],seeds=2);p=avg(q,c.SCENARIOS['pack_dense'],seeds=2);counts['screen_runs']+=4
                    scores.append((z['dps']/180000+p['kills']/130,q,style,gear))
                _,q,style,gear=max(scores,key=lambda a:a[0]);res={}
                for sc in SC:
                    res[sc]={p:avg(q,c.SCENARIOS[sc],p,8,31019) for p in ('default','plain','no_mark','no_spend')};counts['holdout_runs']+=32
                sens={}
                for label,extra in ([('low',{'rain_contact':.10,'charged_rain_speed':1}),('high',{'rain_contact':.45,'charged_rain_speed':1.5})] if pol=='rain' else [('low',{'rod_chain':.35,'rod_contact':.35,'repeat_spacing':.5}),('high',{'rod_chain':.9,'rod_contact':.9,'repeat_spacing':.1})] if pol in ('rod','barrage') else [('activation',{'charge_per_activation':True})]):
                    sens[label]=avg(q,c.SCENARIOS['boss_mobile']|extra,seeds=8,seed0=31019);counts['sensitivity_runs']+=8
                report['solo'].append(dict(stage=st,name=name,policy=pol,config=q,style=style,gear_template=gear,results=res,sensitivity=sens))
            print(st,name,dict(counts),flush=True)
            report['counts']=dict(counts);(ROOT/'comparison_DEV0.18.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
    # Role split: exact common tree, shared gear and ascendancy; role-specific scenario only.
    for r in d.read('crossbow_refinement_DEV0.11.json'):
        if r['tier']!='budget':continue
        base=r['optimized'];st=r['stage'];name=base['q']['name'];cl=w.v.CANDIDATES[name][0];a=next(z for z in d.cat.ASC if z['name']==name);n=d.ST[st][3];orig=set(base['q']['passive_ids']);gear=base['gear'];asc=base['q']['ascendancy']
        candidates=[q for q in report['solo'] if q['stage']==st and q['name']==name]
        for cap in w.BUDGETS:
            core=w.trim(cl,orig,n-cap,lambda i:w.node_weight(cl,'bow_lightning',i)+w.node_weight(cl,'crossbow_lightning',i))
            bb=w.extend(cl,core,n,'bow_lightning',orig-core)
            if bb is None:continue
            m=w.model(cl,orig,bb,24,n)
            if not m:continue
            for row in candidates:
                q0=row['config'];pol=row['policy'];style=row['style'];weapon=next((z for z in d.weapons('bow',st) if z[0]['base_id']==q0['weapon']['id'] and z[1]['mod_ids']==q0['weapon']['mod_ids']),None)
                if not weapon:continue
                gp=groups(st,style,pol);req=d.dm.support_req(base['q']['support_groups']+list(gp.values()))
                aa=m['shared']+m['set1'];bs=m['shared']+m['set2'];qa=w.crossderive(base,cl,aa,gear,req);qb=derive(st,'bow_lightning',a,asc,weapon,gear,style,pol,w.route_dict(cl,bs),extra_req=req)
                counts['pair_attempts']+=1
                if not qa or not qb:continue
                attrs=w.attribute_pair(cl,m,qa['q'],qb,'crossbow','bow')
                if not attrs:continue
                qa=w.crossderive(base,cl,aa,gear,req,attrs[0]);qb=derive(st,'bow_lightning',a,asc,weapon,gear,style,pol,w.route_dict(cl,bs),attrs[1],extra_req=req)
                if not qa or not qb:continue
                counts['pair_legal']+=1
                zr={}
                for sc in SC:
                    zr[sc]={'bow':avg(qb,c.SCENARIOS[sc],seeds=4,seed0=31019),'crossbow':x.avg(qa,c.SCENARIOS[sc],4,31019)};counts['pair_runs']+=8
                report['pairs'].append(dict(stage=st,name=name,policy=pol,tree=m,gear=gear,attribute_assignments=attrs,bow=qb,crossbow=qa['q'],results=zr))
        print('pairs',st,name,dict(counts),flush=True)
    report['counts']=dict(counts);(ROOT/'comparison_DEV0.18.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':main()
