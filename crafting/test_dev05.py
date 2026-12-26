import unittest
from dataclasses import replace
from pathlib import Path
from crafting.engine import Catalog, Engine, WeightProfile, Affix, Operation, InvalidOperation, UnknownWeights
from crafting.stats import bounds, StatRequirement, deficit_requirements, brimstone_example
from crafting.planner import Goal
from crafting.request import run_request
from crafting.abyss import reveal_pool

class Dev05(unittest.TestCase):
    def setUp(self):
        self.c=Catalog("amulets");self.e=Engine(self.c,WeightProfile(1000))
    def item(self,*affixes,rarity="rare",base="Solar Amulet",ilvl=82):
        return self.c.make(base,ilvl,rarity,tuple(Affix(a) if isinstance(a,str) else a for a in affixes))
    def test_catalog(self):
        self.assertEqual(len(self.c.bases),28)
        self.assertEqual(len(self.c.natural),212)
        self.assertEqual(sum(m["domain"]=="desecrated" for m in self.c.mods.values()),31)
        self.assertEqual(sum(m["domain"]=="conquerors" for m in self.c.mods.values()),9)
        self.assertEqual(len(self.c.guaranteed),31)
        self.assertEqual(sum(v["weight"] is None for v in self.c.weights.values()),2)
        with self.assertRaises(InvalidOperation):self.c.base_id("Sapphire Ring")
    def test_group_lock(self):
        with self.assertRaises(InvalidOperation):
            self.e.validate(self.item("GlobalMeleeSkillGemLevel3","GlobalProjectileSkillGemLevel3"))
        self.assertNotIn("GlobalProjectileSkillGemLevel3",self.e.eligible(self.item("GlobalMeleeSkillGemLevel3"),"suffix",50))
    def test_class_rules(self):
        s=self.item("GlobalMeleeSkillGemLevel3","IncreasedSpirit5",rarity="magic")
        t=self.e.essence(s,"Greater Essence of the Body")
        self.assertIn(Affix("IncreasedLife7","essence"),t.affixes)
        self.assertEqual(t.rarity,"rare")
        with self.assertRaises(InvalidOperation):self.e.essence(s,"Swift Alloy")
    def test_bounds(self):
        s=self.item("GlobalMeleeSkillGemLevel3","IncreasedSpirit5","IncreasedLife7")
        s=replace(s,implicit_rolls=(("base_spirit_from_equipment",13),))
        self.assertEqual(bounds(self.e,s,"spirit"),(60,63))
        self.assertEqual(bounds(self.e,s,"life"),(100,119))
        self.assertTrue(StatRequirement(self.e,"spirit",60).reached(s))
        self.assertFalse(StatRequirement(self.e,"spirit",63).reached(s))
        self.assertTrue(StatRequirement(self.e,"spirit",63,"possible").reached(s))
        self.assertTrue(Goal(deficit_requirements(self.e,{"spirit":100},{"spirit":160})).reached(s))
    def test_resists(self):
        s=self.item("AllResistances6","AbyssModArmourJewelleryKurgalSuffixColdChaosResistance",base="Pearlescent Amulet")
        s=replace(s,affixes=tuple(replace(a,origin="desecrated") if a.id.startswith("Abyss") else a for a in s.affixes))
        self.assertEqual(bounds(self.e,s,"fire_res"),(24,28))
        self.assertEqual(bounds(self.e,s,"cold_res"),(37,45))
        self.assertEqual(bounds(self.e,s,"chaos_res"),(13,17))
    def test_observed_removal(self):
        a=Affix("Strength6",rolls=(("additional_strength",26),))
        s=self.item(a,"GlobalMeleeSkillGemLevel3","IncreasedSpirit5","IncreasedLife7")
        self.assertEqual(bounds(self.e,s,"strength"),(26,26))
        for t in self.e.exact(s,Operation("fracture")):self.assertEqual(bounds(self.e,t,"strength"),(26,26))
        with self.assertRaises(InvalidOperation):self.e.validate(self.item(Affix("Strength6",rolls=(("additional_strength",99),))))
    def test_abyss(self):
        pool=reveal_pool(self.e,self.item("IncreasedSpirit5"),"prefix","Ancient Collarbone","Omen of the Sovereign")
        self.assertIn("AbyssModAmuletUlamanPrefixGlobalDeflectionRating",pool)
        self.assertNotIn("AbyssModRingUlamanPrefixShockMagnitudeIfConsumedFrenzyCharge",pool)
    def test_slot_caps(self):
        s=self.item(base="Absent Amulet")
        self.assertEqual(self.e.limits(s),{"prefix":2,"suffix":2})
        self.assertEqual(self.e.limits(self.item(base="Gloam Amulet")),{"prefix":2,"suffix":4})
    def test_request(self):
        x=run_request(Path(__file__).parent/"data"/"example_amulet_request.json")
        self.assertEqual(x["best"],"blue candidate")
        self.assertEqual(x["ranked"][0]["net_cost_per_success"],15.)
        self.assertEqual(x["other"][0]["label"],"other blue candidate")
    def test_brimstone(self):
        x=brimstone_example()
        self.assertEqual(x["raw_rolls"]["strength"],(26,26))
        self.assertEqual(x["rows"][-2]["success_probability"],0)
        self.assertGreater(x["rows"][-1]["success_probability"],0)
    def test_catalyst_rolls(self):
        from crafting.quality import explicit_ranges,set_observed_quality
        s=self.item(Affix("IncreasedLife7",rolls=(("base_maximum_life",110),)))
        t=set_observed_quality(self.e,s,"Flesh Catalyst",20)
        stat=explicit_ranges(self.e,t)["modifiers"][0]["stats"][0]
        self.assertEqual((stat["min"],stat["max"]),(132.,132.))
    def test_strict_unknown(self):
        e=Engine(self.c)
        with self.assertRaises(UnknownWeights):e.exact(self.item(),Operation("exalt",side="suffix"))
        self.assertAlmostEqual(sum(e.exact(self.item(),Operation("exalt",side="prefix")).values()),1.)
