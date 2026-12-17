"""DEV0.4 combat sensitivity for legal rare examples.
Numbers are idealized hit throughput under explicit conditions, not in-game DPS.
No market or random rolls, no untested debuffs credited by default.
"""
import json,math,itertools
from pathlib import Path
import build_configs as b
from gear_model import STAGES,stats,lines,nonweapon_stat
ROOT=Path(__file__).parent
LOADS=json.loads((ROOT/'gear_loadouts.json').read_text())
def scale(q,kind,base,elemental_support=1,extra_inc=0):
    gear=nonweapon_stat(q['items'])
    inc=q['damage_inc_by_type'][kind]+gear['inc_'+kind+'_damage']+extra_inc
    if kind in ('fire','cold','lightning'):
        inc+=q['weapon_stats']['global_ele_inc']+gear['inc_elemental_damage_with_attacks']
    return base*(1+inc/100)*elemental_support
def res_mult(res,pen,lower=0):
    r=res-lower
    return 1-(r-min(max(0,r),pen))/100
def support_names(group):return {s['name'] for s in group['supports']}
def cost_mult(group):
    return math.prod(1+x['manaMultiplier']/100 for x in group['supports'])*(.6 if 'Efficiency II' in support_names(group) else 1)
def coeff(s,m,l):return b.statrow(s,m,l)['fields'].get('baseMultiplier',1)
def cost(s,l):return b.statrow(s,l=l)['fields'].get('cost',{}).get('Mana',0)
def crit_expected(q,enemy_evasion=1800):
    w=q['weapon_stats'];z=q['tree_stats'];s=q['stats'];key=str(enemy_evasion)
    hit=min(1,s['hit_raw_near'][key]/100);crit=s['crit_pct_scenarios'][key]/100
    # Crit is independent of hit model here; accuracy penalty at distance omitted.
    bonus=w['base_crit_bonus']*(1+z.get('inc_critical_damage_bonus',0)/100)/100
    return hit,1+crit*bonus
def defense(q):
    s=q['stats'];r=s['resistances_before_cap'];pool=s['life']+s['es']
    return {'elemental_max_raw_hit_no_other_mitigation':round(min(pool/(1-min(75,r[k])/100) for k in ('fire','cold','lightning'))),
            'chaos_max_raw_hit_no_other_mitigation':round((s['life']+s['es']/2)/(1-min(75,r['chaos'])/100)),
            'physical_pool_before_armour':pool,'poison_bleed_life_pool':s['life']}
def trap_stats(q):
    p=q['profile'];s=q['stage'];l=q['stats']['skill_effective_level'];z=q['tree_stats'];w=q['weapon_stats']
    weaver=next(x for x in q['core_groups'] if 'Weaver' in x['group']); izaro=q['core_groups'][-1]
    wcdr= b.statrow('SupportWeaverTrapPlayer',l=s['gem'],q=0)['stats']['base_cooldown_speed_+%']
    gcdr=38+z.get('inc_cooldown_recovery_rate',0); pcdr=gcdr+(40 if 'Cooldown Recovery II' in support_names(izaro) else 0)
    # Correct separation: throwing-local recovery does not apply to pulse.
    tcdr=gcdr+z.get('throw_cdr',0)+w['local_throw_cdr']+wcdr+(40 if 'Cooldown Recovery II' in support_names(weaver) else 0)
    eff=1+z.get('inc_mana_cost_efficiency',0)/100
    ids=('PoisonTrapThrowPlayer','FireTrapThrowPlayer') if p=='trap_fire' else ('FreezingTrapThrowPlayer','ConcussiveTrapThrowPlayer')
    casts={i:cost(i,l) for i in ids}
    pair=.7*sum(casts.values())*cost_mult(weaver)/eff
    iz_cost=cost('IzarosPrototypePlayer',s['gem'])*cost_mult(izaro)/eff
    duration=10*(1.35 if 'Prolonged Duration II' in support_names(izaro) else 1)
    recharge={i:b.statrow(i,l=l)['fields']['cooldown']/(1+tcdr/100) for i in ids}
    setup=1/(.7*w['aps']*(1+q['stats']['global_attack_speed_pct']/100))
    return {'level':l,'pulse_seconds':2.5/(1+pcdr/100),'pulse_cdr_pct':pcdr,'throw_cdr_pct':tcdr,'global_cdr_pct':gcdr,'recharge_s':recharge,'pair_mana':pair,'totem_mana':iz_cost,'totem_duration_s':duration,'minimum_animation_s':setup,'mana_regen_s':q['stats']['mana_regen_s'],'mana_eff':eff,'supports':sorted(support_names(weaver))}
