"""DEV0.13: conditional dagger and sword encounter candidates, not measured DPS.
Uses common DEV0.10 HP/time/coverage scenarios; exact hit tags, resource accounting,
ordinary weapon frontier and validated existing rare gear. Unsupported effects excluded.
"""
import collections,copy,itertools,json,math,random,re,statistics
from pathlib import Path
from functools import lru_cache
import dev12_catalog as cat,dev12_weapon_screen as ws,tree_plan as t,gear_model as g,build_configs as b,dev06_compare as v,dev08_casters as caster,dev09_poison as poison,dev10_compare as common,dev11_crossbow as cross,dev05_mechanics as dm
ROOT=Path(__file__).parent
read=cat.LOAD
ROUTES=read('routes_DEV0.12.json')
AR={(x['profile'],x['asc_id']):x for x in ROUTES['ascendancy_shortlists']}
TR={(x['profile'],x['class']):x for x in ROUTES['routes']}
BASE={x['id']:x for x in read('coverage_DEV0.12.json')['bases']}
MOD={x['id']:x for x in ws.M}
W=read('weapon_screen_DEV0.12.json')['base_frontiers']
ST={'maps':('85_4affix',85,19,108,4),'endgame_economy_links':('90_6affix',90,20,113,5)}
SPEC={'dagger':('dagger_poison','dagger_elemental'),'sword_2h':('sword_2h_bleed',)}
ATTR=('strength','dexterity','intelligence')
PROPS={
 'viper':('ViperStrikePlayer',['Deadly Poison II','Swift Affliction II','Chaos Attunement','Efficiency II','Rapid Attacks II']),
 'volley':('PestilentVolleyPlayer',['Fire Attunement','Elemental Armament II','Efficiency II','Rapid Attacks II','Magnified Area II']),
 'shroud':('ShroudPlayer',['Explosive Retreat','Cooldown Recovery II','Efficiency II','Rapid Attacks II']),
 'fireball':('FireballPlayer',['Rapid Casting II','Efficiency II','Magnified Area II']),
 'leap':('ThunderousLeapPlayer',['Efficiency II','Rapid Attacks II','Magnified Area II']),
 'perforate':('PerforatePlayer',['Deep Cuts II','Swift Affliction II','Heavy Swing','Efficiency II','Brutality II']),
 'haemorrhage':('HaemorrhagePlayer',['Heavy Swing','Brutality II','Efficiency II','Rapid Attacks II','Physical Mastery'])}
@lru_cache(None)
def supports(kind,st,policy):
    n=ST[st][4]
    names=['viper','volley',policy] if kind=='dagger' else ['perforate','haemorrhage']
    return {k:b.group(k,[PROPS[k][0]],PROPS[k][1][:n]) for k in names}
@lru_cache(None)
def mode(k,md,lev):return b.statrow(PROPS[k][0],md,lev)
@lru_cache(None)
def weapons(fam,st):
    rows=[(r,w) for r in W if r['family']==fam and r['stage']==ST[st][0] for w in r['frontier']]
    unique={}
    for key in ('pdps','raw_hit','crit_weighted_local_proxy','projectile_levels','melee_levels','ailment_magnitude','mana_leech','weapon_accuracy'):
        for r,w in sorted(rows,key=lambda a:(a[1]['stats'][key],a[1]['stats']['pdps']),reverse=True)[:3]:
            # Bleed weapons should not be selected simply for elemental hit.
            unique[(r['base_id'],tuple(w['mod_ids']))]=(r,w)
    return list(unique.values())
@lru_cache(None)
def gears(st):
    s='maps' if st=='maps' else 'endgame'
    rows=[('hybrid',copy.deepcopy({k:x for k,x in v.LOADS[s]['items'].items() if k!='Weapon'}))]
    for n in ('Assassin','Pathfinder'):
        d=next(x for x in read('comparison_poison_DEV0.9.json') if x['name']==n and x['stage']==s)
        rows.append((n,copy.deepcopy(d['character']['gear'])))
    # preserve only normal item eligibility
    out=[]
    for name,it in rows:
        for x in it.values():
            x['mods']=[a for a in x['mods'] if g.eligible(a,caster.ordinary_base(g.B[x['base']]))]
        out.append((name,it,g.nonweapon_stat(it)))
    return out
@lru_cache(None)
def passive_stats(profile,cl,points,ascids):
    row=TR[(profile,cl)]['stages'][str(points)]
    nodes=t.class_tree(cl)[1]
    texts=[l for i in row['node_ids']+list(ascids) for l in t.NS[str(i)]['stats']]
    lines=tuple(q.strip() for l in texts for q in t.plain(l).splitlines())
    return row,lines,g.stats(texts),sum(nodes[i]['attribute'] for i in row['node_ids'])
