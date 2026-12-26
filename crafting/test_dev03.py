import unittest,random
from pathlib import Path
from crafting.engine import *
from crafting.forging import *
from crafting.economics import *
from crafting.planner import Goal,Requirement

class Dev03(unittest.TestCase):
    def setUp(self):
        self.c=Catalog(); self.e=Engine(self.c,WeightProfile(1000))
        self.base=self.c.make("Sapphire Ring",82,"rare",(Affix("AddedColdDamage8"),Affix("FireResist6"),Affix("Dexterity8"),Affix("LifeRegeneration1")))
    def test_reforge_protect(self):
        op=Operation("reforge",marks=(("LifeRegeneration1","Eternal Gold"),))
        d=self.e.exact(self.base,op)
        self.assertAlmostEqual(sum(d.values()),1)
        for t in d:
            fixed=[a for a in t.affixes if a.fractured]
            self.assertEqual(len(fixed),1)
            self.assertTrue(all(a in t.affixes for a in self.base.affixes if a.id!="LifeRegeneration1"))
            self.assertEqual(self.c.mods[fixed[0].id]["side"],"suffix")
        self.assertIn(self.e.draw(self.base,op,random.Random(1)),d)
    def test_two_marks(self):
        op=Operation("reforge",marks=(("LifeRegeneration1","Eternal Gold"),("Dexterity8","Auric Gold")))
        d=self.e.exact(self.base,op)
        self.assertAlmostEqual(sum(d.values()),1)
        for t in d:
            self.assertEqual(sum(a.fractured for a in t.affixes),2)
            self.assertEqual(len(t.affixes),4)
        t=next(iter(d))
        self.assertTrue(all(all(a in n.affixes for a in t.affixes if a.fractured) for n in self.e.exact(t,Operation("annul"))))
        with self.assertRaises(InvalidOperation): self.e.exact(t,Operation("reforge",marks=(("AddedColdDamage8","Eternal Gold"),)))
    def test_blood_unknown(self):
        self.assertEqual(len(blood_pool(self.e)),5)
        with self.assertRaises(UnknownWeights):
            self.e.exact(self.base,Operation("reforge",marks=(("LifeRegeneration1",BLOOD),)))
        t=observed_blood_reforge(self.e,self.base,"LifeRegeneration1",blood_pool(self.e)[0])
        self.assertTrue(any(a.fractured and a.origin=="special" for a in t.affixes))
    def test_forge_ilvl(self):
        s=self.c.make("Sapphire Ring",35,"rare",(Affix("Strength3"),))
        with self.assertRaises(InvalidOperation): self.e.exact(s,Operation("reforge",marks=(("Strength3","Eternal Gold"),)))
    def test_vermilion_max_level(self):
        with self.assertRaises(InvalidOperation):
            self.e.exact(self.base,Operation("reforge",marks=(("LifeRegeneration1","Vermilion Gold"),)))
        s=self.c.make("Sapphire Ring",64,"rare",(Affix("Strength3"),))
        self.assertAlmostEqual(sum(self.e.exact(s,Operation("reforge",marks=(("Strength3","Vermilion Gold"),))).values()),1.)
    def test_single_crafted(self):
        s=self.c.make("Sapphire Ring",82,"rare",(Affix("AddedColdDamage8"),Affix("FireResist6","essence")))
        with self.assertRaises(InvalidOperation): self.e.exact(s,Operation("alloy",force="Swift Alloy"))
        t=next(iter(self.e.exact(s,Operation("annul",side="suffix"))))
        self.e.exact(t,Operation("alloy",force="Swift Alloy"))
    def test_fracture_desecrated_excluded(self):
        s=self.e.observed_desecration(self.base,["ColdDamagePercent6"],"ColdDamagePercent6")
        d=self.e.exact(s,Operation("fracture"))
        self.assertEqual(len(d),4)
        self.assertTrue(all(not any(a.fractured and a.origin=="desecrated" for a in t.affixes) for t in d))
        with self.assertRaises(InvalidOperation):
            self.e.exact(self.e.remove(s,Affix("LifeRegeneration1")),Operation("fracture"))
    def test_full_desecrate(self):
        s=self.e.add(self.e.add(self.base,Affix("IncreasedLife5")),Affix("IncreasedMana5"))
        t=self.e.observed_desecration(s,["AllResistances5"],"AllResistances5",removed="LifeRegeneration1")
        self.assertEqual(len(t.affixes),6)
        self.assertIn(Affix("AllResistances5","desecrated"),t.affixes)
    def test_magic_limits(self):
        self.assertEqual(self.e.limits(self.c.make("Dusk Ring",82,"magic")),{"prefix":2,"suffix":0})
    def test_prices(self):
        b=PriceBook(Path(__file__).parent/"data"/"prices_cow_2026-12-25.json")
        self.assertAlmostEqual(b.cost((("Perfect Chaos Orb",1),("Omen of Whittling",1))),6.09)
        with self.assertRaises(MissingPrice): b.price("unpriced material")
        with self.assertRaises(ValueError): PriceBook(Path(__file__).parent/"data"/"prices_cow_2026-12-25.json",league="HC Conquerors of Wraeclast")
    def test_economics(self):
        report=market_example()
        self.assertEqual(report["restart_scenarios"][0]["first_action"],"Eternal Gold")
        self.assertEqual(report["restart_scenarios"][1]["first_action"],"Auric Gold")
        self.assertIn("unavailable",report["one_operation"][0])
        for r in report["restart_scenarios"]:
            self.assertLessEqual(r["lower_bound"],r["net_cost_per_success"]+1e-8)
            self.assertGreaterEqual(r["upper_bound"],r["net_cost_per_success"]-1e-8)
    def test_economic_guarantee(self):
        start=self.c.make("Sapphire Ring",82,"magic",(Affix("AddedColdDamage8"),))
        goal=Goal((Requirement(frozenset({"FireResist6"})),))
        p=EconomicPlanner(self.e,goal,(QuoteAction("Essence",Operation("essence",force="Greater Essence of Insulation"),2.),),base_cost=5.)
        v=p.optimize(start,1)
        self.assertEqual(v["net_cost_per_success"],7.)
        self.assertEqual(v["success_per_attempt"],1.)
    def test_floor_fallback(self):
        s=self.c.make("Sapphire Ring",82,"normal")
        d=self.e.exact(s,Operation("transmute","perfect"))
        self.assertTrue(any(Affix("AllResistances5") in t.affixes for t in d))
        self.assertFalse(any(Affix("AllResistances4") in t.affixes for t in d))

if __name__=="__main__":unittest.main()
