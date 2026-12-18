import unittest
from dev33_dagger_ramp import *
class RampTests(unittest.TestCase):
 def make(self,mode='one',local='replace'):
    r=route();h,e=gear(mode)
    a=config(r['gen_stats'],**pair(*h));b=config(r['extract_stats'],**pair(*e),cin_extra=1)
    return RampTrial(a,b,1,True,h,'bite',5,8,3,local)
 def test_local(self):
    a=self.make();r,u=a.hands
    self.assertEqual(a.imp_count(r,True),1);self.assertEqual(a.imp_count(u,True),5)
    self.assertEqual(a.imp_count(r,False),0);self.assertEqual(a.imp_count(u,False),5)
 def test_add_and_off_sensitivity(self):
    a=self.make(local='add');self.assertEqual(a.imp_count(a.hands[1],True),6)
    b=self.make(local='off');self.assertEqual(b.imp_count(b.hands[1],True),1)
 def test_unique_damage(self):
    self.assertAlmostEqual(belmund()['raw'],193.2);self.assertEqual(belmund()['aps'],1.4)
 def test_spectral_knives_no_local_hits(self):
    a=self.make('two');a.stealth=True;a.action('knives')
    self.assertEqual(a.dmg['generator'],0)
    # Includes automated sources, but not five impales for each spectral projectile.
    self.assertLess(a.stat['impale_added'],20)
 def test_switch_removes_local_weapon(self):
    a=self.make('two');a.change_set('extract')
    self.assertEqual(a.current_set,2)
    self.assertAlmostEqual(a.c.raw,pair(*gear('two')[1])['raw'])
 def test_zero_preload_and_delay(self):
    a=self.make();self.assertFalse(a.blades);self.assertEqual(a.choose(),'strike')
    a.action('strike');self.assertNotEqual(a.choose(),'curse')
 def test_mean_and_conservation(self):
    r=mean(range(2),mode='one',policy='convert',delay=3)
    self.assertGreater(r['dps'],0);self.assertGreaterEqual(r['ward'],100-1e-8)
 def test_rune_and_cap_consumed(self):
    for kw in ({'augment':'extract'},{'augment':'iron'},{'mode':'two','cap_bonus':25}):
        self.assertGreater(run_one(3,**kw)['dps'],0)
if __name__=='__main__':unittest.main()
