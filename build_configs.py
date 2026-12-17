"""Initial skill groups, item-roll examples and mechanics scenarios.
No game client/PoB engine, no verified market price. All damage outputs conditional.
"""
from pathlib import Path
import json,re,math
from mode_math import read_data,evaluate
from screen import compatible
ROOT=Path(__file__).resolve().parent
IX,R=read_data(); SK={s['id']:s for s in IX['skills']}
G={g['name']:g for g in IX['gems'] if g['gemType']=='Support' and g['tier']>0}
T=json.loads((ROOT/'tree_plans.json').read_text())
A=json.loads((ROOT/'weapon_affixes.json').read_text())
def coeff(s,m,l):return evaluate(R[s],m,l)['fields']['baseMultiplier']
def statrow(id,m=1,l=20,q=0):return evaluate(R[id],m,l,q)
def group(name,effects,supports,active_slots=0,max_slots=5):
    out=[];families=set()
    assert len(supports)+active_slots<=max_slots
    for supp in supports:
        gem=G[supp]; fam={x.strip() for x in (gem['family'] or gem['name']).split(',')}
        assert not fam&families,(name,supp,'family overlap')
        families|=fam
        e=statrow(gem['effect'],l=1)
        applicable=[a for a in effects if compatible(SK[a],SK[gem['effect']])]
        assert applicable,(name,supp,effects)
        out.append({'name':supp,'effect':gem['effect'],'family':gem['family'] or gem['name'],'tier':gem['tier'],'applies_structurally_to':applicable,'stats':e['stats'],'manaMultiplier':e['fields'].get('manaMultiplier',0)})
    return {'group':name,'effects':effects,'socketed_active_gems':active_slots,'support_count':len(out),'total_slots_used':active_slots+len(out),'supports':out}
