import unittest
from dataclasses import replace
from dev29_dagger_cycles import Config,Sim
from dev29_dagger_refine import base
class DaggerCycles(unittest.TestCase):
 def test_conversion_and_cap(self):
  s=Sim(Config(poison_cap=2),0)
  for raw in (100,200,300):s.poison(raw,1,'vortex')
  self.assertEqual(len(s.active_poison()),2)
  s.t=2;s.convert()
  self.assertEqual(len(s.nec),2);self.assertEqual(len(s.reg),0)
  self.assertTrue(all(x[1]==6 for x in s.nec))
  s.poison(400,1,'vortex');s.convert()
  self.assertEqual(len(s.nec),3)
 def test_viper_slot(self):
  s=Sim(Config(poison_cap=1),0)
  s.poison(400,1,'vortex');s.poison(100,1,'strike')
  self.assertEqual(len(s.active_poison()),2)
 def test_impale_conservation(self):
  s=Sim(Config(impale_cap=2),0)
  for raw in (10,20,30):s.add_imp(raw)
  self.assertEqual(len(s.imp),2)
  self.assertEqual(s.stat['impale_overflow'],1)
  s.extraction(1);self.assertEqual(len(s.imp),1)
 def test_no_wither_hit_amp(self):
  s=Sim(Config(),0);s.wither=[4]*10;s.hit(0,100,'test')
  self.assertAlmostEqual(s.dmg['test'],70)
 def test_arm_requires_infiltrator(self):
  with self.assertRaises(ValueError):Config(arm=True)
 def test_seed_reproducibility(self):
  c=replace(base(),duration=5,arm=True,instilled=True,despair=.245)
  self.assertEqual(Sim(c,1).run(),Sim(c,1).run())
 def test_curse_window(self):
  s=Sim(Config(despair=.245),0)
  s.curse_from=1.5;s.curse_until=10.5
  self.assertAlmostEqual(s.resistance(),.3);s.t=2
  self.assertAlmostEqual(s.resistance(),.055);s.t=11
  self.assertAlmostEqual(s.resistance(),.3)
if __name__=='__main__':unittest.main()
