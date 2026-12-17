"""Parameterized upper/conditional models; not a claim about actual game-engine DPS.
Unit W = average raw weapon hit before offensive mods, crit, defence or mitigation.
W/s is a coefficient, not character DPS. Different weapons do not have identical W.
"""
from pathlib import Path
import math,json
from mode_math import read_data,evaluate

ROOT=Path(__file__).resolve().parent

def pulse_rate(overlap,cdr,damage_multiplier=2.04,penalty=.70,early_fraction=0,uptime=1):
    """Effective long-run coefficient for observed overlap, not total created spears."""
    return overlap*damage_multiplier*penalty*(1-.8*early_fraction)*uptime*(1+cdr)/2.5

def dart_pulses(duration,interval,trigger_events,cdr=0,capacity=6,hit_fraction=1,coefficient=1.16):
    """Sequential cooldown-recharge assumption. Each pulse spends stocked uses.
    Only one projectile per activation and speculative eligibility of all supplied
    events. Ignore poison, independent detonations, and any damage penalty on darts.
    """
    recharge=.3/(1+cdr); stock=capacity; next_recharge=math.inf
    pulses=0; launches=0; t=interval
    while t<=duration+1e-9:
        while next_recharge<=t+1e-9:
            stock=min(capacity,stock+1)
            next_recharge=next_recharge+recharge if stock<capacity else math.inf
        spent=min(stock,trigger_events)
        if stock==capacity and spent:next_recharge=t+recharge
        stock-=spent;launches+=spent;pulses+=1;t+=interval
    return {"pulses":pulses,"dart_activations":launches,"W_per_s":round(launches*hit_fraction*coefficient/duration,4)}

def gas_rate(clouds_fired, explosions_landed, aps, det_time, damage=8.76,leave_no_trace=True, uptime=1):
    """One explicit detonation action; no stacking or self-detonation assumed."""
    assert 0<=explosions_landed<=clouds_fired
    return explosions_landed*damage*(1.2 if leave_no_trace else 1)*uptime/(clouds_fired/aps+det_time)

def siphon_rate(shock_success,shock_time,siphon_time,shockwave=7.24,dash=2.34):
    """Each cycle includes one shock attempt then one Siphoning Strike.
    Ignores damage of shock source and residual/shock damage multiplier."""
    return (dash+shock_success*shockwave)/(shock_time+siphon_time)

def main():
    ix,rows=read_data()
    def f(s,m,l):return evaluate(rows[s],m,l)["fields"]["baseMultiplier"]
    pulse=evaluate(rows["IzarosPrototypePulsePlayer"],1,20)["stats"]
    assert pulse["base_cooldown_modifiable_repeat_interval_ms"]==2500
    assert pulse["izaros_prototype_triggered_hazards_damage_+%_final"]==-30
    spear=f("SpearfieldPlayer",2,20);gas=f("GasArrowPlayer",3,20)
    la=f("LightningArrowPlayer",1,20)
    cdr_support=evaluate(rows["SupportCooldownRecoveryPlayerTwo"],1,1)["stats"]["support_cooldown_reduction_cooldown_recovery_+%"]/100
    cdr_paths=[0,.38,.38+cdr_support]
    out={"units":"W/s, weapon average normalized to 1; not actual DPS",
         "assumptions":["equal W only for illustration", "no mitigation or general offensive scaling, poison or critical hits","level 20 unless specified","attack rate illustrative, not the user's weapon","no claim that all hazards or gas cloud explosions can hit one target"],
         "gem_scaling":[{"gem_level":l,"lightning_arrow":f("LightningArrowPlayer",1,l),"spearfield_explosion":f("SpearfieldPlayer",2,l),"gas_arrow_explosion":f("GasArrowPlayer",3,l),"siphon_wave":f("SiphoningStrikePlayer",2,l)} for l in [16,18,19,20,22]],
         "lightning_arrow_direct":[{"aps":a,"W_per_s":la*a} for a in [1.5,2]],
         "spearfield":[{"cdr":c,"pulse_interval":round(2.5/(1+c),4),"overlap":n,"W_per_s":round(pulse_rate(n,c,spear),4),"W_per_s_at_80pct_uptime_25pct_early":round(pulse_rate(n,c,spear,early_fraction=.25,uptime=.8),4)} for c in cdr_paths for n in [1,3,5,10,20]],
         "spearfield_breakpoints":[{"cdr":c,"aps_reference":a,"required_mean_hits_per_pulse":round((la*a)/pulse_rate(1,c,spear),3),"required_integer_hits":math.ceil((la*a)/pulse_rate(1,c,spear))} for c in cdr_paths for a in [1.5,2]],
         "darts_conditional":[{"global_cdr":c,"pulse_cdr":p,"capacity":cap,"events_per_pulse":n,**dart_pulses(60,2.5/(1+p),n,c,cap,.5)} for c,p,cap in [(0,0,6),(.38,.38,6),(.38,.38,7),(.38,.78,7)] for n in [1,3,5,10,70]],
         "gas_arrow":[{"aps":a,"detonator_action_seconds":t,"clouds_fired":n,"explosions_landed":h,"W_per_s":round(gas_rate(n,h,a,t,gas),4)} for a in [1.5,2] for t in [.6,1.2,2] for n in [1,2,3] for h in sorted({1,n})],
         "siphon":[{"shock_probability":p,"shock_attempt_seconds":t,"siphon_seconds":1/1.5,"W_per_s":round(siphon_rate(p,t,1/1.5),4)} for p in [.25,.5,.75,1] for t in [.6,1,1.5]],
         "brinerot_arc":{"coefficient":f("BrinerotArcingLightningPlayer",1,20),"cooldown":.15,"one_source_limit_W_per_s":round(1.87/.15,4),"two_source_limit_IF_independent":round(2*1.87/.15,4),"warning":"not attainable DPS; cadence, independence, durability and redeploy unknown"}}
    (ROOT/"candidate_scenarios.json").write_text(json.dumps(out,indent=2))
    print("scenario rows",sum(len(v) for v in out.values() if isinstance(v,list)))
    return out
if __name__=="__main__":main()
