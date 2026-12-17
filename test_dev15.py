import unittest,copy
import dev15_weapon_sets as f
D=f.d.read('comparison_DEV0.15.json')
class TestDev15(unittest.TestCase):
    def assert_tree(self,m):
        cl=m['class_name'];a=set(m['shared']+m['set1']);b=set(m['shared']+m['set2'])
        self.assertEqual(len(a),m['points']);self.assertEqual(len(b),m['points'])
        self.assertEqual(a&b,set(m['shared']));self.assertLessEqual(m['specialized'],24)
        self.assertIsNotNone(f.model(cl,a,b,24,m['points']))
        self.assertIsNone(f.model(cl,a,b,max(-1,m['specialized']-1),m['points']))
    def attr_test(self,c,q1,q2):
        m=c['tree'];a,b=c['attribute_assignments'];cl=m['class_name']
        self.assertEqual(set(a),f.generic(cl,m['shared']+m['set1']))
        self.assertEqual(set(b),f.generic(cl,m['shared']+m['set2']))
        self.assertTrue(all(a[i]==b[i] for i in set(a)&set(b)))
        for q in (q1,q2):
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertGreaterEqual(min(q['res'][k] for k in ('fire','cold','lightning')),75)
    def test_trees_and_attributes(self):
        for r in D['marks']+D['pairs']:
            c=r['config'];self.assert_tree(c['tree'])
            if 'mark' in c:
                self.attr_test(c,c['q'],c['secondary'])
                self.assertEqual(c['q']['weapon'],c['secondary']['weapon'])
                self.assertEqual(c['q']['ascendancy'],c['secondary']['ascendancy'])
                self.assertGreaterEqual(c['secondary']['attrs']['dexterity'],f.MARK_REQ[c['mark']['level']])
            else:
                self.attr_test(c,c['bear'],c['crossbow']['q'])
                self.assertEqual(c['bear']['asc']['ids'],c['crossbow']['q']['ascendancy']['ids'])
                self.assertEqual(c['bear']['gear'],c['crossbow']['gear'])
    def test_marks_finite(self):
        for r in D['marks']:
            c=r['config']
            for z in r['results'].values():
                for mode,rr in z.items():
                    self.assertLessEqual(rr['mark_activations'],c['mark']['uses']*rr['mark_casts'])
                    self.assertLessEqual(rr['swaps'],2*rr['mark_casts'])
                    self.assertGreaterEqual(rr['mana_left'],0)
                    if mode in ('none','loss'):self.assertEqual(rr['mark_activations'],0)
    def test_third_set_count_validator(self):
        m=D['marks'][0]['config']['tree'];a=m['shared']+m['set1'];b=m['shared']+m['set2']
        self.assertIsNotNone(f.model_many(m['class_name'],[a,b,a],30,m['points']))
        self.assertIsNone(f.model_many(m['class_name'],[a,b,a,a],30,m['points']))
        self.assertIsNone(f.model_many(m['class_name'],[a,b,a[:-1]],30,m['points']))
    def test_mark_effect_parse(self):
        z=f.mark_stats(["10% increased Effect of your [Mark] Skills","[Mark] Skills have 10% increased Use Speed","[Mark] Skills have 25% increased Skill Effect Duration"])
        self.assertEqual(z,{'effect':10,'speed':10,'duration':25})
    def test_critical_consumption(self):
        c=copy.deepcopy(D['marks'][0]['config']);e=f.MarkEncounter(c,f.common.SCENARIOS['boss_static'],11)
        h={'normal':{'physical':100}};v={'physical':200}
        self.assertEqual(e.critical_event(0,h,v),v)
        e.finish('mark')
        for _ in range(c['mark']['uses']):self.assertGreater(e.critical_event(0,h,v)['physical'],200)
        self.assertEqual(e.critical_event(0,h,v),v)
    def test_no_extra_gear_for_marks(self):
        for r in D['marks']:
            c=r['config'];self.assertTrue(c['mark']['shared_weapon']);self.assertEqual(c['persistent_reservation'],{'I':0,'II':0})
if __name__=='__main__':unittest.main()