GROUPS={
  'spear':[
      group('Spearfield budget',['SpearfieldPlayer'],['Heavy Swing','Brutality II','Magnified Area II']),
      group('Spearfield advanced',['SpearfieldPlayer'],['Heavy Swing','Pure Brutality','Pursuit III','Magnified Area II','Rapid Attacks II']),
      group('Glacial Lance clear',['GlacialLancePlayer'],['Elemental Armament II','Cold Attunement','Rapid Attacks II','Magnified Area II','Cold Mastery']),
      group('Izaro utility',['IzarosPrototypePlayer','IzarosPrototypePulsePlayer'],['Cooldown Recovery II','Magnified Area II','Prolonged Duration II','Urgent Totems II','Efficiency II']),
      group('Dart Traps optional',['ReleaseDartsPlayer'],['Cooldown Recovery II','Brutality II','Mana Leech'])],
  'gas_bow':[
      group('Gas Arrow budget',['GasArrowPlayer'],['Fire Attunement','Elemental Armament II','Magnified Area II']),
      group('Gas Arrow advanced no assumed overlap',['GasArrowPlayer'],['Fire Attunement','Elemental Armament II','Magnified Area II','Fire Mastery','Efficiency II']),
      group('Gas Arrow overlap experiment',['GasArrowPlayer'],['Fire Attunement','Elemental Armament II','Magnified Area II','Fire Mastery','Multishot II']),
      group('Fireball detonator low gem level',['FireballPlayer'],['Rapid Casting II','Magnified Area II','Efficiency II'])],
  'trap_fire':[
      group('Weaver clear 2 skills / 3 sockets',['WeaverTrapThrowPlayer','PoisonTrapThrowPlayer','PoisonTrapPlayer','FireTrapThrowPlayer','FireTrapPlayer'],['Elemental Armament II'],2,3),
      group('Weaver clear 2 skills / 4 sockets',['WeaverTrapThrowPlayer','PoisonTrapThrowPlayer','PoisonTrapPlayer','FireTrapThrowPlayer','FireTrapPlayer'],['Elemental Armament II','Cooldown Recovery II'],2,4),
      group('Weaver clear 2 skills / 5 sockets',['WeaverTrapThrowPlayer','PoisonTrapThrowPlayer','PoisonTrapPlayer','FireTrapThrowPlayer','FireTrapPlayer'],['Elemental Armament II','Cooldown Recovery II','Fire Attunement'],2),
      group('Poison Trap separately (alternate boss setup)',['PoisonTrapThrowPlayer','PoisonTrapPlayer'],['Elemental Armament II','Fire Attunement','Magnified Area II','Fire Mastery','Cooldown Recovery II']),
      group('Fire Trap separately (alternate boss setup)',['FireTrapThrowPlayer','FireTrapPlayer'],['Elemental Armament II','Fire Attunement','Magnified Area II','Cooldown Recovery II','Fire Exposure']),
      group('Izaro utility',['IzarosPrototypePlayer','IzarosPrototypePulsePlayer'],['Cooldown Recovery II','Magnified Area II','Prolonged Duration II','Urgent Totems II','Efficiency II'])],
  'trap_frost':[
      group('Shrapnel standalone',['ShrapnelTrapThrowPlayer','ShrapnelTrapPlayer'],['Pure Brutality','Magnified Area II','Cooldown Recovery II','Heft','Rapid Attacks II']),
      group('Weaver Freezing-Concussive (two active gems)',['WeaverTrapThrowPlayer','FreezingTrapThrowPlayer','FreezingTrapPlayer','IceFragmentsFreezingTrapPlayer','ConcussiveTrapThrowPlayer','ConcussiveTrapPlayer'],['Elemental Armament II','Cooldown Recovery II','Magnified Area II'],2),
      group('Freezing Trap separately (alternate)',['FreezingTrapThrowPlayer','FreezingTrapPlayer','IceFragmentsFreezingTrapPlayer'],['Elemental Armament II','Cold Attunement','Magnified Area II','Cold Mastery','Cooldown Recovery II']),
      group('Concussive Trap separately (alternate)',['ConcussiveTrapThrowPlayer','ConcussiveTrapPlayer'],['Elemental Armament II','Cold Attunement','Magnified Area II','Cooldown Recovery II','Efficiency II']),
      group('Izaro utility',['IzarosPrototypePlayer','IzarosPrototypePulsePlayer'],['Cooldown Recovery II','Magnified Area II','Prolonged Duration II','Urgent Totems II','Efficiency II'])]
}
# Ascendancy variants use base path IDs; chosen Grand Heist variant ID stored separately.
ASC={
 'spear': {'nodes':['56451','38263','43555','42151','36668','58418','1894','27091'],'variant':{'42151':'42117'},'note':'Stolen Sight conditional on reliable blind; test via direct skill, not assume hazards count.'},
 'gas_bow':{'nodes':['30803','52001','36668','58418','1894','27091','60377','1226'],'variant':{},'note':'Stolen Sight if blind applied reliably, Perfect Crime for Shade mitigation; both flex.'},
 'trap_fire':{'nodes':['56451','38263','43555','42151','36668','58418','30803','52001'],'variant':{'42151':'42117'},'note':'All 8 points committed; no Maligaro.'},
 'trap_frost':{'nodes':['56451','38263','43555','42151','36668','58418','4991','29322'],'variant':{'42151':'42117'},'note':'Spectral Impale conditional; compare with Stolen Sight replacing Maligaro branch.'}
}
def validate_asc(conf):
    base='45406';nodes={x['id']:x for x in IX['nodes'] if x['asc']=='Shadow2'}
    assert len(set(conf['nodes']))==8
    s=set(conf['nodes'])|{base};seen={base}
    while True:
        t=seen|{v for k in seen for v in nodes[k]['in']+nodes[k]['out'] if v in s}
        if seen==t:break
        seen=t
    assert seen==s,(seen,s)
def vals_for_affix(id):
    a=next(x for x in A if x['id']==id)
    assert max(a['vals'])>0
    return a
def midpoint_percent(id):
    a=vals_for_affix(id);m=re.search(r'\((\d+)-(\d+)\)%',a['stat'])
    return (int(m[1])+int(m[2]))/2
def midpoint_added(id):
    a=vals_for_affix(id)
    vals=[int(v) for v in re.findall(r'\d+',a['stat'])]
    assert len(vals)==4
    return sum(vals)/4
