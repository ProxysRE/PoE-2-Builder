"""Common finite encounters, DEV0.10. Scenarios, not measured T15 or market DPS.
One clock, health/overkill, finite mana, action/reload time, pack travel, dodge windows.
Retain existing damage kernels and make unsupported mechanics visible as sensitivity.
"""
import json,math,random,statistics,collections,copy,itertools
from pathlib import Path
import tree_plan as t
import dev08_casters as m,dev08_validation as sv,dev06_compare as v,dev05_mechanics as d,combat_model as c,dev09_poison as p,dev09_minions as minions,gear_model as g
ROOT=Path(__file__).parent
DT=.05
SCENARIOS={
 'boss_static':dict(hp=6_000_000,threshold=100_000,period=0,dodge=0,coverage=1,overlap=2,weakness=0,seconds=60),
 'boss_mobile':dict(hp=6_000_000,threshold=100_000,period=3,dodge=.7,coverage=.8,overlap=2,weakness=0,seconds=60),
 'boss_hard':dict(hp=12_000_000,threshold=400_000,period=3.5,dodge=1,coverage=.65,overlap=1,weakness=0,seconds=60),
 'boss_favorable':dict(hp=6_000_000,threshold=100_000,period=3,dodge=.7,coverage=.8,overlap=3,weakness=.45,seconds=60),
 'pack_light':dict(hp=20_000,n=3,travel=.8,coverage=1,seconds=60),
 'pack_medium':dict(hp=60_000,n=3,travel=1.2,coverage=1,seconds=60),
 'pack_dense':dict(hp=60_000,n=6,travel=1.2,coverage=.75,seconds=60),
 'pack_rare':dict(hp=120_000,n=3,travel=1.5,coverage=.8,seconds=60,rare=True)}
def read(f):return json.loads((ROOT/f).read_text())
def candidates():
    rows=[];cast=read('oracle_refinement_DEV0.8.json')+read('stormweaver_refinement_DEV0.8.json')
    for r in cast:
        q=copy.deepcopy(r['character']);q['archmage_floor']=True
        name=q['name']+' '+('Comet' if r['archetype']=='comet_bomb' else 'Arc')
        rows.append(dict(name=name,kind=r['archetype'],stage=q['stage'],q=q,gear=r['gear'],arch=True))
    for r in read('comparison_DEV0.6.json')['rows']:
        if r['stage']=='entry' or r['name'] not in ('Amazon','Witchhunter'):continue
        gear=copy.deepcopy(read('comparison_DEV0.6.json')['shared_nonweapon_items'][r['stage']])
        u=next((x for x in r['resource_variants'] if x['character'].get('oisin')),None)
        for label,x in [('standard',r['optimized']),('Oisin',u)]:
            if x is None or label=='Oisin' and r['name']!='Amazon':continue
            old=x['character']
            for it in gear.values():it['mods']=[a for a in it['mods'] if g.eligible(a,m.ordinary_base(g.B[it['base']]))]
            v.LOADS[r['stage']]['items'].update(copy.deepcopy(gear));v.cfg.cache_clear()
            q=v.derive(old['name'],old['stage'],old['weapon'],old['route_variant'],list(old['attribute_choices'].values()).count('intelligence'),old.get('oisin',False))
            assert q is not None
            rows.append(dict(name=r['name']+' crossbow '+label,kind='crossbow',stage=q['stage'],q=q,gear=copy.deepcopy(gear),arch=False))
    poison=read('comparison_poison_DEV0.9.json')
    for name in ('Assassin','Pathfinder','Amazon'):
        for st in ('maps','endgame'):
            for rot in ('growth','burst'):
                r=next(x for x in poison if x['name']==name and x['stage']==st and x['rotation']==rot)
                rows.append(dict(name=name+' poison '+rot,kind='poison_'+rot,stage=st,q=r['character'],gear=r['character']['gear'],arch=False))
    for name in ('Lich','Infernalist'):
        for st in ('maps','endgame'):
            r=next(x for x in read('comparison_minion_DEV0.9.json')['rows'] if x['stage']==st and x['name']==name and x['kind']=='storm')
            q=r['character'];z=g.stats([line for i in q['passive_ids']+q['asc']['ids'] for line in t.NS[str(i)]['stats']]);gs=g.nonweapon_stat(q['gear'])
            q['es']=(gs['gear_energy_shield']+gs['flat_energy_shield']+z['flat_energy_shield'])*(1+(gs['inc_energy_shield']+z['inc_energy_shield'])/100)
            rows.append(dict(name=name+' storm minions',kind='minion',stage=st,q=q,gear=q['gear'],arch=False))
    for r in list(rows):
        if r['stage']!='endgame':continue
        x=copy.deepcopy(r);x['stage']='endgame_economy_links';q=x['q']
        if x['kind'] in ('comet_bomb','arc_orb'):
            q['gem']=19;q['slot_plan']={'comet':4,'arc':4,'living':3,'orb':3};q['gem_plan']={'living':17,'orb':17}
        elif x['kind']=='crossbow':
            q['skill_levels']=[q['gem_level']-1,q['gem_level']-1,q['gem_level']-3]
            q['support_groups']=d.ammo_groups(4)
            if q.get('oisin'):q['support_groups'],_=v.oisin_groups(q['support_groups'],'maps')
            # Detonator's third/fourth supports held at four, not counted as three.
        elif x['kind'].startswith('poison'):
            q['gem']-=1;q['groups']=p.support_groups(4)
        else:continue # no mixed-level minion rebuild without deriving spirit/count again
        rows.append(x)
    return rows

