import unittest, random
from dataclasses import replace
from crafting.engine import *
from crafting.planner import Goal, Requirement
from crafting.adaptive import AdaptivePlanner, Action, example
from crafting.quality import *

class NewCraftTests(unittest.TestCase):
    def setUp(self):
        self.c=Catalog(); self.e=Engine(self.c,WeightProfile(1000,uniform_multi_essence=True))
    def item(self,*ids,rarity="rare",base="Sapphire Ring",ilvl=82):
        return self.c.make(base,ilvl,rarity,[Affix(k) for k in ids])
    def test_all_guaranteed(self):
        self.assertEqual(len(self.c.guaranteed),30)
        for name,r in self.c.guaranteed.items():
            s=self.item("AddedColdDamage8",rarity="magic" if r["kind"]=="upgrade" else "rare")
            op=Operation("alloy" if name.endswith(" Alloy") else "essence",force=name)
            d=self.e.exact(s,op)
            self.assertAlmostEqual(sum(d.values()),1,name)
            self.assertTrue(all(any(a.id in r["mods"] for a in t.affixes) for t in d),name)
            self.assertTrue(all(t.rarity=="rare" for t in d),name)
    def test_multi_strict(self):
        e=Engine(self.c)
        with self.assertRaises(UnknownWeights):
            e.exact(self.item("AddedColdDamage8",rarity="magic"),Operation("essence",force="Greater Essence of the Infinite"))
    def test_blocked_attribute(self):
        d=self.e.exact(self.item("Strength4",rarity="magic"),Operation("essence",force="Essence of the Infinite"))
        self.assertEqual(len(d),2)
        self.assertTrue(all(Affix("Strength4") in s.affixes for s in d))
    def test_perfect_full_side(self):
        s=self.item("AddedColdDamage8","IncreasedMana8","IncreasedLife5","FireResist6")
        d=self.e.exact(s,Operation("essence",force="Perfect Essence of the Mind"))
        self.assertEqual(len(d),3)
        self.assertTrue(all(Affix("FireResist6") in t.affixes for t in d))
        with self.assertRaises(InvalidOperation):
            self.e.exact(s,Operation("essence",side="suffix",force="Perfect Essence of the Mind"))
    def test_alloy_omen(self):
        s=self.item("AddedColdDamage8","IncreasedMana8","FireResist6")
        t=self.e.exact(s,Operation("alloy",side="suffix",force="Sovereign Alloy"))
        self.assertEqual(len(t),1)
        n=next(iter(t))
        self.assertIn(Affix("AddedColdDamage8"),n.affixes)
        self.assertIn(Affix("Crafted:SovereignResist","essence"),n.affixes)
    def test_swift_group(self):
        s=self.item("AddedColdDamage8","CastSpeedJewellery1")
        with self.assertRaises(InvalidOperation): self.e.exact(s,Operation("alloy",force="Swift Alloy"))
        s=self.item("AddedColdDamage8","FireResist6")
        t=next(iter(self.e.exact(s,Operation("alloy",side="suffix",force="Swift Alloy"))))
        self.assertNotIn("CastSpeedJewellery1",self.e.eligible(t))
    def test_breach(self):
        s=self.item("AddedColdDamage8","FireResist6",base="Refined Breach Ring")
        t=next(iter(self.e.exact(s,Operation("essence",side="suffix",force="Essence of the Breach"))))
        self.assertEqual(max_quality(self.e,t),65)
        fixed=Affix("Crafted:BreachMaxQuality","essence",True)
        self.assertIn(fixed,t.affixes)
        self.assertTrue(all(fixed in x.affixes for x in self.e.exact(t,Operation("annul"))))
        with self.assertRaises(InvalidOperation): self.e.exact(t,Operation("essence",force="Essence of the Breach"))
    def test_mark_to_observed(self):
        s=self.item("AddedColdDamage8","FireResist6")
        d=self.e.exact(s,Operation("essence",side="prefix",force="Essence of the Abyss"))
        t=next(t for t in d if Affix("Crafted:AbyssMark:suffix","essence") in t.affixes)
        chosen="AbyssModRingAmuletUlamanSuffixSkillSpeed"
        n=self.e.observed_desecration(t,[chosen],chosen)
        self.assertEqual(len(n.affixes),len(t.affixes))
        self.assertIn(Affix(chosen,"desecrated"),n.affixes)
        with self.assertRaises(InvalidOperation):
            self.e.exact(n,Operation("essence",force="Essence of the Abyss"))
    def test_whittle_replaces(self):
        s=self.item("AddedColdDamage8","FireResist6","LifeRegeneration1")
        op=Operation("whittle","perfect")
        d=self.e.exact(s,op)
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(all(len(t.affixes)==3 and Affix("AddedColdDamage8") in t.affixes and Affix("FireResist6") in t.affixes for t in d))
        self.assertTrue(all(Affix("LifeRegeneration1") not in t.affixes for t in d))
        self.assertIn(self.e.draw(s,op,random.Random(1)),d)
    def test_whittle_no_omen_combo(self):
        with self.assertRaises(InvalidOperation):
            self.e.exact(self.item("AddedColdDamage8"),Operation("whittle",side="prefix"))
    def test_quality(self):
        s=self.item("AddedColdDamage8","ColdResist6","FireResist6")
        t=set_observed_quality(self.e,s,"Tul's Catalyst",20)
        d=explicit_ranges(self.e,t)
        self.assertTrue(next(x for x in d["modifiers"] if x["mod"]=="AddedColdDamage8")["quality_matched"])
        self.assertFalse(next(x for x in d["modifiers"] if x["mod"]=="FireResist6")["quality_matched"])
        with self.assertRaises(InvalidOperation): set_observed_quality(self.e,s,"Tul's Catalyst",21)
        with self.assertRaises(InvalidOperation): set_observed_quality(self.e,replace(s,corrupted=True),"Tul's Catalyst",20)
    def test_sovereign_sensitivity(self):
        s=self.c.make("Sapphire Ring",82,"rare",(Affix("Crafted:SovereignResist","essence"),Affix("ColdResist6")))
        t=set_observed_quality(self.e,s,"Tul's Catalyst",20)
        a=explicit_ranges(self.e,t,"additive"); b=explicit_ranges(self.e,t,"multiplicative")
        self.assertNotEqual(a,b)
        self.assertEqual(next(x for x in a["modifiers"] if x["mod"]=="ColdResist6")["stats"][0]["max"],52.5)
    def test_adaptive_safe(self):
        d=example()
        repair=d["repair_full_suffixes"]
        self.assertGreater(repair[1]["success_probability"],repair[0]["success_probability"])
        self.assertEqual(repair[0]["first_action"],"Perfect chaos + Whittling")
        self.assertIn("stop",repair[1]["branches"])
        self.assertAlmostEqual(sum(x["probability"] for x in repair[1]["branches"].values()),1)
    def test_adaptive_cap(self):
        s=self.item("AddedColdDamage8")
        g=Goal((Requirement(frozenset({"AllResistances5"})),))
        p=AdaptivePlanner(self.e,g,(Action("Exalt",Operation("exalt"),1),),state_cap=1)
        with self.assertRaises(OverflowError): p.optimize(s,1,1)
    def test_adaptive_protect(self):
        s=self.item("AddedColdDamage8","FireResist6")
        cold=Requirement(frozenset({"AddedColdDamage8"}))
        g=Goal((Requirement(frozenset({"AllResistances5"})),))
        p=AdaptivePlanner(self.e,g,(Action("Chaos",Operation("chaos"),1),),(cold,))
        self.assertIsNone(p.optimize(s,1,1)["first_action"])

if __name__=="__main__": unittest.main()
