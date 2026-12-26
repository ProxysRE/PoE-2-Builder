"""Ring crafting model. Game eligibility and uncertain probability weights are separate."""
from __future__ import annotations
from dataclasses import dataclass, replace
from pathlib import Path
from functools import lru_cache
import json
import random

DATA = Path(__file__).parent / "data"

class InvalidOperation(ValueError): pass
class UnknownWeights(ValueError): pass

@dataclass(frozen=True, order=True)
class Affix:
    id: str
    origin: str = "natural"
    fractured: bool = False

@dataclass(frozen=True)
class Item:
    base: str
    ilvl: int
    rarity: str = "normal"
    affixes: tuple[Affix, ...] = ()
    corrupted: bool = False
    quality: int = 0

@dataclass(frozen=True)
class WeightProfile:
    # None = refuse to fabricate missing weights.
    missing_weight: float | None = None
    side_model: str = "weighted"  # alternative: equal available sides

@dataclass(frozen=True)
class Operation:
    kind: str
    tier: str = "normal"
    side: str | None = None
    force: str | None = None

FLOORS = {
    "transmute": {"normal": 0, "greater": 44, "perfect": 70},
    "augment": {"normal": 0, "greater": 44, "perfect": 70},
    "regal": {"normal": 0, "greater": 35, "perfect": 50},
    "exalt": {"normal": 0, "greater": 35, "perfect": 50},
    "chaos": {"normal": 0, "greater": 35, "perfect": 50},
}
# Ring-specific outcomes verified by displayed magnitude, not essence name.
# The ordinary tier's natural ilvl is not used as an essence requirement.
ESSENCES = {
    "Essence of Insulation": ("FireResist4", 28),
    "Greater Essence of Insulation": ("FireResist6", 48),
}

class Catalog:
    def __init__(self):
        d = json.loads((DATA / "rings.json").read_text())
        self.bases = {b["id"]: b for b in d["bases"]}
        self.mods = {m["id"]: m for m in d["mods"]}
        self.weights = json.loads((DATA / "weights_rings.json").read_text())["weights"]
        self.natural = tuple(m["id"] for m in d["mods"] if m["domain"] == "item" and not m["essence_only"])
    def base_id(self, name):
        if name in self.bases: return name
        matches = [k for k,b in self.bases.items() if b["name"].casefold() == name.casefold()]
        if len(matches) != 1: raise InvalidOperation(f"Unknown/ambiguous base: {name}")
        return matches[0]
    def make(self, base, ilvl, rarity="normal", affixes=()):
        return Item(self.base_id(base), ilvl, rarity, tuple(sorted(affixes)))

