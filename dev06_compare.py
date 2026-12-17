"""DEV0.6: compare the same crossbow rotation across legal ascendancies.
Conditional throughput only, not client/market-tested DPS. No extra shock, exposure,
herald/explosion chaining, direct bolt impact, jewels, runes or corruptions credited.
"""
import json, math, itertools, collections, copy, re
from pathlib import Path
from functools import lru_cache
import gear_model as g
import tree_plan as t
import build_configs as b
import combat_model as c
import crossclass as cc
import dev05_mechanics as d
ROOT=Path(__file__).parent
LOADS={x['stage']['name']:copy.deepcopy(x) for x in c.LOADS if x['profile']=='amazon_crossbow'}
# Shared entry gear: replace one belt ES prefix with a legal strength suffix,
# otherwise Mercenary's 98-point route cannot equip the identical weapon.
_entry_belt=LOADS['entry']['items']['Belt']
_entry_belt['mods']=[m for m in _entry_belt['mods'] if m['group']!='EnergyShield']
assert g.add(_entry_belt,'Strength',g.STAGES[0])
# Avoid implausible base item level below the base's required character level.
# Keep the stage's affix-level and number caps; only item-level examples change.
for _load in LOADS.values():
    for _it in _load['items'].values():
        _it['ilvl']=max(_it['ilvl'],_it['requirements'].get('level',0))
ROUTES={x['class']:x for x in json.load(open(ROOT/'crossclass_routes.json')) if x['profile']=='crossbow_lightning'}
ASC={x['name']:x for x in json.load(open(ROOT/'ascendancy_routes.json'))}
CANDIDATES={'Amazon':('Huntress',{'9294','35187','41008','55796'}),'Witchhunter':('Mercenary',{'3704','37078','46535','61973'}),'Invoker':('Monk',{'7621','8143','63713','65173'})}
PREFIX=('LocalPhysicalDamage','LocalPhysicalDamagePercent','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','IncreasedWeaponElementalDamagePercent','LocalAccuracyRating')
SUFFIX=('GlobalIncreaseProjectileSkillGemLevelWeapon','ManaLeechLocalPermyriad','ManaGainedFromEnemyDeath','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','LocalCriticalStrikeMultiplier')
BASES=('Intricate Crossbow','Engraved Crossbow','Stout Crossbow','Elegant Crossbow','Gemini Crossbow','Flexed Crossbow','Siege Crossbow')
ATTR=('strength','dexterity','intelligence')
TYPES=('physical','fire','cold','lightning')
def plan(name):
    cl,ids=CANDIDATES[name]
    return next(x for x in ASC[name]['plans'] if x['points']==8 and set(x['notable_ids'])==ids)

def inc_damage(texts,kind,area=False,projectile=True):
    types={kind}
    if kind!='physical':types.add('elemental')
    # Explicit, unconditional attack terms only. All qualifying tags must apply.
    allowed=types|{'attack'}|({'area'} if area else set())|({'projectile'} if projectile else set())
    result=0
    for raw in texts:
        m=re.fullmatch(r'(\d+)% increased (.*?)damage(?: with (hits|attacks|crossbows))?',t.plain(raw).strip())
        if m and set(m[2].split())<=allowed:result+=int(m[1])
    return result

@lru_cache(None)
def cfg(name,stage_name,route_variant='seeded'):
    s=next(s for s in g.STAGES if s['name']==stage_name);cl=CANDIDATES[name][0]
    route=ROUTES[cl] if route_variant=='seeded' else CRIT_ROUTE
    r=route['stages'][str(s['level']+23)]
    start,nodes,graph=t.class_tree(cl)
    assert t.validate(graph,start,r['node_ids'])
    a=plan(name);root,ag,_,_=cc.asc_graph(ASC[name]['id'])
    assert t.validate(ag,root,a['ids'])
    texts=[v for i in r['node_ids'] for v in nodes[i]['stats']]+[v for i in a['ids'] for v in t.NS[i]['stats']]
    z=g.stats(texts)
    # Exact per-tag parsing, including common attack speed qualifiers.
    f=collections.Counter()
    for i in r['node_ids']:f.update(cc.score_features(nodes[i],cc.PROFILES['crossbow_lightning']))
    for i in a['ids']:f.update(cc.score_features(t.NS[i],cc.PROFILES['crossbow_lightning']))
    groups=d.ammo_groups(3+g.STAGES.index(s));req=collections.Counter(d.support_req(groups))
    gear={k:v for k,v in LOADS[stage_name]['items'].items() if k!='Weapon'}
    gs=g.nonweapon_stat(gear)
    dm={str((k,ar,pr)):inc_damage(texts,k,ar,pr) for k,ar,pr in itertools.product(TYPES,(False,True),(False,True))}
    pen=dict.fromkeys(TYPES,0)
    for raw in texts:
        m=re.fullmatch(r'damage penetrates (\d+)% (fire|cold|lightning|elemental) resistances?',t.plain(raw))
        if m:
            for k in TYPES[1:]:
                if m[2] in (k,'elemental'):pen[k]+=int(m[1])
    return s,cl,r,a,texts,z,f,groups,req,gear,gs,dm,pen,[i for i in r['node_ids'] if nodes[i]['attribute']]

