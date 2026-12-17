"""DEV0.12 broad coverage ledger. No cross-family DPS ranking or final exclusions.
Source: pinned PoB literal weaponTypes, base tables and existing numeric data.
"""
import json,csv,collections,re,math,itertools
from pathlib import Path
import mode_math as mm,screen,tree_plan as tree
ROOT=Path(__file__).parent
LOAD=lambda x:json.loads((ROOT/x).read_text())
IX,MODES=mm.read_data()
SK={s['id']:s for s in IX['skills']}
CAT=LOAD('dev12_weapon_catalog.json')
META={s['id']:s for s in CAT['skills']}
ASC=LOAD('ascendancy_routes.json')
GEMS=[g for g in IX['gems'] if g['tier']>0 and g['gemType']!='Support']
SUP=[g for g in IX['gems'] if g['tier']>0 and g['gemType']=='Support']
# Current 1.0 families; axe/claw/flail/fishing data entries not treated as released.
FAMILIES=('bow','crossbow','spear','mace_1h','mace_2h','sword_1h','sword_2h','dagger','quarterstaff','talisman','trap','wand','caster_staff','sceptre','unarmed','shield')
WEAPON_TYPE={'Bow':'bow','Crossbow':'crossbow','Spear':'spear','One Hand Mace':'mace_1h','Two Hand Mace':'mace_2h','One Hand Sword':'sword_1h','Two Hand Sword':'sword_2h','Dagger':'dagger','Talisman':'talisman','Trap':'trap','Wand':'wand','Sceptre':'sceptre','None':'unarmed','Shield':'shield','Focus':'focus'}
OFFHAND={
 'bow':['quiver'],'crossbow':['none'],'spear':['shield','sceptre','focus','dual_wield_candidate','none'],
 'mace_1h':['shield','sceptre','focus','dual_wield_candidate','none'],
 'sword_1h':['shield','sceptre','focus','dual_wield_candidate','none'],
 'dagger':['shield','sceptre','focus','dual_wield_candidate','none'],
 'mace_2h':['none','Titan_Giant_Blood_candidate'], 'sword_2h':['none','Titan_Giant_Blood_candidate'],
 'quarterstaff':['none'],'talisman':['none'],'trap':['none_pending_slot_audit'],
 'wand':['shield','focus','sceptre','none'],'caster_staff':['none'],'sceptre':['shield','focus','one_hand_weapon_candidate','none'],
 'unarmed':['shield_candidate','none'],'shield':['compatible_main_hand_pending']
}
# These are signals, never measured bonuses and not proof of usable links.
SIGNALS={
 'bleed':r'bleed|ruptured|blood loss', 'poison':r'poison|venom', 'ignite':r'ignit|burning', 'shock':r'shock|electrocut',
 'freeze':r'freez|frozen|chill', 'stun':r'\bstun|daze', 'armour_break':r'armou?r.break|broken.armou?r',
 'impale':r'impal', 'coating':r'coat(?:ing|ed)|sand.dis[ck]', 'glory':r'glory','rage':r'\brage\b',
 'charge':r'(power|frenzy|endurance).charge|consum.*charge|generat.*charge', 'trigger':r'trigger|invocation',
 'detonate':r'detonat|explod', 'additional_projectile':r'additional.projectil|extra.projectil|number.of.projectiles',
 'chain':r'chain', 'persistent':r'ground.effect|duration|persistent|reservation',
 'crit':r'critical|crit.chance', 'minion':r'minion|skeleton|companion|spectre',
 'totem':r'totem|ballista', 'corpse':r'corpse', 'infusion':r'infusion|remnant',
 'shapeshift':r'shapeshift|\b(?:wolf|bear|wyvern)\b', 'stealth':r'stealth|ambush|darkness',
 'parry':r'parry|riposte', 'block':r'block|shield', 'mana':r'mana', 'spirit':r'spirit|reserv',
 'life':r'\blife\b|maximum.life', 'cooldown':r'cooldown|reload', 'mark':r'\bmark\b|marked', 'curse':r'curse|hex',
 'fissure':r'fissure', 'wind':r'wind|vortex|twister', 'dual_wield':r'dual.wield|both.weapons',
 'trap':r'trap|hazard','attack':r'\battack|melee|slam|strike', 'spell':r'\bspell|cast',
 'physical':r'physical','fire':r'\bfire\b|fire.damage','cold':r'\bcold\b|cold.damage','lightning':r'lightning','chaos':r'chaos',
 'area':r'area.of.effect|area.damage|is.area.damage', 'projectile':r'projectil|arrow|bolt',
 'velocity':r'movement.speed|travel.skill', 'ailment':r'ailment','damage_over_time':r'damage.over.time|degen'
}
PAT={k:re.compile(v,re.I) for k,v in SIGNALS.items()}
def signals(text):return sorted(k for k,p in PAT.items() if p.search(text.replace('_',' ')))
def base_family(b):
    if b['type']=='Staff':return 'quarterstaff' if b['weapon'] and ('warstaff' in b['tags'] or b['subType']=='Warstaff') else 'caster_staff'
    return WEAPON_TYPE.get(b['type'])
