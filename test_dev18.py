import unittest,json
import dev18_bows as b
class TestBows(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.j=json.load(open(b.ROOT/'comparison_DEV0.18.json'))
  cls.rows=cls.j['solo']+cls.j['refined']+cls.j['multi_rods']
 def test_counts(self):
  self.assertEqual(len(self.j['solo']),40);self.assertEqual(len(self.j['refined']),16)
  self.assertTrue(self.j['pairs']);self.assertTrue(self.j['multi_rods'])
 def test_gear(self):
  for r in self.rows:
   q=r['config']
   self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
   self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
   self.assertEqual(q['family'],'bow')
   for m in q['gear']['Quiver']['mods']:self.assertTrue(b.g.eligible(m,b.d.caster.ordinary_base(b.g.B[q['gear']['Quiver']['base']])))
 def test_conservation(self):
  for r in self.rows:
   for sc in r['results'].values():
    for z in sc.values():
     self.assertAlmostEqual(z['charges_gained'],z['charges_spent']+z['charges_expired']+z['charges_remaining'])
     self.assertAlmostEqual(z['rain_created'],z['rain_processed']+z['rain_lost']+z['rain_left'])
     self.assertAlmostEqual(z['rod_placed']*8,z['rod_spent']+z['rod_lost']+z['rod_left'])
    self.assertEqual(sc['no_mark']['charges_gained'],0)
    self.assertEqual(sc['plain']['rod_placed'],0)
    self.assertEqual(sc['plain']['rain_created'],0)
 def test_pair_shared(self):
  for r in self.j['pairs']:
   m=r['tree'];a=r['attribute_assignments'];self.assertIsNotNone(b.w.model(m['class_name'],m['shared']+m['set1'],m['shared']+m['set2'],24,m['points']))
   self.assertTrue(all(a[0][i]==a[1][i] for i in a[0].keys()&a[1].keys()))
   self.assertEqual(r['bow']['asc'],r['crossbow']['ascendancy'])
   self.assertEqual({k:v for k,v in r['bow']['gear'].items() if k!='Quiver'},r['gear'])
 def test_rain_single_charge(self):
  q=next(r['config'] for r in self.rows if r['policy']=='rain')
  e=b.Encounter(dict(q=q,kind='bow'),b.c.SCENARIOS['boss_mobile'],123)
  e.charges=3;e.gain=3;e.charge_until=15;e.shot('rain')
  self.assertEqual(e.charges,2);self.assertEqual(e.spent,1)
  self.assertGreater(e.rain_created,q['skill_data']['rain']['arrows'])
 def test_spiral_can_only_hit_once(self):
  q=next(r['config'] for r in self.rows if r['policy']=='spiral')
  e=b.Encounter(dict(q=q,kind='bow'),b.c.SCENARIOS['boss_mobile']|{'coverage':1},123)
  e.charges=3;e.gain=3;e.charge_until=15;e.shot('spiral')
  self.assertLessEqual(e.hits['spiral'],1);self.assertEqual(e.spent,3)
 def test_barrage_payment(self):
  q=next(r['config'] for r in self.rows if r['policy']=='barrage')
  e=b.Encounter(dict(q=q,kind='bow'),b.c.SCENARIOS['boss_mobile'],123)
  e.charges=3;e.gain=3;e.charge_until=15;e.finish('barrage');self.assertIn(e.buff,(5,8));self.assertIn(e.charges,(0,3))
  e.finish('arrow');self.assertGreater(e.barrage_next,2);self.assertEqual(e.buff,0)
 def test_sensitivity(self):
  rows=self.j['refined_sensitivity'];self.assertEqual(len(rows),8)
  for r in rows:
   self.assertEqual(len(r['results']),9)
   for z in r['results'].values():self.assertAlmostEqual(z['charges_gained'],z['charges_spent']+z['charges_expired']+z['charges_remaining'])
 def test_multi_rods(self):
  for r in self.j['multi_rods']:
   p=r['config']['skill_data']['rod'];self.assertGreaterEqual(p['arrows'],3)
   e=b.Encounter(dict(q=r['config'],kind='bow'),b.c.SCENARIOS['boss_mobile'],123);e.shot('rod')
   self.assertEqual(e.rod_placed,p['arrows']);self.assertLessEqual(len(e.rods),10)
if __name__=='__main__':unittest.main()
