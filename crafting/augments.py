"""Observed socket planner. Scores are caller-provided marginal values, not DPS.
Class-specific text is kept verbatim. Unsupported lines remain visible and unscored.
"""
import base64,gzip,json,re,itertools
from functools import lru_cache
from math import isfinite
from .engine import DATA,InvalidOperation

@lru_cache(maxsize=1)
def catalogues():
    return json.loads(gzip.decompress(base64.b64decode((DATA/'augment_pack.json.gz.b64').read_text())))

def catalogue(category):
    if category not in catalogues():raise InvalidOperation('unsupported augment class; select a source slug')
    return catalogues()[category]

def numeric_effect(text):
    """Recognize only explicit, unambiguous effects. Return stats and unresolved lines."""
    effects={};unknown=[]
    patterns=[
        (r'Adds (\d+) to (\d+) (Fire|Cold|Lightning|Physical|Chaos) Damage', lambda m:{'flat_'+m[3].lower()+'_avg':(int(m[1])+int(m[2]))/2}),
        (r'\+(\d+)% to (Fire|Cold|Lightning|Chaos) Resistance',lambda m:{m[2].lower()+'_res':int(m[1])}),
        (r'\+(\d+)% to all Elemental Resistances',lambda m:{x+'_res':int(m[1]) for x in ('fire','cold','lightning')}),
        (r'(\d+)% increased (Skill Speed|Attack Speed|Freeze Buildup|Physical Damage|Rarity of Items found|Armour, Evasion and Energy Shield|Attack Damage against Rare or Unique Enemies)',lambda m:{'increased_'+m[2].lower().replace(',','').replace(' ','_'):int(m[1])}),
        (r'Gain (\d+)% of Damage as Extra Damage of all Elements',lambda m:{'extra_'+x+'_pct':int(m[1]) for x in ('fire','cold','lightning')}),
        (r'\+(\d+) to Level of all Attack Skills',lambda m:{'attack_skill_levels':int(m[1])}),
        (r'\+(\d+) to maximum Life',lambda m:{'life':int(m[1])}),
        (r'\+(\d+) to maximum Mana',lambda m:{'mana':int(m[1])}),
    ]
    for line in text.splitlines():
        for pattern,parse in patterns:
            m=re.fullmatch(pattern,line.strip(),flags=re.I)
            if m:
                for k,v in parse(m).items():effects[k]=effects.get(k,0)+v
                break
        else:unknown.append(line)
    return effects,unknown

def compare(category,slots,prices,values,budget,bonded_slots=(),max_results=20):
    """Enumerate ordered combinations in *observed* sockets. Empty slots are None.
    Existing locked augments cannot be overwritten. Cost charges replacements only.
    Requires explicit finite prices; no assumption about market availability.
    Bonded slots are caller-observed active effects, never inferred from rune count.
    Scores are additive sensitivities supplied by caller, not character multipliers.
    """
    cat=catalogue(category);entries=cat['entries']
    if not 1<=len(slots)<=4 or any(i not in range(len(slots)) for i in bonded_slots) or not isfinite(budget) or budget<0 or max_results<1:
        raise InvalidOperation('invalid observed sockets/budget')
    if any(n not in entries for n in slots if n is not None) or any(n not in entries or not isfinite(p) or p<0 for n,p in prices.items()) or any(not isfinite(v) for v in values.values()):
        raise InvalidOperation('unknown augment or invalid quote/value')
    choices=[]
    for old in slots:
        if old is not None and entries[old]['locked']:choices.append([old])
        else:choices.append(list(dict.fromkeys([old,*prices])))
    if __import__('math').prod(map(len,choices))>250000:raise InvalidOperation('combination cap: narrow candidate list')
    results=[]
    for combo in itertools.product(*choices):
        # Do not recommend duplicate special augments until their limits are verified.
        if any(combo.count(n)>max(1,slots.count(n)) for n in set(combo) if n is not None and entries[n]['type']!='rune'):continue
        cost=sum(prices[n] for n,old in zip(combo,slots) if n!=old)
        if cost>budget:continue
        effects={};unknown=[]
        for i,n in enumerate(combo):
            if n is None:continue
            entry=entries[n]
            lines=[entry['effect']]
            if i in bonded_slots and entry['bonded']:lines.append(entry['bonded'])
            for line in lines:
                stats,other=numeric_effect(line)
                for k,v in stats.items():effects[k]=effects.get(k,0)+v
                unknown.extend((i,n,x) for x in other)
        score=sum(values.get(k,0)*v for k,v in effects.items())
        results.append({'slots':combo,'cost':cost,'score':score,'effects':effects,'unscored':unknown})
    results.sort(key=lambda x:(-x['score'],x['cost'],str(x['slots'])))
    return {'source':cat['source'],'model':'caller marginal score, not DPS; unscored effects excluded; no unique stacking or bonded mechanics inferred','evaluated':len(results),'results':results[:max_results]}
