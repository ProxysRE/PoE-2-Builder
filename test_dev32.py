import unittest,json
from dataclasses import replace
from dev30_dagger_automation import Trial
from dev32_dagger_gear_sets import ROOT,graph,config,SetTrial,weapon,pair
from tree_plan import validate
class GearSetTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.rows=json.loads((ROOT/'dagger_gear_sets_DEV0.32.json').read_text())['routes']
 def test_legal_tree_budgets(self):
    start,nodes,g,fs=graph()
    for r in self.rows:
        s,a,b=map(set,(r['shared'],r['gen'],r['extract']))
        self.assertFalse(s&a or s&b or a&b)
        self.assertEqual(len(s|a),113);self.assertEqual(len(s|b),113)
        self.assertLessEqual(len(a),24);self.assertLessEqual(len(b),24)
        self.assertTrue(validate(g,start,s|a));self.assertTrue(validate(g,start,s|b))
 def test_unsplit_reproduces_trial(self):
    # Base class captures old c before change; identical config should match.
    c=config(self.rows[-1]['gen_stats'])
    self.assertEqual(Trial(c,9).run(),SetTrial(c,c,9,False).run())
 def test_switch_stats(self):
    c=config(self.rows[0]['gen_stats']);b=replace(c,inc=8,extra_extract=2)
    a=SetTrial(c,b,1,True);a.change_set('extract')
    self.assertEqual(a.globals,9);self.assertEqual(a.group_size(),4)
    a.change_set('bite');self.assertEqual(a.c,c)
 def test_gear_quality(self):
    a=weapon('Cinquedea','mid');b=weapon('Cinquedea','mid',0)
    self.assertAlmostEqual(a['raw'],1.2*b['raw'])
    self.assertAlmostEqual(pair(a,a)['aps'],a['aps'])
 def test_snapshot_poison_uses_creator(self):
    c=config(self.rows[0]['gen_stats']);b=replace(c,poison_inc=5)
    z=SetTrial(c,b,1,True);z.change_set('extract')
    blade=z.make_blade([(10,8,False)],True,'vortex');z.change_set('bite');z.blade_hit(blade)
    u=SetTrial(c,b,1,False);u.change_set('extract')
    blade=u.make_blade([(10,8,False)],True,'vortex');u.change_set('bite');u.blade_hit(blade)
    self.assertGreater(z.reg[-1][0],u.reg[-1][0])
if __name__=='__main__':unittest.main()
