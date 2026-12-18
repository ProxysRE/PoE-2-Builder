"""DEV0.19: dual 1H sword mechanism dependency discovery, not a DPS model.

The dependency graph is monotone: reachability means a possible interaction,
not a sustainable rotation. Conditions explicitly distinguish map kills from
isolated boss, and do not assume received hits, manual parry or free resources.
"""
from pathlib import Path
from dataclasses import dataclass
from itertools import product
import json
from itertools import combinations
import screen

ROOT = Path(__file__).parent
@dataclass(frozen=True)
class Rule:
    id: str
    components: tuple[str, ...]
    requires: tuple[str, ...]
    grants: str
    source: str
    spirit: int = 0
    caveat: str = ""

def rule(id, components, needs, gives, source, spirit=0, caveat=""):
    return Rule(id,tuple(components),tuple(needs),gives,source,spirit,caveat)

R = (
 rule("mark",["Sniper's Mark"],["crit_hit"],"frenzy","Snipers_Mark",caveat="6 s cooldown; rarity controls charges"),
 rule("rage",["Blood Rage"],["rage"],"frenzy","Blood_Rage",caveat="Consumes Rage; 8 s cooldown at L20; stochastic"),
 rule("combat_frenzy",["Combat Frenzy"],["freeze_electrocute_pin"],"frenzy","Combat_Frenzy",30,"6.1 s cooldown L20; one initial charge"),
 rule("dash_kill",["Rending Dash"],["kill"],"frenzy","Rending_Dash",caveat="Kill-only; excluded on isolated boss"),
 rule("engage_greentusk",["Engage","Greentusk:off","Greentusk:main"],["hit"],"frenzy","Greentusk",caveat="Guide-reported interaction; ordering and exact yield need testing"),
 rule("gladiator_ready",["Gladiator's Prowess"],["hit"],"ready","Gladiators_Prowess",caveat="Hold to enter; time and mana not free"),
 rule("blood_ready",["Bloodied Blade"],["hit"],"ready","Bloodied_Blade"),
 rule("sand_ready",["Sand Scour"],["hit"],"ready","Sand_Scour"),
 rule("gladiator_frenzy",["Gladiator's Prowess"],["frenzy","hit"],"blood_sand_ready","Gladiators_Prowess",caveat="Consumes one; hold to ready"),
 rule("gladiator_bleed",["Gladiator's Prowess"],["frenzy","hit"],"bleed","Gladiators_Prowess"),
 rule("perforate_bleed",["Perforate"],["ready","hit"],"bleed","Perforate",caveat="Final drill needs overlap"),
 rule("rupture",["Haemorrhage"],["bleed","ready","hit"],"bleed_rupture","Haemorrhage",caveat="Remaining bleed budget; no infinite multiplication"),
 rule("herald_blood",["Herald of Blood"],["bleed","kill"],"blood_clear","Herald_of_Blood",30,"Requires enemy Blood Loss, not simply bleed; verify sufficient accumulation"),
 rule("slicing",["Slicing Winds"],["frenzy","hit"],"wind_blades","Slicing_Winds",caveat="All charges spent; buff uptime and hit eligibility"),
 rule("wind_pop",["Rending Dash"],["wind_blades","hit"],"wind_burst","Rending_Dash",caveat="4.1 s cooldown base L20; stored physical pre-mitigation damage, no double scaling"),
 rule("echo",["Echoing Strikes"],["frenzy","ready","hit"],"echo_ready_strike","Echoing_Strikes",caveat="9 s cooldown; needs eligible non-conditional strike; overlap unresolved"),
 rule("eviscerate",["Eviscerate"],["frenzy","hit"],"eviscerate_burst","Eviscerate",caveat="Consumes all; cannot gain charges while using; no kill extensions on boss"),
 rule("cyclone",["Cyclone"],["blood_sand_ready","hit"],"enhanced_cyclone","Cyclone",caveat="35% less attack speed dual wield; each hand separate; enhancement finite"),
 rule("charged",["Charged Slash"],["hit"],"shock","Charged_Slash",caveat="Base slash can shock; readied spin cannot"),
 rule("charged_ready",["Charged Slash"],["ready","hit"],"chain_clear","Charged_Slash",caveat="Projectile overlap not assumed"),
 rule("herald_thunder",["Herald of Thunder"],["shock","kill"],"lightning_clear","Herald_of_Thunder",30,"Non-Herald attack kill; no fresh-boss proc"),
 rule("rain",["Rain of Steel"],["heavy_stun"],"buried_blades","Rain_of_Steel",caveat="Glory threshold, not guaranteed every stun"),
 rule("seething",["Seething Metal"],["buried_blades","ready"],"floating_sword_burst","Seething_Metal",30,"Competes with charging blades; 2 s base liquefy interval, no assumed overlap"),
 rule("charged_blades",["Charged Slash"],["buried_blades","ready"],"blade_lightning","Charged_Slash",caveat="Must actually hit blades with chaining lightning; do not also liquefy same blade"),
)

