import unittest
from dataclasses import replace
from dev38_screamheart_fight import Fight,Scenario,gem
class TestFight(unittest.TestCase):
    def test_exact_coefficients(self):
        a=Fight(Scenario(),0)
        self.assertEqual(a.g['level'],26)
        self.assertEqual(a.v['level'],24)
        self.assertAlmostEqual(a.g['fields']['baseMultiplier'],1.11)
        self.assertAlmostEqual(a.v['fields']['baseMultiplier'],2.81)
        self.assertEqual(a.g['stats']['active_skill_impale_magnitude_+%_final'],200)
    def test_extract_strongest(self):
        f=Fight(replace(Scenario(),surpass_chance=0,extra_extract=0,maligaro=False),0)
        for x in [2,3,7,5]:f.add_imp(x)
        self.assertEqual(f.extract(),12)
        self.assertEqual(f.imp,[3,2])
        self.assertAlmostEqual(f.damage['spectral_explosion'],12*.6*.8)
    def test_poison_ticks(self):
        f=Fight(replace(Scenario(),extra_poison=0,chaos_res=0),0)
        f.poisons=[(100,2),(50,1),(200,1),(400,1)]
        f.tick(2)
        self.assertAlmostEqual(f.damage['poison'],800,places=5)
    def test_wb_not_extract(self):
        f=Fight(replace(Scenario(),overlap=1,accuracy=1),0)
        f.add_imp(10);f.generator()
        self.assertEqual(f.count['extracted'],0)
        self.assertEqual(len(f.imp),25)
    def test_mana_never_negative(self):
        f=Fight(replace(Scenario(),mana_max=50),0);r=f.run()
        self.assertGreaterEqual(r['mana_end'],0)
        self.assertEqual(r['damage']['30'],0)
    def test_damage_monotonic_and_reproducible(self):
        a=Fight(Scenario(),17).run();b=Fight(Scenario(),17).run()
        self.assertEqual(a,b);d=list(a['damage'].values())
        self.assertEqual(d,sorted(d));self.assertAlmostEqual(d[-1],sum(a['components'].values()),places=5)
    def test_extraction_not_scaled_twice(self):
        c=Scenario();a=Fight(c,0);b=Fight(replace(c,pay_inc=100),0)
        for f in (a,b):
            f.add_imp(500);self.assertEqual(f.extract(),500)
        self.assertEqual(a.damage,b.damage)
    def test_eclipse_spend_proxy(self):
        f=Fight(Scenario(),0);f.dark=10;f.eclipse=0
        self.assertAlmostEqual(f.ambush(),1+.02*30*1.27)
        self.assertEqual(f.dark,10)
if __name__=='__main__':unittest.main()
