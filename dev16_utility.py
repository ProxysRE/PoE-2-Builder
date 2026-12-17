"""DEV0.16 first auxiliary-set expansion: timed Elemental Weakness, rarity,
attribute/weapon legality, and actual optional Frenzy expenditure by Charge Regulation.
A same-clock simulation, not live DPS. No unearned charges or unsupported debuffs."""
import collections,copy,itertools,math,re,statistics,json
from functools import lru_cache
import dev15_weapon_sets as w
d,x,t,g,common=w.d,w.x,w.t,w.g,w.common
ROOT=d.ROOT
ATTR=w.ATTR
ST=d.ST
CURSE_REQ={18:137,19:147,20:157}
def curse_stats(lines):
    z=collections.Counter()
    for raw in lines:
        for l in t.plain(raw).splitlines():
            for k,pat in [('effect',r'(\d+)% increased curse magnitudes'),('duration',r'(\d+)% increased curse duration'),('activation',r'(\d+)% faster curse activation'),('area',r'(\d+)% increased area of effect of curses'),('speed',r'(\d+)% increased (?:cast|skill) speed'),('speed',r'curse skills have (\d+)% increased cast speed'),('eff',r'(\d+)% increased mana cost efficiency of curses')]:
                if (m:=re.fullmatch(pat,l)):z[k]+=int(m[1])
    return z
@lru_cache(None)
def cweight(cl,i):
    _,nodes,_=w.graph(cl);n=nodes[i];s=curse_stats(n['stats'])
    return s['effect']*2+s['duration']*.25+s['activation']*.4+s['speed']*.35+s['area']*.09+s['eff']*.12+(.8 if n['attribute'] else 0)
@lru_cache(None)
def group(st,style):
    supports=['Efficiency II','Heightened Curse','Prolonged Duration II','Focused Curse','Rapid Casting II'] if style=='magnitude' else ['Efficiency II','Rapid Casting II','Focused Curse','Prolonged Duration II','Heightened Curse']
    return d.b.group('curse',['ElementalWeaknessPlayer'],supports[:ST[st][4]])
def supstats(gr):
    s=collections.Counter()
    for a in gr['supports']:s.update(a['stats'])
    return s
