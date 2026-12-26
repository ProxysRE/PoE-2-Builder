"""Safe empty-side desecration and repeat/echo economic sensitivity.
No unknown reveal weights guessed by default. Retry means exact restoration of the
original base via Light, and assumes a new independent reveal is then possible.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite, isclose
from .engine import InvalidOperation,UnknownWeights,Operation
from .abyss import reveal_pool,reveal_chance

@dataclass(frozen=True)
class RevealMethod:
    name:str
    hit:float
    cost:int
    echo_cost:int


def verify_reversible(e,item,side,bone,omen=None):
    """All offered outcomes must preserve old affixes and annul back to identical state."""
    if any(a.id.startswith('Crafted:AbyssMark:') for a in item.affixes):raise InvalidOperation('Mark consumed; repeat is not equal-state')
    pool=reveal_pool(e,item,side,bone,omen)
    for k in pool:
        t=e.observed_desecration(item,[k],k)
        if not set(item.affixes)<=set(t.affixes):raise InvalidOperation('unsafe reveal')
        d=e.exact(t,Operation('annul_light'))
        if d!={item:1.}:raise InvalidOperation('cannot prove exact state restoration')
    return pool


def observed_options(e,item,side,bone,offered,goal,omen=None,removed=None):
    """Inspect actual offers, not a probability; list choices that meet goal."""
    pool=set(reveal_pool(e,item,side,bone,omen,removed))
    if not 1<=len(offered)<=3 or len(set(offered))!=len(offered) or not set(offered)<=pool:raise InvalidOperation('observed offers not in supported eligible pool')
    rows=[]
    for k in offered:
        state=e.observed_desecration(item,offered,k,removed)
        rows.append({'id':k,'goal_reached':goal.reached(state),'removed':removed,'stats':e.cat.mods[k]['stats']})
    return rows


def adaptive_reveals(methods,reset_cost,budget,max_attempts,*,repeat_verified=False,echo_payment='upfront'):
    """Finite-budget adaptive search from identical empty-side state. Pay Echoes
    upfront by default (conservative), or on a miss as a labeled alternate scenario.
    No reset after final failure. Maximize success, ties minimize expected spend.
    Integer cost units, no missing prices and no assumed item sale.
    """
    if any(type(x)!=int or x<0 for x in (budget,max_attempts,reset_cost)) or max_attempts>40:raise ValueError('bad budget, attempts or reset price')
    if echo_payment not in ('upfront','on_miss'):raise ValueError('bad echo payment scenario')
    if max_attempts>1 and (not repeat_verified or reset_cost==0):raise InvalidOperation('retries require explicit restoration/independence and reset cost')
    methods=tuple(methods)
    if any(not isfinite(m.hit) or not 0<=m.hit<=1 or type(m.cost)!=int or m.cost<=0 or type(m.echo_cost)!=int or m.echo_cost<=0 for m in methods):raise ValueError('bad method')
    @lru_cache(None)
    def solve(b,n):
        best=(0.,0.,None)
        if not n:return best
        for m in methods:
            for echo in (False,True):
                worst=m.cost+(m.echo_cost if echo else 0)
                if worst>b:continue
                p=1-(1-m.hit)**(2 if echo else 1)
                cost=m.cost+(m.echo_cost*(1 if echo_payment=='upfront' else 1-m.hit) if echo else 0)
                subsequent=(0.,0.,None)
                if n>1 and b-worst>=reset_cost:subsequent=solve(b-worst-reset_cost,n-1)
                if subsequent[0]>0:
                    p,cost=p+(1-p)*subsequent[0],cost+(1-p)*(reset_cost+subsequent[1])
                if p>best[0]+1e-12 or (isclose(p,best[0],abs_tol=1e-12) and cost<best[1]-1e-12):best=(p,cost,{'method':m.name,'echo':echo,'after_miss':subsequent[2]})
        return best
    p,cost,policy=solve(budget,max_attempts)
    return {'probability':p,'expected_currency_units':cost,'policy':policy,'budget':budget,'max_attempts':max_attempts,'echo_payment':echo_payment,'scope':'supplied hit probabilities; independent reveal sets/retries scenario; exact restore required; no retry on consumed Mark or removal of original affix'}


def vest_abyss_case():
    from pathlib import Path
    from .case_studies import observed
    from .engine import Engine,Affix
    from .economics import PriceBook
    from .finish_request import units,ROUND_CEILING
    from .finishing import UNITS
    from .planner import Goal,Requirement
    c,i=observed('body_armours');e=Engine(c)
    i=e.essence(i,'Greater Essence of Ruin')
    # Hypothetical completed prefixes; only final suffix empty, both original T1 protected.
    i=e.add(e.add(i,Affix('LocalIncreasedEvasionRating11')),Affix('LocalIncreasedEvasionAndBase6'))
    target='AbyssModBodyArmourUlamanSuffixDeflectDamagePrevented'
    g=Goal((Requirement(frozenset({target})),))
    data=Path(__file__).parent/'data';book=PriceBook(data/'prices_abyss_2026-12-26.json');old=PriceBook(data/'prices_cow_2026-12-25.json')
    def cost(*names):return units(book.cost(tuple((n,1) for n in names)),ROUND_CEILING)
    reset=units(book.price('Omen of Light')+old.price('Orb of Annulment'),ROUND_CEILING)
    rows=[]
    for multiplier in (.25,1,4):
        methods=[];details=[]
        for bone in ('Preserved Rib','Ancient Rib'):
            pool=verify_reversible(e,i,'suffix',bone)
            # Pure sensitivity: ordinary and named relative offer weights, NOT natural spawn weights.
            weights={k:(multiplier if c.mods[k]['domain']=='desecrated' else 1.) for k in pool}
            r=reveal_chance(e,i,g,'suffix',bone,weights,reroll=True)
            price=cost(bone,'Omen of Dextral Necromancy');echo=cost('Omen of Abyssal Echoes')
            methods.append(RevealMethod(bone,r['chance'],price,echo));details.append({'bone':bone,'cost_divine':price/UNITS,**r})
        for b in (5,20,40):
            rows.append({'named_to_normal_weight_ratio':multiplier,'methods':details,'plan':adaptive_reveals(methods,reset,b*UNITS,3,repeat_verified=True)})
    return {'target':target,'target_range_pct':[3,5],'reset_divine':reset/UNITS,'results':rows,'units_per_divine':UNITS,'scope':'hypothetical completed prefixes; open suffix, explicit direction cost; ordinary and special offer weights sensitivity only; exact state restoration model, independence and redesecration after Light assumed; not game odds'}
