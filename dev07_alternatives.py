"""DEV0.7: conditional cross-mechanic comparison. Not PoB or a live benchmark.
Spear burst / maintenance and finite trap stock / shared cap, no guessed shock uptime.
"""
import json, math, itertools, collections, copy, re
from pathlib import Path
from functools import lru_cache
import gear_model as g, tree_plan as t, crossclass as cc, build_configs as b
import combat_model as c, dev06_compare as v, dev05_mechanics as d
ROOT=Path(__file__).parent
SPEARS=json.loads((ROOT/'spear_bases.json').read_text())['bases']
g.B.update({x['name']:x for x in SPEARS})
for tier,lev in ((1,50),(2,70)):
    g.MODS.append({'id':f'TrapGlobalLimit{tier}','type':'Suffix','group':'TrapGlobalLimit','level':lev,'stats':[f'+{tier} to Trap Limit'],'keys':['trap','default'],'vals':[1,0]})
TRAPS={ (q['profile'],q['stage']['name']):q for q in c.LOADS if q['profile'].startswith('trap')}
FREE={q['class']:q for q in json.loads((ROOT/'crossclass_routes_free.json').read_text()) if q['profile']=='storm_lance'}
ASC=v.ASC
SPEAR_ASC={'Amazon':('Huntress',v.plan('Amazon')),'Invoker':('Monk',v.plan('Invoker')),'Stormweaver':('Sorceress',next(p for p in ASC['Stormweaver']['plans'] if p['points']==8 and set(p['notable_ids'])=={'2857','12882','38578','39640'}))}
# Dynamic choice in official export: six ordinary points plus the two-point Grand Heist branch.
# Izaro choice 42117 is not a normal allocation ID in this snapshot; manually documented from PoEDB.
TRAP_ASC={'ids':['56451','38263','43555','42151','36668','58418','30803','52001'],'points':8,'choice':'Izaro’s Prototype (42117)','name':'Infiltrator'}
ATTR=v.ATTR
TYPES=('physical','fire','cold','lightning','chaos')
def accfactor(m):return 1-.9*min(1,max(0,(m-2)/7))
def statdamage(texts,kind,area,proj,weapon):
    allowed={'attack',kind}|({'elemental'} if kind in ('fire','cold','lightning') else set())|({'area'} if area else set())|({'projectile'} if proj else set())|({'trap','hazard'} if weapon=='trap' else set())
    supported={'hits','attacks',weapon,weapon+'s'}|({'traps','hazards','trap','hazard'} if weapon=='trap' else set())
    out=0
    for s in texts:
        m=re.fullmatch(r'(\d+)% increased (.*?)damage(?: with ([a-z]+))?',t.plain(s).strip())
        if m and set(m[2].split())<=allowed and (m[3] is None or m[3] in supported):out+=int(m[1])
    return out

@lru_cache(None)
def sg(stage,n,bonus='Rapid Attacks II'):
    p=['Elemental Armament II','Lightning Attunement','Efficiency II']
    storm=p.copy()
    if n>=4:storm.append(bonus)
    if n>=5:storm.append('Rapid Attacks II' if bonus!='Rapid Attacks II' else 'Magnified Area II')
    lightning=p+(['Rapid Attacks II'] if n>=4 else [])+(['Magnified Area II'] if n>=5 else [])
    explosive=['Elemental Armament II','Fire Attunement','Efficiency II']+(['Rapid Attacks II'] if n>=4 else [])+(['Magnified Area II'] if n>=5 else [])
    return [b.group('Storm Lance',['StormLancePlayer'],storm),b.group('Lightning Spear',['LightningSpearPlayer'],lightning),b.group('Explosive Spear',['ExplosiveSpearPlayer'],explosive)]

def spear_gear(stage):
    # All spear classes share the same armor/rings. Swap attribute suffixes where the
    # weapon-gem Dex requirement is higher than the crossbow's hybrid requirement.
    it={k:copy.deepcopy(x) for k,x in v.LOADS[stage['name']]['items'].items() if k!='Weapon'}
    tier=g.STAGES.index(stage)
    if tier==0:
        # Keep elemental res. Replace combined local armour/evasion prefix on gloves
        # and body armor; resulting items still have <= four affixes.
        for slot in ('Gloves','Body Armour'):
            q=it[slot];old=next((m for m in q['mods'] if m['group']=='LocalArmourAndEvasion'),None)
            if old:
                q['mods'].remove(old)
                if not g.add(q,'Dexterity',stage):q['mods'].append(old)
    else:
        for slot in ('Gloves','Belt','Ring 1'):
            q=it[slot];old=next((m for m in q['mods'] if m['group'] in ('Strength','ChaosResistance')),None)
            if old:
                q['mods'].remove(old)
                if not g.add(q,'Dexterity',stage):q['mods'].append(old)
    if tier==1:
        # Tier19 pure-Dex gems need 147 Dex in addition to shared armour's 67 Str.
        # One Dex suffix was insufficient for short Huntress/Monk free routes.
        for slot,replace in [('Amulet','MaximumLifeIncreasePercent'),('Ring 1','IncreasedMana')]:
            q=it[slot];old=next((m for m in q['mods'] if m['group']==replace),None)
            if old:
                q['mods'].remove(old)
                if not g.add(q,'Dexterity',stage):q['mods'].append(old)
    return it

