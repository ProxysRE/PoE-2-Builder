"""DEV0.4: auditable ordinary rare-item loadouts and conditional character model.
NOT a PoB replacement: deliberately excludes unidentified effects, price and in-game execution.
"""
import json,re,math,itertools,collections
from pathlib import Path
import tree_plan as tp
import build_configs as bc
ROOT=Path(__file__).parent
D=json.loads((ROOT/'gear_data.json').read_text())
B={b['name']:b for b in D['bases']}
MODS=D['mods']; C=D['constants']
TREES=json.loads((ROOT/'tree_plans.json').read_text())
GEMS={g['name']:g for g in D['gems']}
STAGES=[
 {'name':'entry','level':75,'gem':17,'ilvl':65,'mod_cap':4,'roll_cap':55,'weapon_prefixes':2},
 {'name':'maps','level':85,'gem':19,'ilvl':78,'mod_cap':5,'roll_cap':70,'weapon_prefixes':3},
 {'name':'endgame','level':90,'gem':20,'ilvl':82,'mod_cap':6,'roll_cap':82,'weapon_prefixes':3}]
TYPES=('Fire','Cold','Lightning')
def eligible(m,b):
    return next((w for k,w in zip(m['keys'],m['vals']) if k in b['tags']),0)>0
def roll(s):
    # integer midpoint inside each actual range; fixed decimal kept, no illegal fractional int rolls
    return re.sub(r'\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)',lambda m:str(round((float(m[1])+float(m[2]))/2,1) if '.' in m[1]+m[2] else (int(m[1])+int(m[2]))//2),s)
def pick(b,g,ilvl):
    a=[m for m in MODS if m['group']==g and m['level']<=ilvl and eligible(m,b)]
    return max(a,key=lambda m:(m['level'],m['id'])) if a else None
def item(name,stage):
    b=B[name];assert b['req'].get('level',0)<=stage['level'],name
    return {'base':name,'id':b['id'],'ilvl':stage['ilvl'],'implicit':b['implicit'],'requirements':b['req'],'mods':[], 'quality':0}
def add(it,g,stage,cap=None):
    if any(m['group']==g for m in it['mods']):return False
    m=pick(B[it['base']],g,min(stage['ilvl'],cap if cap is not None else stage['roll_cap']))
    if not m:return False
    if len(it['mods'])>=stage['mod_cap'] or sum(q['type']==m['type'] for q in it['mods'])>=3:return False
    it['mods'].append({**m,'rolls':[roll(s) for s in m['stats']]});return True
def num(s):
    x=re.search(r'[+-]?\d+(?:\.\d+)?',s);return float(x[0]) if x else 0
def stats(lines):
    z=collections.Counter()
    for line in lines:
        s=tp.plain(line).strip()
        n=num(s)
        if re.fullmatch(r'\+\d+ to (strength|dexterity|intelligence)( and (strength|dexterity|intelligence))?',s):
            for x in ('strength','dexterity','intelligence'):
                if x in s:z[x]+=n
        elif 'to all attributes' in s:
            for x in ('strength','dexterity','intelligence'):z[x]+=n
        elif 'to all elemental resistances' in s:
            for x in TYPES:z[x.lower()+'_res']+=n
        elif re.fullmatch(r'\+\d+% to (fire|cold|lightning|chaos) resistance',s):z[s.split()[-2]+'_res']+=n
        elif re.fullmatch(r'\+\d+ to maximum (life|mana|energy shield)',s):z['flat_'+s.split('maximum ')[1].replace(' ','_')]+=n
        elif re.fullmatch(r'\+\d+ to (accuracy rating|evasion rating|armour|spirit)',s):z['flat_'+s.split(' to ')[1].replace(' ','_')]+=n
        elif re.fullmatch(r'\d+% (increased|reduced) (maximum )?(life|mana|energy shield|evasion rating|evasion|armour|mana regeneration rate|movement speed|attack speed|skill speed|accuracy rating|critical hit chance|critical damage bonus|mana cost efficiency|cooldown recovery rate)',s):
            key=re.sub(r'^\d+% (increased|reduced) (maximum )?','',s).replace(' ','_');key={'evasion':'evasion_rating'}.get(key,key)
            z['inc_'+key]+=n*(-1 if 'reduced' in s else 1)
        elif 'reduced armour, evasion and energy shield' in s or 'increased global armour, evasion and energy shield' in s:
            for x in ('armour','evasion_rating','energy_shield'):z['inc_'+x]+=n*(-1 if 'reduced' in s else 1)
        elif re.fullmatch(r'\d+% increased armour and evasion',s):
            z['inc_evasion_rating']+=n;z['inc_armour']+=n
        elif re.fullmatch(r'\d+% increased evasion and energy shield',s):
            z['inc_evasion_rating']+=n;z['inc_energy_shield']+=n
        elif 'increased cooldown recovery rate for throwing traps' in s:z['throw_cdr']+=n
        elif re.fullmatch(r'\d+% increased (?:elemental damage with attacks|fire damage|cold damage|lightning damage|physical damage)',s):z['inc_'+s.split(' increased ')[1].replace(' ','_')]+=n
        elif re.fullmatch(r'adds \d+ to \d+ (physical|fire|cold|lightning) damage(?: to attacks)?',s):
            a,c,t=re.match(r'adds (\d+) to (\d+) (\w+)',s).groups();z['added_'+t]+=(int(a)+int(c))/2
        elif 'to level of all trap skills' in s:z['trap_levels']+=n
        elif 'to level of all projectile skills' in s:z['projectile_levels']+=n
        elif 'mana per enemy killed' in s:z['mana_on_kill']+=n
        elif 'physical damage as mana' in s or 'physical attack damage as mana' in s:z['mana_leech_pct']+=n
        elif 'increased crossbow reload speed' in s:z['reload']+=n
        elif re.fullmatch(r'\+\d+% to critical damage bonus',s):z['base_crit_bonus']+=n
    return z
def lines(it):
    return [roll(x) for x in it['implicit'].splitlines()]+[s for m in it['mods'] for s in m['rolls']]
def strict_tree(profile,s):
    t=TREES[profile]['stages'][str(s['level']-1+24)]
    nodes=tp.class_tree(TREES[profile]['class'])[1]
    texts=[v for i in t['node_ids'] for v in nodes[i]['stats']]
    # Explicit damage tags only. No heuristics for conditional stats or hybrid weighting.
    def attack_inc(kind,projectile,trap,area):
        total=0
        for line in texts:
            a=tp.plain(line)
            m=re.fullmatch(r'(\d+)% increased (.+)',a)
            if not m:continue
            val,what=int(m[1]),m[2]
            allowed={'damage','attack damage','damage with attacks',kind+' damage'}
            if kind in ('fire','cold','lightning'):allowed|={'elemental damage','elemental damage with attacks'}
            if projectile:allowed.add('projectile damage')
            if trap:allowed|={'trap damage','hazard damage'}
            if area:allowed|={'area damage','attack area damage','area damage with attacks'}
            if profile=='amazon_crossbow':allowed.add('damage with crossbows')
            if what in allowed:total+=val
        return total
    damage={k:attack_inc(k,profile=='amazon_crossbow',profile.startswith('trap'),profile.startswith('trap')) for k in ('physical','fire','cold','lightning','chaos')}
    pen={k:0 for k in ('fire','cold','lightning')}
    for x in texts:
        u=tp.plain(x);m=re.fullmatch(r'damage penetrates (\d+)% (fire|cold|lightning|elemental) resistances?',u)
        if m:
            for k in pen:
                if m[2] in (k,'elemental'):pen[k]+=int(m[1])
    return t,stats(texts),damage,pen,texts
def weapon_stats(it,other,profile):
    b=B[it['base']];w=b['weapon'];z=stats(lines(it))
    raw=((w['PhysicalMin']+w['PhysicalMax'])/2+z['added_physical'])*(1+z['inc_physical_damage']/100)
    acc=z['flat_accuracy_rating']; phys=raw+other['added_physical']+(.25*acc if profile=='amazon_crossbow' else 0)
    return {'physical_mean':phys,'local_physical_mean':raw,'weapon_local_accuracy':acc,'aps':w['AttackRateBase']*(1+z['inc_attack_speed']/100),'local_crit':w['CritChanceBase']*(1+z['inc_critical_hit_chance']/100),'base_crit_bonus':100+z['base_crit_bonus'],'local_throw_cdr':z['throw_cdr'],'levels':z['trap_levels'] if profile.startswith('trap') else z['projectile_levels'],'global_ele_inc':z['inc_elemental_damage_with_attacks'],'local_mana_leech_pct':z['mana_leech_pct'],'reload_base':w.get('ReloadTimeBase',0)}
def weapon_options(profile,s,tree_damage,other):
    name=('Refined Trap' if s['level']==75 else 'Masterwork Trap') if profile.startswith('trap') else ('Intricate Crossbow' if s['level']>=75 else 'Engraved Crossbow')
    # Use accurate first-match mod eligibility and level caps; compare every 2/3 prefix subset.
    groups=['LocalPhysicalDamage','LocalPhysicalDamagePercent','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','IncreasedWeaponElementalDamagePercent','LocalAccuracyRating']
    out=[]
    for comb in itertools.combinations(groups,s['weapon_prefixes']):
        it=item(name,s)
        if not all(add(it,g,s) for g in comb):continue
        add(it,'GlobalIncreaseTrapSkillGemLevelWeapon' if profile.startswith('trap') else 'GlobalIncreaseProjectileSkillGemLevelWeapon',s)
        add(it,'TrapCooldownRecoveryWeapon' if profile.startswith('trap') else 'ManaLeechLocalPermyriad',s)
        if s['mod_cap']>=5:add(it,'LocalIncreasedAttackSpeed',s)
        w=weapon_stats(it,other,profile)
        e=w['global_ele_inc'];phys=w['physical_mean'];l=int(s['gem']+w['levels']+(1 if profile.startswith('trap') else 0))
        if profile=='trap_fire':
            score=phys*bc.coeff('PoisonTrapPlayer',2,l)*(1+(tree_damage['fire']+e)/100)
        elif profile=='trap_frost':
            score=phys*(.75*(1+(tree_damage['cold']+e)/100)+.25*(1+tree_damage['physical']/100))*bc.coeff('FreezingTrapPlayer',1,l)
        else:
            score=phys*w['aps']*bc.statrow('RapidShotPlayer',1,l)['fields'].get('baseMultiplier',1)*(.6*(1+(tree_damage['fire']+e)/100)+.4*(1+tree_damage['physical']/100))
        out.append((score,it,w))
    return sorted(out,key=lambda a:-a[0])
def nonweapon_stat(items):
    result=collections.Counter()
    for slot,it in items.items():
        if slot=='Weapon':continue
        b=B[it['base']];z=stats(lines(it))
        # Armour flat & percentage rolls are local only when on armour. Never double count.
        if b['type'] in ('Body Armour','Helmet','Gloves','Boots'):
            for k,rawk in [('evasion_rating','Evasion'),('energy_shield','EnergyShield'),('armour','Armour')]:
                base=b['armour'].get(rawk,0)
                val=(base+z.pop('flat_'+k,0))*(1+z.pop('inc_'+k,0)/100)
                result['gear_'+k]+=val
            result['movement_penalty']+=b['armour'].get('MovementPenalty',0)*100
        result.update(z)
    return result
def set_gear(profile,s):
    t,tree,damage,pen,texts=strict_tree(profile,s)
    # Hybrid gear accessible to both builds; no uniques, runes, jewels or corruptions required.
    tier=STAGES.index(s)
    names=[['Sleek Jacket','Brigand Mask','War Wraps','Wanderer Shoes'],['Falconer\'s Jacket','Soaring Mask','Vaal Wraps','Quickslip Shoes'],['Assassin Garb','Grinning Mask','Secured Wraps','Daggerfoot Shoes']][tier]
    if profile=='amazon_crossbow':
        names=[['Dastard Armour','Warded Helm','Steelmail Gauntlets','Veteran Sabatons'],['Death Mail','Champion Helm','Cultist Gauntlets','Fortress Sabatons'],['Death Mail','Gladiatorial Helm','Blacksteel Gauntlets','Blacksteel Sabatons']][tier]
    armflat='LocalBaseEvasionRatingAndEnergyShield' if profile.startswith('trap') else 'LocalBaseArmourAndEvasionRating'
    armpct='LocalEvasionAndEnergyShield' if profile.startswith('trap') else 'LocalArmourAndEvasion'
    items={slot:item(name,s) for slot,name in zip(('Body Armour','Helmet','Gloves','Boots'),names)}
    for sl,name in [('Ring 1','Ruby Ring'),('Ring 2','Sapphire Ring'),('Amulet','Pearlescent Amulet'),('Belt','Fine Belt')]:items[sl]=item(name,s)
    for sl,it in items.items():
        # Shared life target. Damage rings are still usable with life/mana.
        add(it,'IncreasedLife',s)
        if sl=='Boots':add(it,'MovementVelocity',s,s['ilvl'])
        elif sl in ('Body Armour','Helmet','Gloves'):
            add(it,armflat,s)
        elif sl.startswith('Ring'):
            add(it,'PhysicalDamage',s)
        else:add(it,'IncreasedMana',s)
    # Reserve one mana regeneration suffix on each ring and skill-level on amulet.
    for sl in ('Ring 1','Ring 2'):add(items[sl],'ManaRegeneration',s)
    add(items['Amulet'],'GlobalIncreaseTrapSkillGemLevel' if profile.startswith('trap') else 'GlobalIncreaseProjectileSkillGemLevel',s,s['ilvl'])
    # 10% campaign resistance + 5% tattoos. No assumed Atlas boon.
    target={k:[120,135,145][tier] for k in ('fire','cold','lightning')}
    for _ in range(24):
        z=nonweapon_stat(items)
        deficit={k:max(0,v-z[k+'_res']-tree[k+'_res']) for k,v in target.items()}
        if not any(deficit.values()):break
        options=[]
        for sl,it in items.items():
            for g in ('FireResistance','ColdResistance','LightningResistance','AllResistances'):
                if len(it['mods'])>=s['mod_cap'] or sum(m['type']=='Suffix' for m in it['mods'])>=3 or any(m['group']==g for m in it['mods']):continue
                m=pick(B[it['base']],g,s['roll_cap'])
                if not m:continue
                inc=stats([roll(x) for x in m['stats']])
                value=sum(min(deficit[k],inc[k+'_res']) for k in deficit)
                if value>0:options.append((value,-len(it['mods']),sl,g))
        if not options:break
        _,_,sl,g=max(options);assert add(items[sl],g,s)
    # Fill remaining rolls in order: mana/defence -> chaos res -> useful attributes,
    # leaving intentionally unneeded slots empty. Mid/advanced gear better, not market-priced.
    for sl,it in items.items():
        if sl=='Body Armour':add(it,armpct,s)
        elif sl in ('Helmet','Gloves','Boots'):
            add(it,'IncreasedMana' if profile.startswith('trap') else armpct,s)
        elif sl.startswith('Ring'):add(it,'IncreasedMana',s)
        elif sl=='Amulet':add(it,'MaximumLifeIncreasePercent',s)
        elif sl=='Belt':add(it,'EnergyShield',s)
        if nonweapon_stat(items)['chaos_res']<75:add(it,'ChaosResistance',s)
        # Fill dex/int/str as needed, avoid fantasy crafted all T1 entry rolls.
        if sl in ('Helmet','Gloves','Boots','Ring 1','Ring 2','Amulet','Belt'):
            add(it,'Intelligence' if profile.startswith('trap') else 'Strength',s)
            if profile=='amazon_crossbow':add(it,'Dexterity',s)
        if sl=='Gloves':add(it,'IncreasedAttackSpeed',s)
    if profile.startswith('trap') and tier==1:
        # Repair a mid-stage int shortage with an available suffix, or replace a chaos roll.
        for sl in ('Helmet','Gloves','Boots'):
            it=items[sl]
            if any(m['group']=='Intelligence' for m in it['mods']):continue
            if add(it,'Intelligence',s):break
            old=next((m for m in it['mods'] if m['group']=='ChaosResistance'),None)
            if old:
                it['mods'].remove(old)
                if add(it,'Intelligence',s):break
                it['mods'].append(old)
    gear=nonweapon_stat(items)
    choices=weapon_options(profile,s,damage,gear)
    assert choices
    _,wp,w=choices[0];items['Weapon']=wp
    # Account for fixed attributes from tree, gear, starting class, 5-point choices.
    classbase=next(c['base'] for c in tp.META['classes'] if c['name']==TREES[profile]['class'])
    attnames=('strength','dexterity','intelligence')
    a={k:classbase[i]+tree[k]+gear[k]+stats(lines(wp))[k] for i,k in enumerate(attnames)}
    # Total socketed support req counted from exact gem metadata, not one support at a time.
    if profile=='trap_fire':
        selected=[bc.GROUPS[profile][1 if tier==0 else 2],bc.GROUPS[profile][-1]]
    elif profile=='trap_frost':
        selected=[bc.GROUPS[profile][0],bc.GROUPS[profile][1],bc.GROUPS[profile][-1]]
    else:selected=json.loads((ROOT/'amazon_crossbow.json').read_text())['config']['support_groups']
    selected=[{**g,'supports':g['supports'][:max(1,([3,4,5][tier])-g['socketed_active_gems'])]} for g in selected]
    for g in selected:
        g['support_count']=len(g['supports']);g['total_slots_used']=g['socketed_active_gems']+len(g['supports'])
    sup_req=collections.Counter()
    for grp in selected:
        # Tier-1 stage still assumes built-in skill socket count available, separately checked in client.
        for g in grp['supports']:
            gm=GEMS[g['name']]
            for k,key in zip(attnames,('reqStr','reqDex','reqInt')):
                if gm[key]>0:sup_req[k]+=5
    req={k:sup_req[k] for k in attnames}
    for it in items.values():
        for k,rk in zip(attnames,('str','dex','int')):
            req[k]=max(req[k],it['requirements'].get(rk,0))
    # current unmodified ordinary hybrid skill gem req: 72 at L17,80 at L19,86 at L20.
    active_req=[70,80,86][tier]
    for k in (('dexterity','intelligence') if profile.startswith('trap') else ('strength','dexterity')):
        req[k]=max(req[k],active_req)
    # Choose for starter mana remnants L<=actual attributes; no assumed 157 Int.
    left=t['attribute_nodes'];allocation=collections.Counter()
    for k in attnames:
        needed=max(0,math.ceil((req[k]-a[k])/5)); n=min(left,needed);a[k]+=5*n;left-=n;allocation[k]+=n
    preferred='intelligence' if profile.startswith('trap') else 'dexterity'
    allocation[preferred]+=left;a[preferred]+=5*left
    attrs={k:int(v) for k,v in a.items()}
    node_data=tp.class_tree(TREES[profile]['class'])[1]
    generic_ids=[i for i in t['node_ids'] if node_data[i]['attribute']]
    choices_by_id=dict(zip(generic_ids,[k for k in attnames for _ in range(allocation[k])]))
    assert len(choices_by_id)==t['attribute_nodes']
    deficits={k:round(max(0,req[k]-a[k]),2) for k in attnames}
    # include campaign 20 life, 5% life/ mana, 30% defensive reward, 25% regen optional.
    life=(16+12*s['level']+2*a['strength']+20+gear['flat_life']+tree['flat_life'])*(1+(5+gear['inc_life']+tree['inc_life'])/100)
    mana=(30+4*s['level']+2*a['intelligence']+gear['flat_mana']+tree['flat_mana'])*(1+(5+gear['inc_mana']+tree['inc_mana'])/100)
    regen=.04*mana*(1+(25+gear['inc_mana_regeneration_rate']+tree['inc_mana_regeneration_rate'])/100)
    es=(gear['gear_energy_shield']+gear['flat_energy_shield']+tree['flat_energy_shield'])*(1+(30+gear['inc_energy_shield']+tree['inc_energy_shield'])/100)
    ev=(7+gear['gear_evasion_rating']+gear['flat_evasion_rating']+tree['flat_evasion_rating'])*(1+(30+gear['inc_evasion_rating']+tree['inc_evasion_rating'])/100)
    res={k:round(gear[k+'_res']+tree[k+'_res']-(45 if k!='chaos' else 0),1) for k in ('fire','cold','lightning','chaos')}
    acc=(6*(s['level']-1)+6*a['dexterity']+gear['flat_accuracy_rating']+tree['flat_accuracy_rating']+w['weapon_local_accuracy'])*(1+(tree['inc_accuracy_rating']+gear['inc_accuracy_rating'])/100)
    # Uncapped hit chance as source PoB formula, point-blank, enemy evasion scenario 1000 and 1800.
    hit_raw={str(e):125*acc/(acc+.3*e) for e in (1000,1800)}
    crit={e:min(100,w['local_crit']*(1+gear['inc_critical_hit_chance']/100)+(.25*max(0,h-100) if profile=='amazon_crossbow' else 0)) for e,h in hit_raw.items()}
    lvl=s['gem']+w['levels']+(gear['trap_levels']+1 if profile.startswith('trap') else gear['projectile_levels'])
    return {'profile':profile,'stage':s,'items':items,'tree_point_count':len(t['node_ids']),'attributes':attrs,'attribute_allocation':dict(allocation),'attribute_choice_by_node_id':choices_by_id,'attribute_requirements':req,'attribute_deficit':deficits,'support_requirements_core':dict(sup_req),'core_groups':selected,
      'tree_stats':dict(tree),'damage_inc_by_type':damage,'trap_hazard_damage_inc':sum(int(tp.plain(x).split()[0].rstrip('%')) for x in texts if re.fullmatch(r'\d+% increased (?:trap|hazard) damage',tp.plain(x))),'penetration':pen,'stats':{'life':round(life),'mana':round(mana),'mana_regen_s':round(regen,2),'es':round(es),'evasion':round(ev),'armour':round((gear['gear_armour']+gear['flat_armour']+tree['flat_armour'])*(1+(30+gear['inc_armour']+tree['inc_armour'])/100)),'unmitigated_pool':round(life+es),'resistances_before_cap':res,'move_pct_before_other_penalties':round(gear['inc_movement_speed']+tree['inc_movement_speed']-gear['movement_penalty'],2),'accuracy':round(acc),'hit_raw_near':hit_raw,'crit_pct_scenarios':crit,'skill_effective_level':int(lvl),'flat_added_by_type':{k:gear['added_'+k] for k in ('physical','fire','cold','lightning')},'global_attack_speed_pct':tree['inc_attack_speed']+tree['inc_skill_speed']+gear['inc_attack_speed'],'gear_mana_on_kill':gear['mana_on_kill'],'gear_mana_leech_pct':gear['mana_leech_pct'],'gear_mana_regen_pct':gear['inc_mana_regeneration_rate'],'resistance_deficit':{k:max(0,75-v) for k,v in res.items() if k!='chaos'}},'weapon_stats':w,'weapon_alternatives':[{'score_proxy':round(q,2),'prefixes':[m['group'] for m in it['mods'] if m['type']=='Prefix'],'weapon_stats':ws} for q,it,ws in choices]}
def main():
    out=[set_gear(p,s) for p in ('trap_fire','trap_frost','amazon_crossbow') for s in STAGES]
    (ROOT/'gear_loadouts.json').write_text(json.dumps(out,indent=2))
    for q in out:
        print(q['profile'],q['stage']['name'],q['stats']['skill_effective_level'],q['attributes'],q['attribute_deficit'],q['stats']['resistances_before_cap'],q['stats']['life'],q['stats']['es'],q['stats']['mana_regen_s'],q['weapon_stats']['physical_mean'])
if __name__=='__main__':main()
