#!/usr/bin/env python3
"""PoE2 1.0 structural screening. Not a DPS calculator.
Uses the postfix type-expression semantics verified in PoB v0.26.0 CalcTools.lua.
"""
from pathlib import Path
import csv, json, collections, argparse

ROOT = Path(__file__).resolve().parent
WEIGHTS = {"boss": 60, "clear": 60, "availability": 25, "comfort": 25, "defence": 20}

def weighted_score(scores):
    """Scores must be comparable, externally calibrated 0..1, never fabricated."""
    if set(scores) != set(WEIGHTS) or any(not 0 <= v <= 1 for v in scores.values()):
        raise ValueError("Need five measured/calibrated scores in [0,1]")
    return sum(scores[k] * w for k,w in WEIGHTS.items())/sum(WEIGHTS.values())

def expression_matches(expression, skill_types, minion_types=()):
    """PoB expression evaluation: postfix AND/OR/NOT; remaining stack ORed."""
    available = set(skill_types) | set(minion_types)
    stack = []
    for token in expression:
        if token == "NOT":
            if not stack: raise ValueError(expression)
            stack[-1] = not stack[-1]
        elif token in ("AND", "OR"):
            if len(stack) < 2: raise ValueError(expression)
            b, a = stack.pop(), stack.pop()
            stack.append(a and b if token == "AND" else a or b)
        else:
            stack.append(token in available)
    return any(stack)

def compatible(active, support):
    """Direct gem pair, initial actor/skill types only. Not a final socket validation.
    Added/removed skill types, altered stat sets, support families, item/actor-specific
    constraints and actual availability must be checked during subsequent search.
    """
    if active["cannotSupport"] or active["support"] or not support["support"]:
        return False
    if support["fromItem"] and active["fromItem"]:
        return False
    types = active["types"]
    minions = [] if support["ignoreMinions"] else active["minionTypes"]
    return not expression_matches(support["exclude"], types) and (
        not support["require"] or expression_matches(support["require"], types, minions))

def load():
    with (ROOT / "index.json").open() as f: return json.load(f)

def run():
    data = load()
    ids = {s["id"]: s for s in data["skills"]}
    # Tier > 0 is only a provisional filter for standalone gems; not proof of
    # league availability. Tier 0 effects remain indexed for later research.
    active = [g for g in data["gems"] if g["tier"] > 0 and g["gemType"] != "Support"]
    support = [g for g in data["gems"] if g["tier"] > 0 and g["gemType"] == "Support"]
    pairs = 0
    fields = ["skill", "skill_id", "support", "support_id", "family"]
    with (ROOT / "direct_pairs.csv").open("w", newline="", encoding="utf-8") as file:
        out = csv.writer(file); out.writerow(fields)
        for a in active:
            for s in support:
                if compatible(ids[a["effect"]], ids[s["effect"]]):
                    pairs += 1
                    out.writerow([a["name"], a["id"], s["name"], s["id"], s["family"]])
    # Additional effects are not assumed equippable. Search indicators are not DPS.
    candidates = []
    for a in active:
        s = ids[a["effect"]]
        mechanics = set(s["mechanics"])
        if mechanics.intersection({"multi_hit","trigger","scaling","chain","proxy"}):
            candidates.append({"name":a["name"],"effect":a["effect"],"mechanics":sorted(mechanics),"tier":a["tier"]})
    candidates.sort(key=lambda c:(c["name"],c["effect"]))
    (ROOT/"mechanic_watchlist.json").write_text(json.dumps(candidates,indent=2,ensure_ascii=False),encoding="utf-8")
    result={"standalone_active_entries":len(active),"standalone_support_entries":len(support),
            "pairs_screened":len(active)*len(support),"direct_tag_compatible_pairs":pairs,
            "mechanics_watchlist_entries":len(candidates),"tier0_active_entries":sum(g["tier"]==0 and g["gemType"]!="Support" for g in data["gems"]),
            "scope":"structural compatibility only; no DPS, no full-build rank, no league availability confirmation"}
    (ROOT/"screen_results.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))

if __name__=="__main__": run()
