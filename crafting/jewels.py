"""Time-lost jewel evaluation given actually allocated nodes inside its radius."""
from .engine import load_jewel_pack,InvalidOperation
from .quality import explicit_ranges

def radius_projection(engine,item,small,notable):
    if not engine.cat.kind.startswith('time_lost_') or any(type(n)!=int or n<0 for n in (small,notable)):
        raise InvalidOperation('requires time-lost jewel and observed allocated counts')
    engine.validate(item)
    modes=load_jewel_pack()[engine.cat.kind]['radius_modes']
    effects={};unknown=[]
    for a in explicit_ranges(engine,item)['modifiers']:
        mode=modes.get(a['mod'])
        if mode is None:
            unknown.append(a['mod']);continue
        for s in a['stats']:
            n=small if mode=='small' else notable
            x,y=effects.get(s['id'],(0,0))
            effects[s['id']]=(x+n*s['min'],y+n*s['max'])
    return {'allocated_small':small,'allocated_notable':notable,'additional_stats':effects,'unmodeled':unknown,
            'scope':'unrounded additive grant only; effect-of-passive, conversion, radius changes and existing node stats unmodeled; counts must already reflect actual radius'}
