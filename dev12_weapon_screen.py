"""Rare weapon-only exploration across released attack families.
No player's global damage, resistance, supports, tree, spirit, geometry or market costs.
A per-base frontier retains several objectives; no build is rejected by these proxies.
"""
import json,re,math,itertools,collections
from pathlib import Path
from functools import lru_cache
import dev12_catalog as cat,mode_math as mm,gear_model as gear
ROOT=Path(__file__).parent
M=cat.LOAD('dev12_weapon_mods.json')
GROUPS=('LocalPhysicalDamage','LocalPhysicalDamagePercent','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalFireDamage','LocalColdDamage','LocalLightningDamage','IncreasedWeaponElementalDamagePercent','LocalAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','LocalCriticalStrikeMultiplier','GlobalIncreaseMeleeSkillGemLevelWeapon','GlobalIncreaseProjectileSkillGemLevelWeapon','GlobalIncreaseTrapSkillGemLevelWeapon','DamagingAilmentEffect','ManaLeechLocalPermyriad','LifeLeechLocalPermyriad','LocalStunDamageIncrease')
BY_GROUP={k:[m for m in M if m['group']==k] for k in GROUPS}
STAGES=({'name':'85_4affix','level':85,'item_level':78,'roll_cap':60,'cap':4,'gem':19},{'name':'90_6affix','level':90,'item_level':82,'roll_cap':82,'cap':6,'gem':20})
TYPES=('Physical','Fire','Cold','Lightning')
# Tuple fields: add physically/elementally, local phys%, speed%, local crit%, crit bonus, global ele%, accuracy, skill levels, ailments, leech/stun.
KEYS=('physical','fire','cold','lightning','phys_inc','speed_inc','crit_inc','crit_bonus','ele_inc','acc','melee_lvl','projectile_lvl','trap_lvl','ailment','mana_leech','life_leech','stun')
K={s:i for i,s in enumerate(KEYS)}
def raw_mod(m):
    z=[0.]*len(KEYS)
    for line in m['stats']:
        s=gear.roll(line).strip()
        match=re.fullmatch(r'Adds (\d+) to (\d+) (Physical|Fire|Cold|Lightning) Damage',s)
        if match:z[K[match[3].lower()]]+=(int(match[1])+int(match[2]))/2;continue
        for key,pat in {'phys_inc':r'(\d+)% increased Physical Damage','speed_inc':r'(\d+)% increased Attack Speed','crit_inc':r'(\d+)% increased Critical Hit Chance','crit_bonus':r'\+(\d+)% to Critical Damage Bonus','ele_inc':r'(\d+)% increased Elemental Damage with Attacks','acc':r'\+(\d+) to Accuracy Rating','melee_lvl':r'\+(\d+) to Level of all Melee Skills','projectile_lvl':r'\+(\d+) to Level of all Projectile Skills','trap_lvl':r'\+(\d+) to Level of all Trap Skills','ailment':r'(\d+)% increased Magnitude of Damaging Ailments you inflict','mana_leech':r'Leeches (\d+(?:\.\d+)?)% of Physical Damage as Mana','life_leech':r'Leeches (\d+(?:\.\d+)?)% of Physical Damage as Life','stun':r'Causes (\d+)% increased Stun Buildup'}.items():
            match=re.fullmatch(pat,s)
            if match:z[K[key]]+=float(match[1]);break
    return tuple(z)
VEC={m['id']:raw_mod(m) for m in M if m['group'] in GROUPS}
def legal(m,b):
    # PoB tests tags in order, first matching tag determines weight.
    return next((v for k,v in zip(m['keys'],m['vals']) if k in b['tags']),0)>0
def picks(b,cap):
    out=[]
    for group,mods in BY_GROUP.items():
        good=[m for m in mods if m['level']<=cap and legal(m,b)]
        if good:out.append(max(good,key=lambda m:(m['level'],m['id'])))
    return out
def local_stats(b,v):
    w=b['weapon'];base=[(w.get(t+'Min',0)+w.get(t+'Max',0))/2 for t in TYPES]
    p=(base[0]+v[0])*(1+v[4]/100);ele=sum(base[i]+v[i] for i in (1,2,3))
    speed=w['AttackRateBase']*(1+v[5]/100);crit=w['CritChanceBase']*(1+v[6]/100)/100
    crit_factor=1+min(1,crit)*(1+v[7]/100)
    return (p,ele,speed,crit,p*speed,ele*speed,(p+ele*(1+v[8]/100))*speed,(p+ele*(1+v[8]/100))*speed*crit_factor,p+ele,v[9],v[10],v[11],v[12],v[13],v[14],v[15],v[16])