def base_status(b):
    if 'runeforged' in b['tags']:return 'runeforging_separate'
    if b['hidden']:return 'hidden_unverified'
    if 'demigods' in b['tags'] or 'not_for_sale' in b['tags']:return 'special_unverified'
    if base_family(b) is None:return 'unavailable_or_unmapped'
    return 'ordinary_candidate'
def weapon_families(s,meta):
    types=set(s['types'])
    wt=meta['weapon_types']
    if 'ShieldSkill' in types or s['id']=='ShieldWallPlayer':return [('shield','shield_skill')],[]
    if 'ThrowsTrap' in types or s['id']=='DetonatePlayer':return [('trap','trap_skill')],[]
    if wt is not None:
        out=[];unknown=[]
        for w in wt:
            if w=='Staff':
                # PoB internal Staff weaponType is shared by the warstaff/quarterstaff attack subtype.
                if 'Attack' in types:out.append(('quarterstaff','explicit_warstaff_attack'))
                else:out.extend([('quarterstaff','explicit_staff_subtype_requires_check'),('caster_staff','explicit_staff_subtype_requires_check')])
            elif w in WEAPON_TYPE:out.append((WEAPON_TYPE[w],'explicit_weapon_type'))
            else:unknown.append(w)
        return sorted(set(out)),unknown
    if 'Shapeshift' in types:return [('talisman','form_requirement_pending')],[]
    if 'Attack' in types and 'Hit' in types:return [],['unresolved_attack_weapon_requirement']
    # Absence of the weapon restriction isn't evidence of universal actor/slot legality.
    return [(f,'no_weaponTypes_in_snapshot') for f in FAMILIES if f!='shield'],[]
def effects_for(g):
    e=g['effect'];out=[e]
    out.extend({'WalkingCalamityPlayer':['WalkingCalamityMeteorPlayer'],'WolfLunarBlessingPlayer':['WolfLunarBlessingBeamAttackPlayer'],'ViperStrikePlayer':['TriggeredViperStrikeNovaPlayer']}.get(e,[]))
    for r in (e.replace('AmmoPlayer','Player'),e.replace('ThrowPlayer','Player')):
        if r!=e and r in SK and r not in out:out.append(r)
    return out
def numeric_modes(effects):
    out=[]
    for e in effects:
        r=MODES.get(e)
        if not r:continue
        for mode in r['modes']:
            nums={}
            for level in (19,20):
                try:v=mm.evaluate(r,mode['id'],level)
                except (ValueError,KeyError,StopIteration,TypeError):continue
                h,parts=mm.spell_hit(v['stats'])
                dot={k:val for k,val in v['stats'].items() if ('damage_to_deal_per_minute' in k or '_damage_over_time' in k) and val}
                nums[str(level)]={'coefficient':v['fields'].get('baseMultiplier'),'attack_speed_multiplier':v['fields'].get('attackSpeedMultiplier',0),'additional_attack_time':v['fields'].get('additionalAttackTime',0),'attack_time':v['fields'].get('attackTime'),'spell_hit_base':h,'spell_hit_parts':parts,'dot_fields':dot,'cost':v['fields'].get('cost',{}),'cooldown':v['fields'].get('cooldown',0),'flags':v['flags'],'notes':v['notes'],'no_damage':bool(v['stats'].get('base_deal_no_damage') or v['stats'].get('display_statset_no_hit_damage'))}
            out.append({'effect':e,'mode':mode['id'],'label':mode['label'],'levels':nums})
    return out
