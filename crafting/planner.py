"""Reproducible comparison of crafting policies, including every failed attempt.
Prices and assumptions are inputs; output is not a market quotation."""
from __future__ import annotations
from dataclasses import dataclass
from math import sqrt
import random
from .engine import Engine, Catalog, Item, Affix, Operation, WeightProfile, InvalidOperation

@dataclass(frozen=True)
class Requirement:
    ids: frozenset[str]
    def reached(self,item):
        return any(a.id in self.ids for a in item.affixes)

@dataclass(frozen=True)
class Goal:
    requirements: tuple[Requirement,...]
    def reached(self,item):
        return all(r.reached(item) for r in self.requirements)

@dataclass(frozen=True)
class Step:
    op: Operation
    price_key: str
    require: Requirement | None = None

@dataclass(frozen=True)
class Policy:
    name: str
    start: Item
    base_price_key: str
    steps: tuple[Step,...]

def quantile(xs,p):
    xs=sorted(xs)
    return xs[min(len(xs)-1,int(p*(len(xs)-1)))]

def simulate(engine,policy,goal,prices,n=10000,seed=1,budget=None):
    if n<1 or any(v<0 for v in prices.values()): raise ValueError("invalid trial count/prices")
    if budget is not None and budget<0: raise ValueError("negative budget")
    rng=random.Random(seed)
    successes=[]; failures=[]; stops={}; all_cost=[]
    for _ in range(n):
        state=policy.start
        cost=prices[policy.base_price_key]
        for i,step in enumerate(policy.steps):
            # A rejected/unavailable operation does not consume currency.
            try: state=engine.draw(state,step.op,rng)
            except InvalidOperation:
                stops[f"illegal:{i}"]=stops.get(f"illegal:{i}",0)+1
                break
            cost+=prices[step.price_key]
            if step.require and not step.require.reached(state):
                stops[f"miss:{i}"]=stops.get(f"miss:{i}",0)+1
                break
            if goal.reached(state): break
        if goal.reached(state): successes.append(cost)
        else: failures.append(cost)
        all_cost.append(cost)
    p=len(successes)/n; z=1.96; denom=1+z*z/n
    mid=(p+z*z/(2*n))/denom
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/denom
    result={"policy":policy.name,"trials":n,"successes":len(successes),"success_probability":p,
            "wilson95":[max(0,mid-half),min(1,mid+half)],"mean_attempt_cost":sum(all_cost)/n,
            "mean_cost_per_success":sum(all_cost)/len(successes) if successes else None,"stops":stops}
    if p:
        # Bootstrap from empirically observed successful/failed attempts, geometric restart.
        # Avoid unbounded loops for extremely rare outcomes by inverse geometric sampling.
        import math
        totals=[]
        r=random.Random(seed+1)
        for _ in range(5000):
            count=0 if p==1 else int(math.log1p(-r.random())/math.log1p(-p))
            # For very rare events use the mean for the tail beyond 10000 samples.
            draws=min(count,10000)
            total=r.choice(successes)+sum(r.choice(failures) for _ in range(draws))
            if count>draws: total+=(count-draws)*sum(failures)/len(failures)
            totals.append(total)
        result.update(median=quantile(totals,.5),p90=quantile(totals,.9),budget=budget,
                      budget_success=sum(t<=budget for t in totals)/len(totals) if budget is not None else None,
                      restart_model="no salvage or resale; iid restart; bootstrap empirical attempt outcomes")
    return result

def exact_policy(engine,policy,goal,prices,max_states=50000):
    """Enumerate short policies; abort rather than silently prune probability mass."""
    active={(policy.start,prices[policy.base_price_key]):1.0}
    success=0.; expected=0.; peak=1
    for step in policy.steps:
        next_states={}
        for (state,cost),p in active.items():
            if goal.reached(state):
                success+=p; expected+=p*cost; continue
            try: transitions=engine.exact(state,step.op)
            except InvalidOperation:
                expected+=p*cost; continue
            newcost=cost+prices[step.price_key]
            for nxt,q in transitions.items():
                mass=p*q
                if goal.reached(nxt):
                    success+=mass; expected+=mass*newcost
                elif step.require and not step.require.reached(nxt):
                    expected+=mass*newcost
                else:
                    key=(nxt,newcost)
                    next_states[key]=next_states.get(key,0.)+mass
                    if len(next_states)>max_states: raise OverflowError("exact state cap; use simulation")
        active=next_states; peak=max(peak,len(active))
    for (state,cost),p in active.items():
        expected+=p*cost
        if goal.reached(state): success+=p
    return {"success_probability":success,"mean_attempt_cost":expected,
            "mean_cost_per_success":expected/success if success else None,"peak_states":peak}

def example(n=10000):
    c=Catalog()
    cold=Requirement(frozenset({"AddedColdDamage8","AddedColdDamage9"}))
    fire=Requirement(frozenset({"FireResist6","FireResist7","FireResist8"}))
    allres=Requirement(frozenset({"AllResistances4","AllResistances5"}))
    goal=Goal((cold,fire,allres))
    base=c.make("Sapphire Ring",82)
    essence=Step(Operation("essence",force="Greater Essence of Insulation"),"essence",fire)
    final=Step(Operation("exalt","perfect",side="suffix"),"perfect_exalt_plus_omen",allres)
    policies=[
        Policy("roll cold / essence / directed exalt",base,"base",
               (Step(Operation("transmute","perfect"),"perfect_transmute",cold),essence,final)),
        Policy("buy preselected cold / essence / directed exalt",
               c.make("Sapphire Ring",82,"magic",(Affix("AddedColdDamage8"),)),"magic_cold",(essence,final)),
        Policy("buy all res / essence / directed prefix exalt",
               c.make("Sapphire Ring",82,"magic",(Affix("AllResistances4"),)),"magic_allres",
               (essence,Step(Operation("exalt","perfect",side="prefix"),"perfect_exalt_plus_omen",cold))),
        Policy("buy cold / essence / ordinary perfect exalt",
               c.make("Sapphire Ring",82,"magic",(Affix("AddedColdDamage8"),)),"magic_cold",
               (essence,Step(Operation("exalt","perfect"),"perfect_exalt",allres))),
    ]
    prices={"base":1.0,"perfect_transmute":2.0,"magic_cold":15.0,"magic_allres":8.0,
            "essence":3.0,"perfect_exalt_plus_omen":10.0,"perfect_exalt":5.0}
    out=[]
    for side in ("weighted","equal"):
        for missing in (250.,1000.,2000.):
            eng=Engine(c,WeightProfile(missing,side))
            rows=[dict(simulate(eng,p,goal,prices,n,1234,budget=300),exact=exact_policy(eng,p,goal,prices)) for p in policies]
            out.append({"side_model":side,"missing_weight_scenario":missing,
                        "policies":sorted(rows,key=lambda x:x["exact"]["mean_cost_per_success"] or float("inf"))})
    return {"warning":"Illustrative input prices, not trade quotes. Community weights are estimates; side model and missing weights are assumptions. Targets are tiers, not exact numeric rolls.",
            "price_unit":"hypothetical exalt equivalents","prices":prices,"scenarios":out}
