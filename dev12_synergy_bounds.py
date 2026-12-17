"""Finite conditional bounds for mechanically different candidates.
No real DPS, no implicit unlimited resources, no assumed multi-hit overlap.
Coefficients refer to a unit weapon hit before conversions/modifiers/resistance.
"""
import itertools, math, json
from pathlib import Path
import dev12_catalog as cat
ROOT=Path(__file__).parent
def read(effect,mode):
    return cat.mm.evaluate(cat.MODES[effect],mode,20)
def stats(effect,mode):
    return read(effect,mode)['stats']
def fields(effect,mode):
    return read(effect,mode)['fields']
def coef(effect,mode):
    return fields(effect,mode)['baseMultiplier']
def walking(glory_rate,coverage,seconds=60):
    s=stats('WalkingCalamityPlayer',1); duration=s['base_skill_effect_duration']/1000
    interval=s['walking_calamity_spawn_meteor_every_ms']/1000
    nth=int(s['walking_calamity_large_meteor_every'])
    target_lock=s['walking_calamity_large_meteor_same_target_prevention_duration_ms']/1000
    start=s['active_skill_requires_X_glory']/glory_rate
    small=large=cycles=0
    # From empty glory, no charging during active period; zero time for activation -> conditional optimistic bound.
    while start<=seconds:
        cycles+=1; last_large=-math.inf
        for n in range(1,math.floor(min(duration,seconds-start)/interval+1e-8)+1):
            t=start+n*interval
            if n%nth:
                small+=1
            elif t-last_large>=target_lock:
                large+=1;last_large=t
        start+=duration+s['active_skill_requires_X_glory']/glory_rate
    return {'glory_per_second_assumed':glory_rate,'spatial_hit_fraction_assumed':coverage,'cycles':cycles,'small_meteor_events':small,'large_meteor_events':large,'coefficient_per_second_bound':coverage*(small*coef('WalkingCalamityMeteorPlayer',1)+large*coef('WalkingCalamityMeteorPlayer',2))/seconds}
def lunar(rage,haste,hits):
    s=stats('WolfLunarBlessingPlayer',1); f=fields('WolfLunarBlessingPlayer',1)
    duration=(s['base_skill_effect_duration']+rage*s['skill_lunar_blessing_extend_buff_by_X_ms_per_rage'])/1000
    cd=f['cooldown']/(1+haste)
    # Requires replenishing consumed rage each period; beam delay reduces realized hits in short windows.
    uptime=min(1,duration/cd)
    beam=coef('WolfLunarBlessingBeamAttackPlayer',1)*min(1/fields('WolfLunarBlessingBeamAttackPlayer',1)['cooldown'],hits)*uptime
    return {'rage_per_use_assumed':rage,'cdr_assumed':haste,'hits_per_second_assumed':hits,'required_rage_per_second':rage/cd,'duration':duration,'uptime_ceiling':uptime,'extra_cold_fraction_when_active':s['wolf_lunar_blessing_all_damage_%_to_gain_as_cold_damage']/100,'single_target_beam_coefficient_per_second_ceiling':beam}
def breath(rage,refill,power):
    f=fields('WyvernFlameBreathPlayer',1);s=stats('WyvernFlameBreathPlayer',1)
    cost=f['cost']['RagePerMinute']/60*(1+s['wyvern_devour_empowered_flame_breath_rage_consumption_+%']/100 if power else 1)
    duration=s['channelled_skill_suppress_ongoing_rage_cost_for_first_X_ms']/1000+rage/cost
    reloadrage=rage/refill
    return {'starting_rage_assumed':rage,'refill_per_second_outside_channel_assumed':refill,'power_charge_each_use_assumed':power,'rage_cost_per_second_after_free_window':cost,'channel_duration_ceiling':duration,
            'uptime_if_cd_from_start':duration/max(duration+reloadrage,f['cooldown']),'uptime_if_cd_from_end':duration/(duration+max(reloadrage,f['cooldown'])),'extra_lightning_when_empowered':s['wyvern_devour_empowered_flame_breath_base_all_damage_%_to_gain_as_lightning']/100 if power else 0,'coefficient_per_hit':f['baseMultiplier'],'attack_speed_multiplier_display_only':f['attackSpeedMultiplier']}
