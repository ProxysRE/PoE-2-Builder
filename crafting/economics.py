"""Finite-attempt economic optimizer with adaptive decisions and repeat/restart.
The target function is expected net expense per completed item, not success chance alone.
Max horizon, state cap, candidate actions, and resale quotes are explicit inputs.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite, isclose
from pathlib import Path
import json
from .availability import require_not_blocked
from .engine import Engine, Item, Operation, InvalidOperation, Catalog, Affix, WeightProfile
from .planner import Goal, Requirement

class MissingPrice(KeyError): pass

class PriceBook:
    def __init__(self,path,league="Conquerors of Wraeclast",overrides=None):
        d=json.loads(Path(path).read_text())
        if d["league"]!=league or d["unit"]!="Divine Orb": raise ValueError("quote league/units mismatch")
        self.data=d; self.overrides=overrides or {}; self.league=league
    def price(self,name):
        require_not_blocked(name,self.league)
        if name in self.overrides: v=self.overrides[name]
        elif name in self.data["quotes"]: v=self.data["quotes"][name]["value"]
        else: raise MissingPrice(name)
        if not isfinite(v) or v<0: raise ValueError("invalid currency price")
        return float(v)
    def cost(self,materials):
        materials=tuple(materials)
        if any(not isinstance(n,int) or isinstance(n,bool) or n<=0 for _,n in materials): raise ValueError("material counts must be positive integers")
        return sum(self.price(k)*n for k,n in materials)

@dataclass(frozen=True)
class QuoteAction:
    name:str
    op:Operation
    cost:float

@dataclass(frozen=True)
class Choice:
    probability:float
    net_cost:float
    action:QuoteAction|None

class EconomicPlanner:
    def __init__(self,engine,goal,actions,base_cost,salvage=None,protect=(),state_cap=100000):
        if not isfinite(base_cost) or base_cost<=0 or any(not isfinite(a.cost) or a.cost<=0 for a in actions):
            raise ValueError("positive price inputs required")
        self.e=engine; self.goal=goal; self.actions=tuple(actions); self.base_cost=float(base_cost)
        self.salvage=salvage or (lambda state:0.)
        self.protect=protect; self.cap=state_cap; self.visited=0
        self.transitions=lru_cache(maxsize=4096)(self._transitions)
    def _sale(self,item):
        s=self.salvage(item)
        # Exclude profitable failed attempts from this ratio solver; those need a trading model.
        if not isfinite(s) or s<0 or s>=self.base_cost: raise ValueError("salvage must be >=0 and < purchase cost")
        return s
    def _transitions(self,item,action):
        try: d=self.e.exact(item,action.op)
        except InvalidOperation: return ()
        if not isclose(sum(d.values()),1,rel_tol=0,abs_tol=1e-8): raise RuntimeError("invalid probability mass")
        if any(not all(r.reached(t) for r in self.protect) for t,p in d.items() if p>0): return ()
        return tuple(d.items())
    def evaluate(self,start,horizon,reward):
        self.visited=0
        @lru_cache(maxsize=None)
        def solve(item,steps):
            self.visited+=1
            if self.visited>self.cap: raise OverflowError("economic solver state limit")
            if self.goal.reached(item): return Choice(1.,0.,None)
            best=Choice(0.,-self._sale(item),None)
            if steps:
                for a in self.actions:
                    d=self.transitions(item,a)
                    if not d: continue
                    p=0.; cost=a.cost
                    for n,q in d:
                        v=solve(n,steps-1); p+=q*v.probability; cost+=q*v.net_cost
                    if reward*p-cost > reward*best.probability-best.net_cost+1e-12:
                        best=Choice(p,cost,a)
            return best
        value=solve(start,horizon)
        solve.cache_clear()
        return value
    def optimize(self,start,horizon,iterations=24):
        self.e.validate(start)
        if not isinstance(horizon,int) or horizon<0: raise ValueError("invalid horizon")
        if not all(r.reached(start) for r in self.protect): raise ValueError("protected modifier missing")
        # Dinkelbach-like root search on reward*P - (purchase + net expense).
        # Each candidate policy has positive expected net attempt cost by salvage constraint.
        lo=0.; hi=max(1.,self.base_cost)
        v=None
        for _ in range(40):
            v=self.evaluate(start,horizon,hi)
            if hi*v.probability>=self.base_cost+v.net_cost: break
            hi*=2
        else: return {"reachable":False,"reason":"no positive-success policy found within reward bound"}
        for _ in range(iterations):
            mid=(lo+hi)/2
            q=self.evaluate(start,horizon,mid)
            if mid*q.probability>=self.base_cost+q.net_cost: hi=mid; v=q
            else: lo=mid
        v=self.evaluate(start,horizon,hi)
        return {"reachable":True,"success_per_attempt":v.probability,
                "net_attempt_cost":self.base_cost+v.net_cost,
                "net_cost_per_success":(self.base_cost+v.net_cost)/v.probability,
                "lower_bound":lo,"upper_bound":hi,
                "first_action":v.action.name if v.action else None,
                "states_last_eval":self.visited,"horizon":horizon,
                "scope":"conditional on candidate actions, finite attempt horizon, repeat from same quoted base, no sale of finished target"}

def market_example():
    c=Catalog(); e=Engine(c,WeightProfile(1000))
    book=PriceBook(Path(__file__).parent/"data"/"prices_cow_2026-12-25.json")
    s=c.make("Sapphire Ring",82,"rare",(Affix("AddedColdDamage8"),Affix("FireResist6"),Affix("Dexterity8"),Affix("LifeRegeneration1")))
    target=Requirement(frozenset({"AllResistances4","AllResistances5"}))
    protect=tuple(Requirement(frozenset({k})) for k in ("AddedColdDamage8","FireResist6","Dexterity8"))
    goal=Goal((*protect,target))
    actions=[]
    for name in ("Vermilion Gold","Auric Gold","Eternal Gold"):
        actions.append(QuoteAction(name,Operation("reforge",marks=(("LifeRegeneration1",name),)),book.price(name)))
    actions.extend([QuoteAction("Chaos + Whittling",Operation("whittle"),book.cost((("Chaos Orb",1),("Omen of Whittling",1)))),
                    QuoteAction("Perfect Chaos + Whittling",Operation("whittle","perfect"),book.cost((("Perfect Chaos Orb",1),("Omen of Whittling",1))))])
    rows=[]
    for a in actions:
        try: p=e.probability(s,a.op,goal.reached)
        except InvalidOperation as exc:
            rows.append({"action":a.name,"price_divine":a.cost,"unavailable":str(exc)})
            continue
        rows.append({"action":a.name,"price_divine":a.cost,"success_probability":p,
                     "currency_only_per_success":a.cost/p if p else None})
    # Demonstrate sale/restart with a single hypothetical user base quote, NOT a fetched listing.
    # Restrict to one operation so an irreversible bad fracture is a terminal result.
    cases=[]
    for resale in (0.,8.):
        x=EconomicPlanner(e,goal,actions,base_cost=10.,salvage=lambda s,r=resale:r,protect=protect)
        cases.append({"assumed_failed_base_resale":resale,**x.optimize(s,1)})
    return {"snapshot":"2026-12-25 PC softcore; each quote timestamp in data file",
            "weight_assumptions":"community estimates; missing weight 1000; tier-floor fallback enabled",
            "target":"cold damage T2+, fire resistance >=31% tier, dexterity T1, all-elemental resistance >=12% tier",
            "one_operation":rows,"hypothetical_base_cost":10., "restart_scenarios":cases}
