"""DEV0.5 conditional comparisons: sustained overlap, reload, mana, finite resources.
No claim of achieved DPS. Source values at exact gem levels from PoB data; conflicting
1.0 patch-note coefficients carried separately at L20, not combined with live baseline.
"""
import itertools, json, math, collections
from pathlib import Path
import build_configs as b
import combat_model as c
from gear_model import GEMS
ROOT=Path(__file__).parent
def support_req(groups):
    req=collections.Counter()
    for g in groups:
        for s in g['supports']:
            for name,k in [('strength','reqStr'),('dexterity','reqDex'),('intelligence','reqInt')]:
                if GEMS[s['name']][k]>0:req[name]+=5
    return dict(req)
def ammo_groups(n):
    rows=[
      ('Stormblast', ['StormblastBoltsAmmoPlayer','StormblastBoltsPlayer'], ['Elemental Armament II','Lightning Attunement','Efficiency II','Rapid Attacks II','Magnified Area II']),
      ('Galvanic', ['GalvanicRoundsAmmoPlayer','GalvanicRoundsPlayer'], ['Elemental Armament II','Lightning Attunement','Efficiency II','Rapid Attacks II','Lightning Exposure']),
      ('Explosive Shot', ['ExplosiveShotAmmoPlayer','ExplosiveShotPlayer'], ['Efficiency II','Rapid Attacks II','Magnified Area II','Nimble Reload','Elemental Armament II'])]
    return [b.group(name,eff,sup[:n]) for name,eff,sup in rows]
def has(g,name):return name in c.support_names(g)
def extra_att_speed(g):return 20 if has(g,'Rapid Attacks II') else 0
def elem_mult(g):return 1.25 if has(g,'Elemental Armament II') else 1
def attune(g):return .25 if has(g,'Lightning Attunement') else 0
def ammo_stat(id,l,q=0):
    return b.statrow(id,l=l,q=q)['stats']
def cycle(q,l,n,landed,detonated_fraction,detonator,overhead,impact_fraction,shock,quality,groups):
    assert 0<=landed<=3 and 0<=detonated_fraction<=1 and 0<=impact_fraction<=1 and 0<=shock<=1
    s=q['stats'];z=q['tree_stats'];w=q['weapon_stats'];hit,crit=c.crit_expected(q)
    g,gal,exp=groups
    det=exp if detonator else gal;det_skill='ExplosiveShotPlayer' if detonator else 'GalvanicRoundsPlayer'
    storm=b.statrow('StormblastBoltsPlayer',1,l,quality);blast=b.statrow('StormblastBoltsPlayer',2,l,quality)
    # The effect-level quality reads pen; use the conservative snapshot raw fields.
    pen=q['penetration']['lightning']+blast['stats']['base_reduce_enemy_lightning_resistance_%']
    light=c.scale(q,'lightning',w['physical_mean']*(1+attune(g)),elem_mult(g))*c.res_mult(50,pen)
    imp_light=c.scale(q,'lightning',w['physical_mean']*(.6+attune(g)),elem_mult(g))*c.res_mult(50,pen)
    imp_phys=c.scale(q,'physical',w['physical_mean']*.4)*.75
    blast_hit=light*blast['fields']['baseMultiplier']*crit*hit*(1+shock)*(1.3 if detonator else 1)
    impact=(imp_phys+imp_light)*storm['fields']['baseMultiplier']*crit*hit*(1+shock)
    aps=w['aps']*(1+(s['global_attack_speed_pct']+extra_att_speed(g))/100)
    det_speed=w['aps']*(1+(s['global_attack_speed_pct']+extra_att_speed(det))/100)*(.7 if detonator else 4)
    reload_speed=1+z.get('reload',0)/100
    r_storm=w['reload_base']/reload_speed
    r_det=w['reload_base']/(reload_speed+(.6 if has(det,'Nimble Reload') else 0))/(.7 if detonator else .8)
    clip=int(ammo_stat('StormblastBoltsAmmoPlayer',l,quality)['base_number_of_crossbow_bolts'])
    bolt_count=min(30,3*n)
    # Conservative pay one reload for each clip, + reload of detonation ammo.
    # Duration before first detonation bound; do not retain expired bolts in time.
    load_time=n/aps+math.ceil(n/clip)*r_storm
    time=load_time+r_det+1/det_speed+overhead
    if time>10:available=0   # conservative: decline to model partial expiry
    else:available=min(bolt_count,landed*n)*detonated_fraction
    det_coeff=c.coeff(det_skill,2 if detonator else 1,l)
    if detonator:
        det_hit=(c.scale(q,'fire',w['physical_mean']*.8,elem_mult(det))*c.res_mult(50,q['penetration']['fire'])+c.scale(q,'physical',w['physical_mean']*.2)*.75)*det_coeff*crit*hit*(1+shock)
    else:
        det_hit=(c.scale(q,'lightning',w['physical_mean']*(.7+attune(det)),elem_mult(det))*c.res_mult(50,q['penetration']['lightning'])+c.scale(q,'physical',w['physical_mean']*.3)*.75)*det_coeff*crit*hit*(1+shock)
    eff=1+z.get('inc_mana_cost_efficiency',0)/100
    mana=(n*c.cost('StormblastBoltsPlayer',l)*c.cost_mult(g)+c.cost(det_skill,l)*c.cost_mult(det))/eff
    total=available*blast_hit+bolt_count*impact_fraction*impact+det_hit
    return {'level':l,'quality':quality,'storm_shots':n,'explosion_hits_per_shot':landed,'detonated_fraction':detonated_fraction,'method':'Explosive Shot' if detonator else 'Galvanic','extra_overhead_s':overhead,'impact_fraction':impact_fraction,'shock_taken_inc':shock,'cycle_s':round(time,4),'available_explosion_hits':round(available,4),'damage_per_cycle':round(total,1),'conditional_output_s':round(total/time,1),'mana_cycle':round(mana,2),'mana_s':round(mana/time,2),'regen_only_deficit_s':round(max(0,mana/time-s['mana_regen_s']),2),'first_bolt_age_upper_bound_s':round(time,4),'snapshot_coeff':blast['fields']['baseMultiplier']}
