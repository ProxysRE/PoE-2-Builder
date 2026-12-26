"""Numerical goals over raw item stat contributions, with exact known rolls and
lower/upper bounds for unresolved rolls. No distribution within tiers is assumed.
Character-level multipliers, catalyst magnitude and resistance caps are separate.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from .engine import Engine,InvalidOperation
from .weapon_stats import WEAPON_STAT_KEYS,weapon_sheet

ALIASES={
    'strength':('additional_strength','additional_all_attributes'),
    'dexterity':('additional_dexterity','additional_all_attributes'),
    'intelligence':('additional_intelligence','additional_all_attributes'),
    'life':('base_maximum_life',),
    'spirit':('base_spirit_from_equipment',),
    'mana':('base_maximum_mana',),
    'energy_shield':('base_maximum_energy_shield',),
    'evasion_percent':('evasion_rating_+%',),
    'energy_shield_percent':('maximum_energy_shield_+%',),
    'cold_damage_percent':('cold_damage_+%',),
    'rarity':('base_item_found_rarity_+%',),
    'melee_levels':('melee_skill_gem_level_+','all_skill_gem_level_+'),
}
# All-resistance and dual-resistance stats contribute separately to each component.
for elem in ('fire','cold','lightning','chaos'):
    keys=[f'base_{elem}_damage_resistance_%']
    if elem!='chaos':keys.append('base_resist_all_elements_%')
    for a,b in (('fire','cold'),('fire','lightning'),('cold','lightning'),('fire','chaos'),('cold','chaos'),('lightning','chaos')):
        if elem in (a,b):keys.append(f'{a}_and_{b}_damage_resistance_%')
    ALIASES[elem+'_res']=tuple(keys)

@lru_cache(maxsize=16384)
def raw_totals(engine,item):
    engine.validate(item)
    if engine.cat.kind.startswith("time_lost_"):raise InvalidOperation("radius jewel requires allocated-node context; use radius_projection")
    contributions={}
    sources=[(engine.cat.bases[item.base]['implicit_stats'],item.implicit_rolls)]
    sources += [(engine.cat.mods[a.id]['stats'],a.rolls) for a in item.affixes]
    for stats,rolls in sources:
        rolls=dict(rolls)
        for s in stats:
            k=s['id']; lo,hi=sorted((s['min'],s['max']))
            if k in rolls:lo=hi=rolls[k]
            x,y=contributions.get(k,(0,0));contributions[k]=(x+lo,y+hi)
    return tuple(sorted(contributions.items()))

LOCAL_DEFENCES={
    'local_ward':('ward','local_ward',('local_ward_+%',)),
    'local_armour':('armour','local_base_physical_damage_reduction_rating',('local_physical_damage_reduction_rating_+%','local_armour_and_evasion_+%','local_armour_and_energy_shield_+%','local_armour_and_evasion_and_energy_shield_+%')),
    'local_evasion':('evasion','local_base_evasion_rating',('local_evasion_rating_+%','local_armour_and_evasion_+%','local_evasion_and_energy_shield_+%','local_armour_and_evasion_and_energy_shield_+%')),
    'local_es':('energy_shield','local_energy_shield',('local_energy_shield_+%','local_armour_and_energy_shield_+%','local_evasion_and_energy_shield_+%','local_armour_and_evasion_and_energy_shield_+%')),
}

def local_defence_bounds(engine,item,stat):
    """Unrounded local defence projection, not character effective HP.
    Unknown conditional/extra socket effects are not included."""
    prop,flat,perc=LOCAL_DEFENCES[stat]
    base=engine.cat.bases[item.base].get('properties',{}).get(prop)
    traits=dict(raw_totals(engine,item))
    if base is None:return (0.,0.)
    f=traits.get(flat,(0,0))
    p=[sum(traits.get(k,(0,0))[i] for k in perc) for i in range(2)]
    vals=[max(0,(b+x)*(1+y/100)) for b in (base['min'],base['max']) for x in f for y in p]
    q=1+item.quality/100 if item.quality_type=="armour" else 1
    return (min(vals)*q,max(vals)*q)

def bounds(engine,item,stat):
    if stat in WEAPON_STAT_KEYS:return weapon_sheet(engine,item)["stats"][stat]
    if stat in LOCAL_DEFENCES:return local_defence_bounds(engine,item,stat)
    # Explicit aliases avoid double counting or equating maximum resist with flat resist.
    totals=dict(raw_totals(engine,item))
    keys=ALIASES.get(stat,(stat,))
    vals=[totals.get(k,(0,0)) for k in keys]
    return (sum(v[0] for v in vals),sum(v[1] for v in vals))

@dataclass(frozen=True)
class StatRequirement:
    engine:Engine
    stat:str
    minimum:float
    mode:str='guaranteed'
    def __post_init__(self):
        if self.mode not in ('guaranteed','possible') or not isfinite(self.minimum):
            raise ValueError('invalid numerical goal')
        if self.stat not in ALIASES and self.stat not in LOCAL_DEFENCES and self.stat not in WEAPON_STAT_KEYS and not any(s['id']==self.stat for b in self.engine.cat.bases.values() for s in b['implicit_stats']) and not any(s['id']==self.stat for m in self.engine.cat.mods.values() for s in m['stats']):
            raise ValueError('unknown raw stat: '+self.stat)
    def reached(self,item):
        lo,hi=bounds(self.engine,item,self.stat)
        return (lo if self.mode=='guaranteed' else hi)>=self.minimum

def deficit_requirements(engine,other_gear,targets,mode='guaranteed'):
    """Item-local deficit based on supplied additive contributions excluding this item.
    Flat attributes are raw sums before percentage multipliers; caller must normalize
    target if percentage attributes apply. Negative resistance penalties are valid."""
    if any(not isfinite(v) for v in (*other_gear.values(),*targets.values())):raise ValueError('invalid target')
    return tuple(StatRequirement(engine,k,v-other_gear.get(k,0),mode) for k,v in targets.items())

def brimstone_example():
    from .engine import Catalog,Affix,WeightProfile,Operation
    from .planner import Goal
    from dataclasses import replace
    c=Catalog();e=Engine(c,WeightProfile(1000))
    i=c.make('Prismatic Ring',82,'rare',(
      Affix('ColdDamagePercent6',rolls=(('cold_damage_+%',38),)),
      Affix('ChaosResist6',rolls=(('base_chaos_damage_resistance_%',27),)),
      # Likely Greater Essence of the Infinite; exact origin not confirmed by user.
      Affix('Strength6','essence',rolls=(('additional_strength',26),))))
    i=replace(i,implicit_rolls=(('base_resist_all_elements_%',8),))
    preserve=tuple(StatRequirement(e,k,v) for k,v in [('cold_damage_percent',38),('chaos_res',27),('strength',26)])
    rows=[]
    for mode in ('guaranteed','possible'):
        goal=Goal((*preserve,*(StatRequirement(e,k,20,mode) for k in ('fire_res','cold_res','lightning_res'))))
        for tier in ('normal','greater','perfect'):
            op=Operation('exalt',tier,side='suffix')
            rows.append({'mode':mode,'tier':tier,'success_probability':e.probability(i,op,goal.reached)})
    # Threshold 24 requires the max roll of the +15–16 tier.
    for mode in ('guaranteed','possible'):
        g=Goal((*preserve,*(StatRequirement(e,k,24,mode) for k in ('fire_res','cold_res','lightning_res'))))
        rows.append({'target_each':24,'mode':mode,'tier':'perfect','success_probability':e.probability(i,Operation('exalt','perfect',side='suffix'),g.reached)})
    return {'item':'Brimstone Turn, Prismatic Ring ilvl82','raw_rolls':{k:bounds(e,i,k) for k in ('fire_res','cold_res','lightning_res','chaos_res','strength','cold_damage_percent')},'target_each':20,'assumption':'Strength marked essence provisionally; base values observed; community weights, unknown weights 1000; no catalyst or within-tier roll odds','rows':rows}