def rare_example(base_name,advanced=False):
    b=next(b for b in IX['bases'] if b['name']==base_name and b['weapon'] and not b['hidden'])
    x={k:float(v) for k,v in re.findall(r'(\w+) = ([\d.]+)',b['weapon'])}
    base=(x['PhysicalMin']+x['PhysicalMax'])/2
    assert not any(t+'Min' in x for t in ('Fire','Cold','Lightning','Chaos'))
    phys_id='LocalIncreasedPhysicalDamagePercent'+('7' if advanced else '5')
    flat_id='LocalAddedPhysicalDamage'+('TwoHand' if b['type']=='Trap' else '')+('9' if advanced else '6')
    percent=midpoint_percent(phys_id);flat=midpoint_added(flat_id)
    # No quality, hybrid phys roll, runes or market claim. Illustrative legal affix families.
    affix_ids=[phys_id,flat_id]
    lev=(5 if advanced else 4) if b['type']=='Trap' else (4 if advanced else 3)
    level_prefix='GlobalTrapSkillGemLevelWeapon' if b['type']=='Trap' else ('GlobalMeleeSkillGemLevelWeapon' if b['type']=='Spear' else 'GlobalProjectileSkillGemLevelWeapon')
    affix_ids+=[level_prefix+('5' if advanced else '4')]
    trap_cdr=0
    if b['type']=='Trap':
        ci='TrapCooldownRecoveryWeapon'+('3' if advanced else '2'); trap_cdr=midpoint_percent(ci);affix_ids.append(ci)
    # Suffix speed example common to all. This is for animation throughput, not per-pulse damage.
    speed_id='LocalIncreasedAttackSpeed4'
    speed=midpoint_percent(speed_id);affix_ids.append(speed_id)
    af=[vals_for_affix(a) for a in affix_ids]
    assert len(set(a['group'] for a in af))==len(af)
    assert sum(a['type']=='Suffix' for a in af)<=3 and sum(a['type']=='Prefix' for a in af)<=3
    return {'base':base_name,'type':b['type'],'base_physical_mean':base,'base_aps':x['AttackRateBase'],'base_crit_pct':x['CritChanceBase'],'mean_weapon_physical':round((base+flat)*(1+percent/100),3),'local_attack_speed_pct':speed,'weapon_aps':x['AttackRateBase']*(1+speed/100),'gem_level_bonus':lev,'throw_trap_cdr_pct':trap_cdr,'min_affix_item_level':max(a['level'] for a in af),'affixes':af}
def pulse_period(cdr):return 2.5/(1+cdr)
def spear_rate(hits,cdr,level,pursuit_uptime=0,heavy=True,brutality=True,uptime=1):
    assert 0<=pursuit_uptime<=1 and 0<=uptime<=1
    d=coeff('SpearfieldPlayer',2,level)
    return hits*d*.70/pulse_period(cdr)*(1.35 if heavy else 1)*(1.30 if brutality else 1)*(1+.35*pursuit_uptime)*uptime
def fire_rate(n_poison,n_fire,landed,level,cdr,limit=6,leave=True,uptime=1,support_mult=1):
    assert n_poison+n_fire<=limit and 0<=landed<=n_poison and (not landed or n_fire>0)
    # Assume all fire trap primary hits land. "landed" already accounts for order/overlap.
    pois=coeff('PoisonTrapPlayer',2,level)
    fire=coeff('FireTrapPlayer',1,level)
    return .70*(landed*pois*(1.2 if leave else 1)+n_fire*fire)*support_mult*uptime/pulse_period(cdr)
