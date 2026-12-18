import unittest
from dev22_hybrid import *

class HybridTests(unittest.TestCase):
    def sim(self,**kw):return HybridSim(HybridConfig(source="none",**kw),0)
    def test_support_legal(self):
        with self.assertRaises(ValueError):HybridConfig(evis_links=("sandstorm",))
        with self.assertRaises(ValueError):HybridConfig(evis_links=("wind","wind"))
        with self.assertRaises(ValueError):HybridConfig(evis_links=("brutality","efficiency","perpetual","heightened","wind","rapid"))
        for p in PROFILES.values():HybridConfig(**p)
    def test_cost(self):
        c=HybridConfig(evis_links=("efficiency","brutality","perpetual","heightened"))
        self.assertAlmostEqual(c.cost("evis",85),85*.6*1.2*1.3*1.15)
    def test_armour_mitigation(self):
        s=self.sim(armour=3000);self.assertAlmostEqual(s.mitigated(0,100),25)
        s.break_armour(0);self.assertAlmostEqual(s.remaining_armour(0),2180)
        for _ in range(3):s.break_armour(0)
        self.assertEqual(s.remaining_armour(0),0);self.assertEqual(s.mitigated(0,100),125)
        s.advance(15);self.assertEqual(s.remaining_armour(0),3000)
    def test_armour_does_not_reduce_bleed(self):
        s=self.sim(armour=9000);s.bleed(0,100,1);s.advance(8);self.assertAlmostEqual(s.bleed_dmg,240)
    def test_blade_stored_premitigation(self):
        s=self.sim(armour=3000,evis_links=("wind",));s.contact_hit(0,100,"evis")
        self.assertEqual(s.blades[0],[20.]);s.advance(2);self.assertEqual(s.blades[0],[])
        self.assertGreater(s.wind_dmg,0)
    def test_no_double_detonation(self):
        s=self.sim(evis_links=("wind",));s.contact_hit(0,100,"evis");s.activate_blades(0,4.75)
        s.advance(5);self.assertAlmostEqual(s.wind_dmg,95)
    def test_no_wind_from_unsupported_skill(self):
        s=self.sim(evis_links=("wind",));s.contact_hit(0,100,"cyclone");self.assertEqual(s.blades[0],[])
    def test_cap(self):
        s=self.sim(evis_links=("wind",))
        for _ in range(20):s.contact_hit(0,100,"evis")
        self.assertEqual(len(s.blades[0]),10);self.assertEqual(s.wind_overflow,10)
    def test_disk_origin_and_armour_break(self):
        s=self.sim(armour=3000,glad_links=("eroding",),sand_overlap=1.)
        s.origin="glad";s.create_disk(.47,1.4,.7);s.origin="none";s.advance(.6)
        self.assertEqual(s.remaining_armour(0),0)
        t=self.sim(armour=3000,cyclone_links=("eroding",),sand_overlap=1.)
        t.origin="glad";t.create_disk(.47,1.4,.7);t.advance(.6)
        self.assertEqual(t.remaining_armour(0),3000)
    def test_spirit(self):
        with self.assertRaises(ValueError):HybridConfig(use_herald=True,spirit_budget=29)
    def test_gladiator_mana_no_charge_lost(self):
        s=self.sim(glad_links=("perpetual",));s.gain(1);s.mana=62
        self.assertFalse(s.gladiator());self.assertEqual(s.frenzy,1)
    def test_shared_charge_ledger(self):
        for name,p in PROFILES.items():
            s=HybridSim(HybridConfig(duration=20,**p),2);z=s.run()
            self.assertEqual(z["gained"],z["spent"]+z["expired"]+z["wasted"]+z["remaining"],name)
    def test_control_matches_previous(self):
        from dev20_sword_cycles import Sim,Config
        # Same seed but different RNG calls after contact; exact only with all
        # guaranteed contact and no other random proc except charge.
        a=HybridSim(HybridConfig(duration=20),1).run()
        b=Sim(Config(source="green_swap",duration=20),1).run()
        self.assertLess(abs(a["normalized_dps"]-b["normalized_dps"])/b["normalized_dps"],.2)
if __name__=="__main__":unittest.main()