class Encounter:
    def __init__(self,row,sc,seed,policy='default'):
        self.r=row;self.q=row['q'];self.kind=row['kind'];self.sc=sc;self.rng=random.Random(seed);self.policy=policy
        self.pack='n' in sc;self.n=sc.get('n',1);self.mana=self.q['mana'];self.regen=self.q['regen'];self.initial=sc['hp']
        self.hp=[self.initial]*self.n;self.time=0.;self.done_at=None;self.kills=0;self.packs=0;self.total=0;self.waste=0
        self.actions=collections.Counter();self.work=0.;self.action=None;self.wait=0.;self.spend=0.;self.mana_wait=0.;self.active=0.;self.dodge_time=0.
        self.inf=0;self.remnants=[];self.orb_left=0;self.orb_exp=0.;self.orb_next=math.inf;self.bomb_exp=-1.;self.bomb_progress=0.
        self.bolts=0;self.bolt_expiry=[];self.storm_clip=0;self.gal_clip=0;self.det_clip=0;self.reload_due={};self.reload_wait=0.;self.pending=[];self.next_minion=0.
        self.concentration=[.3*self.initial]*self.n;self.last_concentration=[-100.]*self.n
        self.gas_exp=-1.;self.regular=[[] for _ in self.hp];self.necro=[[] for _ in self.hp];self.plants=[];self.blasts=0;self.infusions=0
        self.last_leech=0.;self.leech_exp=0.;self.prepare()
    def prepare(self):
        q=self.q;k=self.kind
        if k in ('arc_orb','comet_bomb'):
            self.regen=sv.effective_regen(q,100*self.r['arch'])
            self.spells={a:m.hit(q,a,arch=self.r['arch']) for a in ('arc','orb','comet','living')}
            self.spells['inf_arc']=m.hit(q,'arc',arch=self.r['arch'],infused_arc=True)
            self.spells['inf_comet']=m.hit(q,'comet',2,arch=self.r['arch'])
            self.reappear='49189' in set(map(str,q['ascendancy']['ids']))
            self.arc_chains=m.mode('arc',1,self.spells['arc']['level'])['stats']['number_of_chains']
            self.orb_chains=m.mode('orb',1,self.spells['orb']['level'])['stats']['number_of_chains']
        elif k=='crossbow':
            self.storm,self.gal,self.exp=q['support_groups'];self.levels=q.get('skill_levels',[q['gem_level']]*3)
            self.clip=int(d.ammo_stat('StormblastBoltsAmmoPlayer',self.levels[0])['base_number_of_crossbow_bolts'])
            self.gclip=int(d.ammo_stat('GalvanicRoundsAmmoPlayer',self.levels[1])['base_number_of_crossbow_bolts'])
            self.reload=q['weapon_stats']['reload_base']/(1+q['reload_inc']/100)
            self.det_reload=q['weapon_stats']['reload_base']/(1+q['reload_inc']/100+(.6 if d.has(self.exp,'Nimble Reload') else 0))/.7
            self.cross={}
            for key,grp,level,skill,mode,conv,area in [('bolt',self.storm,self.levels[0],'StormblastBoltsPlayer',2,{'lightning':1},True),('impact',self.storm,self.levels[0],'StormblastBoltsPlayer',1,{'lightning':.6,'physical':.4},True),('gal',self.gal,self.levels[1],'GalvanicRoundsPlayer',1,{'lightning':.7,'physical':.3},False),('beam',self.gal,self.levels[1],'GalvanicRoundsPlayer',2,{'lightning':1},False),('det',self.exp,self.levels[2],'ExplosiveShotPlayer',2,{'fire':.8,'physical':.2},True)]:
                self.cross[key]=v.hit(q,grp,conv,v.coeff(skill,mode,level),area,True)
            self.cross_cost={key:v.skillcost(sk,lv)*c.cost_mult(gr)/(1+q['mana_eff']/100) for key,sk,lv,gr in [('bolt','StormblastBoltsPlayer',self.levels[0],self.storm),('gal','GalvanicRoundsPlayer',self.levels[1],self.gal),('det','ExplosiveShotPlayer',self.levels[2],self.exp)]}
        elif k.startswith('poison'):
            self.pdata=p.build_skills({**q,'ordinary_targets':self.pack and not self.sc.get('rare',False)})
        else:
            self.minion_stats=minions.output(q,presence=1,uptime=1)
    def live(self):return [i for i,h in enumerate(self.hp) if h>1e-7]
    def deal(self,i,amount):
        if amount<=0 or self.hp[i]<=0:return 0
        if self.q['name']=='Witchhunter':
            amount*=1+.4*(1-self.concentration[i]/(.3*self.initial))
            self.concentration[i]=max(0,self.concentration[i]-amount);self.last_concentration[i]=self.time
            # Cull on a hit against a target already below its threshold; not automatic on crossing.
            if self.hp[i]<=self.initial*(.05 if not self.pack else .10 if self.sc.get('rare') else .35):amount=max(amount,self.hp[i])
        actual=min(amount,self.hp[i]);self.hp[i]-=actual;self.total+=actual;self.waste+=max(0,amount-actual)
        if self.hp[i]<1e-7:
            self.hp[i]=0;self.kills+=1
            self.mana=min(self.q['mana'],self.mana+self.q.get('mana_kill',0))
            if self.q['name']=='Witchhunter' and self.pack and self.rng.random()<.1:
                # Conservative unscaled physical corpse explosion; undead/demon doubled chance not credited.
                for j in self.live():
                    if self.rng.random()<self.sc['coverage']:self.deal(j,.75*self.initial)
        return actual
    def targets(self,cap,coverage=1):
        ids=self.live()
        return [i for j,i in enumerate(ids[:int(cap)]) if self.rng.random()<coverage]
    def spell_damage(self,key):
        h,_=sv.sample(self.rng,self.spells[key]['distribution']);return h
    def start(self,a,duration,cost):
        if self.mana+1e-8<cost:self.mana_wait+=DT;return
        self.mana-=cost;self.spend+=cost;self.action=a;self.work=max(DT,duration);self.actions[a]+=1
    def choose(self):
        k=self.kind;q=self.q
        if k in ('comet_bomb','arc_orb'):
            if self.pack and (k=='comet_bomb' or self.policy=='arc_only'):
                key='inf_arc' if self.inf>0 and k=='arc_orb' else 'arc'
            elif k=='arc_orb':
                key='orb' if not self.orb_left else 'inf_arc' if self.inf>0 else 'arc'
            else:
                key='inf_comet' if self.inf>0 else 'living' if self.bomb_exp<=self.time else 'comet'
            s=self.spells[key];self.start(key,1/s['rate'],s['cost'])
        elif k=='crossbow':
            weak=self.weak()
            sp=lambda group:q['weapon_stats']['aps']*(1+(q['speed_inc']+d.extra_att_speed(group)+40*weak)/100)
            if self.pack:
                if not self.gal_clip:self.request_reload('gal',self.reload/.8)
                else:self.start('gal',1/(4*sp(self.gal)),self.cross_cost['gal'])
            elif self.bolts<5:
                if not self.storm_clip:self.request_reload('storm',self.reload)
                else:self.start('bolt',1/sp(self.storm),self.cross_cost['bolt'])
            elif not self.det_clip:
                self.request_reload('det',self.det_reload)
            else:self.start('det',1/(sp(self.exp)*.7),self.cross_cost['det'])
        elif k.startswith('poison'):
            gas=self.pdata['gas'];key='gas' if self.gas_exp<=self.time+1/gas['speed'] else ('burst' if self.pack or k=='poison_burst' or len(self.plants)>8 else 'toxic')
            skill=self.pdata[key];self.start(key,1/skill['speed'],skill['cost'])
    def request_reload(self,key,duration):
        if key not in self.reload_due:
            self.reload_due[key]=self.time+duration
            self.actions['reload_'+key]+=1
        self.reload_wait+=DT
    def reload_background(self):
        for key,due in list(self.reload_due.items()):
            if self.time>=due:
                setattr(self,key+'_clip',{'gal':self.gclip,'storm':self.clip,'det':1}[key])
                del self.reload_due[key]
    def weak(self):return int(not self.pack and self.q['name']=='Amazon' and self.hp[0]/self.initial<=self.sc.get('weakness',0))
    def expire_orb(self):
        self.orb_left=0;self.orb_next=math.inf;self.inf+=1
        if self.reappear:self.remnants.append(self.time+3)
    def orb_hit(self):
        if not self.orb_left:return
        for i in self.targets(self.orb_chains+1,self.sc['coverage']):self.deal(i,self.spell_damage('orb'))
        self.orb_left-=1
        if self.orb_left<=0:self.expire_orb()
    def poison_add(self,i,key,mult=1):
        s=self.pdata[key]
        if self.hp[i]<=0 or (self.q['name']=='Assassin' and self.regular[i]):return
        if self.rng.random()<s['hit']:
            crit=1+s['crit_bonus'] if self.rng.random()<s['crit'] else 1
            self.regular[i].append((self.time+s['duration'],s['poison']*crit*mult,s['extra_stack']))
    def finish(self,a):
        k=self.kind;cov=self.sc['coverage'];live=self.live()
        if not live:return
        if k in ('arc_orb','comet_bomb'):
            if a=='orb':self.orb_left=6;self.orb_exp=self.time+12;self.orb_next=self.time+4
            elif a=='living':self.bomb_exp=self.time+15;self.bomb_progress=0
            elif a in ('arc','inf_arc'):
                if a=='inf_arc':self.inf=max(0,self.inf-1);self.infusions+=1
                for j,i in enumerate(self.live()[:int(self.arc_chains+1+(6 if a=='inf_arc' else 0))]):
                    if j==0 or self.rng.random()<self.sc['coverage']:self.deal(i,self.spell_damage(a))
                if self.orb_left:self.orb_hit()
            else:
                if a=='inf_comet':self.inf=max(0,self.inf-1);self.infusions+=1
                self.pending.append((self.time+.55,'comet',self.spell_damage(a),a=='inf_comet'))
        elif k=='crossbow':
            if a=='bolt':
                self.storm_clip-=1;self.bolt_expiry.append(self.time+10);self.bolts=len(self.bolt_expiry)
                # Exactly one potential impact per fired set, not 3; impact delay from snapshot.
                self.pending.append((self.time+.15,'bolt_impact',self.cross['impact']['expected'],False))
                if self.storm_clip==0:self.reload_due['storm']=self.time+self.reload;self.actions['reload_storm']+=1
            elif a=='det':
                # One bolt may overlap more than once in prior hypothesis; never unconditional.
                mult=1.5 if self.weak() else 1
                # Target mobility affects whether each detonation hits; 1..3 intersections are scenarios.
                hit=sum(self.rng.random()<cov for _ in range(self.bolts*self.sc['overlap']))
                self.deal(live[0],(hit*self.cross['bolt']['expected']*1.3+self.cross['det']['expected'])*mult);self.blasts+=hit
                self.leech(self.cross['det']);self.bolts=0;self.bolt_expiry=[];self.det_clip=0;self.reload_due['det']=self.time+self.det_reload;self.actions['reload_det']+=1
            elif a=='gal':
                self.gal_clip-=1;h=self.cross['gal'];beam=self.cross['beam']
                if self.gal_clip==0:self.reload_due['gal']=self.time+self.reload/.8;self.actions['reload_gal']+=1
                # First target primary, two distinct secondaries; no beam overlap on main target.
                self.deal(live[0],h['expected'])
                if len(live)>1:
                    for i in live[1:3]:
                        if self.rng.random()<cov:self.deal(i,beam['expected'])
                # Conservative, non-stacking one-instance approximation, optional Oisin.
                self.leech(h,elemental=self.q.get('oisin',False))
        elif k.startswith('poison'):
            s=self.pdata[a]
            if a=='gas':
                self.gas_exp=self.time+s['cloud'];self.deal(live[0],s['direct']*cov)
            elif a=='toxic':self.plants=(self.plants+[(0.,0.)]*4)[-12:]
            else:
                self.deal(live[0],s['direct']*cov)
                for i in live:
                    if self.rng.random()<cov:self.poison_add(i,'burst')
    def leech(self,h,elemental=False):
        total=sum(h['normal'].values())
        typ=total-h['normal'].get('physical',0) if elemental else h['normal'].get('physical',0)
        value=min(40000,total)*typ/max(1e-8,total)*self.q['mana_leech_pct']/100*.25
        # Strongest non-stacking representative 1-second instance; no instant credit.
        if self.time>=self.leech_exp or value>=self.last_leech:
            self.last_leech=value;self.leech_exp=self.time+1
    def ongoing(self):
        k=self.kind;cov=self.sc['coverage'];q=self.q
        if k in ('arc_orb','comet_bomb'):
            for x in self.remnants:
                if self.time>=x:self.inf+=1
            self.remnants=[x for x in self.remnants if x>self.time]
            if self.orb_left:
                if self.time>=self.orb_exp:self.expire_orb()
                elif self.time>=self.orb_next:self.orb_hit();self.orb_next+=4
            for due,typ,h,infused in self.pending:
                if due>self.time:continue
                if self.live() and self.rng.random()<cov:
                    self.deal(self.live()[0],h)
                    if not infused and self.time<=self.bomb_exp:
                        self.bomb_progress+=h
                        if self.bomb_progress>=2*self.sc['threshold']:
                            if self.live():self.deal(self.live()[0],self.spell_damage('living'))
                            self.bomb_exp=-1;self.inf+=1
                            if self.reappear:self.remnants.append(self.time+3)
            self.pending=[x for x in self.pending if x[0]>self.time]
        if k=='crossbow':
            for due,typ,h,_ in self.pending:
                if due<=self.time and self.live() and self.rng.random()<cov:
                    self.deal(self.live()[0],h);self.leech(self.cross['impact'])
            self.pending=[x for x in self.pending if x[0]>self.time]
            self.bolt_expiry=[x for x in self.bolt_expiry if x>self.time];self.bolts=len(self.bolt_expiry)
            if self.q['name']=='Witchhunter':
                for i in self.live():
                    if self.time-self.last_concentration[i]>5:self.concentration[i]=min(.3*self.initial,self.concentration[i]+.03*self.initial*DT)
        if k.startswith('poison'):
            gas=self.pdata['gas'];tox=self.pdata['toxic'];gason=self.time<self.gas_exp
            for i in self.live():
                for exp,amt,extra in self.regular[i]:
                    if exp<=self.time and q['name']=='Assassin' and self.rng.random()<.5:self.necro[i].append((self.time+16,amt))
                self.regular[i]=[x for x in self.regular[i] if x[0]>self.time];self.necro[i]=[x for x in self.necro[i] if x[0]>self.time]
                cap=1 if q['name']=='Assassin' else (q['stacks']+max([x[2] for x in self.regular[i]]+[0]))*(2 if q['name']=='Pathfinder' else 1)
                dmg=sum(sorted((x[1] for x in self.regular[i]),reverse=True)[:cap])+sum(x[1] for x in self.necro[i])+(gas['poison']*cov if gason else 0)
                self.deal(i,dmg*DT)
            plants=[]
            for stored,elapsed in self.plants:
                stored+=gas['poison']*.5*DT if gason else 0;elapsed+=DT*(1+.01*stored/max(.001,tox['pustule_rate']))
                if elapsed>=15*(1+q['skill_duration']/100):
                    mult=1+3*min(1,stored/max(1,tox['pustule_threshold']))
                    if self.live() and self.rng.random()<self.sc.get('overlap',2)/4*cov:
                        i=self.live()[0];self.deal(i,tox['explosion']*mult);self.poison_add(i,'toxic',mult);self.blasts+=1
                else:plants.append((stored,elapsed))
            self.plants=plants
        if k=='minion' and self.time>=self.next_minion:
            x=self.minion_stats;self.next_minion=self.time+1/(x['actions_s']*q['count'])
            if self.rng.random()<.75*cov:
                for i in self.targets(3):self.deal(i,x['per_hit'])
    def new_pack(self):
        self.hp=[self.initial]*self.n;self.concentration=[.3*self.initial]*self.n;self.last_concentration=[-100.]*self.n;self.regular=[[] for _ in self.hp];self.necro=[[] for _ in self.hp];self.pending=[]
        self.gas_exp=-1;self.plants=[];self.orb_left=0;self.orb_next=math.inf;self.remnants=[];self.bomb_exp=-1
        # Carried loaded bolts / collected infusions / mana persist; previous ground effects do not.
    def run(self):
        for tick in range(1,math.ceil(self.sc['seconds']/DT)+1):
            self.time=tick*DT
            self.mana=min(self.q['mana'],self.mana+(self.regen+(self.last_leech if self.time<self.leech_exp else 0))*DT)
            if self.kind=='crossbow':self.reload_background()
            if self.wait>0:
                self.wait-=DT
                if self.wait<=1e-8:self.wait=0;self.new_pack()
                continue
            dodge=not self.pack and self.sc['period']>0 and self.time%self.sc['period']>=self.sc['period']-self.sc['dodge']
            self.ongoing()
            if not self.live():
                if not self.pack:self.done_at=self.time;break
                self.packs+=1;self.wait=self.sc['travel'];self.action=None;self.work=0;continue
            if dodge:self.dodge_time+=DT;continue
            if self.kind=='minion':continue
            if self.action is None:self.choose()
            if self.action is not None:
                self.active+=DT;self.work-=DT
                if self.work<=1e-8:
                    a=self.action;self.action=None;self.finish(a)
                if not self.live():
                    if not self.pack:self.done_at=self.time;break
                    self.packs+=1;self.wait=self.sc['travel'];self.action=None;self.work=0
        ts=self.done_at or self.sc['seconds']
        return dict(damage=self.total,dps=self.total/ts,kills=self.kills,packs=self.packs,ttk=self.done_at or self.sc['seconds'],finished=self.done_at is not None,remaining_hp=sum(self.hp),waste=self.waste,actions=sum(self.actions.values()),active_s=self.active,spent_mana=self.spend,mana_wait_s=self.mana_wait,mana_left=self.mana,reload_wait_s=self.reload_wait,infusions=self.infusions,blasts=self.blasts,dodge_s=self.dodge_time)

def avg(row,sc,policy='default',seeds=12):
    rr=[Encounter(row,sc,8381+j,policy).run() for j in range(seeds)]
    return {k:statistics.mean(x[k] for x in rr) for k in rr[0]}
def main():
    out=[]
    for row in candidates():
        x={}
        for name,sc in SCENARIOS.items():
            x[name]=avg(row,sc)
            if row['kind']=='arc_orb' and 'n' in sc:
                # Separate policy results; choose faster mapping policy as config choice, not per-run oracle.
                a=avg(row,sc,'arc_only')
                if a['kills']>x[name]['kills']:x[name]={**a,'policy':'arc_only'}
                else:x[name]['policy']='orb_arc'
        out.append({**row,'results':x})
        print(row['stage'],row['name'],round(x['boss_mobile']['dps']),round(x['pack_medium']['kills'],1),round(x['pack_dense']['kills'],1),flush=True)
    (ROOT/'comparison_DEV0.10.json').write_text(json.dumps({'scenarios':SCENARIOS,'seed_count':12,'rows':out},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
