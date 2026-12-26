"""Reproducible user-owned item cases, without assuming replacement price or DPS.
Only safe operations that preserve exact starting affixes. Prices are archived
exchange estimates. Output is conditional on modeled weights and unrounded ranges.
"""
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from math import isclose
from .engine import Catalog,Engine,Affix,Operation,InvalidOperation
from .economics import PriceBook
from .stats import bounds
from .quality import set_observed_armour_quality

def observed(kind):
    c=Catalog(kind)
    if kind=='body_armours':
        return c,c.make('Slipstrike Vest',82,'magic',(
            Affix('LocalIncreasedEvasionRatingPercent8',rolls=(('local_evasion_rating_+%',104),)),
            Affix('EvasionGrantsDeflection6',rolls=(('base_deflection_rating_%_of_evasion_rating',25),))))
    raise ValueError('unknown case')

def amulet_case(base):
    c=Catalog('amulets')
    if base=='Solar Amulet':
        i=c.make(base,81,'magic',(
            Affix('IncreasedEnergyShieldPercent7',rolls=(('maximum_energy_shield_+%',48),)),
            Affix('ColdResist7',rolls=(('base_cold_damage_resistance_%',40),))))
        return c,replace(i,implicit_rolls=(('base_spirit_from_equipment',14),))
    if base=='Gold Amulet':
        i=c.make(base,81,'magic',(
            Affix('ItemFoundRarityIncreasePrefix3',rolls=(('base_item_found_rarity_+%',18),)),
            Affix('AllResistances6',rolls=(('base_resist_all_elements_%',17),))))
        return c,replace(i,implicit_rolls=(('base_item_found_rarity_+%',14),))
    raise ValueError('unknown observed amulet')

def safe_apply(engine,start,dist,operation,cost,protected,state_cap=100000):
    """Apply one operation to all branches, tracking spend per state.
    No illegal or unsafe branch gets silently discarded or normalized."""
    if not protected<=set(start.affixes):raise ValueError('missing originals')
    result=defaultdict(float)
    for (state,spent),mass in dist.items():
        d=engine.exact(state,operation)
        if not isclose(sum(d.values()),1,abs_tol=1e-9):raise RuntimeError('invalid mass')
        for nxt,p in d.items():
            if not protected<=set(nxt.affixes):raise InvalidOperation('protected exact affix lost or changed')
            result[nxt,spent+cost]+=mass*p
            if len(result)>state_cap:raise OverflowError("case state cap")
    return dict(result)

def fill_prefixes(engine,start,d,book,tier,combine=True):
    """Fill all remaining prefixes, choosing one vs two based on observed state.
    Conditional branch selection after regal; no uncontrolled suffix fills."""
    orb={'normal':'Exalted Orb','greater':'Greater Exalted Orb','perfect':'Perfect Exalted Orb'}[tier]
    single=book.cost(((orb,1),('Omen of Sinistral Exaltation',1)))
    double=book.cost(((orb,1),('Omen of Sinistral Exaltation',1),('Omen of Greater Exaltation',1)))
    result=defaultdict(float)
    for (s,cost),p in d.items():
        n=engine.limits(s)['prefix']-sum(engine.cat.mods[a.id]['side']=='prefix' for a in s.affixes)
        local={(s,cost):p}
        if n==2 and combine:
            local=safe_apply(engine,start,local,Operation('double_exalt',tier,side='prefix'),double,set(start.affixes))
        else:
            for _ in range(n):
                local=safe_apply(engine,start,local,Operation('exalt',tier,side='prefix'),single,set(start.affixes))
        for key,mass in local.items():
            result[key]+=mass
            if len(result)>150000:raise OverflowError("prefix fill state cap")
    return dict(result)

