"""Release-era single-resistance conversion, not the pre-1.0 all-mod model."""
from .engine import Affix, InvalidOperation, UnknownWeights

TARGETS={"Blazing Flux":"Fire","Chilling Flux":"Cold","Crackling Flux":"Lightning","Void Flux":"Chaos"}
ELEMENTS=("Fire","Cold","Lightning")

def conversion_candidates(e,item,name):
    e.validate(item)
    if item.corrupted or item.rarity not in ("magic","rare") or name not in TARGETS:
        raise InvalidOperation("invalid flux application")
    target=TARGETS[name]
    if any(target+"Resistance" in e.cat.mods[a.id]["groups"] for a in item.affixes):
        raise InvalidOperation("target resistance already exists")
    # Only ordinary single-element resistances are supported. Refuse uncertain
    # hybrid/desecrated/essence interactions rather than ignore possible outcomes.
    eligible=[]
    for a in item.affixes:
        if a.fractured: continue
        m=e.cat.mods[a.id]
        sources=[x for x in ELEMENTS if x!=target and x+"Resist" in a.id]
        groups=" ".join(m["groups"])
        if any(x in groups for x in ELEMENTS) and "Resistance" in groups and (any(x in groups for x in ELEMENTS if x!=target) or "And" in groups):
            if len(sources)!=1 or a.origin!="natural" or not a.id[len(sources[0]+"Resist"):].isdigit():
                raise UnknownWeights("flux interaction with nonordinary resistance not established")
        if sources and a.origin=="natural" and a.id.startswith(sources[0]+"Resist") and a.id[len(sources[0]+"Resist"):].isdigit():
            eligible.append((a,sources[0]))
    if not eligible: raise InvalidOperation("no eligible resistance")
    return eligible

def exact_flux(e,item,name):
    candidates=conversion_candidates(e,item,name)
    target=TARGETS[name]
    if target=="Chaos":
        raise UnknownWeights("Void Flux cross-family tier mapping not verified; use observed_flux")
    out={}
    for a,source in candidates:
        key=target+a.id[len(source):]
        if key not in e.cat.weights or e.cat.mods[key]["level"]>item.ilvl:
            raise UnknownWeights("equivalent tier unavailable at item level")
        t=e.add(e.remove(item,a),Affix(key))
        out[t]=out.get(t,0)+1/len(candidates)
    return out

def observed_flux(e,item,name,removed,result):
    """For observed ordinary conversion, including Void; no assigned tier-roll odds."""
    candidates=conversion_candidates(e,item,name)
    target=TARGETS[name]
    match=[a for a,_ in candidates if a.id==removed]
    if len(match)!=1 or not result.startswith(target+"Resist") or not result[len(target+"Resist"):].isdigit():
        raise InvalidOperation("invalid observed flux")
    return e.add(e.remove(item,match[0]),Affix(result))
