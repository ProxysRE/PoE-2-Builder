import random
import unittest
from crafting.engine import *
from crafting.planner import *

class CraftTests(unittest.TestCase):
    def setUp(self):
        self.c=Catalog(); self.e=Engine(self.c,WeightProfile(1000)); self.base=self.c.make("Sapphire Ring",82)
    def item(self,*ids,rarity="rare",base="Sapphire Ring",ilvl=82):
        return self.c.make(base,ilvl,rarity,tuple(Affix(k) for k in ids))
    def test_pool(self):
        self.assertEqual(len(self.c.natural),203)
        self.assertEqual(len(set(g for k in self.c.natural for g in self.c.mods[k]["groups"])),31)
    def test_strict_missing(self):
        with self.assertRaises(UnknownWeights): Engine(self.c).exact(self.base,Operation("transmute"))
    def test_floor(self):
        d=self.e.exact(self.base,Operation("transmute","perfect"))
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(any(s.affixes[0].id=="AllResistances5" for s in d))
        self.assertTrue(all(s.affixes[0].id!="AllResistances4" for s in d))
        self.assertTrue(all(s.affixes[0].id!="AddedColdDamage8" for s in d))
        with self.assertRaises(InvalidOperation):
            self.e.exact(self.item(rarity="normal",ilvl=65),Operation("transmute","perfect"))
    def test_ilvl(self):
        d=self.e.exact(self.item(rarity="normal",ilvl=65),Operation("transmute"))
        self.assertTrue(all(self.c.mods[s.affixes[0].id]["level"]<=65 for s in d))
    def test_group(self):
        s=self.item("AddedColdDamage8")
        self.assertNotIn("AddedColdDamage9",self.e.eligible(s))
        with self.assertRaises(InvalidOperation): self.e.add(s,Affix("AddedColdDamage9"))
    def test_essence(self):
        s=self.item("AddedColdDamage8",rarity="magic")
        t=self.e.essence(s,"Greater Essence of Insulation")
        self.assertEqual(t.rarity,"rare"); self.assertTrue(Affix("FireResist6","essence") in t.affixes)
        with self.assertRaises(InvalidOperation): self.e.essence(t,"Greater Essence of Insulation")
    def test_direction(self):
        s=self.item("AddedColdDamage8")
        for t in self.e.exact(s,Operation("exalt","perfect",side="suffix")):
            self.assertEqual(len(t.affixes),2)
            self.assertEqual(sum(self.c.mods[a.id]["side"]=="suffix" for a in t.affixes),1)
    def test_fracture(self):
        s=self.item("AddedColdDamage8","FireResist6","AllResistances4","ColdResist6")
        d=self.e.exact(s,Operation("fracture"))
        self.assertEqual(len(d),4)
        for t in d:
            fixed=next(a for a in t.affixes if a.fractured)
            self.assertTrue(all(fixed in x.affixes for x in self.e.exact(t,Operation("annul"))))
    def test_special_caps(self):
        s=self.item("FireResist6","AllResistances4",base="Penumbra Ring")
        with self.assertRaises(InvalidOperation): self.e.validate(s)
        t=self.item("FireResist6","AllResistances4","ColdResist6","Strength1","Dexterity1",base="Tenebrous Ring")
        self.e.validate(t)
    def test_chaos(self):
        s=self.item("AddedColdDamage8","FireResist6")
        d=self.e.exact(s,Operation("chaos"))
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(all(len(t.affixes)==2 for t in d))
    def test_corruption(self):
        with self.assertRaises(InvalidOperation): self.e.draw(replace(self.base,corrupted=True),Operation("alchemy"),random.Random(1))
    def test_desecrate(self):
        s=self.item("AddedColdDamage8")
        t=self.e.observed_desecration(s,["FireResist6"],"FireResist6")
        self.assertEqual(self.e.exact(t,Operation("annul_light")),{s:1.})
    def test_alchemy(self):
        t=self.e.draw(self.base,Operation("alchemy"),random.Random(1))
        self.assertEqual(len(t.affixes),4); self.assertEqual(t.rarity,"rare")
    def test_double_exalt(self):
        s=self.item("AddedColdDamage8")
        t=self.e.draw(s,Operation("double_exalt"),random.Random(1))
        self.assertEqual(len(t.affixes),3)
    def test_equal_side(self):
        e=Engine(self.c,WeightProfile(1000,"equal"))
        d=e.exact(self.base,Operation("transmute"))
        self.assertAlmostEqual(sum(p for s,p in d.items() if self.c.mods[s.affixes[0].id]["side"]=="prefix"),.5)
    def test_planner(self):
        r=Requirement(frozenset({"FireResist6"}))
        s=self.item("AddedColdDamage8",rarity="magic")
        policy=Policy("guaranteed",s,"base",(Step(Operation("essence",force="Greater Essence of Insulation"),"essence",r),))
        out=simulate(self.e,policy,Goal((r,)),{"base":4,"essence":2},100)
        self.assertEqual(out["mean_cost_per_success"],6)
        self.assertEqual(out["p90"],6)

if __name__=="__main__": unittest.main()
