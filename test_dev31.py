import unittest
from dev31_dagger_mapping import MapConfig,MapRun,Mob
class MappingTests(unittest.TestCase):
 def test_spread_one_and_no_repeat(self):
  a=MapRun(MapConfig(profile='herald'),1)
  e=Mob(1,0,0,100);f=Mob(2,1,0,100);g=Mob(3,0,1,100);a.mobs=[e,f,g]
  a.poison(e,100,1);a.poison(e,100,1,True)
  a.damage(e,101);a.death_events()
  self.assertEqual(len(f.regular)+len(g.regular),1)
  self.assertEqual(len(f.nec)+len(g.nec),0)
  first=f if f.regular else g;other=g if f.regular else f
  a.damage(first,101);a.death_events();self.assertEqual(len(other.regular),1)
  self.assertEqual(a.stat['spreads'],2)
 def test_auto_no_herald(self):
  a=MapRun(MapConfig(profile='auto'),1);e=Mob(1,0,0,100);f=Mob(2,1,0,100);a.mobs=[e,f]
  a.poison(e,100,1);a.damage(e,101);a.death_events();self.assertFalse(f.regular)
 def test_idle_vanish(self):
  a=MapRun(MapConfig(),1);a.a.blades=[[100,50,13,True]];a.a.last_blade=0
  a.advance(29,False);self.assertEqual(len(a.a.blades),1)
  a.advance(1.1,False);self.assertFalse(a.a.blades)
 def test_ward_bounded(self):
  a=MapRun(MapConfig(),1);a.run()
  self.assertGreaterEqual(a.a.ward,a.c.ward_floor-1e-8);self.assertLessEqual(a.a.ward,a.c.ward_max)
  self.assertAlmostEqual(a.a.ward,a.c.ward_max+a.a.ward_recovered-a.a.ward_spent)
 def test_corpse_blade_unpoisoned(self):
  a=MapRun(MapConfig(),1);e=Mob(1,0,0,0,dead=True);a.mobs=[e];a.poison(e,100,1)
  e.imp=[(30,8,True)]*4;a.action('extract')
  self.assertEqual(len(a.a.blades),1);self.assertFalse(a.a.blades[0][3])
 def test_link_does_not_recurse(self):
  a=MapRun(MapConfig(),1);a.whisper_until=10
  a.mobs=[Mob(i,0,0,1000,linked=True) for i in range(3)]
  a.damage(a.mobs[0],100,True)
  self.assertEqual(a.mobs[0].hp,900)
  self.assertAlmostEqual(a.mobs[1].hp,982.5);self.assertAlmostEqual(a.mobs[2].hp,982.5)
 def test_boss_expires_old_blades(self):
  a=MapRun(MapConfig(packs=1),1);a.run();r=a.boss(31,2,duration=5)
  self.assertEqual(r['carried'],0)
 def test_hybrid_reservation_and_no_free_remnant(self):
  self.assertEqual(MapConfig(profile='autoherald').spirit,150)
  self.assertEqual(MapConfig(profile='all').spirit,180)
  a=MapRun(MapConfig(profile='autoherald',packs=1),1);r=a.run()
  self.assertEqual(r['remnants'],0)
  self.assertEqual(a.c.automation,'both')
 def test_same_seed(self):
  m=MapConfig(packs=2,whispers=True)
  self.assertEqual(MapRun(m,1).run(),MapRun(m,1).run())
if __name__=='__main__':unittest.main()