@lru_cache(None)
def context(name,stage_name,weapon,profile='',bonus='Rapid Attacks II'):
    stage=next(s for s in g.STAGES if s['name']==stage_name);tier=g.STAGES.index(stage);n=3+tier
    if weapon=='spear':
        cl,asc=SPEAR_ASC[name];route=FREE[cl]['stages'][str(stage['level']+23)]
        root,ag,_,_=cc.asc_graph(ASC[name]['id']);assert t.validate(ag,root,asc['ids'])
        gear=spear_gear(stage);groups=sg(stage_name,n,bonus);p=cc.PROFILES['storm_lance']
    else:
        cl='Shadow';asc=TRAP_ASC;route=g.TREES[profile]['stages'][str(stage['level']+23)]
        gear={k:copy.deepcopy(vv) for k,vv in TRAPS[(profile,stage_name)]['items'].items() if k!='Weapon'}
        old_groups=TRAPS[(profile,stage_name)]['core_groups']
        if profile=='trap_frost':
            base_group=b.GROUPS['trap_frost'][1]
            pair=b.group('Weaver Freezing-Concussive',base_group['effects'],['Elemental Armament II','Cooldown Recovery II','Magnified Area II'][:tier+1],2,3+tier)
        else:pair=old_groups[0]
        groups=[pair,old_groups[-1]]
        # Main Weaver pair and Izaro, not optional unused separate copies.
        p=cc.PROFILES['fire_trap' if profile=='trap_fire' else 'frost_trap']
    start,nodes,graph=t.class_tree(cl);ids=route['node_ids'];assert t.validate(graph,start,ids)
    texts=[txt for i in ids for txt in nodes[i]['stats']]+[txt for i in asc['ids'] for txt in t.NS[i]['stats']]
    z=g.stats(texts);features=collections.Counter()
    for i in ids:features.update(cc.score_features(nodes[i],p))
    for i in asc['ids']:features.update(cc.score_features(t.NS[i],p))
    req=collections.Counter(d.support_req(groups))
    if weapon=='spear':req['dexterity']=max(req['dexterity'],(126,147,157)[tier])
    else:
        for k in ('dexterity','intelligence'):req[k]=max(req[k],(70,80,86)[tier])
    for q in gear.values():
        q['ilvl']=max(q['ilvl'],q['requirements'].get('level',0))
        for k,r in zip(ATTR,('str','dex','int')):req[k]=max(req[k],q['requirements'].get(r,0))
    gearstats=g.nonweapon_stat(gear)
    dm={str((k,ar,pr)):statdamage(texts,k,ar,pr,weapon) for k,ar,pr in itertools.product(TYPES,(False,True),(False,True))}
    pen=dict.fromkeys(TYPES,0)
    for s in texts:
        m=re.fullmatch(r'damage penetrates (\d+)% (fire|cold|lightning|elemental) resistances?',t.plain(s))
        if m:
            for k in ('fire','cold','lightning'):
                if m[2] in (k,'elemental'):pen[k]+=int(m[1])
    generic=[i for i in ids if nodes[i]['attribute']]
    return stage,cl,asc,route,texts,z,features,groups,req,gear,gearstats,dm,pen,generic