def mana_scenarios(q,t):
    # no kill recovery, flasks, or leech; asks how much outside recovery required.
    results=[];regen=t['mana_regen_s']
    for interval in (.65,1,1.5,2.5):
        burn=t['pair_mana']/interval
        needed=max(0,burn-regen)
        results.append({'s_per_pair':interval,'required_mana_per_second':round(burn,2),'regen_only_deficit_s':round(needed,2),'time_to_empty_s':round(q['stats']['mana']/needed,2) if needed else None,
                        'sustainable_after_stored_uses_without_recharge_on_kill':interval>=max(t['recharge_s'].values()) and interval>=t['minimum_animation_s']})
    boss_maint=t['totem_mana']/t['totem_duration_s']
    # hypothesis: each lost trap pair needs normal replacement; 0 lost per second = stationary boss.
    loss=[{'pairs_replaced_per_second':n,'mana_per_second':round(boss_maint+n*t['pair_mana'],2),'regen_deficit':round(max(0,boss_maint+n*t['pair_mana']-regen),2)} for n in (0,.25,.5,1)]
    return {'mapping':results,'boss_maintenance':loss,'note':'No hits/kill recovery or mana flask credited. Full charges initially. Repeated meta use can differ if only one trap is available. Shrapnel standalone cost 0 snapshot.'}
def fire(q,t):
    l=t['level'];w=q['weapon_stats']['physical_mean'];hit,crit=crit_expected(q)
    mult=1.25 if 'Elemental Armament II' in t['supports'] else 1
    # Gain as extra fire applies after/alongside skill conversion; use one 25% factor only
    # if equipped, not a second phys-type increase.
    gain=1.25 if 'Fire Attunement' in t['supports'] else 1
    x=scale(q,'fire',w*gain,mult)
    ps=coeff('PoisonTrapPlayer',2,l);fs=coeff('FireTrapPlayer',1,l)
    rows=[]
    for gas,penalty,uptime,lower in itertools.product((0,1,2,5),(50,),(0.5,.8,1),(0,15)):
        # 5 Poison+2 Fire, all direct fire hits in target. Need to test rearm and gas overlap.
        raw=(2*fs+gas*ps*1.2)*x*.7*crit*hit*uptime/t['pulse_seconds']
        r=res_mult(penalty,q['penetration']['fire'],lower)
        rows.append({'gas_hits':gas,'fire_hits':2,'occupancy_uptime':uptime,'enemy_fire_res_before_debuff':penalty,'res_reduction':lower,'modeled_hit_output_s':round(raw*r,1)})
    # one pair on map, before moving on; no Izaro, only one gas explosion if works.
    map_hit=x*(fs+1.2*ps)*hit*crit
    return {'boss':rows,'clear_pair_hit_output_before_mitigation':round(map_hit,1),'note':'Gas hit overlap, Leave No Trace applicability and pair order unverified. Pen capped at zero, no ailment crit reroll/recovery. Actual hit chance/distance may differ.'}
def frost(q,t):
    l=t['level'];w=q['weapon_stats']['physical_mean'];hit,crit=crit_expected(q)
    mult=1.25 if 'Elemental Armament II' in t['supports'] else 1
    x=scale(q,'cold',w,mult);y=scale(q,'physical',w)
    # Shrapnel is weapon-granted; actual gem level scaling uncertain. Test L20 and full effective.
    rows=[]
    for sl in sorted(set((20,l))):
        for small,blast,frags,ext in ((0,0,0,0),(2,0,2,2),(6,1,3,3),(8,2,6,5)):
            for uptime in (.5,.8,1):
                pure=1.30
                sh=coeff('ShrapnelTrapPlayer',1,sl)*y*pure
                fc=(4*coeff('FreezingTrapPlayer',1,l)+small*coeff('FreezingTrapPlayer',2,l)+blast*coeff('ConcussiveTrapPlayer',2,l))*x
                # Fragments: conservative omit trap/hazard-specific bonus (they may apply).
                frag=frags*coeff('IceFragmentsFreezingTrapPlayer',1,l)*scale(q,'cold',w,mult,extra_inc=-q['trap_hazard_damage_inc'])
                phys=2*coeff('ConcussiveTrapPlayer',1,l)*y+sh
                # spectral impale based on original premit physical hit; do not scale it twice.
                stored=.7*sh*crit*.3*2.5*ext
                # Physical damage after 25% illustrative mitigation, chaos 30% resistance.
                raw=(.7*((fc+frag)*res_mult(50,q['penetration']['cold'])+phys*.75)*crit + stored*(.75+.6*.7))*uptime*hit/t['pulse_seconds']
                rows.append({'shrapnel_level':sl,'small_hits':small,'ice_blast_hits':blast,'fragment_hits':frags,'extracted':ext,'uptime':uptime,'modeled_hit_output_s':round(raw,1)})
    return {'boss':rows,'note':'Freeze cadence, extraction, secondary projectile counts uncertain; applies one common hit/crit scenario; triggered fragment tag application not separately verified. Physical mitigation is an illustrative 25%, chaos res 30%. No cold attunement or quality bonuses counted.'}
