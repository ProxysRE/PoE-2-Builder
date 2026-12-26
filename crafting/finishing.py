"""Bounded observed-state finishing: maximize goal chance or quoted terminal value.
All prices in integer units (caller chooses conversion). No implied resale quotes.
The search is exact over tier states and proposed actions, not within-tier rolls.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import isclose, isfinite, ceil
from .engine import InvalidOperation, UnknownWeights, Operation
from .adaptive import Action

@dataclass(frozen=True)
class ExactProtection:
    affixes: tuple
    def reached(self,state):
        # Allow locking an existing mod, but never loss of exact ID/origin/rolls.
        return all(any(a.id==b.id and a.origin==b.origin and a.rolls==b.rolls and
                       (not a.fractured or b.fractured) for b in state.affixes) for a in self.affixes)

@dataclass(frozen=True)
class Decision:
    chance:float
    spend:float
    terminal_value:float
    action:Action|None
    @property
    def net(self):return self.terminal_value-self.spend

class Finisher:
    def __init__(self,engine,goal,actions,protect=(),terminal_value=None,state_cap=100000):
        if not isinstance(state_cap,int) or state_cap<1:raise ValueError('state cap')
        self.engine=engine;self.goal=goal;self.actions=actions;self.protect=tuple(protect)
        self.value=terminal_value;self.cap=state_cap;self.visited=0
        self.blocked=set();self.unknown=set()
        self.transitions=lru_cache(maxsize=4096)(self._transition)
        self.solve=lru_cache(maxsize=None)(self._solve)
    def _transition(self,item,action):
        try:d=self.engine.exact(item,action.op)
        except InvalidOperation as exc:
            self.blocked.add((action.label,str(exc)));return ()
        except UnknownWeights as exc:
            # Never report a global optimum with an unpriced probability branch.
            self.unknown.add((action.label,str(exc)));return ()
        if any(not isfinite(p) or p<0 for p in d.values()) or not isclose(sum(d.values()),1,rel_tol=0,abs_tol=1e-8):raise RuntimeError('invalid probability mass')
        if any(not all(r.reached(n) for r in self.protect) for n,p in d.items() if p>0):
            self.blocked.add((action.label,'protected modifier at risk'));return ()
        return tuple((n,p) for n,p in d.items() if p>0)
    def _stop(self,item):
        v=0 if self.value is None else self.value(item)
        if not isfinite(v) or v<0:raise ValueError('terminal value must be finite nonnegative')
        return Decision(float(self.goal.reached(item)),0.,v,None)
    def _options(self,item,budget):
        seen=set()
        for a in self.actions(item):
            if not isinstance(a.cost,int) or isinstance(a.cost,bool) or a.cost<=0:raise ValueError('finite positive integer action cost required')
            if a in seen:continue
            seen.add(a)
            if a.cost<=budget:yield a
    def _candidate(self,item,budget,steps,a):
        d=self.transitions(item,a)
        if not d:return None
        chance=spend=value=0.
        for t,p in d:
            r=self.solve(t,budget-a.cost,steps-1)
            chance+=p*r.chance;spend+=p*r.spend;value+=p*r.terminal_value
        return Decision(chance,a.cost+spend,value,a)
    def _better(self,a,b):
        x,y=(a.chance,b.chance) if self.value is None else (a.net,b.net)
        if x>y+1e-10:return True
        if abs(x-y)>1e-10:return False
        # No spending for a tie; in quoted value mode, prefer success next.
        if a.spend<b.spend-1e-10:return True
        return abs(a.spend-b.spend)<=1e-10 and a.chance>b.chance+1e-10
    def _solve(self,item,budget,steps):
        self.visited+=1
        if self.visited>self.cap:raise OverflowError('finishing state cap; lower action breadth/horizon')
        best=self._stop(item)
        if not steps or not budget or self.goal.reached(item):return best
        for a in self._options(item,budget):
            v=self._candidate(item,budget,steps,a)
            if v is not None and self._better(v,best):best=v
        return best
    def optimize(self,item,budget,steps):
        self.engine.validate(item)
        if any(not isinstance(x,int) or isinstance(x,bool) or x<0 for x in (budget,steps)):raise ValueError('nonnegative integer budget/horizon')
        if not all(r.reached(item) for r in self.protect):raise ValueError('protected modifier missing')
        self.solve.cache_clear();self.transitions.cache_clear();self.visited=0;self.blocked.clear();self.unknown.clear()
        best=self.solve(item,budget,steps)
        def record(v):return {'action':v.action.label if v.action else 'stop','success_probability':v.chance,'expected_spend':v.spend,'expected_terminal_value':v.terminal_value if self.value is not None else None,'expected_net_value':v.net if self.value is not None else None}
        alternatives=[record(self._stop(item))]
        if steps and not self.goal.reached(item):
            for a in self._options(item,budget):
                v=self._candidate(item,budget,steps,a)
                if v:alternatives.append(record(v))
        branches={}
        if best.action:
            for t,p in self.transitions(item,best.action):
                r=self.solve(t,budget-best.action.cost,steps-1)
                label='success' if self.goal.reached(t) else r.action.label if r.action else 'stop'
                row=branches.setdefault(label,{'probability':0.,'eventual_success_mass':0.})
                row['probability']+=p;row['eventual_success_mass']+=p*r.chance
        return {'best':record(best),'alternatives':alternatives,'next_decisions':branches,'states':self.visited,
                'budget':budget,'steps':steps,'blocked':sorted(self.blocked),'unknown':sorted(self.unknown),
                'complete_for_proposed_actions':not self.unknown,
                'objective':'goal probability' if self.value is None else 'quoted terminal value minus additional spend',
                'scope':'bounded candidate actions; target ends attempt; no within-tier probability, no automatic sale/restart'}

# Archive prices are converted pessimistically: ceil cost, floor budget.
UNITS=10000

def vest_actions(engine,book,old_book,protect):
    """Generate actions for the *current* affix IDs; no fixed-ID repair list.
    Only prefix filling and selected repair currencies are in this case scope.
    """
    protected={a.id for p in protect if isinstance(p,ExactProtection) for a in p.affixes}
    def cost(b,*names):return ceil(b.cost(tuple((n,1) for n in names))*UNITS)
    def actions(item):
        if item.rarity!='rare':return
        n=engine.limits(item)['prefix']-sum(engine.cat.mods[a.id]['side']=='prefix' for a in item.affixes)
        if n>0:
            for tier,orb in [('normal','Exalted Orb'),('greater','Greater Exalted Orb'),('perfect','Perfect Exalted Orb')]:
                yield Action(f'{tier} prefix exalt',Operation('exalt',tier,side='prefix'),cost(book,orb,'Omen of Sinistral Exaltation'))
                if n>=2:yield Action(f'{tier} double prefix exalt',Operation('double_exalt',tier,side='prefix'),cost(book,orb,'Omen of Sinistral Exaltation','Omen of Greater Exaltation'))
        # Forgemark applies only to actual removable natural prefix; never mark originals.
        if not any(a.fractured for a in item.affixes):
            for a in item.affixes:
                if a.id in protected or a.origin!='natural' or engine.cat.mods[a.id]['side']!='prefix':continue
                for name in ('Incurable Hide','Undying Hide'):
                    yield Action(f'{name}: {a.id}',Operation('reforge',marks=((a.id,name),)),cost(book,name))
        # Only offer Whittling if the minimum-level set contains no protected mod.
        # The engine still checks all outcomes, including other protected requirements.
        try:lowest=engine.removable(item,lowest=True)
        except InvalidOperation:return
        if not any(a.id in protected for a in lowest):
            yield Action('Chaos + Whittling',Operation('whittle'),cost(old_book,'Chaos Orb','Omen of Whittling'))
            yield Action('Perfect Chaos + Whittling',Operation('whittle','perfect'),cost(old_book,'Perfect Chaos Orb','Omen of Whittling'))
    return actions

def vest_finishing():
    from pathlib import Path
    from .case_studies import observed
    from .engine import Engine,Affix
    from .economics import PriceBook
    from .quality import set_observed_armour_quality
    from .planner import Goal
    from .stats import StatRequirement,bounds
    c,blue=observed('body_armours');e=Engine(c)
    base=e.essence(set_observed_armour_quality(e,blue,20),'Greater Essence of Ruin')
    protect=(ExactProtection(base.affixes),)
    data=Path(__file__).parent/'data';book=PriceBook(data/'prices_cow_2026-12-26.json');old=PriceBook(data/'prices_cow_2026-12-25.json')
    actions=vest_actions(e,book,old,protect)
    goal=Goal((StatRequirement(e,'local_evasion',2000),))
    rows=[]
    for name,prefixes in [('good flat, one empty',('LocalIncreasedEvasionRating11',)),('life, one empty',('IncreasedLife13',)),('low flat + thorns, full',('LocalIncreasedEvasionRating6','AttackerTakesDamage4')),('good flat + thorns, full',('LocalIncreasedEvasionRating11','AttackerTakesDamage4'))]:
        state=base
        for k in prefixes:state=e.add(state,Affix(k))
        for budget in (5000,50000):
            f=Finisher(e,goal,actions,protect,state_cap=100000)
            result=f.optimize(state,budget,2)
            rows.append({'hypothetical_state':name,'prefixes':prefixes,'current_evasion':bounds(e,state,'local_evasion'),**result})
    return {'units_per_divine':UNITS,'goal':'at least 2000 local evasion at 20% quality, guaranteed across rolled tiers','source':'Dec 25–26 archived league quotes; all intermediate states hypothetical, no physical crafting', 'results':rows}