def galvanic_clear(q,l,group):
    s=q['stats'];z=q['tree_stats'];w=q['weapon_stats'];hit,crit=c.crit_expected(q)
    rate=4*w['aps']*(1+(s['global_attack_speed_pct']+extra_att_speed(group))/100)
    clip=ammo_stat('GalvanicRoundsAmmoPlayer',l)['base_number_of_crossbow_bolts']
    reload=w['reload_base']/(1+z.get('reload',0)/100)/.8
    sustained=clip/(clip/rate+reload)
    mana=c.cost('GalvanicRoundsPlayer',l)*c.cost_mult(group)/(1+z.get('inc_mana_cost_efficiency',0)/100)*sustained
    # Lightning beams to additional targets; not multipliers against primary.
    primary=c.coeff('GalvanicRoundsPlayer',1,l)*crit*hit*(c.scale(q,'lightning',w['physical_mean']*(.7+attune(group)),elem_mult(group))*c.res_mult(50,q['penetration']['lightning'])+c.scale(q,'physical',w['physical_mean']*.3)*.75)
    beam=c.coeff('GalvanicRoundsPlayer',2,l)*crit*hit*c.scale(q,'lightning',w['physical_mean']*(1+attune(group)),elem_mult(group))*c.res_mult(50,q['penetration']['lightning'])
    return {'level':l,'clip':clip,'shots_s_after_reload':round(sustained,2),'primary_hit':round(primary,1),'additional_beam_hit':round(beam,1),'primary_hit_output_s':round(primary*sustained,1),'additional_distinct_targets_per_shot_scenarios':[{ 'targets':n,'aggregate_output_s':round((primary+n*beam)*sustained,1)} for n in (0,1,2)],'mana_s':round(mana,2),'regen_only_deficit_s':round(max(0,mana-s['mana_regen_s']),2),'note':'No shock/exposure, heralds, additional chains, mana leech or kill effects; aggregate pack damage not boss DPS. Weapon range and beam tags approximated.'}
