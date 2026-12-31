"""Class-scoped jewellery crafting model. Game eligibility and uncertain probability weights are separate."""
from __future__ import annotations
from dataclasses import dataclass, replace
from pathlib import Path
from functools import lru_cache
import json
import gzip, base64
from .weapon_classes import PACK_INDEX, OFFHAND_CLASSES, MARTIAL_CLASSES, WEAPON_CLASSES
from .jewel_classes import JEWEL_CLASSES
import random
from math import isfinite
from .availability import CURRENT_LEAGUE, CurrencyUnavailable, require_not_blocked, modeled_omens

DATA = Path(__file__).parent / "data"

class InvalidOperation(ValueError): pass
class UnknownWeights(ValueError): pass

@dataclass(frozen=True, order=True)
class Affix:
    id: str
    origin: str = "natural"
    fractured: bool = False
    rolls: tuple[tuple[str,float], ...] = ()  # observed raw (pre-quality) stat values

@dataclass(frozen=True)
class Item:
    base: str
    ilvl: int
    rarity: str = "normal"
    affixes: tuple[Affix, ...] = ()
    corrupted: bool = False
    quality: int = 0
    quality_type: str | None = None
    implicit_rolls: tuple[tuple[str,float], ...] = ()

@dataclass(frozen=True)
class WeightProfile:
    # None = refuse to fabricate missing weights.
    missing_weight: float | None = None
    side_model: str = "weighted"  # alternative: equal available sides
    uniform_multi_essence: bool = False  # explicit assumption for attribute/Mark outcomes

@dataclass(frozen=True)
class Operation:
    kind: str
    tier: str = "normal"
    side: str | None = None
    force: str | None = None
    marks: tuple[tuple[str,str], ...] = ()  # (affix ID, material); one bench reveal
    omens: tuple[str, ...] = ()  # explicit extras; unsupported mechanics must not silently become ordinary rolls

FLOORS = {
    "transmute": {"normal": 0, "greater": 44, "perfect": 70},
    "augment": {"normal": 0, "greater": 44, "perfect": 70},
    "regal": {"normal": 0, "greater": 35, "perfect": 50},
    "exalt": {"normal": 0, "greater": 35, "perfect": 50},
    "chaos": {"normal": 0, "greater": 35, "perfect": 50},
}
ITEM_CLASSES=("rings","amulets","belts","body_armours","helmets","gloves","boots",*PACK_INDEX,*JEWEL_CLASSES)
ARMOUR_CLASSES={"body_armours","helmets","gloves","boots"}
DEFENCE_CLASSES=ARMOUR_CLASSES|OFFHAND_CLASSES

@lru_cache(maxsize=5)
def load_weapon_pack(index):
    return json.loads(gzip.decompress(base64.b64decode((DATA/f"weapon_pack_{index}.json.gz.b64").read_text())))

@lru_cache(maxsize=1)
def load_jewel_pack():
    return json.loads(gzip.decompress(base64.b64decode((DATA/"jewel_pack.json.gz.b64").read_text())))

class Catalog:
    def __init__(self,kind="rings"):
        if kind not in ITEM_CLASSES: raise InvalidOperation("unsupported item class")
        self.kind=kind
        if kind in JEWEL_CLASSES:
            entry=load_jewel_pack()[kind]
            d=entry["catalog"];guaranteed=entry["guaranteed"];wd=entry["weights"]
        elif kind in PACK_INDEX:
            entry=load_weapon_pack(PACK_INDEX[kind])["classes"][kind]
            d=entry["catalog"];guaranteed=entry["guaranteed"];wd=entry["weights"]
        else:
            path=DATA/(kind+".json")
            d=json.loads(path.read_text() if path.exists() else gzip.decompress(base64.b64decode((DATA/(kind+".json.gz.b64")).read_text())))
            guaranteed=json.loads((DATA/("guaranteed_"+kind+".json")).read_text())
            wd=json.loads((DATA/("weights_"+kind+".json")).read_text())
        self.pools={k:frozenset(v) for k,v in d.get("pools",{}).items()}
        self.bases = {b["id"]: b for b in d["bases"]}
        self.mods = {m["id"]: m for m in d["mods"]}
        self.mods.update(guaranteed["special_mods"])
        self.guaranteed = guaranteed["rules"]
        self.weights=wd["weights"]
        self.pool_weights=wd.get("pool_weights",{})
        self.natural_domain = "misc" if kind in JEWEL_CLASSES else "item"
        self.natural = tuple(m["id"] for m in d["mods"] if m["domain"] == self.natural_domain and not m["essence_only"])
    def allowed(self,base,mod):
        pool=self.bases[base].get("pool")
        return pool is None or mod in self.pools[pool]
    def essence_allowed(self,base,mod):
        pool=self.bases[base].get("pool")
        return any(mod in r["mods"] and ("pools_by_mod" not in r or pool in r["pools_by_mod"].get(mod,[])) for r in self.guaranteed.values())
    def base_id(self, name):
        if name in self.bases: return name
        matches = [k for k,b in self.bases.items() if b["name"].casefold() == name.casefold()]
        if len(matches) != 1: raise InvalidOperation(f"Unknown/ambiguous base: {name}")
        return matches[0]
    def make(self, base, ilvl, rarity="normal", affixes=()):
        return Item(self.base_id(base), ilvl, rarity, tuple(sorted(affixes)))

