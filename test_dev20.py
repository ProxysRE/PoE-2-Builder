import unittest
from dataclasses import replace
from dev20_sword_cycles import Config,Sim,average
class FiniteSwordTests(unittest.TestCase):
    def test_no_gain_during_evis(self):
        s=Sim(Config(),1);s.block_gain=True;s.gain(3)
        self.assertEqual(s.frenzy,0);self.assertEqual(s.generated,0)
    def test_charge_expiry_and_cap(self):
        s=Sim(Config(),1);s.gain(9)
        self.assertEqual(s.frenzy,3);self.assertEqual(s.wasted,6)
        s.advance(15);self.assertEqual(s.expired,3);self.assertEqual(s.frenzy,0)
    def test_charge_preservation(self):
        s=Sim(Config(),1);s.gain(3)
        self.assertEqual(s.consume(1,1),6);self.assertEqual(s.frenzy,3);self.assertEqual(s.spent,0)
    def test_no_kills_on_boss(self):
        z=Sim(Config(),1).run();self.assertEqual(z["kills_per_min"],0)
    def test_mana_and_charge_conservation(self):
        for f in ("evis","wind"):
            for src in ("mark","combat","rage","jewel","green_main","green_swap"):
                s=Sim(Config(source=src,family=f,mana_recovery=30),1);z=s.run()
                self.assertGreaterEqual(s.mana,-1e-8)
                self.assertLessEqual(s.mana_spent,600+30*120+1e-6)
                self.assertEqual(z["gained"],z["spent"]+z["expired"]+z["wasted"]+z["remaining"])
    def test_wind_storage_bound(self):
        s=Sim(Config(),1)
        for _ in range(12):s.add_blade(0,100)
        self.assertEqual(len(s.blades[0]),10);self.assertEqual(sum(s.blades[0]),200)
        s.pop(0,4.75);self.assertEqual(s.wind_dmg,950);self.assertEqual(s.blades[0],[])
    def test_wind_times(self):
        s=Sim(Config(),1);s.add_blade(0,100);s.advance(1.9);s.add_blade(0,100);s.advance(1.9)
        self.assertEqual(s.wind_dmg,0);s.advance(.11);self.assertEqual(s.wind_dmg,40)
    def test_no_free_greentusk_dps(self):
        s=Sim(Config(source="green_swap"),1);s.engage()
        self.assertEqual(s.swaps,2);self.assertEqual(s.set,"damage")
        self.assertLess(s.dmg,100*2*1.87*.65)
    def test_mark_target_reset(self):
        s=Sim(Config(role="map"),1);s.mark();self.assertEqual(s.mark_target,0)
        s.deal(0,1e9,"slash");self.assertIsNone(s.mark_target)
    def test_rage_cooldown(self):
        s=Sim(Config(source="rage"),1);s.contact_hit(0,1,"slash")
        for _ in range(5):s.contact_hit(0,1,"slash")
        self.assertEqual(s.rage,5);s.advance(.5);s.contact_hit(0,1,"slash");self.assertEqual(s.rage,10)
        s.advance(10);self.assertEqual(s.rage,0)
    def test_blood_rage_consumes_life(self):
        s=Sim(Config(source="rage"),1);s.rage=20
        self.assertTrue(s.blood_rage());self.assertEqual(s.frenzy,1);self.assertEqual(s.rage,0);self.assertEqual(s.life_spent,33)
        self.assertFalse(s.blood_rage())
    def test_map_kills_finite(self):
        s=Sim(Config(role="map",source="green_swap"),2);z=s.run()
        self.assertLessEqual(s.dmg,s.kills*s.c.pack_hp+s.c.pack_n*s.c.pack_hp)
    def test_baseline_deterministic(self):
        z=average(Config(family="baseline",source="none"),2)
        self.assertAlmostEqual(z["normalized_dps"],808.6)
if __name__=="__main__":unittest.main()