def crossbow_data():
    rows=[];groups=[];clear=[]
    for q in c.LOADS:
        if q['profile']!='amazon_crossbow':continue
        stage=q['stage'];tier=['entry','maps','endgame'].index(stage['name']);g=ammo_groups(3+tier);req=support_req(g)
        assert all(q['attributes'][k]>=v for k,v in req.items()),(stage,req)
        groups.append({'stage':stage['name'],'groups':g,'support_req':req,'attributes':q['attributes'],'note':'New groups REPLACE DEV0.4 core groups; optional Rapid Shot/supports need separate requirement check.'})
        for l in sorted(set((stage['gem'],q['stats']['skill_effective_level']))):
            clear.append({'stage':stage['name'],**galvanic_clear(q,l,g[1])})
            for n,landed,frac,det,overhead,shock in itertools.product((2,5,8),(0,1,2,3),(.5,1),(False,True),(.25,.75),(0,.2)):
                # For Galvanic, a single attack cannot be assumed to explode 15 bolts;
                # scenarios with >2 hits require extra chain/in-game validation. No chain explosion propagation claimed.
                x=cycle(q,l,n,landed,frac,det,overhead,0,shock,0,g)
                x['stage']=stage['name'];x['requires_unverified_mass_chain']=not det and x['available_explosion_hits']>2
                rows.append(x)
    return {'groups':groups,'rows':rows,'galvanic_clear':clear,'source_disagreement':{'level':20,'stormblast_explosion_snapshot':3.47,'stormblast_explosion_patch_history':6.32,'galvanic_snapshot':1.09,'galvanic_patch_history':1.90,'note':'Do not multiply one-hit coefficients or treat 1.82x as established. Current PoEDB level table matches PoB snapshot; patch-history prose differs.'}}
def shock_mult(base_shock, double=False, active=2, other_taken=0):
    assert 0<=base_shock<=1
    return 1+other_taken+(base_shock*.75*max(0,min(active,2)) if double else base_shock*min(1,active))
def lance_sim(rate, projectiles, limit, duration, period, seconds=120, warmup=20):
    # Deterministic equal-spaced placements, no charges for ordinary lodged spears.
    # First pulse after full period. Oldest is removed at limit. Count only pulses
    # after warmup. Assume every spear is in targeting range; not chain multihit.
    assert rate>0 and projectiles>=1 and limit>=1 and period>0
    active=[];ticks=0;counts=[]
    for j in range(math.ceil(seconds*rate)):
        t=j/rate
        if t>=seconds:break
        future=[]
        for start,next_tick in active:
            stop=min(t,start+duration,seconds)
            while next_tick<stop-1e-8:
                if next_tick>=warmup:ticks+=1
                next_tick+=period
            if start+duration>t+1e-8:future.append((start,next_tick))
        active=future
        active=(active+[(t,t+period)]*projectiles)[-limit:]
        if t>=warmup:counts.append(len(active))
    for start,next_tick in active:
        stop=min(seconds,start+duration)
        while next_tick<stop-1e-8:
            if next_tick>=warmup:ticks+=1
            next_tick+=period
    return ticks/(seconds-warmup),sum(counts)/len(counts) if counts else 0
def spear_data():
    row=b.statrow('StormLancePlayer',3,20)
    duration=row['stats']['base_skill_effect_duration']/1000;period=row['stats']['overcharged_spear_base_frequency_ms']/1000
    coefficient=row['fields']['baseMultiplier'];base=int(row['stats']['base_number_of_overcharged_spears_allowed'])
    out=[]
    for rate,p,extra,quality,over in itertools.product((.5,.75,1,1.5),(1,2),(0,2),(0,20),(False,True)):
        lim=base+extra+(1 if quality else 0)+(1 if over else 0)
        dur=duration*(.6 if over else 1)
        ticks,active=lance_sim(rate,p,lim,dur,period)
        out.append({'casts_s':rate,'lodged_spears_created_per_cast':p,'asc_extra_limit':extra,'quality':quality,'overabundance_II':over,'limit':lim,'duration_s':dur,'bolt_hits_s_at_full_coverage':round(ticks,4),'active_immediately_after_cast_avg':round(active,4),'W_per_s_before_defence':round(ticks*coefficient,4),'with_single_shock_20':round(ticks*coefficient*shock_mult(.2),4),'with_two_reduced_shocks':round(ticks*coefficient*shock_mult(.2,True,2),4)})
    cf=b.statrow('CombatFrenzyPlayer',l=20)['stats']['skill_combat_frenzy_x_ms_cooldown']/1000
    return {'rows':out,'charge_max_frequency_per_s_base':1/cf,'charged_lance_duration_s':b.statrow('StormLancePlayer',2,20)['stats']['base_skill_effect_duration']/1000,'note':'Charges excluded from ordinary pulse simulation. Combat Frenzy alone grants <=1/6.1s before quality/extra charge procs; cannot sustain charged throw every second. Extra limit modeled conditional on applying to lodged spear cap. No 16x multiplier, no direct hit or detonations. Boundary ticks coincident with recast not credited.'}