PAYOFFS = ("bleed_rupture","blood_clear","wind_burst","echo_ready_strike",
           "eviscerate_burst","enhanced_cyclone","chain_clear","lightning_clear",
           "floating_sword_burst","blade_lightning")

def routes(target, initial, rules=R, ancestors=frozenset()):
    """Enumerate minimal rule sets satisfying AND prerequisites, disallow cycles."""
    if target in initial:
        return {frozenset()}
    if target in ancestors:
        return set()
    paths=set()
    for r in rules:
        if r.grants!=target:
            continue
        pools=[routes(n,initial,rules,ancestors|{target}) for n in r.requires]
        for combo in product(*pools):
            paths.add(frozenset({r.id}).union(*combo))
    return {p for p in paths if not any(q < p for q in paths)}

def describe(path, rules=R):
    selected=[r for r in rules if r.id in path]
    return {"rules":sorted(path),
            "components":sorted({c for r in selected for c in r.components}),
            "spirit_base":sum(r.spirit for r in selected),
            "unresolved":[r.caveat for r in selected if r.caveat]}

def scenarios():
    # A conditional fact is an explicit hypothesis, not a free proc. The
    # unconditional baseline contains only landed attack and pack kills.
    for role, base in (("boss",{"hit"}),("map",{"hit","kill"})):
        for name,extra in (("basic",set()),("crit",{"crit_hit"}),
                           ("rage",{"rage"}),("ailment",{"freeze_electrocute_pin"}),
                           ("stun",{"heavy_stun"})):
            yield role,name,base|extra

def wind_bound(physical_hits, dash_more=3.75):
    """Stored-damage-only bound, before mitigation. No new damage scaling.
    Supplied hits are currently live blades, not all hits in a rotation.
    For >10 the replacement policy is unresolved, refuse rather than guess.
    """
    if len(physical_hits)>10 or any(h<0 for h in physical_hits):
        raise ValueError("Need 0..10 live non-negative physical hits")
    return .2*sum(physical_hits)*(1+dash_more)

def eviscerate_hit_bound(charges, quality_extra=0):
    """Initial strikes only, both hands separate. No probability/kill extensions."""
    if charges<1 or quality_extra not in (0,1):
        raise ValueError("need charges and 0 or 1 quality strike")
    return 2*charges*(3+quality_extra)

# Base cost only; supports, reduced reservation, granted gems and final
# attribute requirements need a separate validation pass.
SPIRIT = {"Seething Metal":30,"Herald of Blood":30,"Herald of Thunder":30,
          "Combat Frenzy":30,"Wind Dancer":30,"Eternal Rage":100}
ALL_SETS={"Eternal Rage"}
SUPPORT_LINKS = (
    {"support":"Charge Profusion II","skill":"Sniper's Mark","source":"Charge_Profusion_II",
     "effect":"30% chance of one extra same-type charge; 15% random charge; 1.2 cost multiplier",
     "guard":"charge generator; don't count random charge as Frenzy"},
    {"support":"Heightened Charges","skill":"Eviscerate","source":"Heightened_Charges",
     "effect":"25% chance to double benefits of charge consumption",
     "guard":"not unconditional double; verify strike count and quality interaction"},
    {"support":"Cooldown Recovery II","skill":"Seething Metal","source":"Seething_Metal",
     "effect":"cooldown recovery also scales liquefy frequency",
     "guard":"only with buried blade supply, not a free source of blades"},
    {"support":"Multishot II","skill":"Seething Metal","source":"Seething_Metal",
     "effect":"projectile count modifiers convert to 50% surpassing chance for extra floating sword",
     "guard":"not ordinary extra-projectile multiplier; capacity enforced"},
)
def spirit_loadouts(required, budget):
    """Enumerate base-reservation subsets; not yet set-switch or gear legal."""
    if not set(required)<=SPIRIT.keys():
        raise ValueError("unverified reservation")
    optional=sorted(SPIRIT.keys()-set(required))
    return [{"gems":sorted(set(required)|set(p)), "spirit":sum(SPIRIT[g] for g in set(required)|set(p))}
            for k in range(len(optional)+1) for p in combinations(optional,k)
            if sum(SPIRIT[g] for g in set(required)|set(p))<=budget]

