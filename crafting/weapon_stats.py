"""Item-local weapon sheet projection, not skill DPS or unique-item simulation."""
from .engine import InvalidOperation,MARTIAL_CLASSES
from functools import lru_cache

ELEMENTS=("physical","fire","cold","lightning","chaos")
WEAPON_STAT_KEYS=frozenset({"weapon_aps","weapon_crit","weapon_avg_hit","weapon_pdps","weapon_edps","weapon_chaos_dps","weapon_dps",*(f"weapon_{e}_avg" for e in ELEMENTS)})
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def mul(a,b):
    v=[x*y for x in a for y in b];return (min(v),max(v))
def factor(a):return (1+a[0]/100,1+a[1]/100)

@lru_cache(maxsize=16384)
def weapon_sheet(e,item):
    from .stats import raw_totals
    e.validate(item)
    if e.cat.kind not in MARTIAL_CLASSES:raise InvalidOperation("not a martial weapon")
    p=e.cat.bases[item.base]['properties']
    if not p.get('attack_time') or p.get('physical_damage_min') is None or p.get('physical_damage_max') is None or p.get('critical_strike_chance') is None:
        raise InvalidOperation("base weapon properties unavailable")
    t=dict(raw_totals(e,item));get=lambda k:t.get(k,(0,0))
    # Hidden native damage typing on the base, not skill conversion. All known
    # native splits must be fixed; unspecified interactions remain out of scope.
    native={}
    for elem in ELEMENTS[1:]:
        amount=get(f'local_weapon_implicit_hidden_%_base_damage_is_{elem}')
        if amount[0]!=amount[1] or not 0<=amount[0]<=100:raise InvalidOperation("uncertain native damage split")
        native[elem]=amount[0]/100
    native['physical']=1-sum(native.values())
    if native['physical']<0:raise InvalidOperation("invalid base damage typing")
    dmg={}
    for elem in ELEMENTS:
        bounds=[]
        for edge in ('minimum','maximum'):
            base=p['physical_damage_min' if edge=='minimum' else 'physical_damage_max']*native[elem]
            flat=add(get(f'local_{edge}_added_{elem}_damage'),get(f'local_weapon_implicit_hidden_added_{edge}_{elem}_damage'))
            value=add((base,base),flat)
            if elem=='physical':
                value=mul(value,factor(get('local_physical_damage_+%')))
                value=mul(value,(1+item.quality/100,)*2 if item.quality_type=='martial' else (1,1))
            bounds.append(value)
        dmg[elem]={'min_hit':bounds[0],'max_hit':bounds[1],'average':tuple((x+y)/2 for x,y in zip(*bounds))}
    aps=mul((1000/p['attack_time'],)*2,factor(get('local_attack_speed_+%')))
    crit=mul((p['critical_strike_chance']/100,)*2,factor(get('local_critical_strike_chance_+%')))
    crit=tuple(min(100,max(0,x)) for x in crit)
    avg=(0,0);edps=(0,0)
    for elem,d in dmg.items():
        avg=add(avg,d['average'])
        d['dps']=mul(d['average'],aps)
        if elem in ('cold','fire','lightning'):edps=add(edps,d['dps'])
    stats={'weapon_aps':aps,'weapon_crit':crit,'weapon_avg_hit':avg,'weapon_pdps':dmg['physical']['dps'],'weapon_edps':edps,'weapon_chaos_dps':dmg['chaos']['dps'],'weapon_dps':mul(avg,aps)}
    stats.update({f'weapon_{k}_avg':v['average'] for k,v in dmg.items()})
    return {'stats':stats,'damage':dmg,'native_split':native,'scope':'unrounded item-local sheet only; no skill multipliers, global damage, gain-as-extra, critical expectation, reload/action cycle, support gems, augment sockets, or unique modifiers'}