def blade_data():
    raw=b.statrow('BladeVortexPlayer',2,20);blades=raw['stats']['blade_vortex_maximum_number_of_hits_per_blade'];co=raw['fields']['baseMultiplier']
    out=[]
    # Slash+channel rotation, finite impale supply. k consumed to create one blade.
    for hits,gen_seconds,extract_aps,k,quality,landed,spectral in itertools.product((1,3,6,10),(.7,1.0),(2,4,6),(1,2,3),(0,20),(.25,.5,1),(False,True)):
        packs=hits//k
        if packs==0:continue
        time=gen_seconds+packs/extract_aps+.5
        blade_mult=1+(k-1)*(1.3 if quality else 1.)
        total=packs*(blades+(2 if quality else 0))*co*blade_mult*landed
        # Damage-type separate; no double dipping of original hit or impale stored damage.
        out.append({'generator_impales':hits,'generator_s':gen_seconds,'channel_extracts_s':extract_aps,'impales_per_blade':k,'quality':quality,'fraction_blade_hits_on_boss':landed,'spectral':spectral,'blades_per_cycle':packs,'cycle_s':round(time,4),'weapon_equiv_phys_per_s':round(total/time,4),'weapon_equiv_extra_chaos_per_s':round(total/time*.5,4) if spectral else 0})
    return {'rows':out,'note':'Generator hit overlap, extraction cap per hit, channel ramp and blade contact uncertain. No credit for initial generator damage, extracted stored impale, poison or weapon-orbit damage; all blade hits counted only through supplied fraction. Excision gives +1 extraction, extra tree chance not guaranteed. Spectral requires real spectral impales. Not all 20 Whirling Blades projectiles hit a boss.'}
def witchhunter_ttk():
    # Dimensionless time = H/base damage per second. No Mercy scenario assumes
    # linear missing-concentration damage modifier, no recharge, concentration
    # breaks on actual applied hits. Culling fraction varied, not asserted.
    out=[]
    for cull,relative in itertools.product((0,.05,.10),(.65,.75,.85,1.)):
        stop=1-cull
        for opening in (.05,.175,.30):
            out.append({'package':'Decimating+cull', 'assumed_cull_fraction':cull,'opening_fraction':opening,'raw_hit_output_relative_to_reference':relative,'normalized_ttk':round(max(0,stop-opening)/relative,5)})
        ramp=min(.30,stop)
        without_reset=.30/.40*math.log(1+.40*ramp/.30)+max(0,stop-.30)/1.40
        out.append({'package':'No Mercy+cull','assumed_cull_fraction':cull,'opening_fraction':0,'raw_hit_output_relative_to_reference':relative,'normalized_ttk':round(without_reset/relative,5),'minimum_relative_to_beat_reference':round(without_reset,5)})
    return {'rows':out,'note':'No Mercy and Decimating are alternative legal packages, not simultaneous here. Hit damage only, continuous same-target contact, actual cull threshold, phases and concentration regeneration must be tested. 0.175 purely midpoint sensitivity, not distribution assumption.'}
