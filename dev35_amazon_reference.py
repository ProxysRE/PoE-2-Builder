"""Audit a PoB export's actually active equipment, not ladder weapon-mode filter.
CLI: python dev35_amazon_reference.py export.txt [--self-test].
Unknown bases fail closed; add verified 1H bases to the whitelist as needed.
"""
import argparse
import base64
import json
import unittest
import zlib
import xml.etree.ElementTree as ET

ONE_HAND_BASES = {"Sanctuary Sword", "Kalguuran Shortsword", "Molten Shortsword"}
TWO_HAND_BASES = {"Vampiric Longsword", "Holy Longsword", "Greatsword"}

def item_info(item):
    if item is None:
        return {"name": None, "base": None, "kind": "unknown"}
    lines = [s.strip() for s in (item.text or "").splitlines() if s.strip()]
    if len(lines) < 3:
        return {"name": None, "base": None, "kind": "unknown"}
    name, base = lines[1:3]
    clean = base.removeprefix("Runemastered ")
    meta = next((s for s in lines if s.startswith("Base Type Id:")), "")
    kind = "unknown"
    if "/TwoHandWeapons/" in meta or clean in TWO_HAND_BASES:
        kind = "two_hand_sword" if "/TwoHandSwords/" in meta or clean in TWO_HAND_BASES else "other"
    elif "/OneHandWeapons/OneHandSwords/" in meta or clean in ONE_HAND_BASES:
        kind = "one_hand_sword"
    elif "/Sceptres/" in meta or clean == "Shrine Sceptre":
        kind = "other"
    return {"name": name, "base": base, "kind": kind}

def audit(xml):
    root = ET.fromstring(xml)
    items = root.find("Items")
    if items is None:
        raise ValueError("Missing Items")
    active = items.get("weaponSet")
    suffix = {"1": "", "2": " Swap", "3": " Set 3"}.get(active)
    if suffix is None:
        raise ValueError("Missing or unknown active weapon set")
    active_item_set = items.get("activeItemSet")
    sets = items.findall("ItemSet")
    container = next((s for s in sets if s.get("id") == active_item_set), None) if sets else items
    if container is None:
        raise ValueError("Missing active ItemSet")
    ids = {e.get("id"): e for e in items.findall("Item")}
    slots = {s.get("name"): s.get("itemId") for s in container.findall("Slot")}
    pair = [item_info(ids.get(slots.get(f"Weapon {i}{suffix}"))) for i in (1, 2)]
    kinds = [p["kind"] for p in pair]
    eligibility = "yes" if kinds == ["one_hand_sword"]*2 else ("no" if any(k in ("other", "two_hand_sword") for k in kinds) else "unknown")
    stats = {e.get("stat"): float(e.get("value")) for e in root.findall(".//PlayerStat")
             if e.get("stat") in {"TotalDPS","CombinedDPS","AverageDamage","Speed","ManaCost","ManaPerSecondCost"}}
    return {"weapon_set": active, "weapons": pair, "dual_1h": eligibility, "stats": stats}

def decode(code):
    code = "".join(code.split())
    return zlib.decompress(base64.urlsafe_b64decode(code + "="*((-len(code))%4)))

class AuditTests(unittest.TestCase):
    def fixture(self, active, second="Shrine Sceptre"):
        return f'''<PathOfBuilding><Items activeItemSet="1" weaponSet="{active}">
        <Item id="1">Rarity: UNIQUE
Greentusk
Sanctuary Sword</Item><Item id="2">Rarity: RARE
Test
Kalguuran Shortsword</Item><Item id="3">Rarity: RARE
Test
{second}</Item><ItemSet id="1"><Slot name="Weapon 1" itemId="1"/><Slot name="Weapon 2" itemId="1"/>
        <Slot name="Weapon 1 Swap" itemId="2"/><Slot name="Weapon 2 Swap" itemId="3"/></ItemSet></Items></PathOfBuilding>'''
    def test_auxiliary_pair_is_not_main(self):
        self.assertEqual(audit(self.fixture(2))["dual_1h"],"no")
    def test_true_pair(self):
        self.assertEqual(audit(self.fixture(2,"Molten Shortsword"))["dual_1h"],"yes")
    def test_unknown_not_validated(self):
        self.assertEqual(audit(self.fixture(2,"Unknown Base"))["dual_1h"],"unknown")
    def test_active_first(self):
        self.assertEqual(audit(self.fixture(1))["dual_1h"],"yes")
    def test_decode(self):
        txt=self.fixture(1).encode()
        self.assertEqual(decode(base64.urlsafe_b64encode(zlib.compress(txt)).decode().rstrip("=")),txt)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("export",nargs="?")
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test:
        unittest.main(argv=["dev35"],exit=True)
    if not args.export:
        p.error("export file required")
    with open(args.export,encoding="utf-8") as f:
        print(json.dumps(audit(decode(f.read())),ensure_ascii=False,indent=2))
