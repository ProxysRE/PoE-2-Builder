"""DEV0.11: revised crossbow damage + per-hit shock/exposure/ground-bolt simulation.
Voluntary bounded chaining hypotheses; no recursive detonation, no price claims.
"""
import math,collections,random,statistics,json,itertools,copy
from functools import lru_cache
from pathlib import Path
import dev10_compare as old, dev06_compare as v, dev05_mechanics as d, build_configs as b, gear_model as g, combat_model as c, tree_plan as t, crossclass as cc
ROOT=Path(__file__).parent
DT=old.DT
SKILLS={
 'blast':('StormblastBoltsPlayer',2,0,{'lightning':1},True),
 'impact':('StormblastBoltsPlayer',1,0,{'lightning':.6,'physical':.4},True),
 'gal':('GalvanicRoundsPlayer',1,1,{'lightning':.7,'physical':.3},False),
 'beam':('GalvanicRoundsPlayer',2,1,{'lightning':1},False),
 'det':('ExplosiveShotPlayer',2,2,{'fire':.8,'physical':.2},True)}
EFFECTS=[['StormblastBoltsAmmoPlayer','StormblastBoltsPlayer'],['GalvanicRoundsAmmoPlayer','GalvanicRoundsPlayer'],['ExplosiveShotAmmoPlayer','ExplosiveShotPlayer']]
GEM_CANDIDATES=(
 ('Elemental Armament II','Lightning Attunement','Efficiency II','Rapid Attacks II','Elemental Penetration','Lightning Mastery','Supercritical','Heightened Accuracy II','Shock','Lightning Exposure','Nimble Reload'),
 ('Elemental Armament II','Lightning Attunement','Efficiency II','Rapid Attacks II','Elemental Penetration','Lightning Mastery','Supercritical','Heightened Accuracy II','Shock','Lightning Exposure','Nimble Reload','Mana Leech','Lasting Shock'),
 ('Elemental Armament II','Fire Attunement','Efficiency II','Rapid Attacks II','Elemental Penetration','Supercritical','Heightened Accuracy II','Nimble Reload','Mana Leech'))
@lru_cache(None)
def group(idx,names):return b.group(('Stormblast','Galvanic','Explosive Shot')[idx],EFFECTS[idx],list(names))
def group_names(gr):return tuple(x['name'] for x in gr['supports'])
def mods_for(gr,skill):
    result=collections.Counter()
    for x in gr['supports']:
        if skill in x['applies_structurally_to']: result.update(x['stats'])
    return result
@lru_cache(None)
def skillrow(sk,mode,level,quality):return b.statrow(sk,mode,level,quality)
def active_level(q,idx,skill):
    l=q['skill_levels'][idx];return min(40,l+int(mods_for(q['support_groups'][idx],skill).get('supported_lightning_skill_gem_level_+',0)))