def select_asc():
    catalog=json.loads((ROOT/'ascendancy_routes.json').read_text())
    # Explicit packages, none inferred class-weapon restrictions.
    wanted=[
      ('storm_lance','Sorceress1',['2857','38578','39640'],'+2 elemental limit and double shock. Spell-only Tempest Caller prerequisite is dead for this attack.'),
      ('storm_lance','Huntress1',['9294','41008','55796','35187'],'Accuracy -> flat physical/crit, weakness and conditional speed; no limit bonus.'),
      ('storm_lance','Monk2',['7621','63713','8143'],'15% extra lightning, crit ignores non-negative elemental resistance, spirit from body; no assumed cast requirement.'),
      ('crossbow_lightning','Huntress1',['9294','41008','55796','35187'],'Same tested gear framework; most immediately implementable.'),
      ('crossbow_lightning','Mercenary2',['17646','37078','61973'],'Decimating Strike, Cull, corpse explosions. At least 6 points; choose last 2 carefully.'),
      ('crossbow_lightning','Mercenary2',['3704','46535','37078','61973'],'No Mercy up to 40% after concentration break; no Decimating Strike at this budget.'),
      ('crossbow_lightning','Monk2',['7621','63713','8143'],'Attack damage as extra lightning, ignore positive res on crit; compare accuracy cost with Amazon.'),
      ('physical_dagger','Shadow2',['29322','58418','27091'],'Spectral impale on hit + cooldown + blind; verify blade inheriting spectral and poison.'),
      ('physical_dagger','Ranger3',['40','29074','61991'],'Poison blade test: double max independent poisons but half duration; not blanket double DPS.'),
      ('physical_dagger','Huntress1',['41008','9294','55796'],'Large weapon accuracy prefix and boss weakness; test impale supply.'),
      ('lightning_sword','Sorceress1',['2857','39640','8867'],'Double shock/all hit types shock; Arcane Surge may not improve attacks; no forced +limit branch.'),
      ('lightning_sword','Mercenary2',['17646','37078','61973'],'Unrestricted culling and explosion; no sword-specific asc tax.'),
      ('lightning_spell','Druid2',['56933','35762','62523'],'Rage spell more + regen + Exposure; check resource spending, optional final two.'),
      ('lightning_spell','Sorceress1',['2857','39640','12882','38578'],'Direct spell synergy.'),
      ('lightning_spell','Witch3',['23352','26085','58932'],'Explosions plus unholy might and ES sacrifice; mana/ES cost must sustain.'),
      ('fire_trap','Shadow2',['38263','58418','52001'],'Grand Heist variant excluded from automatic catalog; DEV0.4 manual full 8pt route separately.'),
      ('fire_trap','Mercenary2',['17646','37078','61973'],'Kill attribution of traps and cull/decimating must be checked; cannot assume explosions.'),
      ('gas_bow','Shadow2',['52001','58418'],'Detonator damage and cooldown; Fire Attack not restricted to trap.'),
      ('gas_bow','Huntress1',['9294','41008','55796','35187'],'Damage from weapon accuracy and boss weakness, alternate gas ignition source.')
    ]
    out=[]
    for profile,aid,ns,note in wanted:
        a=next(x for x in catalog if x['id']==aid)
        candidates=[p for p in a['plans'] if set(ns)<=set(p['notable_ids'])]
        plan=min(candidates,key=lambda x:(x['points'],len(x['notable_ids']),x['ids'])) if candidates else None
        out.append({'profile':profile,'class':a['class'],'ascendancy':a['name'],'wanted':ns,'minimum':plan,'missing_or_dynamic':not bool(plan),'why':note})
    return out
def main():
    d={'crossbow':crossbow_data(),'spear':spear_data(),'dagger':blade_data(),'witchhunter_ttk':witchhunter_ttk(),'asc_packages':select_asc()}
    (ROOT/'mechanics_DEV0.5.json').write_text(json.dumps(d,indent=2,ensure_ascii=False))
    for x in d['asc_packages']:print(x['profile'],x['ascendancy'],x['minimum']['points'] if x['minimum'] else 'unavailable standard package')
    for s in ('entry','maps','endgame'):
        rows=[x for x in d['crossbow']['rows'] if x['stage']==s and x['storm_shots']==5 and x['method']=='Explosive Shot' and x['detonated_fraction']==1 and x['extra_overhead_s']==.75 and x['shock_taken_inc']==0]
        l=max(x['level'] for x in rows)
        print(s,l,[(x['explosion_hits_per_shot'],x['conditional_output_s'],x['mana_s'],x['regen_only_deficit_s']) for x in rows if x['level']==l])
if __name__=='__main__':main()