def crossbow(q):
    s=q['stats'];z=q['tree_stats'];w=q['weapon_stats'];l=s['skill_effective_level'];hit,crit=crit_expected(q)
    aps=w['aps']*5.5*(1+(s['global_attack_speed_pct']+20)/100)
    reload=w['reload_base']/(1+z.get('reload',0)/100)
    # 60/40 physical/fire conversion, Fire Attunement gain extra fire; attacks cap at 100% hit.
    x=scale(q,'physical',.4*w['physical_mean'])*.75
    y=scale(q,'fire',.85*w['physical_mean'],1.25)*res_mult(50,q['penetration']['fire'])
    per=(x+y)*coeff('RapidShotPlayer',1,l)*crit*hit
    # HVR physical hit, 30% more (Pure Brutality), ignore Heft distribution and Longshot conditional.
    stored=.05*scale(q,'physical',w['physical_mean'],1.30)*coeff('HighVelocityRoundsPlayer',2,l)*crit
    def shots(t):
        full=math.floor(t/(100/aps+reload));rest=t-full*(100/aps+reload)
        return full*100+min(100,math.floor(rest*aps+1e-8))
    # No assumption default Riven duration: actual base stat says 10s while Fully Broken armour
    # keyword says 15s. Scenario both and shorter if movement interrupts.
    rows=[]
    c=cost('RapidShotPlayer',l)*cost_mult(q['core_groups'][2])/(1+z.get('inc_mana_cost_efficiency',0)/100)
    for window,setup in itertools.product((6,10,15),(1,2,3)):
        n=shots(window);baseline_n=shots(window+setup)
        # Riven stored damage does not double scale. Target fully broken so no armour; +25% taken phys.
        extra=stored*hit*1.25
        # Apply full break benefit to physical part only (remove assumed 25% armour reduction and gain 25% damage taken)
        full_per=((x/.75*1.25)+y)*coeff('RapidShotPlayer',1,l)*crit*hit
        d=(full_per+extra)*n/(window+setup)
        rows.append({'window_s':window,'setup_s':setup,'shots':n,'modeled_hit_output_s':round(d,1),'baseline_no_break_output_s':round(per*baseline_n/(window+setup),1),'rapid_cost_per_s_firing_window':round(c*n/window,1),'regen_deficit_in_firing_window':round(max(0,c*n/window-s['mana_regen_s']),1)})
    # Mana leech not credited: actual amount depends on phys after mitigation and boss leech resistance.
    alt=[]
    for mode,speed_mult,cmult in (('baseline',1,1),('replace Rapid Attacks II with Efficiency II',(1+s['global_attack_speed_pct']/100)/(1+(s['global_attack_speed_pct']+20)/100),.6),('add Efficiency II (extra socket)',1,.6)):
        speed=aps*speed_mult
        n=100/(100/speed+reload)
        mana_cost=c*cmult*n
        phys_per_hit=x/.75*1.25*coeff('RapidShotPlayer',1,l)*crit*hit
        phys_rate=phys_per_hit*n
        deficit=max(0,mana_cost-s['mana_regen_s'])
        # Required EFFECTIVE fraction of dealt physical damage recovered as mana, after all leech restrictions.
        alt.append({'mode':mode,'sustained_shots_per_s_before_setup':round(n,2),'mana_per_second':round(mana_cost,2),'regen_only_deficit_s':round(deficit,2),'required_effective_mana_leech_pct_of_physical_damage':round(100*deficit/phys_rate,3) if phys_rate else None,'requires_fourth_socket':mode.startswith('add')})
    return {'boss':rows,'mana_alternatives':alt,'rapid_cost_per_hit':round(c,2),'rapid_rate_per_second':round(aps,2),'reload_s':round(reload,3),'mana_regen_s':s['mana_regen_s'],'local_mana_leech_pct':w['local_mana_leech_pct'],'note':'No damage from armour break/HVR setup credited, no Weakness, heat, Full Salvo, passive ammo reuse, hit range, leech or flask. Full armour break assumed during Riven; not verified on boss. One assumed magazine at start. Relative comparison, not client DPS.'}
def run():
    out=[]
    for q in LOADS:
        row={'profile':q['profile'],'stage':q['stage']['name'],'defense':defense(q)}
        if q['profile'].startswith('trap'):
            t=trap_stats(q);row['timing']=t;row['mana']=mana_scenarios(q,t);row['damage']=fire(q,t) if q['profile']=='trap_fire' else frost(q,t)
        else:row['damage']=crossbow(q)
        out.append(row)
    (ROOT/'combat_scenarios_DEV0.4.json').write_text(json.dumps(out,indent=2))
    for q in out:
        if 'timing' in q:
            t=q['timing']; print(q['profile'],q['stage'],'pulse',round(t['pulse_seconds'],2),'pair mana',round(t['pair_mana'],1),'reg',round(t['mana_regen_s'],1),'recharge', {k:round(v,2) for k,v in t['recharge_s'].items()},'1s clear deficit',q['mana']['mapping'][1]['regen_only_deficit_s'])
        else:print(q['profile'],q['stage'],'rapid mana/hit',q['damage']['rapid_cost_per_hit'],'rapid hit/s',q['damage']['rapid_rate_per_second'],'regen',q['damage']['mana_regen_s'])
if __name__=='__main__':run()