class Engine:
    def __init__(self, catalog=None, profile=WeightProfile(), *, league=CURRENT_LEAGUE):
        self.cat = catalog or Catalog()
        self.profile = profile
        self.league = league
        if profile.side_model not in {"weighted","equal"}: raise ValueError("side_model")
        if profile.missing_weight is not None and profile.missing_weight <= 0: raise ValueError("missing_weight")
    def check_operation_currency(self, op):
        try:
            for name in (*modeled_omens(op), *op.omens, *(m for _, m in op.marks), *((op.force,) if op.force else ())):
                require_not_blocked(name, self.league)
        except CurrencyUnavailable as ex:
            raise InvalidOperation(str(ex)) from ex
        if op.omens:
            raise UnknownWeights("explicit extra omen effects not modeled; use the supported kind/side operation instead")
        if op.force and op.kind not in {"essence","alloy","flux","liquid"}:
            raise InvalidOperation("unexpected forced currency for operation")
    def limits(self, item):
        b = self.cat.bases[item.base]
        if item.rarity == "normal": return {"prefix":0,"suffix":0}
        if item.rarity == "magic": return {s:1 if self.cat.kind in JEWEL_CLASSES else max(0,b[s+"_limit"]-2) for s in ("prefix","suffix")}
        if item.rarity == "rare":
            limits={s:b[s+"_limit"] for s in ("prefix","suffix")}
            if self.cat.kind in JEWEL_CLASSES:
                for a in item.affixes:
                    m=self.cat.mods.get(a.id,{})
                    for stat in m.get("stats",[]):
                        for side in limits:
                            if stat["id"]=="local_maximum_"+side+"es_allowed_+":limits[side]+=stat["max"] if stat["min"]==stat["max"] else 0
            return limits
        raise InvalidOperation("unsupported rarity")
    @lru_cache(maxsize=16384)
    def validate(self,item):
        if item.base not in self.cat.bases or not 1 <= item.ilvl <= 100: raise InvalidOperation("invalid base/ilvl")
        if not isinstance(item.quality,int) or item.quality<0: raise InvalidOperation("invalid quality")
        if item.ilvl < self.cat.bases[item.base]["drop_level"]: raise InvalidOperation("ilvl below base drop level")
        self._validate_rolls(item.implicit_rolls,self.cat.bases[item.base]["implicit_stats"])
        seen=set(); occupied={"prefix":0,"suffix":0}
        for a in item.affixes:
            if a.id not in self.cat.mods: raise InvalidOperation("unknown affix")
            m=self.cat.mods[a.id]
            self._validate_rolls(a.rolls,m["stats"])
            if not self.cat.allowed(item.base,a.id) and not (a.origin=="essence" and self.cat.essence_allowed(item.base,a.id)):
                raise InvalidOperation("modifier not eligible for base")
            if seen.intersection(m["groups"]): raise InvalidOperation("duplicate modifier group")
            seen.update(m["groups"]); occupied[m["side"]]+=1
            if a.origin not in {"natural","essence","desecrated","special"}: raise InvalidOperation("unknown origin")
            if a.origin=="natural" and (a.id not in self.cat.weights or m["level"]>item.ilvl): raise InvalidOperation("illegal natural affix")
            if a.origin=="essence" and (m["domain"] not in {self.cat.natural_domain,"crafted"} or (self.cat.kind in (ARMOUR_CLASSES|set(PACK_INDEX)|set(JEWEL_CLASSES)) and not self.cat.essence_allowed(item.base,a.id))): raise InvalidOperation("illegal essence affix")
            if a.origin=="natural" and m["domain"]!=self.cat.natural_domain: raise InvalidOperation("special mod cannot roll naturally")
            if a.origin=="desecrated" and m["domain"] not in {self.cat.natural_domain,"desecrated"}: raise InvalidOperation("invalid desecrated mod")
        if any(occupied[s]>n for s,n in self.limits(item).items()): raise InvalidOperation("too many affixes")
        if sum(a.origin=="desecrated" for a in item.affixes)>1: raise InvalidOperation("multiple desecrations")
        if any(a.fractured and a.origin=="desecrated" for a in item.affixes): raise InvalidOperation("desecrated cannot be fractured")
        if sum(a.origin=="essence" or self.cat.mods[a.id]["domain"]=="crafted" for a in item.affixes)>1: raise InvalidOperation("only one crafted modifier")
        if any(a.id.startswith("Crafted:AbyssMark:") for a in item.affixes) and any(a.origin=="desecrated" for a in item.affixes): raise InvalidOperation("mark conflicts with desecrated modifier")
        if any(a.id in {"Crafted:BreachMaxQuality","CraftedJewelAdditionalPrefixAllowed","CraftedJewelAdditionalSuffixAllowed"} and not a.fractured for a in item.affixes): raise InvalidOperation("this crafted modifier must be fractured")
        from .quality import CATALYSTS, REFINED_CATALYSTS, max_quality
        if self.cat.kind in (DEFENCE_CLASSES|MARTIAL_CLASSES):
            expected="armour" if self.cat.kind in DEFENCE_CLASSES else "martial"
            if item.quality>max_quality(self,item) or (item.quality and item.quality_type!=expected):
                raise InvalidOperation("invalid equipment quality cap/type")
        elif self.cat.kind in JEWEL_CLASSES:
            if item.quality>max_quality(self,item) or (item.quality and item.quality_type not in REFINED_CATALYSTS):raise InvalidOperation("invalid jewel quality")
        elif item.quality and (self.cat.kind not in {"rings","amulets"} or item.quality>max_quality(self,item) or item.quality_type not in CATALYSTS):
            raise InvalidOperation("invalid quality cap/type")
        return item
    @staticmethod
    def _validate_rolls(rolls,stats):
        keys={x["id"]:(min(x["min"],x["max"]),max(x["min"],x["max"])) for x in stats}
        if len(dict(rolls))!=len(rolls): raise InvalidOperation("duplicate observed stat")
        for k,v in rolls:
            if k not in keys or not isinstance(v,(int,float)) or not isfinite(v) or not keys[k][0]<=v<=keys[k][1]:
                raise InvalidOperation("observed raw stat outside range: "+k)
    def add(self,item,a):
        return self.validate(replace(item,affixes=tuple(sorted((*item.affixes,a)))))
    def remove(self,item,a):
        if a.fractured: raise InvalidOperation("fractured mod is protected")
        return replace(item,affixes=tuple(x for x in item.affixes if x!=a))
    @lru_cache(maxsize=4096)
    def eligible(self,item,side=None,floor=0):
        self.validate(item)
        if side not in {None,"prefix","suffix"}: raise InvalidOperation("invalid side")
        groups={g for a in item.affixes for g in self.cat.mods[a.id]["groups"]}
        occupied={s:sum(self.cat.mods[a.id]["side"]==s for a in item.affixes) for s in ("prefix","suffix")}
        limits=self.limits(item)
        if floor>item.ilvl: raise InvalidOperation("item level below currency minimum")
        candidates=tuple(k for k in self.cat.natural if
            self.cat.allowed(item.base,k) and self.cat.mods[k]["level"] <= item.ilvl and
            (side is None or self.cat.mods[k]["side"]==side) and
            occupied[self.cat.mods[k]["side"]]<limits[self.cat.mods[k]["side"]] and
            not groups.intersection(self.cat.mods[k]["groups"]))
        if not floor: return candidates
        # The tooltip preserves a family's highest available tier when the floor
        # would otherwise exclude its entire type. Types use group + side here.
        buckets={}
        for k in candidates:
            m=self.cat.mods[k]
            buckets.setdefault((m["side"],m.get("type"),tuple(m["groups"])),[]).append(k)
        allowed=[]
        for keys in buckets.values():
            high=[k for k in keys if self.cat.mods[k]["level"]>=floor]
            if not high:
                top=max(self.cat.mods[k]["level"] for k in keys)
                high=[k for k in keys if self.cat.mods[k]["level"]==top]
            allowed.extend(high)
        return tuple(allowed)
    def weight(self,k,base=None):
        if self.cat.pool_weights and base is not None:
            w=self.cat.pool_weights.get(self.cat.bases[base].get("pool"),{}).get(k)
        else:w=self.cat.weights.get(k,{}).get("weight")
        if w is None:
            if self.profile.missing_weight is None: raise UnknownWeights(k)
            return self.profile.missing_weight
        return float(w)
    @lru_cache(maxsize=4096)
    def add_distribution(self,item,side=None,floor=0):
        ids=self.eligible(item,side,floor)
        if not ids: raise InvalidOperation("no eligible modifier")
        weights=[self.weight(k,item.base) for k in ids]
        if self.profile.side_model=="equal" and side is None:
            sides={self.cat.mods[k]["side"] for k in ids}
            sums={s:sum(w for k,w in zip(ids,weights) if self.cat.mods[k]["side"]==s) for s in sides}
            weights=[w/sums[self.cat.mods[k]["side"]]/len(sides) for k,w in zip(ids,weights)]
        total=sum(weights)
        return tuple((k,w/total) for k,w in zip(ids,weights))
    def prepare(self,item,op):
        self.validate(item)
        if item.corrupted: raise InvalidOperation("corrupted item")
        kind="chaos" if op.kind=="whittle" else op.kind
        if kind not in FLOORS or op.tier not in FLOORS[kind]: raise InvalidOperation("unsupported operation/tier")
        if self.cat.kind in JEWEL_CLASSES and op.tier!="normal":raise InvalidOperation("jewel modifiers have no tiers; use ordinary currency")
        if FLOORS[kind][op.tier]>item.ilvl: raise InvalidOperation("item level below currency minimum")
        if op.kind=="whittle" and op.side: raise InvalidOperation("combined whittling/direction not modeled")
        required={"transmute":"normal","augment":"magic","regal":"magic","exalt":"rare","chaos":"rare"}
        if item.rarity!=required[kind]: raise InvalidOperation("wrong rarity")
        if op.kind in {"transmute","regal"}:
            item=replace(item,rarity="magic" if op.kind=="transmute" else "rare")
        if op.kind in {"transmute","augment","regal"} and op.side is not None:
            raise InvalidOperation("unverified directional restriction for this currency")
        return item,FLOORS[kind][op.tier]
    def removable(self,item,side=None,origin=None,lowest=False):
        if side not in {None,"prefix","suffix"}: raise InvalidOperation("invalid side")
        a=[a for a in item.affixes if not a.fractured and (side is None or self.cat.mods[a.id]["side"]==side) and (origin is None or a.origin==origin)]
        if lowest and a:
            level=min(self.cat.mods[x.id]["level"] for x in a)
            a=[x for x in a if self.cat.mods[x.id]["level"]==level]
        if not a: raise InvalidOperation("no removable affix")
        return a
    def _remove_probs(self,item,op):
        if item.corrupted or item.rarity not in {"magic","rare"}: raise InvalidOperation("cannot remove")
        if op.kind=="annul_light" and op.side: raise InvalidOperation("Light + direction not modeled")
        return self.removable(item,op.side,origin="desecrated" if op.kind=="annul_light" else None,lowest=op.kind=="whittle")
    def guaranteed_distribution(self,item,name,side=None):
        """Conditional outcomes for verified ring-specific essences/alloys.
        A full target side forces removal from that side; an omen restricts removal.
        Multi-output relative weights are unknown unless caller enables scenario.
        """
        self.validate(item)
        rule=self.cat.guaranteed.get(name)
        if item.corrupted or not rule or side not in {None,"prefix","suffix"}: raise InvalidOperation("unsupported guaranteed operation")
        if rule["kind"]=="upgrade" and (item.rarity!="magic" or side): raise InvalidOperation("requires magic item without crystallisation")
        if rule["kind"]=="replace" and item.rarity!="rare": raise InvalidOperation("requires rare item")
        if any(a.origin=="essence" or self.cat.mods[a.id]["domain"]=="crafted" for a in item.affixes): raise InvalidOperation("existing crafted modifier; remove it first")
        if rule.get("fractured") and any(a.fractured for a in item.affixes): raise InvalidOperation("existing fracture")
        if name=="Essence of the Abyss" and any(a.origin=="desecrated" for a in item.affixes): raise InvalidOperation("desecrated item")
        existing={g for a in item.affixes for g in self.cat.mods[a.id]["groups"]}
        options=[]
        for k in rule["mods"]:
            if "pools_by_mod" in rule and self.cat.bases[item.base].get("pool") not in rule["pools_by_mod"].get(k,[]):continue
            m=self.cat.mods[k]
            # Do not let a perfect essence replace its own existing mod group.
            if existing.intersection(m["groups"]): continue
            a=Affix(k,"essence",rule.get("fractured",False))
            if rule["kind"]=="upgrade":
                try: branches=[self.add(replace(item,rarity="rare"),a)]
                except InvalidOperation: continue
            else:
                try: removable=self.removable(item,side)
                except InvalidOperation: continue
                branches=[]
                for rem in removable:
                    try: branches.append(self.add(self.remove(item,rem),a))
                    except InvalidOperation: continue
            if branches: options.append(branches)
        if not options: raise InvalidOperation("guaranteed modifier blocked or no legal removal")
        if len(options)>1 and not self.profile.uniform_multi_essence:
            raise UnknownWeights("multi-output guaranteed currency: "+name)
        result={}
        for branches in options:
            for t in branches: result[t]=result.get(t,0)+1/(len(options)*len(branches))
        return result
    def essence(self,item,name):
        d=self.guaranteed_distribution(item,name)
        if len(d)!=1: raise InvalidOperation("non-deterministic essence: use exact/draw")
        return next(iter(d))
    def observed_desecration(self,item,offered,chosen,removed=None):
        """Conditional operation; no probability assigned to acquiring offered options."""
        self.validate(item)
        if item.corrupted or item.rarity!="rare" or chosen not in offered or not 1<=len(offered)<=3: raise InvalidOperation("invalid observed reveal")
        if any(a.origin=="desecrated" for a in item.affixes): raise InvalidOperation("already desecrated")
        m=self.cat.mods.get(chosen)
        if not m or m["domain"] not in {self.cat.natural_domain,"desecrated"} or m["level"]>item.ilvl: raise InvalidOperation("unsupported revealed mod")
        marks=[a for a in item.affixes if a.id.startswith("Crafted:AbyssMark:")]
        if marks:
            if removed is not None: raise InvalidOperation("mark replaces itself, not another affix")
            if self.cat.mods[marks[0].id]["side"]!=m["side"]: raise InvalidOperation("reveal must replace Mark on its side")
            item=self.remove(item,marks[0])
        elif removed is not None:
            # Conditional on observed removal, not a way to choose the removed mod.
            if len(item.affixes)<sum(self.limits(item).values()): raise InvalidOperation("random removal on non-full item not modeled")
            candidates=[a for a in item.affixes if a.id==removed and not a.fractured]
            if len(candidates)!=1: raise InvalidOperation("invalid observed removed modifier")
            item=self.remove(item,candidates[0])
        return self.add(item,Affix(chosen,"desecrated"))
    def _double_exalt_prepare(self,item,op):
        state,floor=self.prepare(item,Operation("exalt",op.tier,side=op.side))
        if op.side not in (None,"prefix","suffix"):raise InvalidOperation("invalid double exalt side")
        sides=(op.side,) if op.side else ("prefix","suffix")
        free=sum(self.limits(state)[side]-sum(self.cat.mods[a.id]["side"]==side for a in state.affixes) for side in sides)
        if free<2:raise InvalidOperation("double exalt requires two available slots on eligible side(s)")
        return state,floor
    def exact(self,item,op):
        """Distribution for one atomic operation. No hidden defaults for weights."""
        self.check_operation_currency(op)
        self.validate(item)
        if item.corrupted: raise InvalidOperation("corrupted item")
        if op.kind=="double_exalt":
            state,floor=self._double_exalt_prepare(item,op)
            result={}
            for k,p in self.add_distribution(state,op.side,floor):
                mid=self.add(state,Affix(k))
                for j,q in self.add_distribution(mid,op.side,floor):
                    t=self.add(mid,Affix(j))
                    result[t]=result.get(t,0.)+p*q
            return result
        if op.kind=="liquid":
            if self.cat.kind not in JEWEL_CLASSES or not op.force or op.side:raise InvalidOperation("unsupported liquid emotion or direction")
            return self.guaranteed_distribution(item,op.force)
        if op.kind in {"essence","alloy"}:
            if self.cat.kind in JEWEL_CLASSES or not op.force or (op.kind=="alloy") != op.force.endswith(" Alloy"): raise InvalidOperation("wrong guaranteed currency family")
            return self.guaranteed_distribution(item,op.force,op.side)
        if op.kind in {"annul","annul_light"}:
            a=self._remove_probs(item,op)
            return {self.remove(item,x):1/len(a) for x in a}
        if op.kind=="flux":
            from .flux import exact_flux
            return exact_flux(self,item,op.force)
        if op.kind=="reforge":
            from .forging import exact_reforge
            return exact_reforge(self,item,op.marks)
        if op.kind=="fracture":
            candidates=[a for a in item.affixes if a.origin!="desecrated" and not a.fractured and not a.id.startswith("Crafted:AbyssMark:")]
            if item.rarity!="rare" or len(candidates)<4 or any(a.fractured for a in item.affixes): raise InvalidOperation("fracture requires unfractured rare with >=4 fracturable affixes")
            return {self.validate(replace(item,affixes=tuple(sorted(replace(x,fractured=True) if x==a else x for x in item.affixes)))):1/len(candidates) for a in candidates}
        state,floor=self.prepare(item,op)
        result={}
        if op.kind in {"chaos","whittle"}:
            # Direction refers to removal only; directional addition needs separate evidence.
            a=self.removable(state,op.side,lowest=op.kind=="whittle")
            branches=[(self.remove(state,x),1/len(a)) for x in a]
            side=None
        else: branches=[(state,1.)]; side=op.side
        for s,p in branches:
            for k,q in self.add_distribution(s,side,floor):
                nxt=self.add(s,Affix(k))
                result[nxt]=result.get(nxt,0.)+p*q
        return result
    def draw(self,item,op,rng):
        self.check_operation_currency(op)
        self.validate(item)
        if item.corrupted: raise InvalidOperation("corrupted item")
        if op.kind=="reforge":
            from .forging import draw_reforge
            return draw_reforge(self,item,op.marks,rng)
        if op.kind in {"essence","alloy","flux","liquid"}:
            d=self.exact(item,op)
            return rng.choices(list(d),weights=list(d.values()),k=1)[0]
        if op.kind in {"annul","annul_light"}:
            return self.remove(item,rng.choice(self._remove_probs(item,op)))
        if op.kind=="fracture":
            d=self.exact(item,op)
            return rng.choice(list(d))
        if op.kind=="alchemy":
            self.validate(item)
            if item.corrupted or item.rarity!="normal": raise InvalidOperation("only normal -> rare alchemy modeled")
            state=replace(item,rarity="rare")
            for _ in range(4): state=self._draw_add(state,None,0,rng)
            return state
        if op.kind=="double_exalt":
            s,f=self._double_exalt_prepare(item,op)
            return self._draw_add(self._draw_add(s,op.side,f,rng),op.side,f,rng)
        s,f=self.prepare(item,op)
        side=op.side
        if op.kind in {"chaos","whittle"}:
            s=self.remove(s,rng.choice(self.removable(s,side,lowest=op.kind=="whittle")))
            side=None
        return self._draw_add(s,side,f,rng)
    def _draw_add(self,s,side,floor,rng):
        d=self.add_distribution(s,side,floor)
        k=rng.choices([k for k,p in d],weights=[p for k,p in d],k=1)[0]
        return self.add(s,Affix(k))
    def probability(self,item,op,predicate):
        return sum(p for state,p in self.exact(item,op).items() if predicate(state))