def valid_spirit_sets(sets,budgets):
    if not sets or len(sets)!=len(budgets): return False
    if any(not set(s)<=SPIRIT.keys() for s in sets): return False
    if any(any(g in s for s in sets) and not all(g in s for s in sets) for g in ALL_SETS):return False
    return all(sum(SPIRIT[g] for g in set(s))<=b for s,b in zip(sets,budgets))


def inventory():
    ix=json.loads((ROOT/"index.json").read_text())
    cat=json.loads((ROOT/"dev12_weapon_catalog.json").read_text())
    meta={x["id"]:x for x in cat["skills"]}
    ids={x["id"]:x for x in ix["skills"]}
    gems=[g for g in ix["gems"] if g["tier"]>0 and g["gemType"]!="Support"]
    sup=[g for g in ix["gems"] if g["tier"]>0 and g["gemType"]=="Support"]
    sword_gems=[]
    for g in gems:
        s=ids.get(g["effect"])
        if not s: continue
        w=meta.get(s["id"],{}).get("weapon_types")
        if w is None or "One Hand Sword" not in w or s["hidden"]:continue
        sword_gems.append({"name":g["name"],"effect":g["effect"],"weapon_types":w,
          "dual_only":"DualWieldOnly" in s["types"],
          "persistent":"HasReservation" in s["types"],
          "support_tag_candidates":[t["name"] for t in sup if t["effect"] in ids and screen.compatible(s,ids[t["effect"]])]})
    bases=[b["name"] for b in cat["bases"] if b["type"]=="One Hand Sword" and not b["hidden"]]
    all_asc=[{"class":a["class"],"name":a["name"],"dynamic_nodes":a["excluded_dynamic_nodes"]} for a in json.loads((ROOT/"ascendancy_routes.json").read_text())]
    return {"explicit_1h_sword_compatible_gems":sword_gems,"nonhidden_1h_bases":bases,
            "all_ascendancies_unranked":all_asc,
            "warning":"Literal sword weapon compatibility includes generic martial skills; tag pairs not final links. Utility without weaponTypes and item-granted/tier0 entries require additional audit."}

def run():
    from dataclasses import asdict
    inv=inventory()
    out=[]
    for role,variant,initial in scenarios():
        for p in PAYOFFS:
            for path in sorted(routes(p,initial),key=lambda p:(len(p),sorted(p))):
                row=describe(path)
                out.append({"role":role,"condition":variant,"payoff":p,**row,
                            "status":"structural hypothesis; resources, set legality, supports, gear, DPS not solved"})
    d={"scope":"dual 1H sword search seed; current guide/database descriptions need patch/game validation",
       "rules":[{**asdict(r),"source":"https://poe2db.tw/us/"+r.source} for r in R],
       "inventory":inv,"routes":out,
       "support_mechanism_seeds":SUPPORT_LINKS,
       "spirit_base_cost":SPIRIT,"spirit_required_all_sets":sorted(ALL_SETS),
       "spirit_examples":{str(b):{g:len(spirit_loadouts([g],b)) for g in SPIRIT} for b in (100,130,160,190)},
       "conditional_examples":{"wind_10_live_equal_100_physical_hits":wind_bound([100]*10),
                               "eviscerate_3_charges_20_quality_individual_base_hits":eviscerate_hit_bound(3,1)}}
    (ROOT/"dual_sword_graph_DEV0.19.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("Rules",len(R),"payoffs",len(PAYOFFS),"scenario paths",len(out))
    print("Explicit sword-compatible gems",len(inv["explicit_1h_sword_compatible_gems"]),
        "bases",len(inv["nonhidden_1h_bases"]),"ascendancies",len(inv["all_ascendancies_unranked"]),
        "tag links",sum(len(g["support_tag_candidates"]) for g in inv["explicit_1h_sword_compatible_gems"]))
    print("Unique payoff-path sets",len({(r["payoff"],tuple(r["rules"])) for r in out}))
    print("Wind example",d["conditional_examples"])

if __name__=="__main__":run()
