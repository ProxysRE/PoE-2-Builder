"""Conditional Vaal Siphoner projections for corrupted ordinary jewellery.
Separate from Item: post-Siphoner over-cap rolls must not enter the normal engine.
No random-selection odds or distribution within ranges inferred by default.
"""
from .engine import InvalidOperation,UnknownWeights
from .stats import ALIASES


def project(engine,item,*,upper='maximum',uniform_selection=False):
    """Only observed positive natural rolls, no catalysts/fractures/essences.
    'maximum': 110% of max numeric value (tooltip).
    'range': min + 110% of roll span (alternate reading of community example).
    Unrounded projections; restriction to no quality is deliberate.
    """
    engine.validate(item)
    if engine.cat.kind not in ('rings','amulets') or item.rarity!='rare' or not item.corrupted or item.quality or not item.affixes:raise InvalidOperation('requires observed unqualified corrupted rare ring/amulet')
    c=engine.cat
    if upper not in ('maximum','range'):raise ValueError('unknown upper formula')
    previous={};current={}
    for a in item.affixes:
        m=c.mods[a.id];rolls=dict(a.rolls)
        if a.origin!='natural' or a.fractured or set(rolls)!={s['id'] for s in m['stats']} or any(s['min']<0 or s['max']<=0 for s in m['stats']):raise UnknownWeights('require all ordinary positive exact rolls, no special/fractured mod')
        keys=set(rolls)
        lower=[k for k in c.natural if c.allowed(item.base,k) and c.mods[k]['side']==m['side'] and c.mods[k]['groups']==m['groups'] and c.mods[k].get('type')==m.get('type') and c.mods[k]['level']<m['level'] and {x['id'] for x in c.mods[k]['stats']}==keys]
        if lower:
            level=max(c.mods[k]['level'] for k in lower);lower=[k for k in lower if c.mods[k]['level']==level]
        if len(lower)!=1:raise UnknownWeights('lowest or ambiguous previous tier; selected branch not calibrated: '+a.id)
        nxt=c.mods[lower[0]]
        if any(s['min']<0 or s['max']<=0 for s in nxt['stats']):raise UnknownWeights('nonpositive downgraded stat')
        previous[a.id]=(lower[0],{s['id']:(s['min'],s['max']) for s in nxt['stats']})
        current[a.id]={s['id']:(rolls[s['id']],1.1*s['max'] if upper=='maximum' else s['min']+1.1*(s['max']-s['min'])) for s in m['stats']}
    rows=[]
    for a in item.affixes:
        k,low=previous[a.id]
        stats={x.id:(low if x==a else current[x.id]) for x in item.affixes}
        rows.append({'siphoned':a.id,'downgraded_to':k,'explicit_ranges':stats,'selection_probability':1/len(item.affixes) if uniform_selection else None})
    return {'branches':rows,'upper_formula':upper,'scope':'conditional first application, ordinary positive natural stats, no catalyst or implicit/enchant effects; no within-tier distribution; uniform modifier selection opt-in scenario'}


def explicit_threshold(projection,stat,minimum):
    """Evaluate stat against explicit modifiers only; no implicit contribution."""
    keys=ALIASES.get(stat,(stat,));r=[]
    for b in projection['branches']:
        ranges=[v for attrs in b['explicit_ranges'].values() for k,v in attrs.items() if k in keys]
        lo=sum(x[0] for x in ranges);hi=sum(x[1] for x in ranges)
        r.append({'siphoned':b['siphoned'],'range':[lo,hi],'guaranteed':lo>=minimum,'possible':hi>=minimum,'selection_probability':b['selection_probability']})
    weighted=all(x['selection_probability'] is not None for x in r)
    return {'stat':stat,'minimum':minimum,'branches':r,'guaranteed_selection_mass':sum(x['selection_probability'] for x in r if x['guaranteed']) if weighted else None,'possible_selection_mass':sum(x['selection_probability'] for x in r if x['possible']) if weighted else None}

def example():
    from dataclasses import replace
    from .engine import Catalog,Engine,Affix
    c=Catalog();e=Engine(c)
    i=c.make('Prismatic Ring',82,'rare',(Affix('ColdDamagePercent6',rolls=(('cold_damage_+%',38),)),Affix('ChaosResist6',rolls=(('base_chaos_damage_resistance_%',27),)),Affix('Strength6',rolls=(('additional_strength',26),))))
    i=replace(i,corrupted=True)
    return {'scope':'synthetic all-natural corrupted ring; similar rolls to user base but not actual item, strength origin and corrupted state unverified','scenarios':[{'projection':p,'chaos_res_25':explicit_threshold(p,'chaos_res',25)} for p in (project(e,i,upper='maximum',uniform_selection=True),project(e,i,upper='range',uniform_selection=True))]}
