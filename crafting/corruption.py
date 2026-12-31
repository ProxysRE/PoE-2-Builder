"""Terminal corruption model, kept separate from normal craft states.

Category odds are a labeled community scenario (not published game weights).
Observed sockets, special restrictions, singular corruption and exact conditional
enchant weights are never inferred from ordinary affix pools. Supports unique items.
"""
from dataclasses import dataclass
from math import isfinite, floor, isclose
from functools import lru_cache
import base64,gzip,json
from .engine import DATA,InvalidOperation,UnknownWeights

@lru_cache(maxsize=1)
def catalogues():
    return json.loads(gzip.decompress(base64.b64decode((DATA/'corruption_pack.json.gz.b64').read_text())))

def catalogue(category):
    if category not in catalogues():raise InvalidOperation('unsupported corruption category')
    return catalogues()[category]

@dataclass(frozen=True)
class Target:
    category:str
    rarity:str
    ilvl:int
    sockets:int=0
    corrupted:int=0 # times corrupted, NOT number of enchantments
    enchants:tuple[str,...]=()
    # Overrides for exceptional bases, socket-disabled items, disputed caster behavior.
    fourth:str|None=None

    def validate(self):
        c=catalogue(self.category)
        if self.rarity not in ('magic','rare','unique') or type(self.ilvl)!=int or not 1<=self.ilvl<=100 or type(self.sockets)!=int or self.sockets<0 or type(self.corrupted)!=int or self.corrupted not in (0,1,2):
            raise InvalidOperation('invalid corruption target')
        if self.fourth not in (None,'extra_socket','quality_change','ineffective'):raise InvalidOperation('unknown fourth branch')
        pool={r['id'] for s in ('corrupted','corruption-upgrade') for r in c[s] if r['id']}
        if len(set(self.enchants))!=len(self.enchants) or len(self.enchants)>self.corrupted or not set(self.enchants)<=pool:raise InvalidOperation('invalid observed enchantment')
        return self

def is_jewel(category):
    return category in ('ruby','emerald','sapphire','diamond') or category.startswith('time-lost-')

def fourth_branch(t):
    if t.fourth:return t.fourth
    if t.category in ('wands','staves'):
        # Disagreement in sources on current caster socket vs quality outcome:
        # require observed/caller verified categorisation rather than guess.
        raise InvalidOperation('caster fourth branch needs explicit verified override')
    if t.category in ('rings','amulets','belts','quivers','sceptres','traps'):return 'ineffective'
    return 'extra_socket'

from .availability import CURRENT_LEAGUE, require_not_blocked, CurrencyUnavailable

def distribution(target,method='vaal',omen=False,*,assume_categories=False,league=CURRENT_LEAGUE):
    """Branch probabilities; not odds for individual affixes or exact numeric rolls."""
    t=target.validate()
    if omen:
        try:require_not_blocked("Omen of Corruption",league)
        except CurrencyUnavailable as ex:raise InvalidOperation(str(ex)) from ex
    if method=='architect':
        if t.corrupted!=1 or omen:raise InvalidOperation('Architect requires once-corrupted item; no Omen')
        return {'destroy':.5,'enchant':.5}
    if method!='vaal' or t.corrupted:raise InvalidOperation('Vaal requires uncorrupted item')
    if not assume_categories:raise UnknownWeights('Vaal category probabilities are community estimates; opt into scenario')
    if is_jewel(t.category):
        names=('no_change','ineffective','enchant','unique_reroll') if t.rarity=='unique' else ('no_change','replace_affixes','enchant','add_or_remove_affix')
    else:
        names=('no_change','unique_reroll' if t.rarity=='unique' else 'replace_affixes','enchant',fourth_branch(t))
    # Omen only removes genuine no-change, not an ineffective alternative.
    return {n:1/(3 if omen else 4) for n in names if not (omen and n=='no_change')}

def enchant_pool(target,method='vaal',upgrade=False):
    """Candidates by source class and level; uncertain group rows excluded only
    for Architect when existing enchant makes compatibility unverifiable."""
    t=target.validate();c=catalogue(t.category)
    existing=[r for s in ('corrupted','corruption-upgrade') for r in c[s] if r['id'] in t.enchants]
    groups={g for r in existing for g in r['groups'] or ()}
    rows=[r for r in c['corruption-upgrade' if upgrade else 'corrupted'] if r['level']<=t.ilvl]
    if method=='architect':
        rows=[r for r in rows if r['id'] not in t.enchants and not (groups and r['groups'] and groups.intersection(r['groups']))]
        # Unknown groups retained as uncertain outcomes (cannot narrow denominator silently).
    return rows

