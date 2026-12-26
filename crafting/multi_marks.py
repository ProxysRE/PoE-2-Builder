"""Multi-Forgemark candidate generation and reveal-order sensitivity.
Reforging several marks at once is supported; server draw order is unknown.
A candidate represents one configuration, never several artificial retries.
"""
from itertools import combinations,product,permutations
from math import isclose
from .adaptive import Action
from .engine import Operation,InvalidOperation
from .forging import FLOORS,applicable_materials,exact_reforge


def candidates(engine,item,mark_specs,protected=(),max_marks=2,order='canonical',cap=2000):
    """mark_specs: (label, cost integer, material, side-or-None).
    Order scenario deterministic (IDs sorted), or reversed; not an in-game choice.
    Only random natural reroll marks are generated. Upgrade/Bloodmarks are separate.
    """
    if max_marks not in (1,2,3) or order not in ('canonical','reverse') or cap<1:raise ValueError('invalid multi-mark settings')
    if item.rarity!='rare' or item.corrupted or any(a.fractured for a in item.affixes):return
    eligible=[]
    for a in sorted(item.affixes):
        if a.id in protected or a.origin!='natural':continue
        options=[]
        for name,price,material,side in mark_specs:
            if material not in FLOORS or material not in applicable_materials(engine.cat.kind):raise ValueError('only class-compatible ordinary random marks supported')
            if type(price)!=int or price<=0:raise ValueError('positive integer mark price required')
            if side not in (None,'prefix','suffix'):raise ValueError('invalid mark side')
            if side is None or engine.cat.mods[a.id]['side']==side:options.append((name,price,material))
        if options:eligible.append((a.id,options))
    emitted=0
    for n in range(1,min(max_marks,len(eligible))+1):
        for group in combinations(eligible,n):
            for opts in product(*(x[1] for x in group)):
                marks=tuple((a,op[2]) for (a,_),op in zip(group,opts))
                label=' + '.join(f'{op[0]}: {a}' for (a,_),op in zip(group,opts))
                if order=='reverse':marks=marks[::-1]
                emitted+=1
                if emitted>cap:raise OverflowError('multi-mark candidate cap; narrow marks')
                yield Action(label,Operation('reforge',marks=marks),sum(op[1] for op in opts))


def order_sensitivity(engine,item,marks,goal,protect=(),state_cap=50000):
    """All permutations up to 3 marks; equal-orientation paths not counted as retries.
    Extremes are sensitivity over assumed sequential order, not true confidence bounds.
    """
    if not 1<=len(marks)<=3 or any(mat not in FLOORS for _,mat in marks):raise ValueError('one to three ordinary marks required')
    if not all(r.reached(item) for r in protect):raise ValueError('protected modifier missing')
    rows=[];seen=set()
    for order in permutations(marks):
        # Random outcomes depend only on side and material after all selected affixes removed.
        key=tuple((engine.cat.mods[k]['side'],mat) for k,mat in order)
        if key in seen:continue
        seen.add(key)
        d=exact_reforge(engine,item,order,state_cap)
        if not isclose(sum(d.values()),1,rel_tol=0,abs_tol=1e-8):raise RuntimeError('invalid mass')
        if any(not all(r.reached(t) for r in protect) for t,p in d.items() if p>0):raise InvalidOperation('protected property at risk')
        prob=sum(p for t,p in d.items() if goal.reached(t))
        rows.append({'order':order,'states':len(d),'success_probability':prob,'failed_with_fracture_probability':sum(p for t,p in d.items() if not goal.reached(t) and any(a.fractured for a in t.affixes))})
    return {'scenarios':rows,'min_success':min(x['success_probability'] for x in rows),'max_success':max(x['success_probability'] for x in rows),'scope':'assumed sequential draw orders, no control claim or server confidence bounds'}


def vest_multi_case():
    from pathlib import Path
    from .case_studies import observed
    from .engine import Engine,Affix
    from .quality import set_observed_armour_quality
    from .economics import PriceBook
    from .finishing import ExactProtection,UNITS
    from .finish_request import units,ROUND_CEILING
    from .planner import Goal
    from .stats import StatRequirement,bounds
    from .purchase_fallback import break_even_gap
    c,i=observed('body_armours');e=Engine(c)
    i=e.essence(set_observed_armour_quality(e,i,20),'Greater Essence of Ruin')
    protected=(ExactProtection(i.affixes),)
    s=e.add(e.add(i,Affix('LocalIncreasedEvasionRating6')),Affix('AttackerTakesDamage4'))
    goal=Goal((StatRequirement(e,'local_evasion',2000),))
    book=PriceBook(Path(__file__).parent/'data'/'prices_cow_2026-12-26.json')
    specs=[(name,units(book.price(name),ROUND_CEILING),name,'prefix') for name in ('Incurable Hide','Undying Hide')]
    rows=[]
    for a in candidates(e,s,specs,{x.id for x in i.affixes},2):
        r=order_sensitivity(e,s,a.op.marks,goal,protected)
        cost=a.cost/UNITS
        r.update(action=a.label,marks=a.op.marks,cost_divine=cost,break_even_gap_divine=[break_even_gap(cost,p) for p in (r['max_success'],r['min_success'])]);rows.append(r)
    return {'hypothetical_item':'vest after Ruin + low flat evasion + thorns','current_evasion':bounds(e,s,'local_evasion'),'goal':'2000 guaranteed local evasion at 20% quality before runes','quotes':book.data['retrieved_on'],'rows':rows,'scope':'conditional community tier weights; no actual item sale quotes or expenditure; break-even gap assumes same fallback resale as current resale'}