def asc_options(prof,a):
    plans=[p for p in a['plans'] if p['points']==8]
    if not plans:return []
    out={tuple(x['ids']):x for x in AR[(prof,a['id'])]['shortlist'] if x['points']==8}
    # Explicit functional branches cannot be lost in generic profile shortlist.
    for must in ({'52001','58418'},{'22050','12799'},{'41008','9294'},{'3704','46535','61973'},{'12000','30115'},{'29074'}):
        good=[p for p in plans if must<=set(p['notable_ids'])]
        if good:out[tuple(good[0]['ids'])]=good[0]
    return list(out.values())
def inc(lines,typ,fam,projectile,melee,area):
    allowed={'damage','attack damage','damage with attacks',typ+' damage','damage with '+({'dagger':'daggers','talisman':'talismans','bow':'bows'}.get(fam,'swords'))}
    if fam=='dagger':allowed|={'damage with one handed weapons','damage with one handed melee weapons'}
    elif fam=='bow':allowed|={'damage with two handed weapons','damage with bow skills','damage with bows'}
    else:allowed|={'damage with two handed weapons','damage with two handed melee weapons'}
    if fam=='talisman':allowed|={'damage while shapeshifted','damage with shapeshifting skills','damage with shapeshift skills'}
    if area:allowed|={'area damage','attack area damage','area damage with attacks'}
    if melee:allowed|={'melee damage','melee attack damage'}
    if projectile:allowed|={'projectile damage','projectile attack damage'}
    if typ in ('fire','cold','lightning'):allowed|={'elemental damage','elemental damage with attacks'}
    return sum(int(m[1]) for x in lines if (m:=re.fullmatch(r'(\d+)% increased (.+)',x)) and m[2] in allowed)
def ailment(lines,k):
    keys={'magnitude of damaging ailments you inflict','magnitude of '+k+' you inflict',k+' magnitude','magnitude of '+k+'s you inflict'}
    return sum(int(m[1]) for x in lines if (m:=re.fullmatch(r'(\d+)% increased (.+)',x)) and m[2] in keys)
def ailment_rules(lines):
    out=collections.Counter()
    for x in lines:
        m=re.fullmatch(r'(\d+)% (increased|reduced) (poison|bleeding) duration',x)
        if m:out[m[3]+'_duration']+=int(m[1])*(1 if m[2]=='increased' else -1)
        m=re.fullmatch(r'(?:poisons?|bleeding) you inflict deals? damage (\d+)% faster',x)
        if m:out['poison_faster' if x.startswith('poison') else 'bleeding_faster']+=int(m[1])
        m=re.fullmatch(r'targets can be affected by \+(\d+) of your poisons at the same time',x)
        if m:out['poison_stacks']+=int(m[1])
        m=re.fullmatch(r'(\d+)% increased magnitude of bleeding you inflict with critical hits',x)
        if m:out['crit_bleed_mag']+=int(m[1])
    return dict(out)
def flat_attr(cl,z,gs,req,n):
    base=next(x['base'] for x in t.META['classes'] if x['name']==cl)
    a={k:base[i]+z[k]+gs[k] for i,k in enumerate(ATTR)};alloc={}
    for k in ATTR:
        need=max(0,math.ceil((req[k]-a[k])/5));alloc[k]=need;n-=need;a[k]+=need*5
    if n<0:return None
    a['dexterity']+=5*n;alloc['dexterity']+=n
    return a,alloc