def enchant_chance(target,desired_ids,method='vaal',*,uniform=False):
    """Conditional on enchant branch. Uniform is a sensitivity scenario, never fact."""
    rows=enchant_pool(target,method)
    if not rows:raise InvalidOperation('empty enchantment pool')
    want=set(desired_ids)
    known={r['id'] for r in rows if r['id']}
    if not want or not want<=known:raise InvalidOperation('target enchant unavailable or unresolved')
    hits=sum(r['id'] in want for r in rows)
    if not uniform and hits!=len(rows):raise UnknownWeights('individual enchantment weights unknown')
    if method=='architect' and target.enchants and any(r['groups'] is None for r in rows):
        raise UnknownWeights('unresolved group eligibility in Architect pool')
    return hits/len(rows)

def economics(probabilities,success,failed_resale,base_price,currency_price,budget=None):
    """Repeat attempts on repurchasable equivalents. Sale quotes apply to failure
    only; base price also serves as opportunity cost for already owned gear.
    Budget chance is conservative, assumes no resale funds reused mid-attempt."""
    if set(probabilities)!=set(success) or set(probabilities)!=set(failed_resale):
        raise ValueError('explicit success probability and failure resale for every branch')
    if any(not isfinite(p) or p<0 or p>1 for p in (*probabilities.values(),*success.values())) or not isclose(sum(probabilities.values()),1,abs_tol=1e-9):
        raise ValueError('invalid probability')
    if not isfinite(base_price) or base_price<=0 or not isfinite(currency_price) or currency_price<0 or any(not isfinite(v) or v<0 for v in failed_resale.values()):raise ValueError('invalid quotes')
    if 'destroy' in failed_resale and (failed_resale['destroy']!=0 or success['destroy']!=0):raise ValueError('destroyed item cannot succeed or have resale')
    if any(v>base_price+currency_price for v in failed_resale.values()):raise ValueError('failed resale exceeds total acquisition cost; repeat model not applicable')
    p=sum(probabilities[k]*success[k] for k in probabilities)
    failed_value=sum(probabilities[k]*(1-success[k])*failed_resale[k] for k in probabilities)
    net=base_price+currency_price-failed_value
    result={'success_probability':p,'net_attempt_cost':net,'expected_attempts':1/p if p else None,'net_cost_per_success':net/p if p else None,'destroy_probability':probabilities.get('destroy',0)}
    if budget is not None:
        if not isfinite(budget) or budget<0:raise ValueError('invalid budget')
        attempts=floor(budget/(base_price+currency_price))
        result.update(gross_attempts=attempts,success_within_gross_budget=1-(1-p)**attempts)
    return result

def socket_comparison(target,base_price,vaal_price,omen_price,resale,budget=None,*,league=CURRENT_LEAGUE):
    """Compare obtaining +1 socket only. Prices must be supplied, not fetched.
    The Omen may be economically worse even though it improves chance per attempt."""
    result={}
    for use_omen in (False,True):
        if use_omen:
            try:require_not_blocked('Omen of Corruption',league)
            except CurrencyUnavailable as ex:
                result['omen_unavailable']=str(ex);continue
        d=distribution(target,omen=use_omen,assume_categories=True,league=league)
        if 'extra_socket' not in d:raise InvalidOperation('target has no modeled extra socket branch')
        result['omen' if use_omen else 'plain']=economics(d,{k:float(k=='extra_socket') for k in d},{k:resale[k] for k in d},base_price,vaal_price+(omen_price if use_omen else 0),budget)
    return result

def sacrifice_removal(engine,item,target,orb):
    """Conditional on successful enchant upgrade, uniform removable explicit
    modifier scenario. Upgrade mapping is not inferred; catalogue exposes pool."""
    from .engine import JEWEL_CLASSES,WEAPON_CLASSES,DEFENCE_CLASSES
    kind=engine.cat.kind
    target.validate()
    category=kind.replace('_','-')
    if not (target.category==category or (kind in DEFENCE_CLASSES and target.category.startswith(category+'-'))) or target.ilvl!=item.ilvl or target.rarity!=item.rarity or target.corrupted!=1 or len(target.enchants)!=1:
        raise InvalidOperation('requires matching once-corrupted item with one observed enchant')
    if not any(r['id']==target.enchants[0] for r in catalogue(target.category)['corrupted']):
        raise InvalidOperation('requires an ordinary corruption enchantment')
    required='Yugul' if kind in JEWEL_CLASSES else 'Yaomac' if kind in WEAPON_CLASSES|{'quivers'} else 'Kopec' if kind in DEFENCE_CLASSES else 'Kamasa' if kind in {'rings','amulets','belts'} else None
    # Verify names in version source before using; a caller must have an eligible observed enchantment.
    if required is None or orb!=required+"'s Orb of Sacrifice" or not item.corrupted or item.rarity!='rare':
        raise InvalidOperation('wrong Sacrifice class or state')
    engine.validate(item)
    candidates=engine.removable(item)
    return {engine.validate(engine.remove(item,a)):1/len(candidates) for a in candidates}
