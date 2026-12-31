"""JSON interface for a *single observed item*, budgets and optional terminal quotes.
No automatic trade actions. Caller supplies a limited, auditable candidate set.
"""
from dataclasses import replace
from pathlib import Path
import json
from .availability import check_declared, check_action_omens
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from .engine import Catalog,Engine,Affix,Operation,WeightProfile
from .planner import Goal,Requirement
from .stats import StatRequirement
from .economics import PriceBook
from .adaptive import Action
from .finishing import Finisher,ExactProtection,UNITS

def units(x,rounding):
    n=Decimal(str(x))*UNITS
    if not n.is_finite() or n<0:raise ValueError('invalid currency value')
    return int(n.to_integral_value(rounding=rounding))

def run_finish_request(path):
    p=Path(path);d=json.loads(p.read_text());c=Catalog(d['item_class']);e=Engine(c,WeightProfile(**d.get('weights',{})),league=d['league'])
    if d['unit']!='Divine Orb':raise ValueError('invalid unit')
    book=PriceBook(p.parent/d['price_book'],d['league']) if 'price_book' in d else None
    if book and book.data['realm']!=d['realm']:raise ValueError('price realm mismatch')
    def req(x):
        if isinstance(x,dict):return StatRequirement(e,x['stat'],x['minimum'],x.get('mode','guaranteed'))
        if not x or any(k not in c.mods for k in x):raise ValueError('unknown/empty affix goal')
        return Requirement(frozenset(x))
    goal=Goal(tuple(req(x) for x in d['goal']))
    if not goal.requirements:raise ValueError('empty goal')
    def read_item(a):
        i=c.make(a['base'],a['ilvl'],a['rarity'],tuple(Affix(**{**x,'rolls':tuple(sorted(x.get('rolls',{}).items()))}) if isinstance(x,dict) else Affix(x) for x in a['affixes']))
        return e.validate(replace(i,quality=a.get('quality',0),quality_type=a.get('quality_type'),corrupted=a.get('corrupted',False),implicit_rolls=tuple(sorted(a.get('implicit_rolls',{}).items()))))
    i=read_item(d['item'])
    ids=set(d.get('protect_exact',[]));selected=tuple(x for x in i.affixes if x.id in ids)
    if ids!={x.id for x in selected}:raise ValueError('missing protected affix')
    protect=(ExactProtection(selected),*tuple(req(x) for x in d.get('protect',[])))
    static=[];marks=[];labels=set();availability={}
    for spec in d['actions']:
        materials=[k for k,_ in spec.get('materials',[])]+spec.get('currencies',[])
        availability[spec['name']]=check_declared(materials,d['league'])
        name=spec['name']
        if not name or name in labels:raise ValueError('duplicate/empty action name')
        labels.add(name)
        if ('price' in spec)==('materials' in spec):raise ValueError('exactly one price source required')
        if 'price' in spec and not spec.get('source'):raise ValueError('price provenance required')
        if 'materials' in spec and book is None:raise ValueError('price book required')
        price=units(spec['price'] if 'price' in spec else book.cost(spec['materials']),ROUND_CEILING)
        if price<=0:raise ValueError('positive action cost required')
        if ('operation' in spec)==('mark_each' in spec):raise ValueError('exactly one action type required')
        if 'operation' in spec:
            v=spec['operation'];op=Operation(**{**v,'marks':tuple(tuple(m) for m in v.get('marks',[])),'omens':tuple(v.get('omens',[]))})
            e.check_operation_currency(op);check_action_omens(op,materials,d["league"]);static.append(Action(name,op,price))
        else:
            mark=spec['mark_each'];side=mark.get('side')
            if side not in (None,'prefix','suffix'):raise ValueError('invalid mark side')
            marks.append((name,price,mark['material'],side))
    from .multi_marks import candidates
    max_marks=d.get('max_marks',1);mark_order=d.get('mark_order','canonical')
    def actions(state):
        yield from static
        yield from candidates(e,state,marks,ids,max_marks,mark_order,d.get('mark_action_cap',2000))
    value=None;liquidation=None;offer=d.get('finished_offer')
    def checked(record,rounding=ROUND_FLOOR):
        if not record.get('source') or not record.get('observed_at'):raise ValueError('terminal/offer quote provenance required')
        return units(record['price'],rounding)
    if 'terminal_quotes' in d:
        q=d['terminal_quotes'];fallback=checked(q['fallback'])
        rules=[(Goal(tuple(req(x) for x in r['when'])),checked(r)) for r in q.get('rules',[])]
        if any(not r.requirements for r,_ in rules):raise ValueError('empty quote rule')
        def liquidation(state):return next((v for r,v in rules if r.reached(state)),fallback)
        if offer is None:
            target=checked(q['target'])
            def value(state):return target if goal.reached(state) else liquidation(state)
    budget=units(d['budget'],ROUND_FLOOR);cap=d.get('state_cap',100000)
    if offer is not None:
        from .purchase_fallback import compare_buy_fallback
        if liquidation is None:raise ValueError('explicit fallback resale quote required, use zero if no sale assumed')
        r=compare_buy_fallback(e,goal,i,read_item(offer['item']),checked(offer,ROUND_CEILING),actions,liquidation,budget,d['horizon'],protect,tuple(req(x) for x in offer.get('requirements',[])),cap)
    else:
        f=Finisher(e,goal,actions,protect,value,state_cap=cap)
        r=f.optimize(i,budget,d['horizon'])
    return {'units_per_divine':UNITS,'currency_availability':availability,'league':d['league'],'realm':d['realm'],'item_class':c.kind,'exactly_protected':sorted(ids),'max_marks':max_marks,'mark_order_scenario':mark_order,'snapshot':book.data['retrieved_on'] if book else None,'terminal_quotes':d.get('terminal_quotes'),'finished_offer':offer,'weight_profile':d.get('weights',{}),'result':r}