def hit(q,key,enemy_res=50,evasion=1800,exposed=False,full=False,low=False):
    skill,mode,idx,conv,area=SKILLS[key];gr=q['support_groups'][idx]
    level=active_level(q,idx,skill);quality=q.get('quality',[0,0,0])[idx]
    sr=skillrow(skill,mode,level,quality);stat=sr['stats'];coef=sr['fields'].get('baseMultiplier')
    if coef is None:
        # Snapshot omits Stormblast impact coefficient at effective level 25.
        # Retain exact lower level coefficient, not interpolation or zero mana.
        assert (skill,mode,level)==('StormblastBoltsPlayer',1,25)
        coef=skillrow(skill,mode,24,quality)['fields']['baseMultiplier']
    sup=mods_for(gr,skill);gs=collections.Counter(q['gear_stats']);w=q['weapon_stats']
    phys=w['physical_mean'];base={k:phys*conv.get(k,0) for k in ('physical','fire','cold','lightning')}
    for k in ('fire','cold','lightning'):base[k]+=gs['added_'+k]+q.get('weapon_elemental',{}).get(k,0)
    total=sum(base.values())
    for k in ('fire','cold','lightning'):base[k]+=total*sup['non_skill_base_all_damage_%_to_gain_as_'+k]/100
    raw=125*q['accuracy']*(1+sup['support_additional_accurary_rating_+%_final']/100)/(q['accuracy']*(1+sup['support_additional_accurary_rating_+%_final']/100)+.3*evasion)
    chance=min(1,raw/100)
    if full and sup['cannot_miss_against_full_life_enemies']:chance=1
    crit=(w['local_crit']*(1+q['crit_inc']/100)+(.25*max(0,raw-100) if q['name']=='Amazon' else 0))*(1+sup['support_critical_damage_critical_strike_chance_+%_final']/100)/100
    bonus=(q['base_crit_bonus']+sup['base_critical_strike_multiplier_+'])*(1+q['crit_bonus_inc']/100)/100
    normal={};critical={}
    for k,f in base.items():
        inc=q['damage_inc'][str((k,area,True))]+gs['inc_'+k+'_damage']+(35 if low and q['name']=='Witchhunter' else 0)
        if k!='physical':inc+=w['global_ele_inc']+gs['inc_elemental_damage_with_attacks']
        more=(1+sup['support_attack_skills_elemental_damage_+%_final']/100 if k!='physical' else 1)*(1+sup['support_deliberation_damage_+%_final']/100)
        less=1
        for others in [('cold','fire'),('cold','lightning'),('fire','lightning')]:
            if k in others:less*=1+sup['support_'+'_and_'.join(others)+'_damage_+%_final']/100
        pen=(q['pen'].get(k,0)+sup['base_penetrate_elemental_resistances_%']+(stat.get('base_reduce_enemy_lightning_resistance_%',0) if k=='lightning' else 0)) if k!='physical' else 0
        rm=.75 if k=='physical' else c.res_mult(enemy_res,pen,20 if exposed and k=='lightning' else 0)
        normal[k]=f*coef*(1+inc/100)*more*less*rm
        critical[k]=normal[k]*(1+bonus)
    return dict(hit=chance,crit=min(1,max(0,crit)),normal=normal,critical=critical,expected=chance*((1-min(1,crit))*sum(normal.values())+min(1,crit)*sum(critical.values())),level=level,shock_chance_mult=(1+stat.get('active_skill_shock_chance_+%_final',0)/100)*(1+sup['support_conduction_chance_to_shock_+%_final']/100)*(1+sup['support_lasting_shock_chance_to_shock_+%_final']/100)*(1+q.get('shock_chance',0)/100),shock_duration=8*(1+sup['shock_duration_+%']/100),exposure_duration=sup['inflict_exposure_for_x_ms_on_shock']/1000,leech_extra=sup['base_mana_leech_from_physical_attack_damage_permyriad']/100)
def reload(q,idx,base_factor):
    stats=mods_for(q['support_groups'][idx],EFFECTS[idx][0])
    # Reload support can apply to Ammo or Attack; never counted twice.
    bonus=max(stats['reload_speed_+%'],mods_for(q['support_groups'][idx],EFFECTS[idx][1])['reload_speed_+%'])
    local_speed=q['weapon_stats']['aps']/g.B[q['weapon']['base']]['weapon']['AttackRateBase']
    return q['weapon_stats']['reload_base']/local_speed/(1+(q['speed_inc']+stats['attack_speed_+%']+q['reload_inc']+bonus)/100)/base_factor
def speed(q,idx,weak=0):
    s=mods_for(q['support_groups'][idx],EFFECTS[idx][1])
    return q['weapon_stats']['aps']*(1+(q['speed_inc']+s['attack_speed_+%']+40*weak)/100)
def cost(q,idx):
    sk=EFFECTS[idx][1];lv=active_level(q,idx,sk)
    return v.skillcost(sk,lv)*c.cost_mult(q['support_groups'][idx])/(1+q['mana_eff']/100)
def projectiles(q):
    return 3+int(q['weapon']['base'] in ('Gemini Crossbow','Runemastered Dyad Crossbow') and q.get('rain_extra',True))
def quality_clip(q,idx):
    return int(skillrow(EFFECTS[idx][0],1,active_level(q,idx,EFFECTS[idx][1]),q.get('quality',[0]*3)[idx])['stats']['base_number_of_crossbow_bolts'])+int(q['weapon']['base']=='Engraved Crossbow')
