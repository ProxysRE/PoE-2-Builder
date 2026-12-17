"""Partial numeric evaluator for literal PoB 1.0 mode tables, not a PoB replacement.

Sources: v0.26.0 CalcTools.lua getSkillStatValue, CalcActiveSkill.lua level overlay,
CalcOffence.lua base attack source and attackSpeedMultiplier, Data/Misc.lua constants.
Custom statMap, preDamageFunc, baseMods, conversions, hit counts, conditionals,
enemy stats, support mods, item modifiers and exact engine calculations are NOT evaluated.
"""
from pathlib import Path
from collections import defaultdict
import csv, json, math

ROOT=Path(__file__).resolve().parent
BASE_EFFECTIVENESS=3.885209
TYPES=("physical","fire","cold","lightning","chaos")

def read_data():
    rows=[json.loads(line) for line in (ROOT/"numeric_modes.jsonl").read_text().splitlines() if line]
    index=json.loads((ROOT/"index.json").read_text())
    # Preserve duplicates in source files; match PoB Data.lua load order by last row.
    return index, {r["id"]:r for r in rows}

def evaluate(row,mode_id,level,quality=0,alt_quality=False,actor_level=None):
    if str(level) not in row["levels"]:
        raise ValueError(f"{row['id']} has no exact level {level}")
    mode=next(m for m in row["modes"] if m["id"]==mode_id)
    main=row["levels"][str(level)]
    local_level=mode["levels"].get(str(level))
    # PoB merges requested exact-level mode fields into the main level;
    # stat values separately fall back to level 1.
    fields={**main,**(local_level or {})}
    stat_level=local_level or mode["levels"].get("1",{})
    out=defaultdict(float)
    notes=[]
    if local_level is None and mode["levels"]:
        notes.append("mode_level_1_fallback")
    for k,factor,_ in row["quality"]+(row["altQuality"] if alt_quality else []):
        if factor is not None: out[k]+=math.trunc(factor*quality)
        else: notes.append("quality_factor_missing:"+k)
    values=stat_level.get("values",[])
    interpolation=stat_level.get("statInterpolation",[])
    for i,k in enumerate(mode["stats"]):
        v=values[i] if i<len(values) else 1
        method=interpolation[i] if i<len(interpolation) else 1
        if method==3:
            a=actor_level if len(mode["levels"])<5 else stat_level.get("actorLevel")
            if a is None:
                notes.append("unresolved_actor_level:"+k);continue
            effectiveness=BASE_EFFECTIVENESS*mode.get("baseEffectiveness",1)*(1+mode.get("incrementalEffectiveness",0)*(a-1))*(1+mode.get("damageIncrementalEffectiveness",0))**(a-1)
            v=math.floor(effectiveness*v+0.5)
        elif method==2:
            notes.append("unsupported_linear_interpolation:"+k);continue
        elif method not in (0,1):
            notes.append("unsupported_interpolation:"+k);continue
        out[k]+=v
    for pair in mode["constantStats"]:
        if len(pair)>=1: out[pair[0]]+=pair[1] if len(pair)>=2 else 0
    if mode["customMap"]: notes.append("custom_stat_map_not_evaluated")
    if mode["customMods"]: notes.append("custom_base_mods_not_evaluated")
    if mode["customDamage"]: notes.append("custom_damage_function_not_evaluated")
    return {"id":row["id"],"name":row["name"],"mode":mode_id,"label":mode["label"],"level":level,"quality":quality,"fields":fields,"stats":dict(out),"flags":mode["baseFlags"],"notes":notes}

def spell_hit(stats):
    lo=hi=0
    parts={}
    for t in TYPES:
        a,b=stats.get(f"spell_minimum_base_{t}_damage"),stats.get(f"spell_maximum_base_{t}_damage")
        if a is not None and b is not None:
            lo+=a;hi+=b;parts[t]=(a,b)
    return (lo+hi)/2 if parts else None,parts

def weapon_rate_proxy(ev, weapon_aps=1):
    """No enemy, no extra hit counts, no supports; excludes overrides/conditions."""
    f=ev["fields"]
    speed=1+f.get("attackSpeedMultiplier",0)/100
    if speed<=0 or "attackTime" in f: return None
    t=1/(weapon_aps*speed)+f.get("additionalAttackTime",0)/speed
    return min(1/t,1/f["cooldown"]) if f.get("cooldown",0)>0 else 1/t