def frost_rate(n_shrap,n_freeze,n_concuss,small_hits,blast_hits,frag_hits,extracted,level,cdr,limit=6,spectral=True,supports=False):
    assert n_shrap+n_freeze+n_concuss<=limit and 0<=small_hits<=8*n_freeze and 0<=blast_hits<=n_concuss and 0<=extracted<=min(20,5*n_shrap)
    assert 0<=frag_hits<=extracted*2 # assumption max 2 with Avalanche; not claim per extraction trigger
    shrap=coeff('ShrapnelTrapPlayer',1,level)*n_shrap
    fr=coeff('FreezingTrapPlayer',1,level)*n_freeze+coeff('FreezingTrapPlayer',2,level)*small_hits
    con=coeff('ConcussiveTrapPlayer',1,level)*n_concuss+coeff('ConcussiveTrapPlayer',2,level)*blast_hits
    # Treat fragment hits as actual inputs; conservatively apply pulse penalty to them too.
    frag=coeff('IceFragmentsFreezingTrapPlayer',1,level)*frag_hits
    # Impale storage based on the penalized *physical impaling hit*. Already incurred pulse penalty.
    stored=.7*coeff('ShrapnelTrapPlayer',1,level)*.3*2.5*extracted
    if supports:
        shrap*=1.3;stored*=1.3;fr*=1.25;frag*=1.25
        con+=.25*coeff('ConcussiveTrapPlayer',2,level)*blast_hits
    impale=stored*(1.6 if spectral else 1)
    return {'raw_W_per_s':.7*(shrap+fr+con+frag)/pulse_period(cdr)+impale/pulse_period(cdr),'impale_W_per_s':impale/pulse_period(cdr),'blast_W_per_s':.7*coeff('ConcussiveTrapPlayer',2,level)*blast_hits/pulse_period(cdr)}
def bow_rate(aps,det_time,level,landed=1,multishot=False):
    speed=.8 if multishot else 1
    dmg=.75 if multishot else 1
    assert landed<= (3 if multishot else 1)
    return coeff('GasArrowPlayer',3,level)*1.2*landed*dmg/(1/(aps*speed)+det_time)
def brinerot_bound(source_count,durability,redeploy,arc_cd,hit_rate,independent=True):
    # If each qualifying trigger costs one hit of durability; no cooldown reset loops.
    n=source_count if independent else 1
    return 1.87*min(n/arc_cd,source_count*durability/redeploy,hit_rate*source_count)
