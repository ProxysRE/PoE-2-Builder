"""League availability is separate from game-data presence and mechanic support.

A dated exchange observation is evidence, not a live quote or proof of a drop.
Unknown names/leagues are not treated as verified. Explicit legacy restrictions
take precedence over stale prices and caller-supplied overrides.
"""
from functools import lru_cache
import json
from pathlib import Path

DATA = Path(__file__).parent / "data"
CURRENT_LEAGUE = "Conquerors of Wraeclast"
STANDARD_LEAGUES = frozenset(("standard", "hardcore", "hardcore standard", "standard hardcore",
                             "ssf standard", "standard ssf", "ssf hardcore", "hardcore ssf"))
SOURCES = ("https://poe2db.tw/us/Version_0.4.0", "https://poe2db.tw/us/Version_0.5.0")
LEGACY = frozenset(("Omen of Homogenising Exaltation", "Omen of Homogenising Coronation",
                    "Omen of Corruption"))

class CurrencyUnavailable(ValueError):
    pass

def _key(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("currency/league name must be nonempty text")
    return " ".join(name.casefold().split())

@lru_cache(maxsize=1)
def _index():
    return {_key(r["name"]): r["name"] for r in json.loads((DATA/"currency_index.json").read_text())["currency"]}

@lru_cache(maxsize=1)
def _observations():
    records = {}
    for path in sorted(DATA.glob("prices_*.json")):
        d = json.loads(path.read_text())
        for name, quote in d.get("quotes", {}).items():
            if quote.get("source") and quote.get("observed_at"):
                k = (_key(d["league"]), _key(name))
                record = {"source": quote["source"], "observed_at": quote["observed_at"], "realm":d.get("realm")}
                if k not in records or records[k]["observed_at"] < record["observed_at"]:
                    records[k] = record
    # Dated public currency listing, not a price used by the optimiser.
    records[(_key(CURRENT_LEAGUE), _key("Omen of Catalysing Exaltation"))] = {
        "source": "https://vaal.tools/crafting/", "observed_at": "2027-01-01",
        "realm": "public league exchange listing"}
    return records

def status(name, league=CURRENT_LEAGUE):
    key, league_key = _key(name), _key(league)
    canonical = _index().get(key, name)
    row = {"currency": canonical, "league": league, "in_game_index": key in _index()}
    if key in {_key(x) for x in LEGACY}:
        standard = league_key in STANDARD_LEAGUES
        return {**row, "status": "standard_only" if standard else "blocked",
                "sources": list(SOURCES), "reason": "Legacy stock, no new league supply; patch 0.5.0 Standard-only exchange."}
    observation = _observations().get((league_key, key))
    if observation:
        return {**row, "status": "observed_available", **observation}
    return {**row, "status": "unverified", "reason": "No league-specific evidence in registry; game-data presence is not availability."}

def require_not_blocked(name, league=CURRENT_LEAGUE):
    row = status(name, league)
    if row["status"] == "blocked":
        raise CurrencyUnavailable(f"{row['currency']} unavailable in {league}: Standard-only legacy currency")
    return row

def require_verified(name, league=CURRENT_LEAGUE):
    row = require_not_blocked(name, league)
    if row["status"] == "unverified":
        raise CurrencyUnavailable(f"{row['currency']} availability unverified in {league}; check current league evidence")
    return row

def catalogue(league=CURRENT_LEAGUE):
    return [status(name, league) for name in sorted(set(_index().values()) | LEGACY)]

def check_declared(materials, league=CURRENT_LEAGUE):
    """Check declared material names; never turn unknown evidence into a ban."""
    return [require_not_blocked(name, league) for name in materials]

def modeled_omens(op):
    """Effects already encoded by Operation.kind/side, not independent flags."""
    names = []
    direction = {"prefix": "Sinistral", "suffix": "Dextral"}.get(op.side)
    if op.kind == "whittle":
        names.append("Omen of Whittling")
    if op.kind == "annul_light":
        names.append("Omen of Light")
    if op.kind == "double_exalt":
        names.append("Omen of Greater Exaltation")
    families = {"exalt":"Exaltation", "double_exalt":"Exaltation",
                "annul":"Annulment", "chaos":"Erasure", "regal":"Coronation",
                "essence":"Crystallisation", "alloy":"Crystallisation"}
    if direction and op.kind in families:
        names.append(f"Omen of {direction} {families[op.kind]}")
    return tuple(names)

def check_action_omens(op, materials, league=CURRENT_LEAGUE):
    rows = check_declared(materials, league)
    modeled = {_key(n) for n in modeled_omens(op)}
    for row in rows:
        name = row["currency"]
        if _key(name).startswith("omen of ") and _key(name) not in modeled:
            raise ValueError(f"{name} effect is not encoded by operation {op.kind}/{op.side}; refusing ordinary-roll substitution")
    return rows