def summarize(e,d,stat,thresholds):
    assert isclose(sum(d.values()),1,abs_tol=1e-8)
    rows=[(bounds(e,s,stat),cost,p) for (s,cost),p in d.items()]
    return {'branches':len(d),'expected_currency_divine':sum(c*p for _,c,p in rows),
            'max_currency_divine':max(c for _,c,p in rows),
            'expected_lower':sum(x[0]*p for x,c,p in rows),'expected_upper':sum(x[1]*p for x,c,p in rows),
            'maximum_possible':max(x[1] for x,c,p in rows),
            'thresholds':{str(t):{'guaranteed_tier':sum(p for x,c,p in rows if x[0]>=t),'possible_tier':sum(p for x,c,p in rows if x[1]>=t)} for t in thresholds}}

def vest_case(book=None,upgrades=None,tiers=("normal","greater","perfect")):
    if book is None:book=PriceBook(Path(__file__).parent/'data'/'prices_cow_2026-12-26.json')
    c,observed_item=observed('body_armours')
    e=Engine(c) # fail closed: 144/144 pool weights present, community estimates
    i=set_observed_armour_quality(e,observed_item,20)
    rows=[]
    for name in upgrades or ('Greater Essence of Ruin','Greater Essence of Insulation','Greater Essence of the Body','Greater Regal Orb','Perfect Regal Orb'):
        op=Operation('regal','greater' if name=='Greater Regal Orb' else 'perfect') if name.endswith('Regal Orb') else Operation('essence',force=name)
        d=safe_apply(e,i,{(i,0.):1.},op,book.price(name),set(i.affixes))
        for tier in tiers:
            # Exact sequential and atomic distributions are identical in model;
            # choose lower currency cost for the two-add step.
            orb={'normal':'Exalted Orb','greater':'Greater Exalted Orb','perfect':'Perfect Exalted Orb'}[tier]
            combine=book.price('Omen of Greater Exaltation')<book.price(orb)+book.price('Omen of Sinistral Exaltation')
            dist=fill_prefixes(e,i,d,book,tier,combine)
            row=summarize(e,dist,'local_evasion',(1600,1800,2000,2200,2400))
            row.update(upgrade=name,exalt=tier,combine_omens=combine,chaos_res_min=min(bounds(e,s,'chaos_res')[0] for s,_ in dist),life_min=min(bounds(e,s,'life')[0] for s,_ in dist),prefixes_filled=True)
            rows.append(row)
    return {'base':'Illusion’s Slipstrike Vest of Warping','ilvl':82,'observed_evasion':bounds(e,observed_item,'local_evasion')[0],
            'quality20_evasion':bounds(e,i,'local_evasion')[0],'protected':['104% local evasion','25% evasion as deflection rating'],
            'scope':'unrounded local evasion, before runes/character scaling. 20% quality assumed, quality/socket cost excluded, no resale or restart. Model probabilities over tiers only; all pool weights are community estimates. Upgrade then fill prefixes only; not globally optimal.',
            'quotes':book.data['retrieved_on'],'policies':rows}

def amulet_checks(book=None):
    if book is None:book=PriceBook(Path(__file__).parent/'data'/'prices_cow_2026-12-26.json')
    out={}
    for name in ('Solar Amulet','Gold Amulet'):
        c,i=amulet_case(name);e=Engine(c)
        e.validate(i)
        rows=[]
        for essence in ('Greater Essence of Ruin','Greater Essence of the Body'):
            try:d=safe_apply(e,i,{(i,0.):1.},Operation('essence',force=essence),book.price(essence),set(i.affixes))
            except InvalidOperation:continue
            for tier in ('greater','perfect'):
                dist=fill_prefixes(e,i,d,book,tier)
                row=summarize(e,dist,'spirit',(40,50,60))
                row.update(essence=essence,exalt=tier)
                rows.append(row)
        out[name]={'starting':{stat:bounds(e,i,stat) for stat in ('spirit','rarity','energy_shield_percent','cold_res','fire_res','lightning_res')},'policies':rows}
    return out