COMPLEX={"Channel","Sustained","Cooldown","Triggered","InbuiltTrigger","RequiresCharges",
"ConsumesCharges","HasUsageCondition","ComboStacking","PerformsFinalStrike","Minion","Meta",
"Totem","SummonsTotem","Limit","Traps","Hazard","Trap","Rain","Duration","Persistent",
"TriggersOtherSkill","EmpowersOtherSkill","DamageOverTime","Warcry","UsesCorpse",
"ObjectDurability","NoAttackOrCastTime","CreatesGroundEffect","Repeatable","Vaal","ConsumesInfusion","ConsumesRage","ConsumesCoating",
"SkillConsumesShock","SkillConsumesFreeze","SkillConsumesIgnite","SkillConsumesBleeding",
"SkillConsumesPowerChargesOnUse","SkillConsumesFrenzyChargesOnUse","SkillConsumesEnduranceChargesOnUse",
"ConsumesFullyBrokenArmour","SkillConsumesParried","GainsStages","TriggeredByTrap"}

def screen():
    index,rows=read_data(); skills={r["id"]:r for r in index["skills"]}
    evaluated=[];mode_counts=defaultdict(int)
    # Includes all tier>0 standalone active gem modes with exact lvl20 data;
    # special granted skills stay available in number tables for explicit modeling.
    for gem in index["gems"]:
        if gem["tier"]<=0 or gem["gemType"]=="Support":continue
        s=skills[gem["effect"]]; row=rows[gem["effect"]]
        if "20" not in row["levels"]: continue
        for mode in row["modes"]:
            ev=evaluate(row,mode["id"],20)
            f=ev["fields"];st=ev["stats"];flags=ev["flags"]
            if st.get("base_deal_no_damage") or st.get("display_statset_no_hit_damage") or st.get("display_skill_poisons_without_hit"):continue
            if "ground" in (mode["label"] or "").lower():continue
            if "Hit" not in s["types"]:continue
            if flags.get("attack") and f.get("baseMultiplier") is not None:
                rate=weapon_rate_proxy(ev)
                metric=f["baseMultiplier"]*rate if rate else None;kind="nominal_weapon_equiv_per_s_at_1_base_aps"
            elif flags.get("spell"):
                damage,_=spell_hit(st)
                if not damage or not row["castTime"]:continue
                rate=1/row["castTime"]
                if f.get("cooldown",0)>0: rate=min(rate,1/f["cooldown"])
                metric=damage*rate;kind="nominal_spell_coefficient_per_s"
            else:continue
            if metric is None:continue
            caveats=sorted(set(s["types"]) & COMPLEX)
            caveats+=ev["notes"]
            if st.get("base_number_of_projectiles",1)>1:caveats.append("multi_projectile_not_multiplied")
            if st.get("base_skill_show_average_damage_instead_of_dps"):caveats.append("average_damage_only_not_sustained_dps")
            if st.get("display_statset_hide_usage_stats"):caveats.append("secondary_mode_not_independent_action")
            if st.get("supplementary_stat_container_attack_speed_+%_final"):caveats.append("supplementary_speed_not_applied")
            if st.get("never_shock"):caveats.append("cannot_shock")
            if st.get("base_consume_enemy_shock_on_hit"):caveats.append("consumes_enemy_shock")
            if st.get("cannot_gain_power_charges_during_skill"):caveats.append("power_charge_gain_prohibited")
            if f.get("cost",{}).get("ManaPerMinute"):caveats.append("channel_mana")
            evaluated.append({"gem":gem["name"],"id":row["id"],"mode":mode["id"],"label":mode["label"],"kind":kind,
            "nominal_proxy":round(metric,4),"baseMultiplier":f.get("baseMultiplier"),"rate":round(rate,4),
            "castTime":row["castTime"],"mana":f.get("cost",{}).get("Mana"),
            "weapon_types":"|".join(row["weapons"]),"caveats":"|".join(caveats)})
            mode_counts[kind]+=1
    evaluated.sort(key=lambda x:(x["kind"],-x["nominal_proxy"],x["gem"],x["mode"]))
    if evaluated:
        with (ROOT/"raw_mode_screen.csv").open("w",encoding="utf-8",newline="") as file:
            writer=csv.DictWriter(file,fieldnames=list(evaluated[0]));writer.writeheader();writer.writerows(evaluated)
    print(json.dumps({"modes_screened":len(evaluated),"by_metric":dict(mode_counts),"without_listed_caveats":sum(not r["caveats"] for r in evaluated)},indent=2))
    for k in mode_counts:
        print("\n"+k)
        for x in [r for r in evaluated if r["kind"]==k][:15]: print(x["gem"],x["label"],x["nominal_proxy"],x["caveats"])
    return evaluated

if __name__=="__main__":screen()
