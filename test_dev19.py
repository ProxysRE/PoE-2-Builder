import unittest
import dev19_dual_swords as d

class GraphTests(unittest.TestCase):
    def test_isolated_boss_excludes_kills(self):
        self.assertFalse(d.routes("blood_clear",{"hit"}))
        self.assertFalse(d.routes("lightning_clear",{"hit"}))
        self.assertTrue(d.routes("blood_clear",{"hit","kill"}))
    def test_source_discovery_without_parry(self):
        r=d.routes("wind_burst",{"hit"})
        self.assertIn(frozenset({"engage_greentusk","slicing","wind_pop"}),r)
        self.assertIn(frozenset({"mark","slicing","wind_pop"}),d.routes("wind_burst",{"hit","crit_hit"}))
        self.assertFalse(d.routes("wind_burst",{"hit"},tuple(x for x in d.R if x.id!="engage_greentusk")))
    def test_spirit(self):
        path=frozenset({"combat_frenzy","gladiator_bleed","herald_blood"})
        self.assertEqual(d.describe(path)["spirit_base"],60)
    def test_wind_bound(self):
        self.assertEqual(d.wind_bound([100]*10),950)
        with self.assertRaises(ValueError):d.wind_bound([1]*11)
    def test_eviscerate_hits(self):
        self.assertEqual(d.eviscerate_hit_bound(3,1),24)
        self.assertEqual(d.eviscerate_hit_bound(3),18)
        with self.assertRaises(ValueError):d.eviscerate_hit_bound(0)
    def test_cycle(self):
        a=d.rule("a",[],["b"],"a","")
        b=d.rule("b",[],["a"],"b","")
        self.assertFalse(d.routes("a",set(),(a,b)))
    def test_buried_blades(self):
        self.assertFalse(d.routes("floating_sword_burst",{"hit"}))
        self.assertTrue(d.routes("floating_sword_burst",{"hit","heavy_stun"}))
    def test_spirit_sets(self):
        self.assertFalse(d.valid_spirit_sets([["Eternal Rage"],["Wind Dancer"]],[100,100]))
        self.assertTrue(d.valid_spirit_sets([["Eternal Rage","Wind Dancer"],["Eternal Rage","Seething Metal"]],[130,130]))
        self.assertFalse(d.valid_spirit_sets([["Eternal Rage","Wind Dancer"],["Eternal Rage"]],[100,100]))
        self.assertTrue(all(x["spirit"]<=100 for x in d.spirit_loadouts(["Seething Metal"],100)))
    def test_inventory(self):
        i=d.inventory()
        self.assertIn("Eviscerate",[x["name"] for x in i["explicit_1h_sword_compatible_gems"]])
        self.assertEqual(len(i["all_ascendancies_unranked"]),27)
if __name__=="__main__":unittest.main()
