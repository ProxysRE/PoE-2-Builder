import unittest
from dataclasses import replace
from dev30_dagger_automation import scenario,Trial
class AutomationTests(unittest.TestCase):
 def setUp(self):
  self.c=scenario(automation='both',support_profile='rage',duration=5)
 def test_ward_never_below_floor(self):
  s=Trial(replace(self.c,ward_floor=100),12)
  self.assertTrue(s.pay(500));self.assertFalse(s.pay(1));self.assertEqual(s.ward,100)
  s.advance(.5);self.assertAlmostEqual(s.ward,115)
 def test_ward_no_free_impale(self):
  s=Trial(replace(self.c,ward_floor=600),12);s.rep_next=0
  s.hit(100,0,'bite')
  self.assertEqual(len(s.minions),0);self.assertEqual(len(s.imp),0)
 def test_minion_no_player_impale_scaling(self):
  s=Trial(self.c,12);s.minion_imp()
  self.assertEqual(s.imp[0][0],15);self.assertFalse(s.imp[0][2])
 def test_extraction_max_50(self):
  c=replace(self.c,strategy='shooter',impale_cap=150,duration=15,contact=1,extra_extract=8)
  s=Trial(c,15)
  for _ in range(120):s.add_imp(100)
  s.poison(100,1,'strike');s.action('shoot')
  self.assertEqual(s.stat['max_shoot_extracted'],50)
 def test_rage_and_tacati_do_not_inflate_total_for_fixed_raw(self):
  s=Trial(self.c,12);s.rage=0;s.blade_poison(100,0,'vortex');a=s.reg[-1]
  s.rage=30;s.blade_poison(100,0,'vortex');b=s.reg[-1]
  self.assertAlmostEqual(a[0]*a[2],b[0]*b[2]);self.assertGreater(b[0],a[0])
 def test_repro(self):
  self.assertEqual(Trial(self.c,42).run(),Trial(self.c,42).run())
 def test_swap_time(self):
  s=Trial(self.c,12);s.change_set('extract')
  self.assertAlmostEqual(s.t,self.c.swap_time);self.assertEqual(s.stat['swaps'],1)
 def test_brutality_keeps_chaos(self):
  s=Trial(replace(self.c,support_profile='brutal'),12)
  b=s.make_blade([(10,8,True)],True,'vortex')
  self.assertGreater(b[1],0)
if __name__=='__main__':unittest.main()
