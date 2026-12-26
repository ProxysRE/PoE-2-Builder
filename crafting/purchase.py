"""Compare quoted entry states and ready-made items; no synthetic market prices."""
from dataclasses import dataclass
from math import isfinite
from .economics import EconomicPlanner, QuoteAction
from .engine import UnknownWeights, Item
from .planner import exact_policy, Policy

@dataclass(frozen=True)
class Offer:
    label:str
    item:Item
    price:float
    source:str
    observed_at:str
    salvage:float=0.
    # Fixed recipes allow a cheap white start without exploding a DP tree.
    recipe:Policy|None=None

def compare_offers(engine,goal,offers,actions,horizon,protect=(),recipe_prices=None,state_cap=100000):
    """Rank repeat policies plus direct purchase. Each quoted start is assumed
    repeatably available at its given price; one-off trade stock not modeled."""
    if not isinstance(horizon,int) or horizon<0: raise ValueError("invalid horizon")
    if any(not isfinite(p) or p<0 for p in (recipe_prices or {}).values()): raise ValueError("invalid recipe price")
    actions=tuple(actions)
    rows=[]
    offers=tuple(offers)
    if len({o.label for o in offers})!=len(offers): raise ValueError("duplicate offer labels")
    for o in offers:
        engine.validate(o.item)
        if not o.label or not o.source or not o.observed_at or not isfinite(o.price) or o.price<=0 or not 0<=o.salvage<o.price:
            raise ValueError("invalid offer or missing provenance")
        row={"label":o.label,"purchase_price":o.price,"source":o.source,"observed_at":o.observed_at,"assumed_failed_resale":o.salvage}
        if not all(r.reached(o.item) for r in protect):
            row.update(reachable=False,reason="starting item lacks protected requirement")
        elif goal.reached(o.item):
            row.update(reachable=True,success_per_attempt=1.,net_cost_per_success=o.price,net_attempt_cost=o.price,first_action="buy finished",method="direct purchase")
        elif o.recipe is not None:
            if o.recipe.start!=o.item or o.salvage or protect:
                raise ValueError("fixed recipe requires matching start, zero salvage and no hard protection")
            try:
                v=exact_policy(engine,o.recipe,goal,{**(recipe_prices or {}),o.recipe.base_price_key:o.price},max_states=state_cap)
                row.update(reachable=bool(v["success_probability"]),success_per_attempt=v["success_probability"],net_cost_per_success=v["mean_cost_per_success"],net_attempt_cost=v["mean_attempt_cost"],first_action=o.recipe.steps[0].op.kind if o.recipe.steps else None,method="fixed recipe")
            except (UnknownWeights,OverflowError,KeyError) as exc: row.update(reachable=None,reason=str(exc))
        else:
            try:
                solver=EconomicPlanner(engine,goal,actions,o.price,lambda _:o.salvage,protect,state_cap)
                row.update(solver.optimize(o.item,horizon),method="adaptive craft")
                finished=[x.price for x in offers if goal.reached(x.item) and all(r.reached(x.item) for r in protect)]
                if finished:
                    reward=min(finished)
                    v=solver.evaluate(o.item,horizon,reward)
                    ceiling=reward*v.probability-v.net_cost
                    row.update(max_base_price_vs_finished=ceiling if v.probability>0 else None,finished_price_reference=reward)
            except (UnknownWeights,OverflowError) as exc: row.update(reachable=None,reason=str(exc))
        rows.append(row)
    viable=sorted((r for r in rows if r.get("reachable")),key=lambda r:r["net_cost_per_success"])
    # Cost and per-attempt success are distinct: a cheap but volatile craft
    # should never be presented as a strict improvement over a safer option.
    frontier=[a["label"] for a in viable if not any(
        b["net_cost_per_success"]<=a["net_cost_per_success"] and b["success_per_attempt"]>=a["success_per_attempt"] and
        (b["net_cost_per_success"]<a["net_cost_per_success"] or b["success_per_attempt"]>a["success_per_attempt"])
        for b in viable)]
    return {"ranked":viable,"other":[r for r in rows if not r.get("reachable")],"frontier":frontier,
            "best":viable[0]["label"] if viable else None,"scope":"quoted starts; input-action/horizon limited; iid repurchase; no stock or budget guarantees"}

def example():
    from .engine import Catalog,Engine,WeightProfile,Affix,Operation
    from .planner import Goal,Requirement,Step
    c=Catalog(); e=Engine(c,WeightProfile(1000))
    cold=Requirement(frozenset({"AddedColdDamage8","AddedColdDamage9"}))
    fire=Requirement(frozenset({"FireResist6","FireResist7","FireResist8"}))
    allres=Requirement(frozenset({"AllResistances4","AllResistances5"}))
    goal=Goal((cold,fire,allres))
    def item(r,*ids):return c.make("Sapphire Ring",82,r,tuple(Affix(k) for k in ids))
    white=item("normal")
    magic=item("magic","AddedColdDamage8","AllResistances5")
    rare=item("rare","AddedColdDamage8","FireResist6")
    done=item("rare","AddedColdDamage8","FireResist6","AllResistances5")
    essence=Operation("essence",force="Greater Essence of Insulation")
    exalt=Operation("exalt","perfect",side="suffix")
    recipe=Policy("white",white,"base",(Step(Operation("transmute","perfect"),"transmute",cold),Step(essence,"essence",fire),Step(exalt,"exalt",allres)))
    def offer(label,i,price,recipe=None):return Offer(label,i,price,"illustrative input only","not a market quote",recipe=recipe)
    actions=(QuoteAction("Greater Essence of Insulation",essence,3.),QuoteAction("Perfect Exalted + suffix omen",exalt,5.))
    return compare_offers(e,goal,[offer("white",white,1.,recipe),offer("magic cold + allres",magic,12.),offer("rare cold + fire",rare,6.),offer("finished",done,25.)],actions,1,recipe_prices={"transmute":2.,"essence":3.,"exalt":5.})