def oisin_groups(base,stage_name):
    groups=copy.deepcopy(base)
    gal=groups[1]
    replace={'entry':'Lightning Attunement','maps':'Rapid Attacks II','endgame':'Lightning Exposure'}[stage_name]
    gem=next(x for x in b.IX['gems'] if x['name']=="Oisin's Oath")
    assert all(v['family']!=gem['family'] for v in gal['supports'])
    effects=[i for i in gal['effects'] if b.compatible(b.SK[i],b.SK[gem['effect']])]
    assert effects
    row=b.statrow(gem['effect'],l=1)
    gal['supports']=[v for v in gal['supports'] if v['name']!=replace]+[{'name':gem['name'],'effect':gem['effect'],'family':gem['family'],'tier':0,'applies_structurally_to':effects,'stats':row['stats'],'manaMultiplier':row['fields'].get('manaMultiplier',0)}]
    return groups,replace

def derive(name,stage_name,it,route_variant='seeded',int_extra=0,oisin=False,support_groups=None,attribute_override=None,extra_req=None):
    s,cl,r,a,texts,z,f,groups,req0,gear,gs,dm,pen,generic=cfg(name,stage_name,route_variant)
    ws=g.stats(g.lines(it));w=g.weapon_stats(it,gs,'amazon_crossbow' if name=='Amazon' else 'crossbow')
    if oisin:
        groups,_=oisin_groups(groups,stage_name)
        req0=d.support_req(groups)
    if support_groups is not None:
        groups=support_groups
        req0=d.support_req(groups)
    req=dict(req0)
    for k,j in zip(ATTR,('str','dex','int')):
        req[k]=max(req.get(k,0),*(x['requirements'].get(j,0) for x in [*gear.values(),it]))
    for k in ATTR[:2]:req[k]=max(req[k],(70,80,86)[g.STAGES.index(s)])
    for k,val in (extra_req or {}).items():req[k]=max(req.get(k,0),val)
    base=next(x['base'] for x in t.META['classes'] if x['name']==cl)
    attrs={k:base[i]+z[k]+gs[k]+ws[k] for i,k in enumerate(ATTR)}
    if attribute_override is not None:
        assert set(attribute_override)==set(generic) and set(attribute_override.values())<=set(ATTR)
        choices=dict(attribute_override)
        for k in choices.values():attrs[k]+=5
        if any(attrs[k]<req[k] for k in ATTR):return None
    else:
        n=len(generic);alloc=collections.Counter()
        for k in ATTR:
            need=min(n,max(0,math.ceil((req[k]-attrs[k])/5)));alloc[k]+=need;attrs[k]+=need*5;n-=need
        if any(attrs[k]<req[k] for k in ATTR):return None
        ni=min(n,int_extra);alloc['intelligence']+=ni;attrs['intelligence']+=ni*5;n-=ni
        alloc['dexterity']+=n;attrs['dexterity']+=5*n
        choices=dict(zip(generic,[k for k in ATTR for _ in range(alloc[k])]))
    acc=(6*(s['level']-1)+6*attrs['dexterity']+gs['flat_accuracy_rating']+z['flat_accuracy_rating']+w['weapon_local_accuracy'])*(1+(gs['inc_accuracy_rating']+z['inc_accuracy_rating'])/100)
    mana=(30+4*s['level']+2*attrs['intelligence']+gs['flat_mana']+z['flat_mana'])*(1+(5+gs['inc_mana']+z['inc_mana'])/100)
    regen=.04*mana*(1+(25+gs['inc_mana_regeneration_rate']+z['inc_mana_regeneration_rate'])/100)
    life=(16+12*s['level']+2*attrs['strength']+20+gs['flat_life']+z['flat_life'])*(1+(5+gs['inc_life']+z['inc_life'])/100)
    es=(gs['gear_energy_shield']+gs['flat_energy_shield']+z['flat_energy_shield'])*(1+(30+gs['inc_energy_shield']+z['inc_energy_shield'])/100)
    ev=(7+gs['gear_evasion_rating']+gs['flat_evasion_rating']+z['flat_evasion_rating'])*(1+(30+gs['inc_evasion_rating']+z['inc_evasion_rating'])/100)
    ar=(gs['gear_armour']+gs['flat_armour']+z['flat_armour'])*(1+(30+gs['inc_armour']+z['inc_armour'])/100)
    body=g.nonweapon_stat({'Body Armour':gear['Body Armour']})
    spirit=100+gs['flat_spirit'] if name!='Invoker' else 100+int(body['gear_energy_shield']/8)+int(body['gear_evasion_rating']/20)
    if name=='Invoker':ev*=.75
    lvl=int(s['gem']+w['levels']+gs['projectile_levels'])
    res={k:gs[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    return {'name':name,'stage':stage_name,'route_variant':route_variant,'oisin':oisin,'support_groups':groups,'ascendancy':a,'passive_ids':r['node_ids'],'allocation_ids':r['allocation_ids'],'attribute_choices':choices,'attrs':attrs,'requirements':req,'weapon':it,'weapon_stats':w,'gem_level':lvl,'accuracy':acc,'crit_inc':f['crit']+gs['inc_critical_hit_chance'],'crit_bonus_inc':f['crit_bonus']+gs['inc_critical_damage_bonus'],'base_crit_bonus':w['base_crit_bonus']+gs['base_crit_bonus'],'speed_inc':f['speed']+gs['inc_attack_speed'],'reload_inc':z['reload'],'aoe_inc':f['aoe'],'damage_inc':dm,'pen':pen,'gear_stats':dict(gs),'life':life,'es':es,'evasion':ev,'armour':ar,'effective_armour_for_physical':ar+(ev if name=='Invoker' else 0),'res':res,'spirit':spirit,'mana':mana,'regen':regen,'mana_eff':z['inc_mana_cost_efficiency'],'mana_leech_pct':ws['mana_leech_pct']+gs['mana_leech_pct'],'mana_kill':ws['mana_on_kill']+gs['mana_on_kill'],'move':gs['inc_movement_speed']+z['inc_movement_speed']-gs['movement_penalty']}

def hit_crit(q,evasion,accuracy_factor=1):
    raw=125*q['accuracy']*accuracy_factor/(q['accuracy']*accuracy_factor+.3*evasion)
    crit=q['weapon_stats']['local_crit']*(1+q['crit_inc']/100)
    if q['name']=='Amazon':crit+=.25*max(0,raw-100)
    return min(100,raw)/100,min(100,crit)/100,q['base_crit_bonus']/100*(1+q['crit_bonus_inc']/100)

def hit(q,group,conversion,coef,area,proj,res=50,evasion=1800,accuracy_factor=1,low_life=False):
    # Return expected damage per attempted hit and conditional normal/crit components.
    # Conversion occurs before scaling; physical-only increases don't scale converted damage.
    w=q['weapon_stats'];base=w['physical_mean'];gs=collections.Counter(q['gear_stats'])
    fractions=dict(conversion);fractions['lightning']=fractions.get('lightning',0)+d.attune(group)+(.15 if q['name']=='Invoker' else 0)
    pct,crit,bonus=hit_crit(q,evasion,accuracy_factor)
    normal={};critical={}
    for k,f in fractions.items():
        increase=q['damage_inc'][str((k,area,proj))]+gs['inc_'+k+'_damage']
        if k!='physical':increase+=w['global_ele_inc']+gs['inc_elemental_damage_with_attacks']
        if low_life and q['name']=='Witchhunter':increase+=35
        v=base*f*coef*(1+increase/100)*(d.elem_mult(group) if k!='physical' else 1)
        rm=.75 if k=='physical' else c.res_mult(res,q['pen'][k])
        normal[k]=v*rm
        critical[k]=v*(max(1,rm) if q['name']=='Invoker' and k!='physical' else rm)*(1+bonus)
    return {'expected':pct*((1-crit)*sum(normal.values())+crit*sum(critical.values())),'normal':normal,'critical':critical,'hit':pct,'crit':crit}

@lru_cache(None)
def coeff(skill,mode,l):return b.statrow(skill,mode,l)['fields']['baseMultiplier']
@lru_cache(None)
def skillcost(skill,l):return c.cost(skill,l)

def cycle(q,overlap=2,detonated=1,weakness=.45,res=50,evasion=1800,accuracy_factor=1,overhead=.75,shock=0,killrate=0):
    name=q['name'];s,_,_,_,_,_,_,groups,*_=cfg(name,q['stage'],q['route_variant'])
    storm,gal,exp=q['support_groups'];lvl=q['gem_level'];w=q['weapon_stats']
    ls,lg,le=q.get('skill_levels',(lvl,lvl,lvl))
    kw=dict(res=res,evasion=evasion,accuracy_factor=accuracy_factor)
    blast=hit(q,storm,{'lightning':1},coeff('StormblastBoltsPlayer',2,ls),True,True,**kw)
    det=hit(q,exp,{'fire':.8,'physical':.2},coeff('ExplosiveShotPlayer',2,le),True,True,**kw)
    # Explosive Shot detonates immediately and grants 30% more to detonated bolts, from snapshot.
    n=5;reload=w['reload_base']/(1+q['reload_inc']/100)
    clip=int(d.ammo_stat('StormblastBoltsAmmoPlayer',ls)['base_number_of_crossbow_bolts'])
    def rotation(speed_extra):
        sp=lambda g:w['aps']*(1+(q['speed_inc']+d.extra_att_speed(g)+speed_extra)/100)
        t=n/sp(storm)+math.ceil(n/clip)*reload+w['reload_base']/(1+q['reload_inc']/100+(.6 if d.has(exp,'Nimble Reload') else 0))/.7+1/(sp(exp)*.7)+overhead
        count=min(30,overlap*n)*detonated if t<=10 else 0
        total=(count*blast['expected']*1.3+det['expected'])*(1+shock)
        return t,total,count
    time,total,count=rotation(0);base=total/time
    weak_dps=rotation(40)[1]/rotation(40)[0]*1.5
    # TTK normalized to health traversed, not time-weighted arithmetic mean.
    if name=='Amazon':boss=1/((1-weakness)/base+weakness/weak_dps)
    elif name=='Witchhunter':
        # Continuous hit upper scenario: concentration falls linearly over first 30% HP,
        # then full 40% more damage; boss cull at 5%; no extra low-life node credited.
        boss=base/(.30*math.log(1.4)/.4+.65/1.4)
    else:boss=base
    eff=1+q['mana_eff']/100
    mana=(n*skillcost('StormblastBoltsPlayer',ls)*c.cost_mult(storm)+skillcost('ExplosiveShotPlayer',le)*c.cost_mult(exp))/eff
    primary=hit(q,gal,{'lightning':.7,'physical':.3},coeff('GalvanicRoundsPlayer',1,lg),False,True,**kw)
    beam=hit(q,gal,{'lightning':1},coeff('GalvanicRoundsPlayer',2,lg),False,True,**kw)
    # Additional beam hits are separate targets; never boss overlap.
    shots=4*w['aps']*(1+(q['speed_inc']+d.extra_att_speed(gal))/100)
    gclip=int(d.ammo_stat('GalvanicRoundsAmmoPlayer',lg)['base_number_of_crossbow_bolts'])
    sr=gclip/(gclip/shots+reload/.8)
    gmana=skillcost('GalvanicRoundsPlayer',lg)*c.cost_mult(gal)*sr/eff
    # A single normal hit as representative instance, capped total hit before type split.
    def leech_value(h,elemental):
        v=h['normal'];tot=sum(v.values());selected=sum(x for k,x in v.items() if k!='physical') if elemental else v.get('physical',0)
        return min(40000,tot)*selected/max(1e-12,tot)*q['mana_leech_pct']/100
    recovery=max(leech_value(primary,False),0)
    elem_recovery=max(leech_value(primary,True),leech_value(beam,True))
    # No uptime guarantee; use separate 10/25/50% remaining-after-resistance scenarios.
    recoveries=[{'remaining_fraction':k,'physical_instance_per_s':recovery*k,'oisin_instance_per_s':elem_recovery*k,'clear_deficit_physical':max(0,gmana-q['regen']-recovery*k-q['mana_kill']*killrate),'clear_deficit_elemental':max(0,gmana-q['regen']-elem_recovery*k-q['mana_kill']*killrate)} for k in (.1,.25,.5,1)]
    return {'boss_equivalent':boss,'boss_base':base,'cycle_s':time,'explosion_hits':count,'blast_expected':blast['expected']*1.3,'detonator_expected':det['expected'],'boss_mana_s':mana/time,'galvanic_primary':primary['expected'],'galvanic_beam':beam['expected'],'galvanic_spread_output':(primary['expected']+2*beam['expected'])*sr,'galvanic_one_target_output':primary['expected']*sr,'shots_s':sr,'galvanic_mana_s':gmana,'regen_deficit_boss':max(0,mana/time-q['regen']),'regen_deficit_clear':max(0,gmana-q['regen']),'mana_leech_sensitivity':recoveries,'leech_note':'Upper steady single-instance rate built from representative non-crit hit; no stacking, no guaranteed uptime. Elemental recovery is available only when Oisin is socketed. No price.'}

def weapons(stage):
    # Exhaustive within selected mod families and bases; keep a mana-leech suffix for fair sustain comparison.
    # Also keep projectile levels; entry/maps have no slot for attack speed or critical affix at this restriction.
    for name in BASES:
        if g.B[name]['req']['level']>stage['level']:continue
        for pre in itertools.combinations(PREFIX,stage['weapon_prefixes']):
            for su in itertools.combinations(SUFFIX,stage['mod_cap']-stage['weapon_prefixes']):
                if not {'GlobalIncreaseProjectileSkillGemLevelWeapon','ManaLeechLocalPermyriad'}<=set(su):continue
                it=g.item(name,stage)
                it['ilvl']=max(it['ilvl'],it['requirements'].get('level',0))
                if all(g.add(it,x,stage) for x in (*pre,*su)):yield it

def score(q,x):
    # Explicit provisional 120-point offense-only comparison, relative via log geometric combination.
    # No invented market/comfort/defence conversion into scores; penalize mana starvation separately in report.
    return math.sqrt(x['boss_equivalent']*x['galvanic_spread_output'])

CRIT_ROUTE=None
def make_crit_route():
    old=cc.util
    try:
        # Alternative route hypothesis favoring critical chance/bonus; no free talent points.
        cc.util=lambda f,p:old(f,p)+65*math.log(1+max(0,f['crit'])/100)+25*math.log(1+max(0,f['crit_bonus'])/100)
        return cc.compute('crossbow_lightning','Monk')
    finally:cc.util=old

def resource_variants(q):
    out=[]
    s=next(x for x in g.STAGES if x['name']==q['stage'])
    for variant,oisin in [('standard',False),('Oisin on Galvanic',True),('mana per kill',False),('Oisin + mana per kill',True)]:
        it=copy.deepcopy(q['weapon'])
        if 'per kill' in variant:
            replace='LocalIncreasedAttackSpeed' if len([m for m in it['mods'] if m['type']=='Suffix'])==3 else 'ManaLeechLocalPermyriad'
            if oisin and replace=='ManaLeechLocalPermyriad':continue
            it['mods']=[m for m in it['mods'] if m['group']!=replace]
            if not g.add(it,'ManaGainedFromEnemyDeath',s):continue
        qq=derive(q['name'],q['stage'],it,q['route_variant'],oisin=oisin)
        if not qq:continue
        xx=cycle(qq)
        rec=xx['mana_leech_sensitivity'][1]
        deficit=rec['clear_deficit_elemental' if oisin else 'clear_deficit_physical']
        out.append({'variant':variant,'character':qq,'output':xx,'residual_clear_deficit_at_25pct':deficit,'kills_per_second_needed_at_25pct':deficit/qq['mana_kill'] if qq['mana_kill'] else None})
    return out

def socket_budget_ladder(q):
    result=[]
    # Same endgame weapon and armor, cheaper actual gem/socket configurations.
    # Higher base level affects attribute requirements; 17-20 all fit the verified level-20 character.
    for lvl,slots in itertools.product((17,18,19,20),(3,4,5)):
        qq=copy.deepcopy(q);qq['gem_level']=q['gem_level']-20+lvl
        groups=d.ammo_groups(slots)
        # use 1 Oisin in Galvanic, not stacked in Stormblast; all lower-stage links are subsets
        # of max req; recalc Oisin requirements against actual assigned character attributes.
        st={3:'entry',4:'maps',5:'endgame'}[slots]
        groups,replaced=oisin_groups(groups,st)
        req=d.support_req(groups)
        if any(qq['attrs'][k]<v for k,v in req.items()):continue
        qq['support_groups']=groups;qq['oisin']=True
        x=cycle(qq)
        result.append({'uncut_gem_level':lvl,'support_sockets_each':slots,'effective_level':qq['gem_level'],'galvanic_replaced':replaced,'output':x})
    return result

def mixed_gem_ladder(q):
    out=[]
    qq=copy.deepcopy(q);qq['support_groups'],_=oisin_groups(d.ammo_groups(4),'maps')
    offset=q['gem_level']-20
    for levels in [(19,19,17),(19,19,19),(20,19,19),(19,20,19),(19,19,20)]:
        qq['skill_levels']=[l+offset for l in levels]
        x=cycle(qq)
        out.append({'uncut_levels_storm_galv_explosive':levels,'output':x})
    return out
def main():
    global CRIT_ROUTE
    CRIT_ROUTE=make_crit_route()
    print('Invoker alternate crit features',CRIT_ROUTE['stages']['113']['features'],flush=True)
    out=[]
    for s in g.STAGES:
        st=s['name'];ws=list(weapons(s))
        for name in CANDIDATES:
            shared=derive(name,st,LOADS[st]['items']['Weapon'])
            assert shared is not None,(name,st,'shared gear requirements')
            baseline=cycle(shared);variants=[]
            for variant in ('seeded','crit') if name=='Invoker' else ('seeded',):
                for it in ws:
                    q=derive(name,st,it,variant)
                    if q is None:continue
                    x=cycle(q);variants.append((score(q,x),q,x))
            variants.sort(key=lambda z:z[0],reverse=True)
            _,q,x=variants[0]
            print(st,name,q['route_variant'],q['weapon']['base'],[m['group'] for m in q['weapon']['mods']], 'boss',round(x['boss_equivalent']),'clear',round(x['galvanic_spread_output']), 'regen',round(q['regen']), 'mana',round(x['boss_mana_s']),round(x['galvanic_mana_s']),flush=True)
            sens=[]
            for overlap,det,weak,res,eva,acc in itertools.product((1,2,3),(.5,1),(0,.225,.45),(25,50,75),(1000,1800,3000),(1,.75)):
                xx=cycle(q,overlap,det,weak,res,eva,acc)
                sens.append({'overlap':overlap,'detonated':det,'weakness_health_fraction':weak,'enemy_res':res,'enemy_evasion':eva,'accuracy_factor':acc,**{k:xx[k] for k in ('boss_equivalent','boss_base','galvanic_spread_output','cycle_s','explosion_hits')}})
            out.append({'stage':st,'name':name,'candidate_count':len(variants),'shared':{'character':shared,'output':baseline},'optimized':{'character':q,'output':x},'alternative_top5':[{'score_proxy':v,'weapon':z['weapon'],'route_variant':z['route_variant'],'output':y} for v,z,y in variants[:5]],'sensitivity':sens,'resource_variants':resource_variants(q),'mixed_gem_ladder':mixed_gem_ladder(derive(name,st,q['weapon'],q['route_variant'],oisin=True)) if name=='Amazon' and st=='endgame' else [],'socket_budget_ladder':socket_budget_ladder(derive(name,st,q['weapon'],q['route_variant'],oisin=True)) if name=='Amazon' and st=='endgame' else []})
    # Preserve route IDs, item examples and exact outputs for reproduction.
    (ROOT/'comparison_DEV0.6.json').write_text(json.dumps({'rows':out,'invoker_crit_route':CRIT_ROUTE,'shared_nonweapon_items':{k:{sk:it for sk,it in v['items'].items() if sk!='Weapon'} for k,v in LOADS.items()},'assumptions':{'boss':'5 Stormblast shots then one Explosive Shot; 2 hits/shot, all selected bolts detonated, no direct bolt hits; 0.75 s overhead; no shock baseline. Witchhunter continuous damage assumption, no low-life bonus. Amazon 45% HP weakness scenario; old wiki fraction may differ in 1.0; sensitivity 0/22.5/45.','clear':'Galvanic primary + 2 beams to distinct targets; no shock or extra explosions/cull/clear buffs counted.','resistance':'50% monster elemental res before penetration, physical hit multiplier 0.75, accuracy formula for near range; distance sensitivity separately.','mana':'Single instance cap 40k total hit; not a measured enemy leech resistance. Oisin support socket/requirements structurally checked (Lineage, one copy). Gameplay and price untested.','score':'Offense-only geometric mean: equal boss and clear, not a 190-point overall score. No live price, client timing or overlap validated.','skill_coeff':'Raw 1.0 snapshot; patch-history prose discrepancies not applied. Area/projectile subhit tags use mode-level base_is_projectile/is_area_damage snapshot flags; in-game applicability unverified.'}},indent=2,ensure_ascii=False))
if __name__=='__main__':main()
