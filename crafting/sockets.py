"""Conservative ordinary socket preparation before Vaal.
Exceptional/unique base limits must be supplied as observed, and not inferred.
"""
from dataclasses import replace
from .engine import InvalidOperation
from .corruption import Target,is_jewel

TWO={'two-hand-swords','two-hand-axes','two-hand-maces','bows','crossbows','quarterstaves','talismans','staves'}
ONE={'one-hand-swords','one-hand-axes','one-hand-maces','daggers','claws','flails','spears','wands','foci','bucklers','crest-shields','tower-shields','targes'}

def ordinary_limit(category):
    if category in TWO or category.startswith('body-armours-'):return 2
    if category in ONE or category.startswith(('helmets-','gloves-','boots-')):return 1
    if category in ('rings','amulets','belts','quivers','traps') or is_jewel(category):return 0
    raise InvalidOperation('socket cap not verified for this class')

def artificer(target,known_cap=None):
    target.validate()
    if target.corrupted:raise InvalidOperation('cannot add ordinary socket to corrupted target')
    if target.category in ('rings','amulets','belts','quivers') or is_jewel(target.category):raise InvalidOperation('not socketable equipment')
    cap=ordinary_limit(target.category) if known_cap is None else known_cap
    if type(cap)!=int or not 1<=cap<=4 or target.sockets>=cap:raise InvalidOperation('no verified open socket capacity')
    return replace(target,sockets=target.sockets+1)

def prepare_max(target,orb_price,known_cap=None):
    from math import isfinite
    if not isfinite(orb_price) or orb_price<0:raise ValueError('invalid orb price')
    target.validate()
    cap=ordinary_limit(target.category) if known_cap is None else known_cap
    if type(cap)!=int or not 0<=cap<=4:raise InvalidOperation('invalid cap')
    n=max(0,cap-target.sockets);state=target
    for _ in range(n):state=artificer(state,cap)
    return {'state':state,'orbs':n,'cost':n*orb_price,'scope':'ordinary or explicitly observed cap; not a corruption probability'}
