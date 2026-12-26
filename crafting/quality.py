"""Projected explicit mod ranges after jewellery quality and Sovereign Alloy.
No invented price per catalyst or game rounding: quality is supplied as observed amount.
Implicit modifiers require separate tag data and are not scaled here.
"""
from dataclasses import replace
from .engine import Item, Engine, InvalidOperation, DEFENCE_CLASSES, MARTIAL_CLASSES

CATALYSTS={
 "Flesh Catalyst":{"life"}, "Neural Catalyst":{"mana"},
 "Carapace Catalyst":{"defences","armour","evasion","energy_shield"},
 "Uul-Netol's Catalyst":{"physical"}, "Xoph's Catalyst":{"fire"},
 "Tul's Catalyst":{"cold"}, "Esh's Catalyst":{"lightning"},
 "Chayula's Catalyst":{"chaos"}, "Reaver Catalyst":{"attack"},
 "Sibilant Catalyst":{"caster"}, "Skittering Catalyst":{"speed"},
 "Adaptive Catalyst":{"attribute"}, "Necrotic Catalyst":{"minion"},
}

REFINED_CATALYSTS={"Refined "+k:v for k,v in CATALYSTS.items()}

def max_quality(engine:Engine,item:Item):
    base=engine.cat.bases[item.base]
    return 20+sum(s["max"] for s in base["implicit_stats"] if s["id"]=="local_maximum_quality_+")+20*any(a.id=="Crafted:BreachMaxQuality" for a in item.affixes)

def set_observed_quality(engine:Engine,item:Item,catalyst:str,quality:int):
    """Set a known final quality, not an assertion about number of catalysts consumed."""
    engine.validate(item)
    from .jewel_classes import JEWEL_CLASSES
    valid=REFINED_CATALYSTS if engine.cat.kind in JEWEL_CLASSES else CATALYSTS if engine.cat.kind in {"rings","amulets"} else {}
    if item.corrupted or catalyst not in valid or not isinstance(quality,int) or not 0<=quality<=max_quality(engine,item):
        raise InvalidOperation("unsupported quality state")
    return engine.validate(replace(item,quality=quality,quality_type=catalyst if quality else None))

def set_observed_armour_quality(engine:Engine,item:Item,quality:int):
    """Observed or planned ordinary quality; no assumption about scrap count."""
    engine.validate(item)
    if engine.cat.kind not in DEFENCE_CLASSES or item.corrupted or not isinstance(quality,int) or not item.quality<=quality<=max_quality(engine,item):
        raise InvalidOperation("unsupported armour quality application")
    return engine.validate(replace(item,quality=quality,quality_type="armour" if quality else None))

def set_observed_weapon_quality(engine:Engine,item:Item,quality:int):
    """Known final ordinary martial weapon quality; applies only to physical damage."""
    engine.validate(item)
    if engine.cat.kind not in MARTIAL_CLASSES or item.corrupted or not isinstance(quality,int) or not item.quality<=quality<=max_quality(engine,item):
        raise InvalidOperation("unsupported martial quality application")
    return engine.validate(replace(item,quality=quality,quality_type="martial" if quality else None))

def explicit_ranges(engine:Engine,item:Item,stacking="additive"):
    engine.validate(item)
    if stacking not in ("additive","multiplicative"): raise ValueError("sensitivity scenario")
    sovereign=next((a for a in item.affixes if a.id=="Crafted:SovereignResist"),None)
    has_sovereign=sovereign is not None
    sr=dict(sovereign.rolls).get("explicit_resistance_modifier_magnitude_+%") if sovereign else None
    sr_range=(sr/100,sr/100) if sr is not None else (.2,.3)
    tags=(CATALYSTS|REFINED_CATALYSTS).get(item.quality_type,set())
    # Ferocity boosts the opposite side. Catalyst interaction not measured:
    # expose the same additive/multiplicative sensitivity switch as Sovereign.
    ferocity={}
    for a in item.affixes:
        if a.id in ("CraftedJewelPrefixEffect","CraftedJewelSuffixEffect"):
            target="prefix" if a.id=="CraftedJewelPrefixEffect" else "suffix"
            stat=engine.cat.mods[a.id]["stats"][0]
            val=dict(a.rolls).get(stat["id"])
            ferocity[target]=(val/100,val/100) if val is not None else (stat["min"]/100,stat["max"]/100)
    out=[]
    for a in item.affixes:
        m=engine.cat.mods[a.id]
        matched=bool(tags.intersection(m["tags"]))
        q=item.quality/100 if matched else 0
        # Sovereign applies to explicit resistance mods. Combined scaling is unverified;
        # return explicit scenario. These are unrounded mechanical ranges, not exact tooltips.
        r=sr_range if has_sovereign and any("resistance" in t for t in m["tags"]) else (0.,0.)
        f=ferocity.get(m["side"],(0.,0.))
        scale=lambda x,y:(1+q+x+y) if stacking=="additive" else (1+q)*(1+x)*(1+y)
        stats=[]
        for stat in m["stats"]:
            observed=dict(a.rolls).get(stat["id"])
            base=(observed,observed) if observed is not None else (stat["min"],stat["max"])
            v=[x*scale(y,z) for x in base for y in r for z in f]
            stats.append({"id":stat["id"],"min":round(min(v),4),"max":round(max(v),4)})
        out.append({"mod":a.id,"quality_matched":matched,"sovereign_matched":r!=(0.,0.),"ferocity_matched":f!=(0.,0.),"stats":stats})
    return {"quality":item.quality,"quality_type":item.quality_type,"cap":max_quality(engine,item),
            "stacking_scenario":stacking,"rounding":"unrounded; no implicit scaling","modifiers":out}