STAT_NAMES=('physical_mean','elemental_mean','aps','crit_probability','pdps','edps','mixed_local_proxy','crit_weighted_local_proxy','raw_hit','weapon_accuracy','melee_levels','projectile_levels','trap_levels','ailment_magnitude','mana_leech','life_leech','stun_buildup')
def objectives(s):
    # Distinct axes; no arbitrary conversion of levels or ailments into DPS.
    return (s[4],s[5],s[7],s[8],s[9],(s[10],s[4]),(s[11],s[6]),(s[12],s[6]),(s[13],s[8]),(s[14],s[4]),(s[16],s[8]))
OBJECTIVES=('phys_rate','elemental_rate','crit_weighted_mix','single_hit','accuracy','melee_level','projectile_level','trap_level','ailment','mana_leech','stun')
def combinations(mods,cap):
    for n in range(1,4):
        k=cap-n
        if not 1<=k<=3:continue
        for p in itertools.combinations([m for m in mods if m['type']=='Prefix'],n):
            v=tuple(map(sum,zip(*(VEC[m['id']] for m in p))))
            for s in itertools.combinations([m for m in mods if m['type']=='Suffix'],k):
                if len({m['group'] for m in p+s})!=cap:continue
                yield p+s,tuple(map(sum,zip(v,*(VEC[m['id']] for m in s))))
def screen_base(b,st):
    # Keep several finalists for each independent objective *per base*.
    mods=picks(b,st['roll_cap']);winners=[None]*len(OBJECTIVES);count=0
    for chosen,vec in combinations(mods,st['cap']):
        s=local_stats(b,vec);key=objectives(s);count+=1
        for i,k in enumerate(key):
            if winners[i] is None or k>winners[i][0]:winners[i]=(k,chosen,s)
    by_sig={}
    for i,w in enumerate(winners):
        if w is None:continue
        k,ms,s=w;sig=tuple(m['id'] for m in ms)
        if sig not in by_sig:by_sig[sig]={'mod_ids':list(sig),'mod_groups':[m['group'] for m in ms],'mod_lines':[gear.roll(l) for m in ms for l in m['stats']],'stats':dict(zip(STAT_NAMES,s)),'objectives':[]}
        by_sig[sig]['objectives'].append(OBJECTIVES[i])
    return {'base_id':b['id'],'base_name':b['name'],'family':cat.base_family(b),'stage':st['name'],'requirements':b['req'],'implicit_unapplied':b['implicit'],'item_level':max(st['item_level'],b['req'].get('level',0)),'count':count,'frontier':list(by_sig.values())}
@lru_cache(None)
def level_mode(effect,mode,lvl):
    row=mm.evaluate(cat.MODES[effect],mode,lvl)
    return row
def nominal_mode(entry,mode,weapon,st):
    s=weapon['stats'];lvl=st['gem']
    types=set(entry['types'])
    # Levels are additive only for tags verified on the actual subeffect.
    actual_types=set(cat.SK[mode['effect']]['types'])
    lvl+=int((s['melee_levels'] if 'Melee' in actual_types else 0)+(s['projectile_levels'] if 'Projectile' in actual_types else 0)+(s['trap_levels'] if 'ThrowsTrap' in types or 'Trap' in actual_types else 0))
    try:row=level_mode(mode['effect'],mode['mode'],lvl)
    except (ValueError,KeyError,StopIteration,TypeError):return None
    f=row['fields'];stats=row['stats']
    coef=f.get('baseMultiplier')
    fallback=not row['flags'].get('attack') and not row['flags'] and {'Attack','Hit'}<=actual_types
    if coef is None or not (row['flags'].get('attack') or fallback) or stats.get('base_deal_no_damage') or stats.get('display_statset_no_hit_damage'):return None
    rate=None if actual_types&{'Triggered','TriggeredByTrap','InbuiltTrigger'} else mm.weapon_rate_proxy(row,s['aps'])
    # Raw damage before resists and no global damage; local critical bonus not applied.
    rawhit=coef*(s['physical_mean']+s['elemental_mean'])
    return {'effective_skill_level':lvl,'coefficient':coef,'raw_hit_proxy':rawhit,'nominal_single_hit_per_sec':rawhit*rate if rate is not None else None,'nominal_action_rate':rate,'mana_per_use':f.get('cost',{}).get('Mana',0),'mode_flags':row['notes']+(['attack_type_fallback_empty_mode_flags'] if fallback else [])+(['trigger_or_speed_override_rate_not_modelled'] if rate is None else [])}