class Encounter(old.Encounter):
    def prepare(self):
        q=self.q
        self.storm,self.gal,self.exp=q['support_groups']
        self.levels=q['skill_levels'];self.clip=quality_clip(q,0);self.gclip=quality_clip(q,1)
        self.reload=reload(q,0,1);self.det_reload=reload(q,2,.7);self.gal_reload=reload(q,1,.8)
        self.cross_cost={k:cost(q,i) for i,k in enumerate(('bolt','gal','det'))}
        self.shock_until=[-1.]*self.n;self.exposure_until=[-1.]*self.n
        self.shock_strength=min(1,.2*(1+q.get('shock_mag',0)/100));self.shock_ticks=0;self.exposure_ticks=0;self.landed=[];self.inflight=[];self.gal_attempts=0;self.gal_chains=0;self.projectiles_detonated=0;self.hits=0;self.cached={}
        self.rotation=q.get('rotation',{'shots':5,'method':'det'})
        self.hit_cache={} # corrected kernel, per target state with no RNG inside
    def deal(self,i,amount):
        if self.sc.get('ailments',True) and self.shock_until[i]>self.time:amount*=1+self.shock_strength
        return super().deal(i,amount)
    def event(self,i,key,mult=1,cover=1):
        if self.hp[i]<=0 or self.rng.random()>=cover:return False
        full=self.hp[i]>=self.initial-1e-6;low=self.hp[i]<=self.initial*.5
        exp=self.sc.get('ailments',True) and self.exposure_until[i]>self.time
        res=self.enemy_resistance(i);cache=(key,exp,full,low,res)
        if cache not in self.hit_cache:self.hit_cache[cache]=hit(self.q,key,res,self.sc.get('evasion',1800),exp,full,low)
        h=self.hit_cache[cache]
        if self.rng.random()>=h['hit']:return False
        critical=self.rng.random()<h['crit'];vals=h['critical'] if critical else h['normal']
        if critical:vals=self.critical_event(i,h,vals)
        # Actual damage and shock chance are evaluated for this HIT, not the whole clip.
        if self.weak():mult*=1.5
        shock_dmg=vals['lightning']*mult*(1+self.shock_strength if self.shock_until[i]>self.time else 1)
        if self.q['name']=='Witchhunter':shock_dmg*=1+.4*(1-self.concentration[i]/(.3*self.initial))
        self.deal(i,sum(vals.values())*mult);self.hits+=1
        if self.sc.get('ailments',True) and self.hp[i]>0 and shock_dmg>0:
            threshold=self.sc.get('threshold',self.sc['hp']*.1)
            p=min(1,.25*shock_dmg/max(1,threshold)*h['shock_chance_mult'])
            if self.rng.random()<p:
                self.shock_until[i]=max(self.shock_until[i],self.time+h['shock_duration'])
                self.exposure_until[i]=max(self.exposure_until[i],self.time+h['exposure_duration'])
        phys=vals['physical'];typ=sum(vals.values())-phys if self.q.get('oisin') and key in ('gal','beam') else phys
        total=sum(vals.values());leech=(self.q['mana_leech_pct']+h['leech_extra'])/100
        val=min(40000,total)*typ/max(1e-8,total)*leech*self.sc.get('leech_retained',.25)
        if val>0 and (self.time>=self.leech_exp or val>=self.last_leech):self.last_leech=val;self.leech_exp=self.time+1
        return True
    def enemy_resistance(self,i):return self.sc.get("resistance",50)
    def attack_speed(self,idx,weak=0):return speed(self.q,idx,weak)
    def critical_event(self,i,h,vals):return vals
    def reload_background(self):
        for key,due in list(self.reload_due.items()):
            if self.time>=due:
                setattr(self,key+'_clip',{'gal':self.gclip,'storm':self.clip,'det':quality_clip(self.q,2)}[key]);del self.reload_due[key]
    def choose(self):
        q=self.q;weak=self.weak()
        if self.pack:
            if not self.gal_clip:self.request_reload('gal',self.gal_reload)
            else:self.start('gal',1/(4*self.attack_speed(1,weak)),self.cross_cost['gal'])
            return
        n=min(30,projectiles(q)*self.rotation['shots'])
        # Inflight sites are not yet available for detonation.
        if len(self.landed)+projectiles(q)*len(self.inflight)<n and not self.gal_attempts:
            if not self.storm_clip:self.request_reload('storm',self.reload)
            else:self.start('bolt',1/self.attack_speed(0,weak),self.cross_cost['bolt'])
        elif self.inflight:return
        elif not self.landed:self.gal_attempts=0
        elif self.rotation['method']=='gal' and self.gal_attempts<self.rotation.get('max_gal_attempts',3):
            if not self.gal_clip:self.request_reload('gal',self.gal_reload)
            else:self.start('gal',1/(4*self.attack_speed(1,weak)),self.cross_cost['gal'])
        elif not self.det_clip:self.request_reload('det',self.det_reload)
        else:self.start('det',1/(.7*self.attack_speed(2,weak)),self.cross_cost['det'])
    def explode(self,n,by_det):
        count=min(n,len(self.landed));self.landed=self.landed[count:];self.projectiles_detonated+=count
        # Each projectile can be consumed only once; independently sample geometry against boss.
        for _ in range(count):
            if not self.live():break
            if self.event(self.live()[0],'blast',1.3 if by_det else 1,min(1,self.sc['coverage']*self.sc.get('overlap',2)/3)):self.blasts+=1
    def finish(self,a):
        if not self.live():return
        if a=='bolt':
            self.storm_clip-=1;self.inflight.append(self.time+.15)
            if self.storm_clip==0:self.reload_due['storm']=self.time+self.reload;self.actions['reload_storm']+=1
        elif a=='det':
            # Direct impact and each explosion are disjoint hits (cull/concentration/single shock).
            self.event(self.live()[0],'det',cover=self.sc['coverage']);self.explode(len(self.landed),True)
            self.gal_attempts=0;self.det_clip-=1
            if self.det_clip==0:self.reload_due['det']=self.time+self.det_reload;self.actions['reload_det']+=1
        elif a=='gal':
            self.gal_clip-=1
            if self.gal_clip==0:self.reload_due['gal']=self.time+self.gal_reload;self.actions['reload_gal']+=1
            live=self.live();successful=self.event(live[0],'gal')
            if self.pack and successful:
                for i in live[1:3]:self.event(i,'beam',cover=self.sc['coverage'])
            elif not self.pack:
                self.gal_attempts+=1
                # Two chains MAX; only ground bolts as additional destinations, no double hits boss.
                if successful:
                    n=sum(self.rng.random()<self.sc.get('chain_probability',.6) for _ in range(2))
                    n=min(n,len(self.landed));self.gal_chains+=n;self.explode(n,False)
                if not self.landed:self.gal_attempts=0
    def ongoing(self):
        for due in self.inflight:
            if due<=self.time:
                self.landed=(self.landed+[self.time+10]*projectiles(self.q))[-30:]
                if self.live():self.event(self.live()[0],'impact',cover=self.sc['coverage'])
        self.inflight=[x for x in self.inflight if x>self.time]
        self.landed=[x for x in self.landed if x>self.time]
        if self.q['name']=='Witchhunter':
            for i in self.live():
                if self.time-self.last_concentration[i]>5:self.concentration[i]=min(.3*self.initial,self.concentration[i]+.03*self.initial*DT)
        self.shock_ticks+=sum(self.shock_until[i]>self.time for i in self.live())*DT
        self.exposure_ticks+=sum(self.exposure_until[i]>self.time for i in self.live())*DT
    def new_pack(self):
        super().new_pack();self.shock_until=[-1.]*self.n;self.exposure_until=[-1.]*self.n;self.landed=[];self.inflight=[];self.gal_attempts=0
    def run(self):
        r=super().run()
        return dict(**r,shock_target_seconds=self.shock_ticks,exposure_target_seconds=self.exposure_ticks,ground_detonations=self.projectiles_detonated,galvanic_chain_detonations=self.gal_chains,individual_hits=self.hits)
def avg(row,sc,seeds=4,seed0=10431):
    rr=[Encounter(row,sc,seed0+j).run() for j in range(seeds)]
    return {k:statistics.mean(r[k] for r in rr) for k in rr[0]}