def vortex(generation,extraction,impales,coverage):
    # Serialized generation and channel times with no pre-loaded impales.
    # This is an upper bound on one successful impaled target per extraction event.
    s=stats('BladeVortexPlayer',2)
    rate=1/(impales/generation+1/extraction)
    hits=s['blade_vortex_maximum_number_of_hits_per_blade']
    per_blade=coef('BladeVortexPlayer',2)*(1+(impales-1)*s['blade_vortex_damage_+%_final_per_additional_impale_extracted']/100)
    return {'impales_generated_per_second_assumed':generation,'extraction_actions_per_second_assumed':extraction,'impales_consumed_per_blade_assumed':impales,'hit_budget_fraction_assumed':coverage,'blade_creation_per_second_ceiling':rate,'impale_consumption_per_second':rate*impales,'coefficient_per_blade_all_hits_bound':per_blade*hits,'coefficient_per_second_bound':rate*per_blade*hits*coverage}
def rupture(pool,duration,hit_times,physical_hit=1.0):
    # Acceleration of existing pool only, not a second damage source.
    # Rupture's 0.1s latency is conservatively tracked; natural bleed linear.
    natural_rate=pool/duration; remaining=pool; delivered=0.;last=0.;pending=[]
    timeline=[]
    for t,kind in sorted([(t,k) for t,k in hit_times]+[(1.,0),(duration,0)]):
        natural=min(remaining,natural_rate*(t-last));remaining-=natural;delivered+=natural;last=t
        delivered+=sum(v for end,v in pending if end<=t);pending=[(end,v) for end,v in pending if end>t]
        if kind:
            limit=stats('HaemorrhagePlayer',kind)['apply_ruptured_bleeding_as_%_of_physical_damage_dealt']/100*physical_hit
            amount=min(remaining,limit);remaining-=amount;pending.append((t+.1,amount))
        timeline.append({'time':t,'kind':kind,'delivered_bleed':delivered,'unruptured_remaining':remaining,'pending_rupture':sum(v for _,v in pending)})
    return {'initial_pool_assumed':pool,'bleed_duration_assumed':duration,'timeline':timeline,'total_pool_accounted':delivered+remaining+sum(v for _,v in pending)}
def pestilent(clouds,poison_time,volley_time,detonator_time,swap_time):
    s=stats('PestilentVolleyPlayer',1); n=int(s['base_number_of_projectiles'])
    assert 0<=clouds<=n
    # Each successful knife creates at most one cloud on poisoned enemy, one consumed explosion per cloud.
    # 0.6s formation latency; sequential conservative cycle, no free poison / detonation / swap.
    cycle=poison_time+volley_time+.6+detonator_time+swap_time
    return {'explosions_that_hit_assumed':clouds,'projectile_cap':n,'poison_setup_seconds_assumed':poison_time,'volley_seconds_assumed':volley_time,'detonator_seconds_assumed':detonator_time,'total_weapon_swap_seconds_assumed':swap_time,'cycle_seconds':cycle,'explosion_coefficient_per_cycle':clouds*coef('PestilentVolleyPlayer',3),'explosion_coefficient_per_second_bound':clouds*coef('PestilentVolleyPlayer',3)/cycle}
def main():
    data={'walking_calamity':[walking(*p) for p in itertools.product((2,5,10),(.1,.25,.5,1))],
          'lunar_blessing':[lunar(*p) for p in itertools.product((0,30,50),(0,.3,.6),(1,3,6))],
          'flame_breath':[breath(*p) for p in itertools.product((0,30,50),(2,5,10),(False,True))],
          'blade_vortex':[vortex(*p) for p in itertools.product((1,3,6),(1,3,6),(1,2,3),(.25,.5,1))],
          'rupture':[rupture(p,5,[(.5,1),(1.5,2)]) for p in (1,3,6,12)],
          'pestilent_volley':[pestilent(*p) for p in itertools.product((1,2,3,6),(.5,1),(.6,1),(.5,1),(0,.75,1.25))]}
    out={'scope':'Conditional resource and geometry bounds, not common DPS or complete build; assumed inputs not validated. No free trigger / charge / poison uptime; no complete player global stats, supports, conversion, resists, hit avoidance or defense. Separate source for poison and detonator still needs legal build validation. No rankings across rows.','source':'Pinned PoB mode tables level 20; source text checked in PoE2DB. Baseline quality 0.','counts':{k:len(v) for k,v in data.items()},'scenarios':data}
    (ROOT/'synergy_bounds_DEV0.12.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(out['counts'],sum(out['counts'].values()))
if __name__=='__main__':main()
