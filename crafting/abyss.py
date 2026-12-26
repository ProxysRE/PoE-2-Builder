"""Reveal analysis. The game has not disclosed the reveal odds.
Explicit scenario weights and redraw rules must be supplied by the caller.
No random-removal probabilities are inferred from observed removal.
"""
from math import isfinite
from .engine import InvalidOperation, UnknownWeights, DEFENCE_CLASSES, WEAPON_CLASSES, JEWEL_CLASSES

OMENS={"Omen of the Liege":"Amanamu","Omen of the Blackblooded":"Kurgal","Omen of the Sovereign":"Ulaman"}
BONES={"Gnawed Collarbone":(64,0),"Preserved Collarbone":(100,0),"Ancient Collarbone":(100,40),"Gnawed Rib":(64,0),"Preserved Rib":(100,0),"Ancient Rib":(100,40),"Gnawed Jawbone":(64,0),"Preserved Jawbone":(100,0),"Ancient Jawbone":(100,40),"Preserved Cranium":(100,0)}

def reveal_pool(e,item,side,bone,omen=None,removed=None):
    """Eligible modifiers conditional on actual selected side / removed mod.
    Faction omen restricts pool to specified faction, if possible (scenario).
    """
    e.validate(item)
    if item.corrupted or item.rarity!="rare": raise InvalidOperation("requires uncorrupted rare")
    if bone not in BONES: raise UnknownWeights("otherworldly/unknown bone not modeled")
    bone_kind="Cranium" if e.cat.kind in JEWEL_CLASSES else "Rib" if e.cat.kind in DEFENCE_CLASSES else "Jawbone" if e.cat.kind in WEAPON_CLASSES or e.cat.kind=="quivers" else "Collarbone"
    if not bone.endswith(bone_kind):raise InvalidOperation("bone incompatible with equipment class")
    if side not in ("prefix","suffix") or (omen is not None and omen not in OMENS):
        raise InvalidOperation("invalid reveal parameters")
    if omen and e.cat.kind not in (WEAPON_CLASSES|{"quivers","rings","amulets","belts"}):
        raise InvalidOperation("faction omen only for weapon or jewellery")
    cap,floor=BONES[bone]
    if item.ilvl>cap or item.ilvl<floor: raise InvalidOperation("bone item level restriction")
    existing=[a for a in item.affixes if a.origin=="desecrated"]
    if existing: raise InvalidOperation("already desecrated")
    # Match natural eligibility incl minimum-modifier-level fallback.
    state=item
    marks=[a for a in item.affixes if a.id.startswith("Crafted:AbyssMark:")]
    if marks:
        if removed is not None: raise InvalidOperation("Mark replaces itself")
        state=e.remove(item,marks[0])
    elif removed is not None:
        candidates=[a for a in item.affixes if a.id==removed and not a.fractured]
        if len(candidates)!=1: raise InvalidOperation("invalid removal")
        state=e.remove(item,candidates[0])
    ordinary=e.eligible(state,side,floor)
    named=[k for k,m in e.cat.mods.items() if m["domain"]=="desecrated" and m["side"]==side and m["level"]<=item.ilvl]
    ids=[]
    for k in (*ordinary,*named):
        try: e.observed_desecration(item,[k],k,removed)
        except InvalidOperation: continue
        ids.append(k)
    if omen:
        faction=[k for k in ids if OMENS[omen] in k and e.cat.mods[k]["domain"]=="desecrated"]
        if not faction: raise UnknownWeights("faction has no eligible mod; fallback behavior not modeled")
        ids=faction
    if not ids: raise InvalidOperation("no eligible reveal option")
    return tuple(ids)

def reveal_chance(e,item,goal,side,bone,weights,omen=None,removed=None,draws=3,rule="distinct",reroll=False):
    """Chance of at least one goal-enabling offer under supplied weights.
    rule='iid' or 'distinct' (distinct mod ids, not necessarily different groups).
    Optional Echoes assumes a fresh independent offer set after a miss.
    """
    if rule not in ("iid","distinct") or not isinstance(draws,int) or not 1<=draws<=3:
        raise ValueError("invalid reveal scenario")
    pool=reveal_pool(e,item,side,bone,omen,removed)
    if weights is None or any(k not in weights for k in pool):
        raise UnknownWeights("explicit weights required for every eligible option")
    w={k:float(weights[k]) for k in pool}
    if any(not isfinite(x) or x<=0 for x in w.values()): raise ValueError("invalid reveal weight")
    hit={k for k in pool if goal.reached(e.observed_desecration(item,[k],k,removed))}
    if rule=="iid":
        miss=(sum(w[k] for k in pool if k not in hit)/sum(w.values()))**draws
    else:
        # Only failure branches matter. On the last draw collapse all misses
        # analytically, avoiding O(pool^3) enumeration for three reveals.
        remaining=tuple(k for k in pool if k not in hit)
        def fail(keys,n,total,miss_total):
            if not n:return 1.
            if not total:return 1.
            if n==1:return miss_total/total
            return sum(w[k]/total*fail(tuple(x for x in keys if x!=k),n-1,total-w[k],miss_total-w[k]) for k in keys)
        miss=fail(remaining,min(draws,len(pool)),sum(w.values()),sum(w[k] for k in remaining))
        miss=max(0.,min(1.,miss))
    p=1-miss
    return {"eligible":len(pool),"target_options":sorted(hit),"chance":p,
            "chance_with_echoes":1-miss*miss if reroll else None,
            "reroll_used_probability":miss if reroll else None,
            "scope":"conditional on side/removal, supplied reveal weights and draw rule; independent Echoes redraw scenario, not measured game odds"}
