"""Small falsifiable envelope calculations, NOT a build DPS forecast."""
from pathlib import Path
import json

def conduit(cd=0.15, coefficient=1.87, independent=1, eligible_events_per_second=1000, hits_per_activation=1):
    """Output in average weapon-hit units per second; assumes successful hits,
    independent cooldowns as specified and eligible triggering events for each."""
    return independent * min(1/cd, eligible_events_per_second) * coefficient * hits_per_activation

def dart(cd=0.3, coefficient=1.16, cooldown_recovery=0, overlap=1):
    """Assume sequential charge recharge and sustained hazard activity.
    Stored charges affect burst, not calculated steady-state rate."""
    return (1+cooldown_recovery)/cd*coefficient*overlap

def rage(max_rage, increased_regeneration, normal_cost=5, support_cost=10, skip_chance=0.30):
    """Scenario, not an assertion that the assumed cap/regen can be reached.
    Additional sources, resource timing, rounding, reserve and failed procs ignored."""
    regen=0.06*max_rage*(1+increased_regeneration)
    return {"regen_per_second":regen,"casts_per_second_without_support":regen/normal_cost,
            "casts_per_second_with_rageforged":regen/(normal_cost+support_cost*(1-skip_chance))}

result={"model_scope":"hypotheses; weapon-damage units per second, not player DPS",
        "brinerot_arc":{"coefficient":1.87,"cooldown":0.15,"one_hit_each_shared_cooldown":conduit(),
                        "one_hit_each_two_independent_cooldowns":conduit(independent=2)},
        "dart_traps":{"coefficient":1.16,"cooldown":0.3,"one_hit_each":dart(),
                      "one_hit_each_30pct_cdr":dart(cooldown_recovery=.3),
                      "four_hits_each_unverified_upper_scenario":dart(overlap=4)},
        "shaman_rage_scenarios":[{"max_rage":cap,"increased_regen":inc,**rage(cap,inc)} for cap,inc in [(50,1),(80,2),(100,3)]]}
if __name__=="__main__":
    path=Path(__file__).with_name("hypotheses_results.json")
    path.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
