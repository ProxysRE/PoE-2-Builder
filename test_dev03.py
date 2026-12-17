import unittest,json
from pathlib import Path
import tree_plan as t
import build_configs as b
from amazon_crossbow import weapon_hit,riven_cycle,TOP
ROOT=Path(__file__).resolve().parent
class Dev03(unittest.TestCase):
    def test_routes(self):
        plans=json.loads((ROOT/'tree_plans.json').read_text())
        self.assertEqual(len(plans),5)
        for key,z in plans.items():
            start,nodes,g=t.class_tree(z['class'])
            prev=[]
            for budget,s in z['stages'].items():
                ids=s['node_ids']
                self.assertEqual(len(set(ids)),int(budget))
                self.assertTrue(t.validate(g,start,ids))
                self.assertEqual(ids[:len(prev)],prev)
                self.assertEqual(s['allocation_ids'],[nodes[i]['allocation_id'] for i in ids])
                self.assertTrue(set(map(str,t.PROFILES[key]['anchors']))<=set(ids))
                prev=ids
    def test_trap_cap_and_scaling(self):
        with self.assertRaises(AssertionError):b.fire_rate(6,2,2,23,.93,7)
        with self.assertRaises(AssertionError):b.fire_rate(5,2,6,23,.93,7)
        self.assertGreater(b.fire_rate(5,2,2,23,.93,7),b.fire_rate(5,2,1,23,.93,7))
        self.assertAlmostEqual(b.pulse_period(.93),2.5/1.93)
    def test_frost_cap(self):
        with self.assertRaises(AssertionError):b.frost_rate(1,4,2,0,0,0,6,23,.93,7)
        a=b.frost_rate(1,4,2,6,1,3,3,23,.93,7)
        c=b.frost_rate(1,4,2,6,1,3,3,23,.93,7,supports=True)
        self.assertGreater(c['raw_W_per_s'],a['raw_W_per_s'])
    def test_asc_and_sockets(self):
        for a in b.ASC.values():b.validate_asc(a)
        for groups in b.GROUPS.values():
            for g in groups:
                self.assertLessEqual(g['total_slots_used'],5)
                self.assertEqual(len({s['family'] for s in g['supports']}),len(g['supports']))
    def test_bow_multishot(self):
        self.assertLess(b.bow_rate(1.38,1.2,21,1,True),b.bow_rate(1.38,1.2,21,1,False))
        self.assertGreater(b.bow_rate(1.38,1.2,21,2,True),b.bow_rate(1.38,1.2,21,1,False))
    def test_amazon_not_local_scaled(self):
        self.assertAlmostEqual(weapon_hit(65,('phys_pct','accuracy'),TOP),65*2.745+600.5*.25)
    def test_riven_setup(self):
        self.assertGreater(riven_cycle(1.65,.35,10,1,1.3)['ratio'],riven_cycle(1.65,.35,10,3,1.3)['ratio'])
        self.assertAlmostEqual(riven_cycle(1.65,.35,10,1,1.3)['added_W_per_hit'],.377)
if __name__=='__main__':unittest.main()