def derive(fam,st,prof,a,plan,weapon,gear,policy,custom_groups=None,custom_route=None,custom_attrs=None,extra_req=None):
    key,lev,gem,points,n=ST[st];r,w=weapon;base=BASE[r['base_id']];gn,it,gs=gear
    if custom_route is None:
        route,lines,z,num=passive_stats(prof,a['class'],points,tuple(plan['ids']))
    else:
        route=custom_route;start,nodes,graph=t.class_tree(a['class'])
        assert len(route['node_ids'])==points and t.validate(graph,start,route['node_ids'])
        texts=[l for i in route['node_ids'] for l in nodes[i]['stats']]+[l for i in plan['ids'] for l in t.NS[str(i)]['stats']]
        lines=tuple(q.strip() for l in texts for q in t.plain(l).splitlines());z=g.stats(texts);num=sum(nodes[i]['attribute'] for i in route['node_ids'])
    groups=custom_groups if custom_groups is not None else supports(fam,st,policy);req=collections.Counter(dm.support_req(list(groups.values())))
    # Conservative gem base requirements; use actual eligible active gem tiers and no free req bypass.
    if fam=='dagger':req['dexterity']+=86;req['intelligence']+=86
    elif fam=='talisman':req['strength']+=86;req['intelligence']+=86
    elif fam=='bow':req['dexterity']=max(req['dexterity'],147 if lev==85 else 157)
    else:req['strength']+=86;req['dexterity']+=86
    # Leap L9 only: level 31, Dex 62 or lower; dagger already requires 86.
    secondary=None
    if policy=='leap':
        # Valid low-level ordinary spear; no secondary attack damage credited.
        second=min((x for x in BASE.values() if x['family']=='spear' and x['status']=='ordinary_candidate' and x['weapon'].get('AttackRateBase') and x['req'].get('level',0)<=lev),key=lambda x:(x['req'].get('dex',0)+x['req'].get('str',0),-x['weapon']['AttackRateBase']))
        secondary={'id':second['id'],'name':second['name'],'req':second['req'],'aps':second['weapon']['AttackRateBase']}
    for k,j in zip(ATTR,('str','dex','int')):
        req[k]=max(req[k],base['req'].get(j,0),*(x['requirements'].get(j,0) for x in it.values()),secondary['req'].get(j,0) if secondary else 0)
    for k,val in (extra_req or {}).items():req[k]=max(req[k],val)
    if custom_attrs is None:attr=flat_attr(a['class'],z,gs,req,num)
    else:
        nodes=t.class_tree(a['class'])[1];generic={i for i in route['node_ids'] if nodes[i]['attribute']}
        assert set(custom_attrs)==generic and set(custom_attrs.values())<=set(ATTR)
        alloc=collections.Counter(custom_attrs.values());baseattr=next(x['base'] for x in t.META['classes'] if x['name']==a['class'])
        attrs={k:baseattr[i]+z[k]+gs[k]+5*alloc[k] for i,k in enumerate(ATTR)}
        attr=(attrs,dict(alloc)) if all(attrs[k]>=req[k] for k in ATTR) else None
    if not attr:return None
    attrs,alloc=attr
    res={k:gs[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    if min(res[k] for k in ('fire','cold','lightning'))<75:return None
    ss=w['stats'];an=set(plan['notable_ids'])
    # Unsupported negative ascendancy effects must not silently inflate model.
    if an&{'58591','30904','38601','63254','39595','55135','32637'}:return None
    vec=tuple(map(sum,zip(*(ws.VEC[i] for i in w['mod_ids']))));bw=base['weapon']
    parts={k:(bw.get(k.title()+'Min',0)+bw.get(k.title()+'Max',0))/2+vec[ws.K[k]]+gs['added_'+k] for k in ('physical','fire','cold','lightning')}
    parts['physical']=ss['physical_mean']+gs['added_physical']+(.25*ss['weapon_accuracy'] if '41008' in an else 0)
    parts['chaos']=(bw.get('ChaosMin',0)+bw.get('ChaosMax',0))/2
    acc=(attrs['dexterity']*6+lev*6+z['flat_accuracy_rating']+gs['flat_accuracy_rating']+ss['weapon_accuracy'])*(1+(gs['inc_accuracy_rating']+z['inc_accuracy_rating'])/100)
    speed=z['inc_attack_speed']+gs['inc_attack_speed']+z['inc_skill_speed']
    crit=ss['crit_probability']*(1+(z['inc_critical_hit_chance']+gs['inc_critical_hit_chance'])/100)
    rawhit=1.25*acc/(acc+.3*1800)
    if '9294' in an:crit+=.25*max(0,rawhit-1)
    bonus=(1+(vec[ws.K['crit_bonus']]+gs['base_crit_bonus'])/100)*(1+(z['inc_critical_damage_bonus']+gs['inc_critical_damage_bonus'])/100)
    mana=(30+4*lev+2*attrs['intelligence']+gs['flat_mana']+z['flat_mana'])*(1+(gs['inc_mana']+z['inc_mana'])/100)
    regen=mana*.04*(1+(gs['inc_mana_regeneration_rate']+z['inc_mana_regeneration_rate'])/100)
    all_lines=lines+tuple(t.plain(s).strip() for x in it.values() for s in g.lines(x))
    return {'name':a['name'],'class':a['class'],'family':fam,'profile':prof,'policy':policy,'stage':st,'gem':gem,'gear_template':gn,'gear':it,'weapon':{'base':r['base_name'],'id':r['base_id'],'mod_ids':w['mod_ids'],'mod_lines':w['mod_lines'],'stats':ss,'implicit_unapplied':r['implicit_unapplied']},'secondary':secondary,'passive_ids':route['node_ids'],'allocation_ids':route['allocation_ids'],'asc':plan,'attrs':attrs,'attr_alloc':alloc,'requirements':dict(req),'res':res,'mana':mana,'regen':regen,'mana_eff':z['inc_mana_cost_efficiency'],'mana_kill':gs['mana_on_kill']+z['mana_on_kill'],'life':(16+12*lev+2*attrs['strength']+gs['flat_life']+z['flat_life'])*(1+(gs['inc_life']+z['inc_life'])/100)*(1.15 if '12000' in an else 1),'evasion':(7+gs['gear_evasion_rating']+gs['flat_evasion_rating']+z['flat_evasion_rating'])*(1+(gs['inc_evasion_rating']+z['inc_evasion_rating'])/100),'es':(gs['gear_energy_shield']+gs['flat_energy_shield']+z['flat_energy_shield'])*(1+(gs['inc_energy_shield']+z['inc_energy_shield'])/100),'armour':(gs['gear_armour']+gs['flat_armour']+z['flat_armour'])*(1+(gs['inc_armour']+z['inc_armour'])/100),'groups':groups,'parts':parts,'speed_inc':speed,'crit':min(1,crit),'crit_bonus':bonus,'hit':min(1,rawhit),'inc':{f'{k}|{p}|{m}|{ar}':inc(all_lines,k,fam,p,m,ar) for k in parts for p,m,ar in [(True,False,True),(False,True,True),(False,True,False),(False,False,True),(True,False,False)]},'poison_mag':ailment(all_lines,'poison')+ss['ailment_magnitude'],'bleed_mag':ailment(all_lines,'bleeding')+ss['ailment_magnitude'],'ele_inc':vec[ws.K['ele_inc']],'mana_leech':ss['mana_leech'],'cdr':z['inc_cooldown_recovery_rate'],'ailment_rules':ailment_rules(all_lines),'notes':'No implicit, spirit, unparsed conditions, enemy exposure, penetration, shock, free dual-wield or dynamic nodes credited.'}
def names(q,k):return {x['name'] for x in q['groups'][k]['supports']}
def skill(q,k,md=1):
    ss=q['weapon']['stats'];sup=names(q,k)
    lvl=9 if k in ('leap','fireball') else int(q['gem']+(ss['projectile_levels'] if k=='volley' else ss['melee_levels'])+('Physical Mastery' in sup))
    m=mode(k,md,lvl);f=m['fields'];s=m['stats']
    rate=ss['aps']*(1+(q['speed_inc']+(20 if 'Rapid Attacks II' in sup else 0))/100)*(1+f.get('attackSpeedMultiplier',0)/100)
    duration=1/max(.1,rate)/(0.9 if 'Heavy Swing' in sup else 1)
    if 'Multishot II' in sup:duration/=.8
    if k=='leap':duration=1/q['secondary']['aps']+f.get('additionalAttackTime',1.1)+.75 # round trip swap assumed, no secondary attack damage
    if k=='fireball':duration=cat.MODES['FireballPlayer']['castTime']/(1.2 if 'Rapid Casting II' in sup else 1)+.15 # explicit travel scenario, no direct damage
    cost=f['cost'].get('Mana',0)*math.prod(1+x['manaMultiplier']/100 for x in q['groups'][k]['supports'])*(.6 if 'Efficiency II' in sup else 1)/(1+q['mana_eff']/100)
    if k in ('leap','fireball'):return {'duration':duration,'cost':cost,'level':lvl,'hit':0,'raw':{},'damage':0}
    p=q['parts'].copy();total=sum(p.values())
    if 'Brutality II' in sup:p['physical']+=.3*total
    if 'Fire Attunement' in sup:p['fire']+=.25*total
    if 'Chaos Attunement' in sup:p['chaos']+=.2*total
    if k=='volley' and md==3:p['fire']+=p['physical'];p['physical']=0
    co=f.get('baseMultiplier',0)
    raw={}
    for typ,amt in p.items():
        proj=k=='volley';melee=not proj;area=k!='viper'
        mult=1+q['inc'][f'{typ}|{proj}|{melee}|{area}']/100
        if typ in ('fire','cold','lightning'):mult+=q['ele_inc']/100
        if typ in ('fire','cold','lightning') and 'Elemental Armament II' in sup:mult*=1.25
        if typ!='physical' and typ!='chaos' and 'Brutality II' in sup:mult*=.5
        if typ in ('cold','lightning') and 'Fire Attunement' in sup:mult*=.5
        if typ=='physical' and 'Heavy Swing' in sup:mult*=1.35
        if 'Multishot II' in sup:mult*=.75
        raw[typ]=amt*co*mult
    hitmult=.7 if ('Deadly Poison II' in sup or 'Deep Cuts II' in sup) else 1
    # Pre-mitigation ailment base excludes hit-only less damage; no double applied generic increases.
    damage=sum(x*(.75 if typ=='physical' else .7 if typ=='chaos' else .5) for typ,x in raw.items())*hitmult
    return {'duration':duration,'cost':cost,'level':lvl,'raw':raw,'damage':damage,'hit':q['hit'],'crit':q['crit'],'bonus':q['crit_bonus'],'ailment_mult':(2 if ('Deadly Poison II' in sup or 'Deep Cuts II' in sup) else 1)*(1.3 if 'Swift Affliction II' in sup else 1),'duration_mult':.9 if 'Swift Affliction II' in sup else 1,'stat':s}
def kernel(q):
    if q['family']=='dagger':
        return {k:skill(q,k,md) for k,md in [('viper',1),('volley',1),(q['policy'],1)]}|{'blast':skill(q,'volley',3)}
    return {k:skill(q,k,md) for k,md in [('perforate',1),('haemorrhage',1)]}|{'drill':skill(q,'perforate',2),'final':skill(q,'haemorrhage',2),'gore':skill(q,'haemorrhage',3)}
def quick(q,k):
    an=set(q['asc']['notable_ids']);crit=1+q['crit']*q['crit_bonus'];hit=q['hit']
    if q['family']=='dagger':
        p=k['viper'];vol=k['volley'];d=k[q['policy']]
        dot=.2*(p['raw']['physical']+p['raw']['chaos'])*2.2*p['ailment_mult']*(1+q['poison_mag']/100)*.7
        cycle=p['duration']+vol['duration']+.6+d['duration']
        if q['policy']=='shroud':cycle=max(cycle,9/(1+(q['cdr']+40+(30 if '58418' in an else 0))/100)/(2 if '58418' in an else 1))
        return crit*hit*(dot+(p['damage']+vol['damage']+2*k['blast']['damage']*(1.2 if '52001' in an else 1))/cycle)
    p=k['drill'];base=k['perforate'];h=k['haemorrhage']
    dot=.3*p['raw']['physical']*5*p['ailment_mult']*(1+q['bleed_mag']/100)
    return crit*hit*(dot+(3*base['damage']+2*p['damage']+3*h['damage'])/(3*base['duration']+.3+3*h['duration']))
class Encounter(common.Encounter):
    def prepare(self):
        self.k=self.r.get('kernel') or kernel(self.q);self.an=set(self.q['asc']['notable_ids'])
        self.knife_events=[];self.clouds=[];self.bombs=[];self.shroud_next=0.;self.shroud_charges=2 if '58418' in self.an else 1;self.shroud_cap=self.shroud_charges
        self.poison=[[] for _ in self.hp];self.bleed=[None for _ in self.hp];self.ruptures=[];self.drills=[]
        self.pstep=0;self.hstep=0;self.volley_count=0;self.cloud_count=0;self.consumed=0;self.ruptured=0.;self.dot_damage=0.;self.hit_damage=0.;self.stealth=False;self.bleed_applied=0.;self.bleed_drained=0.
        # Set geometric assumptions explicitly, not guaranteed projectile shotgunning.
        self.overlap=self.sc.get('knife_overlap',self.sc.get('overlap',2));self.geo=self.sc.get('detonation_coverage',.75)
    def dealt(self,i,amount,is_hit=True):
        if self.hp[i]<=0 or amount<=0:return 0
        if '12799' in self.an and (not self.pack or self.sc.get('rare')):amount*=1.15
        if '46535' in self.an:amount*=1+.4*(1-self.concentration[i]/(.3*self.initial))
        if is_hit and '3704' in self.an:self.concentration[i]=max(0,self.concentration[i]-amount);self.last_concentration[i]=self.time
        if is_hit and '61973' in self.an and self.hp[i]<=self.initial*(.05 if not self.pack else .10 if self.sc.get('rare') else .35):amount=max(amount,self.hp[i])
        actual=min(amount,self.hp[i]);self.hp[i]-=actual;self.total+=actual;self.waste+=amount-actual
        if is_hit:self.hit_damage+=actual
        else:self.dot_damage+=actual
        if self.hp[i]<1e-7:
            self.hp[i]=0;self.kills+=1;self.mana=min(self.q['mana'],self.mana+self.q['mana_kill'])
            if self.shroud_charges==0 and not self.stealth:self.shroud_charges=1;self.shroud_next=self.time+self.shroud_cd()
        return actual
    def shroud_cd(self):return 9/(1+(self.q['cdr']+40+(30 if '58418' in self.an else 0))/100)
    def active_poison(self,i):return [x for x in self.poison[i] if x[0]>self.time and not x[2]]
    def add_poison(self,i,s,crit):
        if self.hp[i]<=0:return
        if '22050' in self.an and self.active_poison(i):return
        mag=.2*(s['raw']['physical']+s['raw']['chaos'])*2.2*s['ailment_mult']*(1+self.q['poison_mag']/100)*.7*crit
        ar=self.q['ailment_rules'];faster=1+ar.get('poison_faster',0)/100
        dur=4*s['duration_mult']*max(.1,1+ar.get('poison_duration',0)/100)/faster;mag*=faster
        if '29074' in self.an:dur*=.5
        self.poison[i].append((self.time+dur,mag,False))
    def hit(self,i,k,cover=1,extra=1):
        s=self.k[k]
        if self.hp[i]<=0 or self.rng.random()>s.get('hit',0)*cover:return None
        mult=1+s['bonus'] if self.rng.random()<s['crit'] else 1
        self.dealt(i,s['damage']*mult*extra)
        # One physical hit leech instance using pre-assumed 25% retained and capped hit for model.
        leech=min(40000,s['raw'].get('physical',0)*mult*.75)*self.q['mana_leech']/100*.25
        if leech>0 and (self.time>=self.leech_exp or leech>=self.last_leech):self.last_leech=leech;self.leech_exp=self.time+1
        return mult
    def start_skill(self,k,scale=1):
        s=self.k[k];self.start(k,s['duration']*scale,s['cost'])
    def choose(self):
        live=self.live();i=live[0]
        if self.q['family']=='dagger':
            d=self.q['policy'];waiting=bool(self.bombs)
            if self.policy=='viper_only':self.start_skill('viper');return
            if self.clouds and not waiting and (d!='shroud' or self.shroud_charges>0):
                self.start_skill(d);return
            if not self.active_poison(i):
                self.start_skill('viper');return
            if not waiting and len(self.clouds)+len(self.knife_events)<6:
                self.start_skill('volley');return
            self.start_skill('viper')
        else:
            if self.drills:return
            if self.pstep or not self.bleed[i] or self.policy=='perforate_only':
                self.start_skill('perforate');return
            self.start_skill('haemorrhage',1/.75 if self.hstep==2 else 1)
    def finish(self,k):
        live=self.live();i=live[0];cov=self.sc['coverage'];q=self.q
        if q['family']=='dagger':
            if k=='viper':
                mult=self.hit(i,k,cov);self.stealth=False
                if mult is not None:self.add_poison(i,self.k[k],mult)
                # No free Virulent Burst without verified dash/ambush; direct strike only.
            elif k=='volley':
                self.volley_count+=1
                n=int(self.k[k]['stat']['base_number_of_projectiles'])+(2 if 'Multishot II' in names(q,k) else 0)
                # Geometric maximum per target, total projectiles never exceeds n.
                selected=[]
                for j in live:
                    selected.extend([j]*min(self.overlap,n-len(selected)))
                    if len(selected)>=n:break
                for j in selected:self.knife_events.append((self.time+.6,j))
            elif k=='shroud':
                self.shroud_charges-=1;self.stealth=True
                if self.shroud_charges==self.shroud_cap-1:self.shroud_next=self.time+self.shroud_cd()
                self.bombs.append(self.time+2)
            else:self.detonate(self.geo)
        elif k=='perforate':
            for j in self.targets(3,cov):self.hit(j,k)
            self.pstep=(self.pstep+1)%3
            if self.pstep==0:
                # 2 drill ticks in baseline after final strike; sensitivity 1–4, fixed 0.15 s cadence.
                self.drills.extend(self.time+.15*(x+1) for x in range(self.sc.get('drill_ticks',2)))
        else:
            key='final' if self.hstep==2 else 'haemorrhage';self.hstep=(self.hstep+1)%3
            for j in self.targets(4,cov):
                old=self.bleed[j];mult=self.hit(j,key)
                if old and mult is not None and self.hp[j]>0:
                    pool,rate=old;cap=self.k[key]['raw']['physical']*mult*.75*self.k[key]['stat']['apply_ruptured_bleeding_as_%_of_physical_damage_dealt']/100
                    portion=min(pool,cap);self.bleed[j]=(pool-portion,rate) if pool>portion+1e-8 else None
                    if portion:self.ruptures.append((self.time+.1,j,portion));self.ruptured+=portion
                    # Gore only on other targets, no unconfirmed second self hit.
                    for dest in self.live():
                        if dest!=j and self.rng.random()<cov*.4:self.hit(dest,'gore')
    def detonate(self,geo):
        remain=[];cov=self.sc['coverage']
        for exp,host,mag in self.clouds:
            if self.rng.random()>geo:remain.append((exp,host,mag));continue
            self.consumed+=1
            if not self.live():continue
            for i in self.live()[:4]:
                if self.hit(i,'blast',cov,1.2 if '52001' in self.an else 1) is not None:self.blasts+=1
        self.clouds=remain
    def ongoing(self):
        cov=self.sc['coverage']
        if '3704' in self.an:
            for i in self.live():
                if self.time-self.last_concentration[i]>5:self.concentration[i]=min(.3*self.initial,self.concentration[i]+.03*self.initial*common.DT)
        if self.q['family']=='dagger':
            if self.shroud_charges<self.shroud_cap and self.shroud_next<=self.time:
                self.shroud_charges+=1;self.shroud_next=self.time+self.shroud_cd()
            for exp,i in self.knife_events:
                if exp>self.time or self.hp[i]<=0:continue
                strongest=max((v for _,v,_ in self.active_poison(i)),default=0)
                # Only a successfully lodged knife in an already poisoned target creates a cloud.
                if self.hit(i,'volley',cov) is not None and strongest>0:
                    self.clouds.append((self.time+8,i,strongest));self.cloud_count+=1
            self.knife_events=[x for x in self.knife_events if x[0]>self.time]
            self.clouds=[x for x in self.clouds if x[0]>self.time]
            for due in self.bombs:
                if due<=self.time:self.detonate(self.geo*.7)
            self.bombs=[x for x in self.bombs if x>self.time]
            for i in self.live():
                for exp,mag,necro in self.poison[i]:
                    if exp<=self.time and not necro and '22050' in self.an and self.rng.random()<.5:self.poison[i].append((self.time+16,mag,True))
                self.poison[i]=[x for x in self.poison[i] if x[0]>self.time]
                cap=(1+self.q['ailment_rules'].get('poison_stacks',0))*(2 if '29074' in self.an else 1)
                if '22050' in self.an:cap=1
                dmg=sum(sorted((mag for exp,mag,n in self.poison[i] if not n),reverse=True)[:cap])+sum(mag for exp,mag,n in self.poison[i] if n)
                # Only one gas Necrotic Poison; do not assume self-origin spread unless scenario explicitly permits.
                gas=max((m for _,host,m in self.clouds if host!=i or self.sc.get('gas_same_target',False)),default=0)
                self.dealt(i,(dmg+gas*cov)*common.DT,False)
        else:
            for due in self.drills:
                if due>self.time:continue
                for i in self.targets(3,cov):
                    s=self.k['drill'];crit=self.hit(i,'drill')
                    if crit is None or self.hp[i]<=0:continue
                    ar=self.q['ailment_rules'];faster=1+ar.get('bleeding_faster',0)/100
                    rate=.3*s['raw']['physical']*crit*5*s['ailment_mult']*(1+(self.q['bleed_mag']+(ar.get('crit_bleed_mag',0) if crit>1 else 0))/100)*faster
                    pool=rate*8*s['duration_mult']*max(.1,1+ar.get('bleeding_duration',0)/100)/faster
                    # One active bleed, replaces/refreshes only if stronger (or expired).
                    old=self.bleed[i]
                    if old is None or rate>=old[1]:self.bleed[i]=(pool,rate);self.bleed_applied+=pool
            self.drills=[x for x in self.drills if x>self.time]
            moving=self.sc.get('bleed_moving_fraction',.5 if not self.pack and self.sc.get('period') else 0)
            for exp,j,portion in self.ruptures:
                if exp<=self.time:self.dealt(j,portion*(1+moving),False);self.bleed_drained+=portion
            self.ruptures=[x for x in self.ruptures if x[0]>self.time]
            for i in self.live():
                if self.bleed[i]:
                    pool,rate=self.bleed[i];amount=min(pool,rate*common.DT);self.bleed[i]=(pool-amount,rate) if pool>amount+1e-8 else None
                    self.dealt(i,amount*(1+moving),False);self.bleed_drained+=amount
    def new_pack(self):
        super().new_pack()
        self.knife_events=[];self.clouds=[];self.bombs=[];self.poison=[[] for _ in self.hp];self.bleed=[None for _ in self.hp];self.ruptures=[];self.drills=[];self.pstep=0;self.hstep=0
    def run(self):
        z=super().run()
        return z|{'clouds_created':self.cloud_count,'clouds_consumed':self.consumed,'volley_uses':self.volley_count,'ruptured_base_pool':self.ruptured,'bleed_applied_pool':self.bleed_applied,'bleed_drained_pool':self.bleed_drained,'dot_damage':self.dot_damage,'hit_damage':self.hit_damage}
def avg(q,sc,policy='default',seeds=8,seed0=5371):
    row={'name':q['name'],'kind':'dev13','q':q,'kernel':kernel(q)}
    xs=[Encounter(row,sc,seed0+i,policy).run() for i in range(seeds)]
    return {k:statistics.mean(x[k] for x in xs) for k in xs[0]}
def quality_score(results):
    return sum(results[x]['dps'] for x in ('boss_mobile','boss_hard'))/2
def main():
    report=[];counts=collections.Counter();short=collections.defaultdict(list)
    for st in ST:
        for fam,profiles in SPEC.items():
            for prof in profiles:
                for a in cat.ASC:
                    for asc in asc_options(prof,a):
                        an=set(asc['notable_ids'])
                        policies=('shroud','leap')+(('fireball',) if '52001' in an else ()) if fam=='dagger' else ('sword',)
                        for policy in policies:
                            for w,gear in itertools.product(weapons(fam,st),gears(st)):
                                counts['attempted']+=1
                                q=derive(fam,st,prof,a,asc,w,gear,policy)
                                if q is None:continue
                                counts['legal']+=1
                                k=kernel(q);s=quick(q,k)
                                key=(st,fam,a['name'],policy)
                                short[key].append((s,q))
                                short[key]=sorted(short[key],key=lambda x:-x[0])[:2]
            print(st,fam,dict(counts),flush=True)
    # First pass across all represented classes, not only the top nominal damage.
    select=collections.defaultdict(list)
    for key,rs in short.items():
        for s,q in rs:
            x={k:avg(q,common.SCENARIOS[k],seeds=3) for k in ('boss_mobile','pack_dense')}
            counts['screen_scenarios']+=2*3
            # Preserve best by respective measured synthetic axes, not a proxy-only rejection.
            select[(key[0],key[1],key[3])].append((q,x,s))
    for key,rs in select.items():
        finalists={}
        for use in ('boss_mobile','pack_dense'):
            for q,x,s in sorted(rs,key=lambda r:r[1][use]['dps'] if use=='boss_mobile' else r[1][use]['kills'],reverse=True)[:4]:
                sig=(q['name'],q['weapon']['id'],tuple(q['weapon']['mod_ids']),tuple(q['asc']['ids']),q['profile'],q['gear_template'])
                finalists[sig]=(q,x,s)
        for q,x,s in finalists.values():
            res={k:avg(q,sc,seeds=8,seed0=31019) for k,sc in common.SCENARIOS.items()};counts['final_scenarios']+=len(res)*8
            sens={}
            for n in (1,2,3):
                sc=dict(common.SCENARIOS['boss_mobile'])
                if q['family']=='dagger':sc.update(knife_overlap=n,detonation_coverage=(.4,.75,1)[n-1])
                else:sc.update(drill_ticks=(1,2,4)[n-1],bleed_moving_fraction=(0,.5,1)[n-1])
                sens[str(n)]=avg(q,sc,seeds=8,seed0=41119);counts['sensitivity_runs']+=8
            if q['family']=='sword_2h':sens['perforate_only']=avg(q,common.SCENARIOS['boss_mobile'],'perforate_only',8,41119);counts['sensitivity_runs']+=8
            report.append({'character':q,'proxy':s,'results':res,'sensitivity':sens})
        print('finalists',key,len(finalists),flush=True)
    baseline=[]
    for row in read('crossbow_refinement_DEV0.11.json'):
        if row['tier']!='budget':continue
        res={k:cross.avg(row['optimized'],sc,8,31019) for k,sc in common.SCENARIOS.items()}
        baseline.append({'name':row['name'],'stage':row['stage'],'results':res})
    out={'counts':dict(counts),'represented':[{ 'stage':k[0],'family':k[1],'ascendancy':k[2],'policy':k[3],'shortlist_count':len(val)} for k,val in short.items()],'rows':report,'crossbow_reference':baseline,'scope':'Same synthetic encounters, separate damage kernel. Not measured DPS, unparsed mechanics/market costs excluded. Level 85 weapon 4 affixes vs prior budget 85 crossbow gear may differ; 90 gem 20 vs economy links prior L19. No guaranteed overlap or weapon swap time.'}
    (ROOT/'comparison_DEV0.13.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
    print(out['counts'],len(report),flush=True)
if __name__=='__main__':main()
