import unittest
from dev21_stances import StanceConfig,StanceSim

class Stances(unittest.TestCase):
    def sim(self,**kw):
        return StanceSim(StanceConfig(source="none",**kw),0)
    def test_strongest_bleed(self):
        s=self.sim();s.bleed(0,100,1);s.bleed(0,200,1);s.advance(8)
        self.assertAlmostEqual(s.bleed_dmg,480)
    def test_weaker_resumes(self):
        s=self.sim();s.bleed(0,200,1);s.advance(2);s.bleed(0,100,1);s.advance(8)
        self.assertAlmostEqual(s.bleed_dmg,540)
    def test_rupture_no_free_damage(self):
        s=self.sim();s.bleed(0,100,1);self.assertEqual(s.rupture_one(0,1000),240)
        self.assertEqual(s.rupture_one(0,1000),0);s.advance(.05);self.assertEqual(s.rupture_dmg,0)
        s.advance(8);self.assertAlmostEqual(s.bleed_dmg,240)
    def test_herald_only_corpses(self):
        s=self.sim(use_herald=True);s.bleed(0,100,1);s.advance(8)
        self.assertEqual(s.herald_dmg,0);self.assertAlmostEqual(s.bleed_dmg,302.4)
    def test_glory_icd(self):
        s=self.sim(use_sandblast=True);s.contact_hit(0,100,'test');s.contact_hit(0,100,'test')
        self.assertEqual(s.glory,10);s.advance(.5);s.contact_hit(0,100,'test');self.assertEqual(s.glory,20)
        s.sand_end=10;s.advance(.5);s.contact_hit(0,100,'test');self.assertEqual(s.glory,20)
    def test_sand_extension_cap(self):
        s=self.sim(use_sandblast=True);s.glory=100;self.assertTrue(s.sandblast())
        s.create_disk(.31,1.2,1,100);self.assertAlmostEqual(s.sand_end-s.sand_start,26)
    def test_spirit_limit(self):
        with self.assertRaises(ValueError):self.sim(use_herald=True,spirit_budget=29)
    def test_no_free_bleed(self):
        z=self.sim(duration=12).run();self.assertEqual(z['bleed_dps'],0);self.assertEqual(z['enhanced_uptime'],0)
    def test_charge_ledger(self):
        for f in ('cyclone','bleed'):
            s=StanceSim(StanceConfig(family=f,duration=30,use_herald=True),1);z=s.run()
            self.assertEqual(z['generated'],z['spent']+z['expired']+z['wasted']+z['remaining'])
    def test_finite_map_damage(self):
        z=self.sim(role='map',duration=15,use_herald=True,family='bleed',aoe_targets=3).run()
        self.assertLessEqual(z['normalized_dps']*15,z['kills_per_min']*15/60*1100+8*1100)
        self.assertGreater(z['kills_per_min'],0)
if __name__=='__main__':unittest.main()
