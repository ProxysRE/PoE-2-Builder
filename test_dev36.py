import unittest
from dataclasses import replace
from dev36_dagger_burst import Burst,Case
from dev36_dagger_stealth import one

class BurstTests(unittest.TestCase):
    def test_no_free_preload(self):
        b=Burst(Case(),123)
        self.assertEqual((b.darkness,len(b.queue),b.dmg),(0,0,0))
    def test_paid_shroud(self):
        b=Burst(Case(),123)
        b.shroud()
        self.assertGreater(b.t,0)
        self.assertEqual(b.darkness,10)
        self.assertGreater(b.cost,0)
        self.assertEqual(b.added,0)
    def test_generator_conservation(self):
        b=Burst(Case(overlap=1.,contact=1.),123)
        b.shroud();b.generate()
        self.assertEqual(b.added,47)
        self.assertEqual(b.darkness,0)
        self.assertEqual(b.added,len(b.queue)+b.lost)
        b.extract()
        self.assertGreater(b.removed,0)
        self.assertEqual(b.added,len(b.queue)+b.lost+b.removed)
    def test_spectral_does_not_hit(self):
        b=Burst(Case(generator='ek',overlap=1.),123)
        b.shroud();b.generate()
        self.assertEqual(b.dmg,0)
        self.assertGreater(b.added,0)
    def test_no_wither_scaling_on_stored_magnitude(self):
        a=Burst(Case(),42);b=Burst(replace(Case(),wither_applies=False),42)
        a.wither=[4]*10;b.wither=[4]*10
        a.damage(0,0,100);b.damage(0,0,100)
        self.assertAlmostEqual(a.dmg,1.5*b.dmg)
    def test_full_runs(self):
        for opening in ('none','wb','ek'):
            r=one(15,'direct',opening)
            self.assertGreater(r['dps'],0)
            self.assertGreaterEqual(r['mana_end'],0)

if __name__=='__main__':unittest.main()
