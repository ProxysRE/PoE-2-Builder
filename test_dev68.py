import unittest, math
from dev68_rage_swords import generator, sequence, strikes, damage_pair, cycle, tree, CLASSES, BUDGET, feature
from tree_plan import class_tree, validate
class RageSwordTest(unittest.TestCase):
 def test_generator_probability_and_cap(self):
  for mode in ('event','per_charge'):
   for p in (0,.3,1):
    g=generator(5,5,p,3,mode)
    self.assertAlmostEqual(sum(x[2] for x in g),1)
    self.assertTrue(all(ch==5 and u>=1 for ch,u,_ in g))
 def test_charge_curve(self):
  self.assertEqual(list(strikes(5,0)),[(20,1)])
  self.assertEqual(list(strikes(5,1)),[(40,1)])
  self.assertAlmostEqual(sequence(20),29.5)
 def test_rage_scaling_two_hands(self):
  self.assertEqual(damage_pair('T2',60)[1]-damage_pair('T2',30)[1],90)
 def test_damage_types_not_mixed(self):
  f=feature(dict(stats=["20% increased Physical Damage","10% increased Attack Damage","15% increased Chaos Damage"]))
  self.assertEqual(f["inc"],10)
  self.assertEqual(f["physical"],20)
  self.assertEqual(f["chaos"],15)
 def test_berserk_life_and_spirit(self):
  kwargs=dict(cls='Deadeye',f={},tier='T2',cap_policy='full',glory=False,gear_rage=4,curse=0,frozen=.75,gen_mode='event',delay=.05,nonweapon=120)
  a=cycle(**kwargs,berserk=False);b=cycle(**kwargs,berserk=True)
  self.assertGreater(b['rate'],a['rate'])
  self.assertEqual(b['spirit']-a['spirit'],30)
  self.assertAlmostEqual(b['life_loss_pct'],b['rage']*.1)
  self.assertEqual(a['ragecap'],b['ragecap']) # +5 only Gemling
 def test_wither_requires_node(self):
  kwargs=dict(cls='Deadeye',tier='T2',cap_policy='full',glory=False,gear_rage=4,curse=.25,frozen=.75,gen_mode='event',delay=.05,nonweapon=120,berserk=True)
  a=cycle(**kwargs,f={});b=cycle(**kwargs,f={'wither_hit':1})
  self.assertGreater(b['rate'],a['rate'])
  self.assertEqual(b['spirit']-a['spirit'],30)
 def test_reference_consistency(self):
  kw=dict(cls='Deadeye',f={'cap':1},tier='T2',cap_policy='full',glory=False,gear_rage=0,curse=0,gen_mode='event',delay=.05,nonweapon=120,baseline=True,berserk=True)
  self.assertGreater(cycle(**kw,frozen=1)['rate'],cycle(**kw,frozen=0)['rate'])
 def test_connected_route(self):
  p=tree('Titan',.35,['21537','63255','37276','8881'])
  self.assertEqual(len(p['ids']),BUDGET)
  st,n,g=class_tree('Warrior');self.assertTrue(validate(g,st,set(p['ids'])))
if __name__=='__main__':unittest.main()