def utility_wand(base,cl,ss,req,assign=None):
    """Ordinary white low-level wand; its granted chaos bolt is not used.
    Same body gear + asc. Exact attribute choices; no credit for implicit or affixes."""
    _,nodes,_=w.graph(cl);gear=base['gear'];asc=base['q']['ascendancy']
    z=g.stats(w.lines(cl,ss,asc));gs=g.nonweapon_stat(gear)
    lev=next(y['level'] for y in g.STAGES if y['name']==base['q']['stage'])
    req={k:max(req.get(k,0),*(it['requirements'].get(a,0) for it in gear.values())) for k,a in zip(ATTR,('str','dex','int'))}
    gen=sorted(w.generic(cl,ss),key=int)
    raw={k:next(y['base'] for y in t.META['classes'] if y['name']==cl)[i]+z[k]+gs[k] for i,k in enumerate(ATTR)}
    if assign is None:
        need={k:max(0,math.ceil((req[k]-raw[k])/5)) for k in ATTR};n=len(gen)-sum(need.values())
        if n<0:return None
        need['intelligence']+=n;assign=dict(zip(gen,[k for k in ATTR for _ in range(need[k])]))
    if set(assign)!=set(gen) or set(assign.values())-set(ATTR):return None
    attrs={k:raw[k]+5*list(assign.values()).count(k) for k in ATTR}
    if any(attrs[k]<req[k] for k in ATTR):return None
    res={k:gs[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    if min(res[k] for k in ('fire','cold','lightning'))<75:return None
    mana=(30+4*lev+2*attrs['intelligence']+gs['flat_mana']+z['flat_mana'])*(1+(5+gs['inc_mana']+z['inc_mana'])/100)
    regen=mana*.04*(1+(25+gs['inc_mana_regeneration_rate']+z['inc_mana_regeneration_rate'])/100)
    ba=next(r for r in d.BASE.values() if r['name']=='Withered Wand' and r['status']=='ordinary_candidate')
    return dict(name=base['q']['name'],weapon={'base':ba['name'],'id':ba['id'],'mods':[],'requirements':ba['req']},attrs=attrs,requirements=req,attribute_choices=assign,res=res,mana=mana,regen=regen,mana_eff=z['inc_mana_cost_efficiency'],spirit=100+gs['flat_spirit'],passive_ids=sorted(ss,key=int),ascendancy=asc)
def curse_params(cl,m,asc,level,gr,qa,qb,style):
    sr=d.b.statrow('ElementalWeaknessPlayer',1,level);s=sr['stats'];f=sr['fields'];sup=supstats(gr)
    a=curse_stats(w.lines(cl,m['shared']+m['set1'],asc));b=curse_stats(w.lines(cl,m['shared']+m['set2'],asc))
    return dict(level=level,style=style,group=gr,base_reduction=-s['base_skill_buff_all_elements_resistance_%_to_apply'],monster_level_cap=s['skill_curses_cannot_apply_to_targets_above_level'],effect_a=a['effect']+sup['curse_effect_+%'],effect_b=b['effect']+sup['curse_effect_+%'],delay=s['curse_delay_duration_ms']/1000/(1+b['activation']/100)*(1+sup['support_focus_curse_curse_delay_+%_final']/100),duration=s['base_skill_effect_duration']/1000*(1+b['duration']/100)*(1+sup['support_more_duration_skill_effect_duration_+%_final']/100),cast=.7/(1+(b['speed']+sup['base_cast_speed_+%'])/100),cost=f['cost']['Mana']*math.prod(1+z['manaMultiplier']/100 for z in gr['supports'])*(1+sup['support_inspiration_cost_+%_final']/100)/(1+(qb['mana_eff']+b['eff'])/100),radius=s['active_skill_base_area_of_effect_radius']/10*math.sqrt(1+b['area']/100),pool=min(qa['mana'],qb['mana']),regen=min(qa['regen'],qb['regen']))
def derive_curse(base,st,cl,m,l,style,weapon_mode):
    gp=group(st,style);req=d.dm.support_req(base['q']['support_groups']+[gp]);reqb=dict(req);reqb['intelligence']=max(reqb.get('intelligence',0),CURSE_REQ[l])
    a=m['shared']+m['set1'];bb=m['shared']+m['set2'];gear=base['gear']
    qa=w.crossderive(base,cl,a,gear,req)
    def secondary(ch=None):
        if weapon_mode=='locked':
            r=w.crossderive(base,cl,bb,gear,reqb,ch)
            return r['q'] if r else None
        return utility_wand(base,cl,bb,reqb,ch)
    qb=secondary()
    if not qa or not qb:return None
    attr=w.attribute_pair(cl,m,qa['q'],qb,'crossbow','crossbow',preferred=('dexterity','intelligence'))
    if attr is None:return None
    qa=w.crossderive(base,cl,a,gear,req,attr[0]);qb=secondary(attr[1])
    if not qa or not qb:return None
    return dict(**qa,tree=m,secondary=qb,attribute_assignments=attr,curse=curse_params(cl,m,qa['q']['ascendancy'],l,gp,qa['q'],qb,style),weapon_mode=weapon_mode,skills={'I':['Stormblast Bolts','Galvanic Rounds','Explosive Shot'],'II':['Elemental Weakness']},persistent_reservation={'I':0,'II':0})
class CurseEncounter(x.Encounter):
    def prepare(self):
        super().prepare();self.curse=self.r['curse'];self.pending_curse=[];self.until=[-1.]*self.n;self.cast_target=[];self.casts_finished=0;self.cursed_seconds=0.;self.curse_targets=0
        self.mana=min(self.mana,self.curse['pool']);self.regen=self.curse['regen']
    def curse_eligible(self):
        return not self.curse['monster_level_cap'] or self.sc.get('monster_level',82)<=self.curse['monster_level_cap']
    def enemy_resistance(self,i):
        base=super().enemy_resistance(i)
        if self.sc.get('hexproof') or self.sc.get('curse_persistence')=='loss' or self.until[i]<=self.time:return base
        effect=self.curse['effect_a'] if self.sc.get('curse_persistence')=='dynamic' else self.curse['effect_b']
        rarity=.5 if not self.pack else .7 if self.sc.get('rare') else .85 if self.sc.get('magic') else 1
        return base-self.curse['base_reduction']*(1+effect/100)*rarity
    def choose(self):
        enabled=self.policy!='no_curse' and (not self.pack or self.sc.get('rare') or self.policy=='all')
        lead=self.curse['cast']+self.curse['delay'] if self.policy=='early' else 0
        if enabled and self.live() and self.curse_eligible() and not self.pending_curse and not self.inflight and max(self.until[i] for i in self.live())<=self.time+lead and self.mana>=self.curse['cost']:
            self.start('curse',self.curse['cast']+self.sc.get('swap_delay',0),self.curse['cost']);return
        super().choose()
    def finish(self,a):
        if a=='curse':
            self.casts_finished+=1
            targets=tuple(self.live())
            if targets:self.pending_curse.append((self.time+self.curse['delay'],targets))
            return
        super().finish(a)
    def ongoing(self):
        for due,ids in self.pending_curse:
            if due>self.time:continue
            for i in ids:
                if self.hp[i]>0 and self.curse_eligible() and (self.sc.get('curse_persistence')!='loss') and not self.sc.get('hexproof'):
                    # Area/dodge geometry scenario: anchor and other targets separate contacts.
                    cov=self.sc.get('curse_contact',self.sc['coverage'])
                    if self.pack and i!=ids[0]:cov*=min(1,self.curse['radius']/3.1)
                    if self.rng.random()<cov:self.until[i]=self.time+self.curse['duration'];self.curse_targets+=1
        self.pending_curse=[(due,ids) for due,ids in self.pending_curse if due>self.time]
        self.cursed_seconds+=sum(self.until[i]>self.time for i in self.live())*common.DT
        super().ongoing();self.mana=min(self.mana,self.curse['pool'])
    def new_pack(self):
        super().new_pack();self.pending_curse=[];self.until=[-1.]*self.n
    def run(self):
        z=super().run()
        return dict(**z,curse_casts=self.actions['curse'],curse_completed=self.casts_finished,curse_applications=self.curse_targets,curse_target_seconds=self.cursed_seconds)
def avg(cls,row,sc,policy='default',seeds=8,seed0=31019):
    rr=[cls(row,sc,seed0+i,policy).run() for i in range(seeds)]
    return {k:statistics.mean(z[k] for z in rr) for k in rr[0]}
def regulation_params(st):
    l=ST[st][2];s=d.b.statrow('ChargeRegulationPlayer',1,l)
    return dict(level=l,spirit=s['fields']['spiritReservationFlat'],skill_speed=s['stats']['charge_mastery_skill_speed_+%_with_frenzy_charges'],consume_interval=s['stats']['consume_frenzy_power_and_endurance_charge_every_x_ms']/1000,cap=3,duration=15,req=86)
def charge_stats(lines):
    z=collections.Counter()
    for raw in lines:
        for l in t.plain(raw).splitlines():
            for k,pat in [('cap',r'\+(\d+) to maximum frenzy charges'),('duration',r'(\d+)% increased frenzy charge duration'),('recent_speed',r"(\d+)% increased skill speed if you've consumed a frenzy charge in the past 8 seconds"),('recent_dmg',r"(\d+)% increased damage if you've consumed a frenzy charge in the past 8 seconds")]:
                if (m:=re.fullmatch(pat,l)):z[k]+=int(m[1])
    return z
def derive_charge(base,st,cl,m,l):
    gp=w.mark_group(st);reg=regulation_params(st)
    req=d.dm.support_req(base['q']['support_groups']+[gp]);req['dexterity']=max(req.get('dexterity',0),reg['req']);req['intelligence']=max(req.get('intelligence',0),reg['req'])
    rb=dict(req);rb['dexterity']=max(rb['dexterity'],w.MARK_REQ[l])
    a=m['shared']+m['set1'];bb=m['shared']+m['set2'];gear=base['gear']
    qa=w.crossderive(base,cl,a,gear,req);qb=w.crossderive(base,cl,bb,gear,rb)
    if not qa or not qb:return None
    attrs=w.attribute_pair(cl,m,qa['q'],qb['q'],'crossbow','crossbow')
    if not attrs:return None
    qa=w.crossderive(base,cl,a,gear,req,attrs[0]);qb=w.crossderive(base,cl,bb,gear,rb,attrs[1])
    if not qa or not qb or min(qa['q']['spirit'],qb['q']['spirit'])<reg['spirit']:return None
    mp=w.mark_params(cl,m,qa['q']['ascendancy'],st,gp,qb['q'],qa['q'],l)
    sa=charge_stats(w.lines(cl,a,qa['q']['ascendancy']));sb=charge_stats(w.lines(cl,bb,qa['q']['ascendancy']))
    reg['cap']+=min(sa['cap'],sb['cap']);reg['duration']*=1+min(sa['duration'],sb['duration'])/100
    # Extra conditional stats excluded until a full generic modifier hook is available.
    return dict(**qa,mark=mp,tree=m,secondary=qb['q'],attribute_assignments=attrs,reg=reg,persistent_reservation={'I':reg['spirit'],'II':reg['spirit']})
class ChargeEncounter(w.MarkEncounter):
    def prepare(self):
        super().prepare();self.reg=self.r['reg'];self.charges=0;self.expire=0.;self.next_consume=self.reg['consume_interval'];self.gained=0;self.spent=0;self.expired=0;self.charge_time=0.;self.last_charge_clock=0.
    def regulate(self):
        while self.next_consume<=self.time+1e-8:
            if self.expire<=self.next_consume and self.charges:
                self.expired+=self.charges;self.charges=0
            if self.charges and self.policy!='mark_only':self.charges-=1;self.spent+=1
            self.next_consume+=self.reg['consume_interval']
        if self.time>=self.expire and self.charges:self.expired+=self.charges;self.charges=0
    def ongoing(self):
        self.regulate();self.charge_time+=common.DT*(self.charges>0 and self.policy!='mark_only')
        super().ongoing()
    def attack_speed(self,idx,weak=0):
        val=super().attack_speed(idx,weak)
        if self.charges and self.policy!='mark_only':
            # 19% increased skill speed is additive to existing speed;
            # only shot action, no free reload-speed credit.
            sup=x.mods_for(self.q['support_groups'][idx],x.EFFECTS[idx][1])
            val*=1+self.reg['skill_speed']/(100+self.q['speed_inc']+sup['attack_speed_+%']+40*weak)
        return val
    def critical_event(self,i,h,vals):
        before=self.mark_uses;act=self.activations
        vals=super().critical_event(i,h,vals)
        if self.activations>act and (self.mark_uses==0 or self.sc.get('charge_per_activation')):
            n=3 if not self.pack else 2 if self.sc.get('rare') else 1
            new=min(n,self.reg['cap']-self.charges)
            self.gained+=new;self.charges+=new;self.expire=self.time+self.reg['duration']
        return vals
    def run(self):
        z=super().run();return dict(**z,charges_actual_gained=self.gained,charges_spent=self.spent,charges_expired=self.expired,charges_remaining=self.charges,charge_active_seconds=self.charge_time)
def gear_variants(base):
    out=[('original',base)]
    st=next(s for s in g.STAGES if s['name']==base['q']['stage'])
    gear=copy.deepcopy(base['gear'])
    # Substitute legal existing suffixes, never add extra affix slots.
    # Preserve projectile levels, life and all elemental resistances.
    for slot in ('Helmet','Ring 1','Ring 2','Amulet'):
        it=gear[slot];mod=g.pick(g.B[it['base']],'Intelligence',min(st['ilvl'],st['roll_cap'],it['ilvl']))
        if not mod or any(z['group']=='Intelligence' for z in it['mods']):continue
        old=next((z for k in ('ChaosResistance','Strength','ManaLeechPermyriad','ManaRegeneration','CriticalStrikeMultiplier') for z in it['mods'] if z['group']==k and z['type']=='Suffix'),None)
        if old is None:continue
        it['mods'].remove(old);it['mods'].append(dict(**mod,rolls=[g.roll(v) for v in mod['stats']]))
        out.append(('intelligence_'+slot,dict(**{k:v for k,v in base.items() if k!='gear'},gear=copy.deepcopy(gear))))
    return out
def main():
    report={'curses':[],'charges':[],'controls':[]};counts=collections.Counter()
    for row in d.read('crossbow_refinement_DEV0.11.json'):
        if row['tier']!='budget':continue
        base=row['optimized'];q0=base['q'];cl=w.v.CANDIDATES[q0['name']][0];st=row['stage'];n=ST[st][3];orig=set(q0['passive_ids']);name=q0['name']
        scs=('boss_mobile','boss_hard','pack_dense','pack_rare')
        variants=gear_variants(base);control={s:x.avg(base,common.SCENARIOS[s],8,31019) for s in scs};counts['reference_runs']+=32
        report['controls'].append(dict(name=name,stage=st,results=control));cand=[];seen=set()
        for cap,bias in itertools.product(w.BUDGETS,(0,1,3)):
            core=w.trim(cl,orig,n-cap,lambda i:cweight(cl,i)+bias*w.node_weight(cl,'crossbow_lightning',i))
            bb=w.extend(cl,core,n,'curse',orig-core,weight=lambda i:cweight(cl,i))
            if bb is None:continue
            m=w.model(cl,orig,bb,24,n)
            if not m or tuple(m['set2']) in seen:continue
            seen.add(tuple(m['set2']));counts['curse_trees']+=1
            for (gt,gb),l,style,wm in itertools.product(variants,range(18,ST[st][2]+1),('magnitude','fast'),('locked','wand')):
                counts['curse_attempts']+=1
                r=derive_curse(gb,st,cl,m,l,style,wm)
                if not r:continue
                r['gear_variant']=gt;counts['curse_legal']+=1
                for pol in ('default','early','all'):
                    # all = same boss policy as default; reuse once, but separately simulate mapping.
                    z=avg(CurseEncounter,r,common.SCENARIOS['boss_mobile'],pol,2,5371) if pol!='all' else bossdefault
                    if pol=='default':bossdefault=z
                    a=avg(CurseEncounter,r,common.SCENARIOS['pack_dense'],pol,2,5371)
                    counts['screen_runs']+=2+(0 if pol=='all' else 2)
                    cand.append((60*z['dps']/control['boss_mobile']['dps']+60*a['kills']/control['pack_dense']['kills'],r,pol))
        # Best by cap. Include manual no-curse, dynamic, and disappeared.
        for cap in w.BUDGETS:
            rs=[z for z in cand if z[1]['tree']['specialized']==cap]
            if not rs:continue
            _,r,pol=max(rs,key=lambda z:z[0]);res={}
            for s in scs:
                sc=common.SCENARIOS[s];res[s]={}
                for label,extra,p in [('snapshot',{},pol),('dynamic',{'curse_persistence':'dynamic'},pol),('loss',{'curse_persistence':'loss'},pol),('none',{},'no_curse')]:
                    res[s][label]=avg(CurseEncounter,r,sc|extra,p)
                    counts['curse_final_runs']+=8
            sensitivity={}
            for resist in (0,75,100):
                sc=common.SCENARIOS['boss_mobile']|{'resistance':resist}
                sensitivity[str(resist)]={label:avg(CurseEncounter,r,sc,p) for label,p in [('snapshot',pol),('none','no_curse')]}
                counts['resistance_runs']+=16
            report['curses'].append(dict(name=name,stage=st,policy=pol,config=r,results=res,resistance=sensitivity))
        print('curse',st,name,dict(counts),flush=True)
        cand=[];seen=set()
        for cap,bias in itertools.product(w.BUDGETS,(0,1,3)):
            core=w.trim(cl,orig,n-cap,lambda i:w.node_weight(cl,'mark',i)+bias*w.node_weight(cl,'crossbow_lightning',i))
            bb=w.extend(cl,core,n,'mark',orig-core)
            if bb is None:continue
            m=w.model(cl,orig,bb,24,n)
            if not m or tuple(m['set2']) in seen:continue
            seen.add(tuple(m['set2']));counts['charge_trees']+=1
            for (gt,gb),l in itertools.product(variants,(7,13,16,ST[st][2])):
                counts['charge_attempts']+=1
                r=derive_charge(gb,st,cl,m,l)
                if not r:continue
                r['gear_variant']=gt;counts['charge_legal']+=1
                z=avg(ChargeEncounter,r,common.SCENARIOS['boss_mobile'],seeds=3,seed0=5371);counts['screen_runs']+=3
                cand.append((z['dps'],r))
        for cap in w.BUDGETS:
            rs=[z for z in cand if z[1]['tree']['specialized']==cap]
            if not rs:continue
            _,r=max(rs,key=lambda z:z[0]);res={}
            for s in scs:
                sc=common.SCENARIOS[s];res[s]={}
                for label,extra,p in [('regulation',{},'default'),('every_activation',{'charge_per_activation':True},'default'),('mark_only',{},'mark_only'),('none',{},'no_mark')]:
                    res[s][label]=avg(ChargeEncounter,r,sc|extra,p);counts['charge_final_runs']+=8
            report['charges'].append(dict(name=name,stage=st,config=r,results=res))
        print('charge',st,name,dict(counts),flush=True)
    report['counts']=dict(counts);(ROOT/'comparison_DEV0.16.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
    print(counts,flush=True)
if __name__=='__main__':main()
