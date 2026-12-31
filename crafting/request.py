"""Machine-readable inputs for assistant-driven trade and crafting comparisons."""
import json
from .availability import check_declared, check_action_omens
from pathlib import Path
from .engine import Catalog, Engine, WeightProfile, Affix, Operation
from .planner import Goal, Requirement, Policy, Step
from .purchase import Offer, compare_offers
from .economics import PriceBook, QuoteAction
from .stats import StatRequirement, deficit_requirements

def run_request(path):
    d=json.loads(Path(path).read_text())
    c=Catalog(d.get("item_class","rings")); e=Engine(c,WeightProfile(**d.get("weights",{})),league=d["league"])
    if d.get("unit")!="Divine Orb": raise ValueError("quote unit must be Divine Orb")
    def req(ids):
        if isinstance(ids,dict):return StatRequirement(e,ids["stat"],ids["minimum"],ids.get("mode","guaranteed"))
        if not ids or not all(k in c.mods for k in ids):raise ValueError("unknown or empty target affix")
        return Requirement(frozenset(ids))
    stats=deficit_requirements(e,d.get("other_gear",{}),d.get("character_targets",{}),d.get("stat_mode","guaranteed"))
    goal=Goal((*tuple(req(ids) for ids in d.get("goal",[])),*stats))
    if not goal.requirements: raise ValueError("empty goal")
    protect=tuple(req(ids) for ids in d.get("protect",[]))
    book=None
    if "price_book" in d:
        book=PriceBook(Path(path).parent/d["price_book"],d["league"])
        if book.data.get("realm")!=d["realm"]: raise ValueError("price realm mismatch")
    def operation(v):
        op=Operation(**{**v,"marks":tuple(tuple(m) for m in v.get("marks",[])),"omens":tuple(v.get("omens",[]))})
        e.check_operation_currency(op)
        return op
    actions=[];availability={}
    for a in d["actions"]:
        check_declared([k for k,_ in a.get("materials",[])]+a.get("currencies",[]),d["league"])
        if ("price" in a)==("materials" in a): raise ValueError("supply either a price or a material list")
        if "materials" in a and book is None: raise ValueError("material list requires priced book")
        if "price" in a and not a.get("source"):raise ValueError("explicit currency price needs provenance")
        cost=a["price"] if "price" in a else book.cost(a["materials"])
        op=operation(a["operation"])
        availability[a["name"]]=check_action_omens(op,[k for k,_ in a.get("materials",[])]+a.get("currencies",[]),d["league"])
        actions.append(QuoteAction(a["name"],op,cost))
    offers=[]
    for a in d["offers"]:
        i=c.make(a["base"],a["ilvl"],a["rarity"],tuple(Affix(**{**x,"rolls":tuple(sorted(x.get("rolls",{}).items()))}) if isinstance(x,dict) else Affix(x) for x in a.get("affixes",[])))
        from dataclasses import replace
        i=replace(i,corrupted=a.get("corrupted",False),quality=a.get("quality",0),quality_type=a.get("quality_type"),implicit_rolls=tuple(sorted(a.get("implicit_rolls",{}).items())))
        recipe=None
        if "recipe" in a:
            recipe=Policy(a["label"],i,"base",tuple(Step(operation(x["operation"]),x["price_key"],req(x["require"]) if "require" in x else None) for x in a["recipe"]))
        offers.append(Offer(a["label"],i,a["price"],a["source"],a["observed_at"],a.get("salvage",0.),recipe))
    result=compare_offers(e,goal,offers,actions,d["horizon"],protect,d.get("recipe_prices"),d.get("state_cap",100000))
    return {"item_class":c.kind,"numerical_goal_scope":"raw pre-quality additive contributions or unrounded local defence/weapon sheet including ordinary equipment quality; guaranteed/possible bounds, not within-tier odds","league":d["league"],"realm":d["realm"],"unit":d["unit"],"weight_profile":d.get("weights",{}),"quote_basis":d.get("quote_basis","caller supplied"),"currency_availability":availability,"currency_sources":{a["name"]:a.get("source",a.get("materials")) for a in d["actions"]},"snapshot":book.data.get("retrieved_on") if book else None,**result}