def main():
    coverage=cat.LOAD('coverage_DEV0.12.json');bases=coverage['bases']
    # Uniquely identify item variants by metadata id (never name).
    ids=[b['id'] for b in bases];assert len(ids)==len(set(ids))
    ordinary=[b for b in bases if b['status']=='ordinary_candidate' and b['weapon'].get('AttackRateBase',0)>0 and b['weapon'].get('CritChanceBase') is not None]
    special=[{'id':b['id'],'name':b['name'],'family':b['family'],'status':b['status'],'requirements':b['req'],'implicit':b['implicit'],'weapon':b['weapon']} for b in bases if b['status']!='ordinary_candidate' and b['weapon']]
    result=[]
    for st in STAGES:
        for b in ordinary:
            if b['req'].get('level',0)>st['level']:continue
            r=screen_base(b,st)
            result.append(r)
        print(st['name'],'bases',sum(r['stage']==st['name'] for r in result),'legal combos',sum(r['count'] for r in result if r['stage']==st['name']),flush=True)
    by=collections.defaultdict(list)
    for row in result:
        for w in row['frontier']:by[(row['family'],row['stage'])].append((row,w))
    # Keep top 3 on each axis for the per-skill nominal screen, retaining all per-base frontiers in result.
    shortlist={}
    for pair,ws in by.items():
        unique={}
        for obj in ('pdps','edps','crit_weighted_local_proxy','raw_hit','weapon_accuracy','melee_levels','projectile_levels','trap_levels','ailment_magnitude'):
            for r,w in sorted(ws,key=lambda x:(x[1]['stats'][obj],x[1]['stats']['crit_weighted_local_proxy']),reverse=True)[:3]:
                unique[(r['base_id'],tuple(w['mod_ids']))]=(r,w)
        shortlist[pair]=list(unique.values())
    numeric=[];evaluations=0
    for sk in coverage['skills']:
        # No weapon scaling for shields, non-weapon attacks and spells.
        if set(sk['types'])&{'NonWeaponAttack','ShieldSkill'}:continue
        for family in sorted({a['family'] for a in sk['families']}):
            for st in STAGES:
                ws=shortlist.get((family,st['name']),[])
                if not ws:continue
                best=[]
                for mode in sk['numeric_modes']:
                    choices=[]
                    for r,w in ws:
                        a=nominal_mode(sk,mode,w,st)
                        if a is None:continue
                        evaluations+=1
                        choices.append({**a,'base_id':r['base_id'],'base_name':r['base_name'],'mod_ids':w['mod_ids'],'mod_lines':w['mod_lines']})
                    if not choices:continue
                    valid_rate=[a for a in choices if a['nominal_single_hit_per_sec'] is not None]
                    best.append({'effect':mode['effect'],'mode':mode['mode'],'label':mode['label'],'best_raw_hit':max(choices,key=lambda a:a['raw_hit_proxy']),'best_nominal_rate':max(valid_rate,key=lambda a:a['nominal_single_hit_per_sec']) if valid_rate else None})
                if best:numeric.append({'name':sk['name'],'effect':sk['effect'],'family':family,'stage':st['name'],'modes':best,'warning':'Nominal independent single hit / mode; conditional means not guaranteed. No reload, setup, overlap, trigger, dual-wield, combat, resource, support or full build yet.'})
    out={'counts':{'ordinary_base_stage':len(result),'legal_affix_combos':sum(a['count'] for a in result),'frontier_items':sum(len(a['frontier']) for a in result),'numeric_mode_evaluations':evaluations,'skill_weapon_stage_rows':len(numeric),'special_weapon_bases':len(special)},'stages':STAGES,'base_frontiers':result,'special_bases_unranked':special,'skill_nominal_modes':numeric}
    (ROOT/'weapon_screen_DEV0.12.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
    print(json.dumps(out['counts'],indent=2),flush=True)
if __name__=='__main__':main()