def skill_record(g):
    s=SK[g['effect']];m=META.get(s['id'],{'weapon_types':None,'description_signals':[],'named_skill_mentions':[]})
    eff=effects_for(g);n=numeric_modes(eff);families,excluded=weapon_families(s,m)
    ts=set(s['types'])
    word=' '.join(s['types']+s['statKeys']+s['mechanics'])
    # signal strings (source tags, literal stat keys, derived description evidence)
    mech=sorted(set(signals(word))|set(m['description_signals']))
    anydamage=any(v.get('coefficient') or v.get('spell_hit_base') or v.get('dot_fields') for row in n for v in row['levels'].values() if not v['no_damage'])
    role='numeric_hit_or_dot' if anydamage else 'complex_damage_or_proxy' if ts&{'Hit','Minion','SummonsTotem','ThrowsTrap','DamageOverTime','DegenOnlySpellDamage','TriggersOtherSkill'} else 'utility_or_resource'
    if 'Buff' in ts or 'Warcry' in ts or 'Mark' in ts or 'Curse' in ts or 'HasReservation' in ts:
        role='utility_or_proxy_damage' if role!='utility_or_resource' else role
    return {'gem_id':g['id'],'name':g['name'],'effect':s['id'],'effects':eff,'tier':g['tier'],'gem_type':g['gemType'],'types':s['types'],'weapon_types_raw':m['weapon_types'],'families':[{'family':k,'basis':v} for k,v in families],'weapon_types_deferred':excluded,'role':role,'signals':mech,'named_skill_mentions':m['named_skill_mentions'],'numeric_modes':n,'direct_support_count':sum(any(screen.compatible(SK[e],SK[x['effect']]) for e in eff) for x in SUP),'status':'unresolved_weapon' if not families else 'queued_not_eliminated'}
def class_work(skills):
    # Enumerate all (skill, equipment family, ascendancy) without collapsing cross-class options.
    rows=[]
    for s in skills:
        for f in s['families']:
            for a in ASC:
                rows.append({'gem_id':s['gem_id'],'effect':s['effect'],'name':s['name'],'family':f['family'],'basis':f['basis'],'class':a['class'],'ascendancy':a['name'],'asc_id':a['id'],'role':s['role'],'ordinary_notable_plans':len(a['plans']),'dynamic_nodes_deferred':len(a['excluded_dynamic_nodes']),'status':'queued'})
    return rows
def synergy_edges(skills):
    # Directionless intersections are candidates, not multiplicative claims. Named references separately.
    rows=[]
    for s in skills:
        for a in ASC:
            for n in a['notables']:
                raw=' '.join(n['stats']);m=set(signals(raw))&set(s['signals'])
                # Don't treat generic life/mana/damage-type coincidence as a synergy.
                special=sorted(m-{'life','mana','spirit','attack','spell','area','projectile','physical','fire','cold','lightning','chaos','persistent','velocity'})
                if special:
                    rows.append({'effect':s['effect'],'ascendancy':a['name'],'notable':n['name'],'node_id':n['id'],'signals':special,'basis':'text_signal_only'})
    return rows
def main():
    s=[skill_record(g) for g in GEMS]
    assert len(s)==290 and len(ASC)==27
    rows=class_work(s)
    bases=[{**b,'family':base_family(b),'status':base_status(b)} for b in CAT['bases']]
    sy=synergy_edges(s)
    out={'metadata':{'pob_ref':'v0.26.0','warning':'Structural queue and candidate metadata, not build ranking; axes/flails/claws not established as released, passive route and slot constraints require further work.'},'skills':s,'bases':bases,'offhand_candidates':OFFHAND,'synergy_signals':sy,
         'counts':{'active_gems':len(s),'ascendancies':len(ASC),'class_weapon_skill_queue':len(rows),'unresolved_weapon':sum(not x['families'] for x in s),'base_status':dict(collections.Counter(b['status'] for b in bases)),'skill_role':dict(collections.Counter(x['role'] for x in s)),'signal_edges':len(sy),'ordinary_notable_plans':sum(len(a['plans']) for a in ASC),'named_skill_mentions':sum(len(x['named_skill_mentions']) for x in s)}}
    (ROOT/'coverage_DEV0.12.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
    with (ROOT/'coverage_queue_DEV0.12.csv').open('w',newline='',encoding='utf-8') as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps(out['counts'],indent=2))
    print('unresolved',[(x['name'],x['weapon_types_deferred']) for x in s if not x['families']])
if __name__=='__main__':main()