def derive(name,st,weapon,it,profile='',bonus='Rapid Attacks II',int_fraction=.0):
    stage,cl,asc,route,texts,z,f,groups,req0,gear,gs,dm,pen,generic=context(name,st,weapon,profile,bonus)
    w=g.weapon_stats(it,gs,'amazon_crossbow' if name=='Amazon' else 'trap' if weapon=='trap' else 'spear')
    ws=g.stats(g.lines(it));req=dict(req0)
    for k,j in zip(ATTR,('str','dex','int')):req[k]=max(req.get(k,0),it['requirements'].get(j,0))
    base=next(x['base'] for x in t.META['classes'] if x['name']==cl)
    a={k:base[i]+z[k]+gs[k]+ws[k] for i,k in enumerate(ATTR)}
    n=len(generic);alloc=collections.Counter()
    for k in ATTR:
        need=min(n,max(0,math.ceil((req[k]-a[k])/5)));alloc[k]+=need;a[k]+=need*5;n-=need
    if any(a[k]<req[k] for k in ATTR):return None
    ni=round(n*int_fraction);alloc['intelligence']+=ni;alloc['dexterity']+=n-ni;a['intelligence']+=5*ni;a['dexterity']+=5*(n-ni)
    choices=dict(zip(generic,[k for k in ATTR for _ in range(alloc[k])]))
    acc=(6*(stage['level']-1)+6*a['dexterity']+gs['flat_accuracy_rating']+z['flat_accuracy_rating']+w['weapon_local_accuracy'])*(1+(gs['inc_accuracy_rating']+z['inc_accuracy_rating'])/100)
    mana=(30+4*stage['level']+2*a['intelligence']+gs['flat_mana']+z['flat_mana'])*(1+(5+gs['inc_mana']+z['inc_mana'])/100)
    regen=.04*mana*(1+(25+gs['inc_mana_regeneration_rate']+z['inc_mana_regeneration_rate'])/100)
    life=(16+12*stage['level']+2*a['strength']+20+gs['flat_life']+z['flat_life'])*(1+(5+gs['inc_life']+z['inc_life'])/100)
    es=(gs['gear_energy_shield']+gs['flat_energy_shield']+z['flat_energy_shield'])*(1+(30+gs['inc_energy_shield']+z['inc_energy_shield'])/100)
    ev=(7+gs['gear_evasion_rating']+gs['flat_evasion_rating']+z['flat_evasion_rating'])*(1+(30+gs['inc_evasion_rating']+z['inc_evasion_rating'])/100)
    ar=(gs['gear_armour']+gs['flat_armour']+z['flat_armour'])*(1+(30+gs['inc_armour']+z['inc_armour'])/100)
    body=g.nonweapon_stat({'Body Armour':gear['Body Armour']})
    spirit=100+gs['flat_spirit']+ws['flat_spirit'] if name!='Invoker' else 100+int(body['gear_energy_shield']/8)+int(body['gear_evasion_rating']/20)
    if name=='Invoker':ev*=.75
    lvl=int(stage['gem']+w['levels']+(gs['trap_levels']+z['trap_levels'] if weapon=='trap' else gs['projectile_levels']))
    native={}
    bw=g.B[it['base']]['weapon']
    for k in ('fire','cold','lightning','chaos'):
        native[k]=(bw.get(k.title()+'Min',0)+bw.get(k.title()+'Max',0))/2+ws['added_'+k]+gs['added_'+k]
    res={k:gs[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    return {'name':name,'profile':profile,'weapon_type':weapon,'stage':st,'ascendancy':asc,'passive_ids':route['node_ids'],'allocation_ids':route.get('allocation_ids',route['node_ids']),'attribute_choices':choices,'attrs':a,'requirements':req,'weapon':it,'weapon_stats':w,'support_groups':groups,'support_variant':bonus,'gem_level':lvl,'accuracy':acc,'crit_inc':f['crit']+gs['inc_critical_hit_chance'],'crit_bonus_inc':f['crit_bonus']+gs['inc_critical_damage_bonus'],'base_crit_bonus':w['base_crit_bonus']+gs['base_crit_bonus'],'speed_inc':f['speed']+gs['inc_attack_speed'],'damage_inc':dm,'pen':pen,'gear_stats':dict(gs),'native':native,'life':life,'es':es,'evasion':ev,'armour':ar,'effective_armour_for_physical':ar+(ev if name=='Invoker' else 0),'res':res,'spirit':spirit,'mana':mana,'regen':regen,'mana_eff':z['inc_mana_cost_efficiency'],'mana_leech_pct':ws['mana_leech_pct']+gs['mana_leech_pct'],'mana_kill':ws['mana_on_kill']+gs['mana_on_kill'],'move':gs['inc_movement_speed']+z['inc_movement_speed']-gs['movement_penalty'],'tree_stats':dict(z),'tree_features':dict(f),'trap_limit':5+sum(g.num(t.plain(s)) for s in texts+g.lines(it) if re.fullmatch(r'\+\d+ to trap limit',t.plain(s)))}

def names(group):return {x['name'] for x in group['supports']}
@lru_cache(None)
def mode(skill,md,l):return b.statrow(skill,md,l)
def hit(q,group,skill,md,res=50,evasion=1800,dist=2,shieldless=True,detonated=False):
    """Mode stats define damage conversion and coefficient. No generic damage granted by hidden modes."""
    l=q['gem_level']+(1 if 'Lightning Mastery' in names(group) else 0);r=mode(skill,md,l)
    st=r['stats'];co=r['fields']['baseMultiplier']
    base=q['weapon_stats']['physical_mean'];native=q['native'];orig=base+sum(native.values())
    shares={k:st.get('active_skill_base_physical_damage_%_to_convert_to_'+k,0)/100 for k in TYPES[1:]}
    vals={'physical':base*max(0,1-sum(shares.values()))}
    vals.update({k:v1*base+native.get(k,0) for k,v1 in shares.items()})
    ns=names(group)
    if 'Lightning Attunement' in ns:vals['lightning']+=.25*orig
    if 'Fire Attunement' in ns:vals['fire']+=.25*orig
    if 'Cold Attunement' in ns:vals['cold']+=.25*orig
    if q['name']=='Invoker':vals['lightning']+=.15*orig
    hit_chance,crit,bonus=v.hit_crit(q,evasion,accfactor(dist))
    gs=collections.Counter(q['gear_stats']);area=bool(st.get('is_area_damage',0));proj=bool(st.get('base_is_projectile',0))
    norm={};critparts={}
    for k,val in vals.items():
        inc=q['damage_inc'][str((k,area,proj))]+gs['inc_'+k+'_damage']
        ele=k in TYPES[1:4]
        if ele:inc+=q['weapon_stats']['global_ele_inc']+gs['inc_elemental_damage_with_attacks']
        x=val*co*(1+inc/100)*(1.25 if ele and 'Elemental Armament II' in ns else 1)
        if ('Lightning Attunement' in ns and k in ('fire','cold')) or ('Fire Attunement' in ns and k in ('lightning','cold')) or ('Cold Attunement' in ns and k in ('lightning','fire')):x*=.5
        if 'Multishot II' in ns:x*=.75
        if detonated:x*=1.2
        rm=.75 if k=='physical' else .7 if k=='chaos' else c.res_mult(res,q['pen'][k])
        norm[k]=x*rm
        critparts[k]=x*(max(1,rm) if q['name']=='Invoker' and ele else rm)*(1+bonus)
    dmg=hit_chance*((1-crit)*sum(norm.values())+crit*sum(critparts.values()))
    return {'output':dmg,'normal':norm,'critical':critparts,'hit_chance':hit_chance,'crit_chance':crit}

def speed(q,group,base_multiplier,extra=0):
    ns=names(group)
    return q['weapon_stats']['aps']*base_multiplier*(1+(q['speed_inc']+(20 if 'Rapid Attacks II' in ns else 0)+extra)/100)*(.8 if 'Multishot II' in ns else 1)

def mana_cost(q,group,skill,l=None):
    if l is None:l=q['gem_level']
    return v.skillcost(skill,l)*c.cost_mult(group)/(1+q['mana_eff']/100)

def active_lances(placements,cap,terminal,duration=6,period=.8):
    # FIFO shared lodged-spear cap. No boundary ticks at exactly overwrite/expiry.
    active=[];ticks=0
    for ts,shots in [*placements,(terminal,0)]:
        future=[]
        for start,nexttick in active:
            stop=min(ts,start+duration)
            while nexttick<stop-1e-8:
                ticks+=1;nexttick+=period
            if start+duration>ts+1e-8:future.append((start,nexttick))
        active=(future+[(ts,ts+period)]*shots)[-cap:]
    return ticks,len(active)
def spear_cycle(q,coverage=1,det_hits=1,projectiles=1,weakness=.45,shock=0,enemy_res=50,eva=1800,dist=2,limit_bonus=True,detonate=True,qcap=0):
    storm,light,explode=q['support_groups'];ns=names(storm)
    cap=3+qcap+(2 if q['name']=='Stormweaver' and limit_bonus else 0)+(1 if 'Overabundance II' in ns else 0)
    dur=6*(.6 if 'Overabundance II' in ns else 1)
    p=projectiles+(2 if 'Multishot II' in ns else 0)
    # One direct hit per throw, no shotgun from projectiles; lodged effects originate near target.
    direct=hit(q,storm,'StormLancePlayer',1,enemy_res,eva,dist)['output']
    tick=hit(q,storm,'StormLancePlayer',3,enemy_res,eva,2)['output']
    det=hit(q,storm,'StormLancePlayer',4,enemy_res,eva,2)['output']
    ex=hit(q,explode,'ExplosiveSpearPlayer',2,enemy_res,eva,2)['output']
    def simulate(extra):
        rate=speed(q,storm,.6,extra);erate=speed(q,explode,.8,extra)
        if detonate:
            # First throw explosive, then fill while it cooks. Conservative .15s margin to lodge,
            # .75s movement/aiming overhead. No precharged explosive, no auto-charge proc.
            n=max(0,math.floor((2.5-.15)*rate));placements=[((j+1)/rate,p) for j in range(n)]
            ticks,active=active_lances(placements,cap,2.5,dur,.8)
            time=1/erate+2.5+.75
            dmg=(n*direct+coverage*(ticks*tick+active*min(16,det_hits)*det+ex))/time
            mana=(n*mana_cost(q,storm,'StormLancePlayer')+mana_cost(q,explode,'ExplosiveSpearPlayer'))/time
        else:
            ticks,_=d.lance_sim(rate,p,cap,dur,.8,seconds=50,warmup=10)
            dmg=rate*direct+coverage*ticks*tick;time=1/rate;n=rate;active=cap;mana=rate*mana_cost(q,storm,'StormLancePlayer')
        return dmg,mana,n,active,ticks,time
    raw,mana,n,active,ticks,cyc=simulate(0)
    boss=raw
    if q['name']=='Amazon' and raw>0:
        bw=simulate(40)[0]*1.5
        boss=1/((1-weakness)/raw+weakness/bw)
    # Shock is an explicit scenario, not chance/uptime prediction.
    boss*=d.shock_mult(shock,q['name']=='Stormweaver',2)
    lrate=speed(q,light,.6);primary=hit(q,light,'LightningSpearPlayer',1,enemy_res,eva,dist);beam=hit(q,light,'LightningSpearPlayer',2,enemy_res,eva,2)
    lm=mana_cost(q,light,'LightningSpearPlayer')*lrate
    def leech_value(x,elemental=False):
        vals=x['normal'];whole=sum(vals.values());component=sum(vals[k] for k in ('fire','cold','lightning')) if elemental else vals['physical']
        return min(40000,whole)*component/max(1e-12,whole)*q['mana_leech_pct']/100
    # upper single instance rate at scenario 25% remaining. No Oisin socket credited; alternative same-cost only.
    lee=leech_value(primary)*.25;ele=max(leech_value(primary,True),leech_value(beam,True))*.25
    return {'boss':boss,'base_boss':raw,'boss_mana_s':mana,'boss_mana_deficit':max(0,mana-q['regen']),'cast_count_in_cycle_or_rate':n,'active_lances_at_detonation_or_cap':active,'pulse_hits':ticks,'cycle_s':cyc,'cap':cap,'lances_per_cast':p,'detonation_hit_sensitivity':det_hits,'clear_three':lrate*(primary['output']+2*beam['output']),'clear_six':lrate*(primary['output']+5*beam['output']),'clear_mana_s':lm,'leech_phys_at_25':lee,'leech_elemental_if_oisin_at_25':ele,'clear_deficit_phys':max(0,lm-q['regen']-lee),'clear_deficit_oisin_same_cost':max(0,lm-q['regen']-ele),'primary_hit':primary['output'],'beam_hit':beam['output'],'clear_attacks_s':lrate}

def weapons(stage,weapon):
    if weapon=='spear':
        # standard non-Runeforged physical/electro bases, no extra offhand credited
        bases=['Orichalcum Spear','Soaring Spear','Pronged Spear','Guardian Spear','Stalking Spear','Flying Spear','Grand Spear','Spiked Spear','Temple Spear']
        suffix=['GlobalIncreaseProjectileSkillGemLevelWeapon','ManaLeechLocalPermyriad','ManaGainedFromEnemyDeath','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','LocalCriticalStrikeMultiplier']
        must={'GlobalIncreaseProjectileSkillGemLevelWeapon','ManaLeechLocalPermyriad'}
    else:
        bases=['Refined Trap','Jaw Trap','Amphora Trap',"Arsonist's Trap",'Lethal Trap','Hook Trap','Heavy Trap','Mechanised Trap','Masterwork Trap']
        suffix=['GlobalIncreaseTrapSkillGemLevelWeapon','TrapCooldownRecoveryWeapon','TrapGlobalLimit','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','LocalCriticalStrikeMultiplier','ManaGainedFromEnemyDeath']
        must={'GlobalIncreaseTrapSkillGemLevelWeapon'}
    for nm in bases:
        base=g.B[nm]
        if base['type'].lower()!=weapon or base['req'].get('level',0)>stage['level']:continue
        for pre in itertools.combinations(v.PREFIX,stage['weapon_prefixes']):
            for su in itertools.combinations(suffix,stage['mod_cap']-stage['weapon_prefixes']):
                if not must<=set(su):continue
                it=g.item(nm,stage);it['ilvl']=max(it['ilvl'],it['requirements'].get('level',0))
                if all(g.add(it,x,stage) for x in (*pre,*su)):yield it

@lru_cache(None)
def weaver_layouts(cap,stored,recharge,cast_rate,max_seconds=8):
    # Simulate one use of each available socketed trap per Weaver activation;
    # if one is unavailable, no extra duplicate throw credited. Cooldowns recover
    # one stored use at a time; neither a kill nor stealth refill is assumed.
    stock=list(stored);next_due=[math.inf,math.inf];placed=[];tm=0.;rows=[]
    while tm<=max_seconds+1e-9:
        for i in (0,1):
            while next_due[i]<=tm+1e-8:
                stock[i]+=1
                next_due[i]=next_due[i]+recharge[i] if stock[i]<stored[i] else math.inf
        if not any(stock):
            tm=min(next_due);continue
        for i in (0,1):
            if stock[i]:
                if stock[i]==stored[i]:next_due[i]=tm+recharge[i]
                stock[i]-=1;placed=(placed+[i])[-cap:]
        tm+=1/cast_rate
        if tm+.4<=max_seconds+1e-8:
            rows.append({'first':placed.count(0),'second':placed.count(1),'setup_s':tm+.4,'sequence':list(placed)})
    return rows

def trap_cycle(q,gas_fraction=.5,coverage=.8,enemy_res=50,eva=1800,kill_uses_s=0,freeze_blasts=0,heavy_override=False):
    group,iz=q['support_groups'];ns=names(group);z=collections.Counter(q['tree_stats']);l=q['gem_level'];stage=next(s for s in g.STAGES if s['name']==q['stage'])
    base=5;cap=int(q['trap_limit'])
    # Poison / Fire, or Freeze / Concussive. The base trap limit is shared, enhanced explicitly by tree, implicit and suffix.
    fire=q['profile']=='trap_fire';ids=('PoisonTrapThrowPlayer','FireTrapThrowPlayer') if fire else ('FreezingTrapThrowPlayer','ConcussiveTrapThrowPlayer')
    fs=('PoisonTrapPlayer','FireTrapPlayer') if fire else ('FreezingTrapPlayer','ConcussiveTrapPlayer')
    global_cdr=z['inc_cooldown_recovery_rate'];pulse=2.5/(1+(global_cdr+(40 if 'Cooldown Recovery II' in names(iz) else 0))/100)
    base_pulse=pulse
    # Heavy Trap's 4s rearm-time implicit may conflict with forced Izaro rearming.
    # Do not silently credit full pulse frequency: conservative pulse-aligned bound,
    # separate alternative if the forced rearm actually bypasses the implicit.
    if q['weapon']['base']=='Heavy Trap' and not heavy_override:pulse*=math.ceil(4/pulse-1e-9)
    tcdr=global_cdr+z['throw_cdr']+q['weapon_stats']['local_throw_cdr']+mode('SupportWeaverTrapPlayer',1,stage['gem'])['stats']['base_cooldown_speed_+%']+(40 if 'Cooldown Recovery II' in ns else 0)
    vals=[mode(i,1,l)['fields'] for i in ids]
    recharge=[v1['cooldown']/(1+tcdr/100) for v1 in vals]
    ordinary_tree=1 if any(t.NS.get(i,{}).get('name')=='Engineering Enigma' for i in q['passive_ids']) else 0
    extra_uses=1+ordinary_tree+(1 if q['weapon']['base']=='Mechanised Trap' else 0) # Expert Planning + tree + base
    stored=[int(v1['storedUses'])+extra_uses for v1 in vals]
    pair_mana=.7*sum(v1['cost']['Mana'] for v1 in vals)*c.cost_mult(group)/(1+q['mana_eff']/100)
    pair_rate=min(speed(q,group,.7),*(1/r+kill_uses_s for r in recharge))
    # Regen-only sustained pair rate; no mana leech on indirect damage assumed.
    sustainable=min(pair_rate,q['regen']/pair_mana)
    layouts=weaver_layouts(cap,tuple(stored),tuple(recharge),speed(q,group,.7))
    # No extra stock from Stealth or kills in the initial setup. FIFO matters:
    # repeated pairs can remove earlier poison traps when the shared cap is full.
    valid=[r for r in layouts if r['first']>=1 and r['second']>=1]
    if fire:
        a=hit(q,group,fs[0],2,enemy_res,eva,2,detonated=True)['output'];b1=hit(q,group,fs[1],1,enemy_res,eva,2)['output']
        # One or more Fire traps can hit several clouds, but credit the explicitly
        # varied gas overlap, not every cloud. Only actual reachable Weaver layouts.
        options=[]
        for r in valid:
            npoison,nfire=r['first'],r['second']
            output=.7*(nfire*b1+npoison*gas_fraction*a)*coverage/pulse
            options.append({'poison':npoison,'fire':nfire,'setup_s':r['setup_s'],'sequence':r['sequence'],'boss':output})
        opt=max(options,key=lambda a:(a['boss'],-a['setup_s']))
        # For clearing, one pair can hit three separate enemies. Pair output on all targets
        # if one direct fire hit and gas blast each covers that many targets. No poison DoT.
        clear_pair=b1+a*gas_fraction
        opt['gas_fraction']=gas_fraction
    else:
        a=hit(q,group,fs[0],1,enemy_res,eva,2)['output'];b1=hit(q,group,fs[1],1,enemy_res,eva,2)['output']
        small=hit(q,group,fs[0],2,enemy_res,eva,2)['output'];ice=hit(q,group,fs[1],2,enemy_res,eva,2)['output']
        options=[]
        for r in valid:
            nf,nc=r['first'],r['second'];blasts=min(freeze_blasts,nc)
            options.append({'freezing':nf,'concussive':nc,'small_hits_per_freezing':2,'ice_blasts_per_pulse':blasts,'setup_s':r['setup_s'],'sequence':r['sequence'],'boss':.7*(nf*(a+2*small)+nc*b1+blasts*ice)*coverage/pulse})
        opt=max(options,key=lambda a:(a['boss'],-a['setup_s']))
        clear_pair=a+2*small+b1+ice*min(1,freeze_blasts)
    izcost=v.skillcost('IzarosPrototypePlayer',stage['gem'])*c.cost_mult(iz)/(1+q['mana_eff']/100)
    duration=10*(1.35 if 'Prolonged Duration II' in names(iz) else 1)
    initial_pairs=min(min(stored[j]+math.floor(10*(1/recharge[j]+kill_uses_s)) for j in (0,1)),math.floor(10*speed(q,group,.7)),math.floor((q['mana']+q['regen']*10)/pair_mana))
    return {'boss':opt['boss'],'clear_three_burst_10s':clear_pair*3*initial_pairs/10,'initial_pairs_10s_upper_bound':initial_pairs,'base_izaro_pulse_s':base_pulse,'heavy_rearm_override_assumed':heavy_override,'clear_three_sustained':clear_pair*3*sustainable,'clear_three_initial_pair':clear_pair*3,'pair_rate_regen_limited':sustainable,'pair_rate_cooldown_animation':pair_rate,'cast_pair_mana':pair_mana,'mana_s':pair_rate*pair_mana,'recharge_s':recharge,'stored_uses':stored,'pulse_s':pulse,'tree_global_cdr_including_asc':global_cdr,'throw_cdr':tcdr,'limit':cap,'layout':opt,'layouts':options,'boss_maintenance_mana_s_no_trap_loss':izcost/duration,'boss_maintenance_with_half_pair_replaced_per_second':izcost/duration+.5*pair_mana,'kill_recharge_per_skill_s':kill_uses_s}

def main():
    out=[];spearrow=[];traprow=[]
    for stage in g.STAGES:
        st=stage['name'];sws=list(weapons(stage,'spear'));tws=list(weapons(stage,'trap'));n=3+g.STAGES.index(stage)
        for name in SPEAR_ASC:
            results=[]
            for it in sws:
                for bonus in ('Rapid Attacks II','Multishot II','Overabundance II') if n>=4 else ('Rapid Attacks II',):
                    q=derive(name,st,'spear',it,bonus=bonus)
                    if q is None:continue
                    x=spear_cycle(q)
                    results.append((math.sqrt(x['boss']*x['clear_three']),q,x))
            if not results:print('no feasible spear weapon',name,st,flush=True);continue
            results.sort(key=lambda z:z[0],reverse=True);_,q,x=results[0]
            sens=[]
            for cov,det,proj,weak,shock,res,dist in itertools.product((.5,1),(1,2,3),(1,2),(0,.45),(0,.2),(25,50,75),(2,5,9)):
                y=spear_cycle(q,cov,det,proj,weak,shock,res,1800,dist)
                sens.append({'coverage':cov,'det_hits_per_lance':det,'base_lodged_per_cast':proj,'weakness_hp_fraction':weak,'shock':shock,'enemy_res':res,'distance_m':dist,'boss':y['boss'],'clear_three':y['clear_three']})
            pulse=spear_cycle(q,detonate=False);nomulti=spear_cycle(q,limit_bonus=False);quality=spear_cycle(q,qcap=1)
            spearrow.append({'stage':st,'name':name,'candidate_count':len(results),'character':q,'baseline':x,'pulse_only':pulse,'no_asc_limit':nomulti,'quality_raw_extra_cap':quality,'sensitivity':sens,'top5':[{'score_proxy':p,'weapon':qq['weapon'],'support_variant':qq['support_variant'],'baseline':xx} for p,qq,xx in results[:5]]})
            print(st,name,q['weapon']['base'],q['support_variant'],'boss',round(x['boss']),'clear3',round(x['clear_three']),'clear6',round(x['clear_six']), 'pulse',round(pulse['boss']),'mana',round(x['clear_mana_s']),round(q['regen']),flush=True)
        for profile in ('trap_fire','trap_frost'):
            results=[]
            for it in tws:
                q=derive('Infiltrator',st,'trap',it,profile,int_fraction=.5)
                if q is None:continue
                x=trap_cycle(q)
                results.append((math.sqrt(x['boss']*x['clear_three_sustained']),q,x))
            if not results:print('no feasible trap weapon',profile,st,flush=True);continue
            results.sort(key=lambda z:z[0],reverse=True);_,q,x=results[0]
            # versions with and without limit suffix: same stage, comparable result
            limit_options={}
            for typ in (False,True):
                choice=next(((p,qq,xx) for p,qq,xx in results if any(m['group']=='TrapGlobalLimit' for m in qq['weapon']['mods'])==typ),None)
                if choice:limit_options[str(typ)]={'score_proxy':choice[0],'character':choice[1],'baseline':choice[2]}
            sens=[]
            for frac,cov,kills,res,freeze in itertools.product((0,.25,.5,1),(.5,.8,1),(0,.25,.5,1),(25,50,75),(0,1,2) if profile=='trap_frost' else (0,)):
                xx=trap_cycle(q,frac,cov,res,1800,kills,freeze)
                sens.append({'gas_fraction':frac,'coverage':cov,'kill_uses_s_each':kills,'res':res,'freeze_blasts':freeze,'boss':xx['boss'],'clear_three_sustained':xx['clear_three_sustained']})
            traprow.append({'stage':st,'name':profile,'candidate_count':len(results),'character':q,'baseline':x,'limit_affix_comparison':limit_options,'heavy_bypass_upper_candidate_test':max(({'character':qq,'output':trap_cycle(qq,heavy_override=True)} for _,qq,xx in results if qq['weapon']['base']=='Heavy Trap'),key=lambda a:a['output']['boss'],default=None),'sensitivity':sens,'top5':[{'score_proxy':p,'weapon':qq['weapon'],'baseline':xx} for p,qq,xx in results[:5]]})
            print(st,profile,q['weapon']['base'],'cap',x['limit'],'boss',round(x['boss']),'clear3',round(x['clear_three_sustained']),'rate',round(x['pair_rate_regen_limited'],2),'mana',round(x['mana_s']),round(q['regen']),flush=True)
    (ROOT/'comparison_DEV0.7.json').write_text(json.dumps({'spear':spearrow,'trap':traprow,'gear_by_stage':{'spear':{s['name']:context('Amazon',s['name'],'spear')[9] for s in g.STAGES},'trap':{p:{s['name']:context('Infiltrator',s['name'],'trap',p)[9] for s in g.STAGES} for p in ('trap_fire','trap_frost')}},'notes':{'spear':'One direct hit/throw; delayed Explosive Spear timed, one detonation hit per lodged spear baseline; 16 bolts never treated as 16 boss hits. Extra +2 Stormweaver modeled conditional. Shock variable, 0 baseline, no charged throw. Q cap scenario only; no special Runeforging or offhand credit. Clear same 3 distinct targets as crossbow, plus full 6-target separately.','trap':'Global trap cap explicitly enforced, base 5 + tree + weapon implicit/affix. FIFO and finite Weaver stock for up to 8s setup; alternate per-skill recovery, no guessed duplicate throws. Izaro 30% less and global CDR only. Gas overlap/trigger order/coverage conditional, 0.5 gas overlap and 0.8 occupancy baseline; no Freeze consumption in baseline. Clear uses finite recovery, no kills initially, and regen; burst pair distinguished. No claim measured DPS.'}},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
