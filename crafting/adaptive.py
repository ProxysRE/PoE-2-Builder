"""Finite-budget adaptive planning. Exact enumeration under explicit weight assumptions.
Not a globally optimal algorithm for all PoE2 crafting: caller supplies candidate actions,
budget and horizon. Refuses state explosion rather than secretly dropping branches.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from math import isclose
from .engine import Engine, Item, Operation, InvalidOperation
from .planner import Goal, Requirement

@dataclass(frozen=True)
class Action:
    label: str
    op: Operation
    cost: int  # arbitrary integer currency unit, includes required omen

@dataclass(frozen=True)
class Value:
    chance: float
    spend: float
    action: Action | None

class AdaptivePlanner:
    def __init__(self, engine: Engine, goal: Goal, actions: tuple[Action,...],
                 protect: tuple[Requirement,...]=(), state_cap: int=100000):
        if any(not isinstance(a.cost,int) or a.cost<=0 for a in actions):
            raise ValueError("action cost must be positive integer")
        if state_cap<1: raise ValueError("state cap")
        self.engine=engine; self.goal=goal; self.actions=actions
        self.protect=protect; self.state_cap=state_cap; self.visited=0
        self.rejected=0
        self._transitions=lru_cache(maxsize=4096)(self._transition)
        self.solve=lru_cache(maxsize=None)(self._solve)

    def _transition(self,state:Item,action:Action):
        try: d=self.engine.exact(state,action.op)
        except InvalidOperation: return ()
        if not isclose(sum(d.values()),1,rel_tol=0,abs_tol=1e-8):
            raise RuntimeError("transition probabilities do not sum to one")
        # Hard safety constraint: reject if even one positive-weight outcome loses a protected requirement.
        if any(not all(r.reached(t) for r in self.protect) for t,p in d.items() if p>0):
            return ()
        return tuple(d.items())

    def _solve(self,state:Item,budget:int,steps:int)->Value:
        self.visited+=1
        if self.visited>self.state_cap: raise OverflowError("adaptive state cap reached; reduce horizon/actions/budget")
        if self.goal.reached(state): return Value(1.,0.,None)
        if budget<=0 or steps<=0: return Value(0.,0.,None)
        best=Value(0.,0.,None)
        for action in self.actions:
            if action.cost>budget: continue
            d=self._transitions(state,action)
            if not d:
                self.rejected+=1
                continue
            chance=0.; spend=float(action.cost)
            for nxt,p in d:
                v=self.solve(nxt,budget-action.cost,steps-1)
                chance+=p*v.chance
                spend+=p*v.spend
            # Tie break toward conserving currency; abandon impossible paths for free.
            if chance>best.chance+1e-12 or (isclose(chance,best.chance,rel_tol=0,abs_tol=1e-12) and spend<best.spend-1e-12):
                best=Value(chance,spend,action)
        return best

    def optimize(self,state:Item,budget:int,steps:int):
        self.engine.validate(state)
        if budget<0 or steps<0 or not isinstance(budget,int) or not isinstance(steps,int):
            raise ValueError("non-negative integer budget and horizon required")
        if not all(r.reached(state) for r in self.protect): raise ValueError("protected requirement missing at start")
        v=self.solve(state,budget,steps)
        branches=[]
        if v.action:
            # Group branches by next decision so user can inspect when to repair or stop.
            for nxt,p in self._transitions(state,v.action):
                n=self.solve(nxt,budget-v.action.cost,steps-1)
                label="success" if self.goal.reached(nxt) else n.action.label if n.action else "stop"
                branches.append((label,p,n.chance))
        grouped={}
        for label,p,chance in branches:
            rec=grouped.setdefault(label,{"probability":0.,"eventual_success_mass":0.})
            rec["probability"]+=p
            rec["eventual_success_mass"]+=p*chance
        return {"success_probability":v.chance,"expected_additional_spend":v.spend,
                "first_action":v.action.label if v.action else None,
                "branches":grouped,"states":self.visited,"rejected_actions":self.rejected,
                "budget":budget,"max_steps":steps,"scope":"bounded exact search; no salvage/restart/market quotes"}

def example():
    from .engine import Catalog, Affix, WeightProfile
    c=Catalog()
    cold=Requirement(frozenset({"AddedColdDamage8","AddedColdDamage9"}))
    fire=Requirement(frozenset({"FireResist6","FireResist7","FireResist8"}))
    resist=Requirement(frozenset({"AllResistances4","AllResistances5"}))
    goal=Goal((cold,fire,resist))
    start=c.make("Sapphire Ring",82,"rare",(Affix("AddedColdDamage8"),Affix("FireResist6","essence")))
    actions=(
        Action("Perfect exalt + suffix omen",Operation("exalt","perfect",side="suffix"),10),
        Action("Perfect exalt",Operation("exalt","perfect"),5),
        Action("Perfect chaos + Whittling",Operation("whittle","perfect"),20),
        Action("Annul + suffix omen",Operation("annul",side="suffix"),12),
        Action("Perfect chaos + suffix erasure",Operation("chaos","perfect",side="suffix"),14),
    )
    results=[]
    for budget,steps in ((10,1),(20,2),(30,2)):
        e=Engine(c,WeightProfile(1000))
        planner=AdaptivePlanner(e,goal,actions,(cold,fire),state_cap=80000)
        results.append(planner.optimize(start,budget,steps))
    dex=Requirement(frozenset({"Dexterity8"}))
    repair_start=c.make("Sapphire Ring",82,"rare",(Affix("AddedColdDamage8"),Affix("FireResist6","essence"),Affix("Dexterity8"),Affix("LifeRegeneration1")))
    repair_goal=Goal((cold,fire,dex,resist))
    repairs=[]
    for budget,steps in ((20,1),(40,2)):
        e=Engine(c,WeightProfile(1000))
        pl=AdaptivePlanner(e,repair_goal,actions,(cold,fire,dex),state_cap=80000)
        repairs.append(pl.optimize(repair_start,budget,steps))
    return {"repair_full_suffixes":repairs,"warning":"Illustrative prices only; exact conditional on estimated weights. Protect both existing target mods; no resale. Not a real craft quotation.",
            "results":results}