class Engine:
    def __init__(self, catalog=None, profile=WeightProfile()):
        self.cat = catalog or Catalog()
        self.profile = profile
        if profile.side_model not in {"weighted","equal"}: raise ValueError("side_model")
        if profile.missing_weight is not None and profile.missing_weight <= 0: raise ValueError("missing_weight")
    def limits(self, item):
        b = self.cat.bases[item.base]
        if item.rarity == "normal": return {"prefix":0,"suffix":0}
        if item.rarity == "magic": return {"prefix":1,"suffix":1}
        if item.rarity == "rare": return {s:b[s+"_limit"] for s in ("prefix","suffix")}
        raise InvalidOperation("unsupported rarity")
    @lru_cache(maxsize=16384)
    def validate(self,item):
        if item.base not in self.cat.bases or not 1 <= item.ilvl <= 100: raise InvalidOperation("invalid base/ilvl")
        if item.ilvl < self.cat.bases[item.base]["drop_level"]: raise InvalidOperation("ilvl below base drop level")
        seen=set(); occupied={"prefix":0,"suffix":0}
        for a in item.affixes:
            if a.id not in self.cat.mods: raise InvalidOperation("unknown affix")
            m=self.cat.mods[a.id]
            if seen.intersection(m["groups"]): raise InvalidOperation("duplicate modifier group")
            seen.update(m["groups"]); occupied[m["side"]]+=1
            if a.origin not in {"natural","essence","desecrated","special"}: raise InvalidOperation("unknown origin")
            if a.origin=="natural" and (a.id not in self.cat.weights or m["level"]>item.ilvl): raise InvalidOperation("illegal natural affix")
            if a.origin=="essence" and m["domain"]!="item": raise InvalidOperation("illegal essence affix")
        if any(occupied[s]>n for s,n in self.limits(item).items()): raise InvalidOperation("too many affixes")
        if sum(a.fractured for a in item.affixes)>1 or sum(a.origin=="desecrated" for a in item.affixes)>1: raise InvalidOperation("multiple fractures/desecrations")
        return item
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
        return tuple(k for k in self.cat.natural if
            floor <= self.cat.mods[k]["level"] <= item.ilvl and
            (side is None or self.cat.mods[k]["side"]==side) and
            occupied[self.cat.mods[k]["side"]]<limits[self.cat.mods[k]["side"]] and
            not groups.intersection(self.cat.mods[k]["groups"]))
    def weight(self,k):
        w=self.cat.weights.get(k,{}).get("weight")
        if w is None:
            if self.profile.missing_weight is None: raise UnknownWeights(k)
            return self.profile.missing_weight
        return float(w)
    @lru_cache(maxsize=4096)
    def add_distribution(self,item,side=None,floor=0):
        ids=self.eligible(item,side,floor)
        if not ids: raise InvalidOperation("no eligible modifier")
        weights=[self.weight(k) for k in ids]
        if self.profile.side_model=="equal" and side is None:
            sides={self.cat.mods[k]["side"] for k in ids}
            sums={s:sum(w for k,w in zip(ids,weights) if self.cat.mods[k]["side"]==s) for s in sides}
            weights=[w/sums[self.cat.mods[k]["side"]]/len(sides) for k,w in zip(ids,weights)]
        total=sum(weights)
        return tuple((k,w/total) for k,w in zip(ids,weights))
    def prepare(self,item,op):
        self.validate(item)
        if item.corrupted: raise InvalidOperation("corrupted item")
        if op.kind not in FLOORS or op.tier not in FLOORS[op.kind]: raise InvalidOperation("unsupported operation/tier")
        required={"transmute":"normal","augment":"magic","regal":"magic","exalt":"rare","chaos":"rare"}
        if item.rarity!=required[op.kind]: raise InvalidOperation("wrong rarity")
        if op.kind in {"transmute","regal"}:
            item=replace(item,rarity="magic" if op.kind=="transmute" else "rare")
        if op.kind in {"transmute","augment","regal"} and op.side is not None:
            raise InvalidOperation("unverified directional restriction for this currency")
        return item,FLOORS[op.kind][op.tier]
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
    def essence(self,item,name):
        self.validate(item)
        if item.corrupted or item.rarity!="magic" or name not in ESSENCES: raise InvalidOperation("unsupported essence or item")
        k,level=ESSENCES[name]
        if item.ilvl<level: raise InvalidOperation("below modeled essence minimum")
        return self.add(replace(item,rarity="rare"),Affix(k,"essence"))
    def observed_desecration(self,item,offered,chosen):
        """Conditional operation; no probability assigned to acquiring offered options."""
        self.validate(item)
        if item.corrupted or item.rarity!="rare" or chosen not in offered or not 1<=len(offered)<=3: raise InvalidOperation("invalid observed reveal")
        if any(a.origin=="desecrated" for a in item.affixes): raise InvalidOperation("already desecrated")
        m=self.cat.mods.get(chosen)
        if not m or m["domain"] not in {"item","desecrated"} or m["level"]>item.ilvl: raise InvalidOperation("unsupported revealed mod")
        return self.add(item,Affix(chosen,"desecrated"))
    def exact(self,item,op):
        """Distribution for one atomic operation. No hidden defaults for weights."""
        self.validate(item)
        if item.corrupted: raise InvalidOperation("corrupted item")
        if op.kind=="essence": return {self.essence(item,op.force):1.0}
        if op.kind in {"annul","annul_light","whittle"}:
            a=self._remove_probs(item,op)
            return {self.remove(item,x):1/len(a) for x in a}
        if op.kind=="fracture":
            if item.rarity!="rare" or len(item.affixes)<4 or any(a.fractured for a in item.affixes): raise InvalidOperation("fracture requires unfractured rare with >=4 affixes")
            return {replace(item,affixes=tuple(sorted(replace(x,fractured=True) if x==a else x for x in item.affixes))):1/len(item.affixes) for a in item.affixes}
        state,floor=self.prepare(item,op)
        result={}
        if op.kind=="chaos":
            # Direction refers to removal only; directional addition needs separate evidence.
            a=self.removable(state,op.side)
            branches=[(self.remove(state,x),1/len(a)) for x in a]
            side=None
        else: branches=[(state,1.)]; side=op.side
        for s,p in branches:
            for k,q in self.add_distribution(s,side,floor):
                nxt=self.add(s,Affix(k))
                result[nxt]=result.get(nxt,0.)+p*q
        return result
    def draw(self,item,op,rng):
        if op.kind=="essence": return self.essence(item,op.force)
        if op.kind in {"annul","annul_light","whittle"}:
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
            # Omen of Greater Exaltation, modeled with ordinary exalt; side combos not assumed.
            if op.side: raise InvalidOperation("combined omen not verified")
            s,f=self.prepare(item,Operation("exalt",op.tier))
            if sum(self.limits(s).values())-len(s.affixes)<2: raise InvalidOperation("needs two free slots")
            return self._draw_add(self._draw_add(s,None,f,rng),None,f,rng)
        s,f=self.prepare(item,op)
        side=op.side
        if op.kind=="chaos":
            s=self.remove(s,rng.choice(self.removable(s,side)))
            side=None
        return self._draw_add(s,side,f,rng)
    def _draw_add(self,s,side,floor,rng):
        d=self.add_distribution(s,side,floor)
        k=rng.choices([k for k,p in d],weights=[p for k,p in d],k=1)[0]
        return self.add(s,Affix(k))
    def probability(self,item,op,predicate):
        return sum(p for state,p in self.exact(item,op).items() if predicate(state))