def main():
    for a in ASC.values():validate_asc(a)
    out={}
    for profile,base in [('spear','Grand Spear'),('gas_bow','Warmonger Bow'),('trap_fire','Masterwork Trap'),('trap_frost','Masterwork Trap')]:
        budget=rare_example(base); adv=rare_example(base,True)
        tl=T[profile]['stages']['113']['features']
        out[profile]={'ascendancy':ASC[profile],'support_groups':GROUPS[profile],'weapon_examples':[budget,adv],'effective_skill_level_examples':[18+budget['gem_level_bonus']+(1 if 'trap' in profile else 0),20+adv['gem_level_bonus']+(1 if 'trap' in profile else 0)],'tree_features_heuristic':tl}
    out['trap_fire']['alternate_weapon_examples']=[rare_example('Amphora Trap'),rare_example('Mechanised Trap'),rare_example('Heavy Trap')]
    out['trap_frost']['alternate_weapon_examples']=[rare_example('Jaw Trap'),rare_example('Heavy Trap')]
    scenarios={'note':'conditional W/s coefficients before general passive/item damage, mitigation, mana sustain, crit, etc. Actual character DPS NOT given. Fixed overlaps and full occupancy assumptions.',
      'spear':[],'trap_fire':[],'trap_frost':[],'gas_bow':[],'brinerot':[],'setup_and_clear':[]}
    for profile in ('spear','trap_fire','trap_frost','gas_bow'):
        p=out[profile];tree_cdr=p['tree_features_heuristic'].get('cdr',0)/100
        for i,gear in enumerate(p['weapon_examples']):
            l=p['effective_skill_level_examples'][i];w=gear['mean_weapon_physical']
            cdr=.38+.4+tree_cdr
            if profile=='spear':
                for hits in [1,3,5,10]:
                    rate=spear_rate(hits,cdr,l,pursuit_uptime=.75 if i else 0,uptime=.8)
                    scenarios[profile].append({'gear_stage':i,'effective_level':l,'hits_per_pulse':hits,'cdr_pct':round(cdr*100,2),'W_per_s':round(rate,3),'weapon_scaled_only':round(rate*w,1)})
            if profile=='trap_fire':
                for limit,np,nf in [(6,4,2),(7,5,2),(7,6,1)]:
                    for hits in [0,1,2,np]:
                        rate=fire_rate(np,nf,hits,l,cdr,limit,uptime=.8,support_mult=1.25**2)
                        scenarios[profile].append({'gear_stage':i,'effective_level':l,'limit':limit,'poison_count':np,'fire_count':nf,'gas_hits':hits,'W_per_s':round(rate,3),'weapon_scaled_only':round(rate*w,1)})
            if profile=='trap_frost':
                for limit,ns,nf,nc in [(6,1,3,2),(7,1,4,2),(7,2,3,2)]:
                    for small,blast,frags,ext in [(0,0,0,0),(2,0,2,2),(6,1,3,3),(8,2,6,5)]:
                        res=frost_rate(ns,nf,nc,small,blast,frags,ext,l,cdr,limit)
                        rate=res['raw_W_per_s']*.8
                        supported=frost_rate(ns,nf,nc,small,blast,frags,ext,l,cdr,limit,supports=True)['raw_W_per_s']*.8
                        scenarios[profile].append({'gear_stage':i,'effective_level':l,'limit':limit,'shrapnel_count':ns,'freezing_count':nf,'concussive_count':nc,'small_hits':small,'blast_hits':blast,'fragment_hits':frags,'extracted':ext,'W_per_s':round(rate,3),'supported_W_per_s':round(supported,3),'weapon_scaled_only':round(rate*w,1),'unsustained_components':{k:round(v,3) for k,v in res.items()}})
            if profile=='gas_bow':
                for dt in [.6,1.2,2]:
                    for multi,h in [(False,1),(True,1),(True,2),(True,3)]:
                        rate=bow_rate(gear['weapon_aps'],dt,l,h,multi)*1.25**2*.8
                        scenarios[profile].append({'gear_stage':i,'effective_level':l,'det_time':dt,'multishot':multi,'gas_hits':h,'W_per_s':round(rate,3),'weapon_scaled_only':round(rate*w,1)})
            if 'trap' in profile:
                weaver_cdr=statrow('SupportWeaverTrapPlayer',l=20,q=20)['stats']['base_cooldown_speed_+%']/100
                throw_cdr=.38+tree_cdr+.40+gear['throw_trap_cdr_pct']/100+weaver_cdr+p['tree_features_heuristic'].get('throw_cdr',0)/100
                scenarios['setup_and_clear'].append({'profile':profile,'gear_stage':i,'pulse_period':round(pulse_period(cdr),3),'throw_cdr_pct':round(throw_cdr*100,2),'recharge_seconds_by_skill':{a:round(statrow(a,l=l)['fields']['cooldown']/(1+throw_cdr),3) for a in (('FireTrapThrowPlayer','PoisonTrapThrowPlayer') if profile=='trap_fire' else ('FreezingTrapThrowPlayer','ConcussiveTrapThrowPlayer','ShrapnelTrapThrowPlayer'))},'weaver_cast_seconds_no_global_attackspeed':round(1/(.7*gear['weapon_aps']),3),'paired_skills_base_mana_before_support':.7*sum(statrow(a,l=l)['fields']['cost']['Mana'] for a in (('FireTrapThrowPlayer','PoisonTrapThrowPlayer') if profile=='trap_fire' else ('FreezingTrapThrowPlayer','ConcussiveTrapThrowPlayer'))),'warning':'local throwing CDR and Weaver recovery do NOT improve Izaro pulse. Not cooldown-sustainable automatically.'})
    for n in [1,2]:
        for hits in [10,14]:
            for redeploy in [3,6,8]:
                scenarios['brinerot'].append({'sources':n,'durability':hits,'redeploy_seconds':redeploy,'upper_bound_W_per_s':round(brinerot_bound(n,hits,redeploy,.15,6.667),3),'note':'assumes one Arc per source per consumed hit; cooldown independence and quality setup not confirmed'})
    (ROOT/'build_configs.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
    (ROOT/'extended_scenarios.json').write_text(json.dumps(scenarios,indent=2,ensure_ascii=False))
    print('profiles',len(out),'support groups',sum(len(g) for g in GROUPS.values()),'scenarios',sum(len(v) for v in scenarios.values() if isinstance(v,list)))
    return out,scenarios
if __name__=='__main__':main()
