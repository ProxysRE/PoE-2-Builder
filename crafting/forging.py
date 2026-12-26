"""Conquerors 1.0 Forgemarks: target unwanted affixes, replace on same side,
then lock the newly rolled results. Single atomic bench operation models
all marks applied together. Draw order for multiple marks is a scenario.
"""
from collections import defaultdict
from .engine import Affix, InvalidOperation, UnknownWeights, DEFENCE_CLASSES, WEAPON_CLASSES, JEWEL_CLASSES

FAMILIES=(
    ({"rings","amulets"},("Vermilion Gold","Auric Gold","Eternal Gold","Sanguar Oil")),
    (WEAPON_CLASSES|{"quivers"},("Crimson Iron","Sanguine Iron","Sovereign Iron","Sanguar Resin")),
    (DEFENCE_CLASSES|{"belts"},("Scarlet Hide","Incurable Hide","Undying Hide","Sanguar Thread")),
)
FLOORS={name:floor for _,names in FAMILIES for name,floor in zip(names[:3],(0,35,50))}
FLOORS["Raw Bloodstone"]=0
BLOOD="Bloodvial of Rithva"
BLOODS={BLOOD:{"rings","amulets"},"Bloodvial of Komaki":WEAPON_CLASSES|{"quivers"},"Bloodvial of Eldra":DEFENCE_CLASSES,"Bloodvial of Sevira":{"amulets","belts"}}
UPGRADE="Sanguar Oil"
UPGRADES={names[3] for _,names in FAMILIES}
LOWER={names[0] for _,names in FAMILIES}

def applicable_materials(kind):
    return {name for classes,names in FAMILIES if kind in classes for name in names}|{name for name,classes in BLOODS.items() if kind in classes}|({"Raw Bloodstone"} if kind in JEWEL_CLASSES else set())

def prepare(engine,item,marks):
    engine.validate(item)
    if item.corrupted or item.rarity!="rare" or not marks or any(a.fractured for a in item.affixes):
        raise InvalidOperation("marking requires uncorrupted rare without fractures")
    if len({k for k,_ in marks})!=len(marks): raise InvalidOperation("duplicate mark")
    byid={a.id:a for a in item.affixes}
    if sum(material in BLOODS for _,material in marks)>1: raise InvalidOperation("only one Bloodmark")
    pending=[]; state=item
    for k,material in marks:
        if k not in byid or material not in applicable_materials(engine.cat.kind): raise InvalidOperation("unknown mark/affix")
        a=byid[k]; m=engine.cat.mods[k]; side=m["side"]
        # Special/crafted/desecrated mark applicability requires in-game verification.
        if a.origin!="natural": raise InvalidOperation("only ordinary mod marks modeled")
        if material in BLOODS and (side!="suffix" or item.ilvl<65): raise InvalidOperation("Bloodmark requires suffix")
        if material in LOWER and item.ilvl>64: raise InvalidOperation("Vermilion Gold maximum item level 64")
        if material in FLOORS and item.ilvl<FLOORS[material]: raise InvalidOperation("item level below mark minimum")
        if material in UPGRADES and item.ilvl>35: raise InvalidOperation("upgrading mark max ilvl35")
        pending.append((k,side,material))
        state=engine.remove(state,a)
    return state,pending

def outcomes(engine,state,pending):
    k,side,mat=pending
    if mat in BLOODS:
        # Bloodforged pool is known; relative probabilities are not.
        raise UnknownWeights(mat+" outcome weights not established; use observed_blood_reforge")
    if mat in UPGRADES:
        m=engine.cat.mods[k]
        tiers=[x for x in engine.cat.natural if engine.cat.allowed(state.base,x) and engine.cat.mods[x]["groups"]==m["groups"] and engine.cat.mods[x].get("type")==m.get("type") and engine.cat.mods[x]["side"]==side and engine.cat.mods[x]["level"]>m["level"]]
        if not tiers: raise InvalidOperation("no higher tier")
        nxt=min(tiers,key=lambda x:engine.cat.mods[x]["level"])
        # Upgrade may exceed item level; do not model that uncertain case.
        if engine.cat.mods[nxt]["level"]>state.ilvl: raise InvalidOperation("upgraded tier above ilvl not verified")
        return [(engine.add(state,Affix(nxt,"natural",True)),1.)]
    return [(engine.add(state,Affix(x,"natural",True)),p)
            for x,p in engine.add_distribution(state,side,FLOORS[mat])]

def exact_reforge(engine,item,marks,state_cap=50000):
    state,pending=prepare(engine,item,marks)
    d={state:1.}
    for pen in pending:
        nxt=defaultdict(float)
        for t,p in d.items():
            for new,q in outcomes(engine,t,pen):
                nxt[new]+=p*q
                if len(nxt)>state_cap: raise OverflowError("reforge state cap; use draw_reforge")
        d=dict(nxt)
    return d

def draw_reforge(engine,item,marks,rng):
    state,pending=prepare(engine,item,marks)
    for pen in pending:
        d=outcomes(engine,state,pen)
        state=rng.choices([x for x,p in d],weights=[p for x,p in d],k=1)[0]
    return state

def blood_pool(engine,item=None):
    return tuple(k for k,m in engine.cat.mods.items() if m["domain"]=="conquerors" and m["side"]=="suffix" and (item is None or engine.cat.allowed(item.base,k)))

def observed_blood_reforge(engine,item,affix_id,observed_id):
    """Conditional outcome after observing Bloodvial result. Not a probability."""
    s,_=prepare(engine,item,((affix_id,BLOOD),))
    if observed_id not in blood_pool(engine,s) or engine.cat.mods[observed_id]["level"]>s.ilvl:
        raise InvalidOperation("unknown Bloodforged result/ilvl")
    return engine.add(s,Affix(observed_id,"special",True))
