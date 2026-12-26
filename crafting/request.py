"""Machine-readable inputs for assistant-driven trade and crafting comparisons."""
import json
from pathlib import Path
from .engine import Catalog, Engine, WeightProfile, Affix, Operation
from .planner import Goal, Requirement, Policy, Step
from .purchase import Offer, compare_offers
from .economics import PriceBook, QuoteAction

def run_request(path):
    d=json.loads(Path(path).read_text())
    c=Catalog(); e=Engine(c,WeightProfile(**d.get("weights",{})))
    if d.get("unit")!="Divine Orb": raise ValueError("quote unit must be Divine Orb")
    def req(ids):
        if not ids or not all(k in c.mods for k in ids):raise ValueError("unknown or empty target affix")
        return Requirement(frozenset(ids))
    goal=Goal(tuple(req(ids) for ids in d["goal"]))
    if not goal.requirements: raise ValueError("empty goal")
    protect=tuple(req(ids) for ids in d.get("protect",[]))
    book=None
    if "price_book" in d:
        book=PriceBook(Path(path).parent/d["price_book"],d["league"])
        if book.data.get("realm")!=d["realm"]: raise ValueError("price realm mismatch")
    def operation(v):
        return Operation(**{**v,"marks":tuple(tuple(m) for m in v.get("marks",[]))})
    actions=[]
    for a in d["actions"]:
        if ("price" in a)==("materials" in a): raise ValueError("supply either a price or a material list")
        if "materials" in a and book is None: raise ValueError("material list requires priced book")
        if "price" in a and not a.get("source"):raise ValueError("explicit currency price needs provenance")
        cost=a["price"] if "price" in a else book.cost(a["materials"])
        actions.append(QuoteAction(a["name"],operation(a["operation"]),cost))
    offers=[]
    for a in d["offers"]:
        i=c.make(a["base"],a["ilvl"],a["rarity"],tuple(Affix(**x) if isinstance(x,dict) else Affix(x) for x in a.get("affixes",[])))
        from dataclasses import replace
        i=replace(i,corrupted=a.get("corrupted",False),quality=a.get("quality",0),quality_type=a.get("quality_type"))
        recipe=None
        if "recipe" in a:
            recipe=Policy(a["label"],i,"base",tuple(Step(operation(x["operation"]),x["price_key"],req(x["require"]) if "require" in x else None) for x in a["recipe"]))
        offers.append(Offer(a["label"],i,a["price"],a["source"],a["observed_at"],a.get("salvage",0.),recipe))
    result=compare_offers(e,goal,offers,actions,d["horizon"],protect,d.get("recipe_prices"),d.get("state_cap",100000))
    return {"league":d["league"],"realm":d["realm"],"unit":d["unit"],"weight_profile":d.get("weights",{}),"quote_basis":d.get("quote_basis","caller supplied"),"currency_sources":{a["name"]:a.get("source",a.get("materials")) for a in d["actions"]},"snapshot":book.data.get("retrieved_on") if book else None,**result}
