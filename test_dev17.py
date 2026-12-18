import unittest,json
import dev17_spenders as s
class TestSpenders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=json.load(open(s.ROOT/'comparison_DEV0.17.json'))
    def test_sword_legality(self):
        for r in self.report['sword']:
            z=r['config'];m=z['tree'];a=z['attribute_assignments'];self.assertIsNotNone(s.w.model(m['class_name'],m['shared']+m['set1'],m['shared']+m['set2'],24,m['points']))
            self.assertTrue(all(a[0][i]==a[1][i] for i in a[0].keys()&a[1].keys()))
            self.assertEqual(z['q']['ascendancy'],z['secondary']['asc'])
            for q in (z['q'],z['secondary']):
                self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
                self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
            self.assertEqual(z['gear'],z['secondary']['gear'])
    def test_charge_conservation(self):
        for r in self.report['sword']+self.report['inhibitor']:
            for sc in r['results'].values():
                for v in sc.values():
                    self.assertAlmostEqual(v['charges_gained'],v['charges_spent']+v['charges_expired']+v['charges_remaining'])
                    self.assertGreaterEqual(v['charges_remaining'],0)
                    self.assertLessEqual(v['evis_uses'],v['charges_spent'])
                self.assertEqual(sc['no_mark']['charges_gained'],0)
                self.assertEqual(sc['no_mark']['evis_strikes'],0)
    def test_disabled(self):
        for r in self.report['sword']:
            for sc in r['results'].values():
                self.assertEqual(sc['mark_only']['evis_uses'],0)
                self.assertEqual(sc['mark_only']['charges_spent'],0)
        for r in self.report['inhibitor']:
            for sc in r['results'].values():
                self.assertEqual(sc['disabled']['inhibitor_attempts'],0)
                self.assertEqual(sc['default']['charges_spent'],0)
                self.assertEqual(sc['no_mark']['inhibitor_attempts'],0)
    def test_inhibitor_slot(self):
        for r in self.report['inhibitor']:
            cfg=r['config'];group=cfg['q']['support_groups'][cfg['inhibitor_idx']]
            self.assertTrue(any(z['stats'].get('support_charge_inhibitor_damage_+%_final_if_you_have_charge')==15 for z in group['supports']))
            self.assertEqual(group['support_count'],4)
    def test_sword_rates(self):
        for r in self.report['sword']:
            z=r['config']['evis']
            self.assertGreater(z['cost'],0);self.assertAlmostEqual(z['first']/z['repeat'],5.8)
            self.assertEqual(z['strikes'],4)
    def test_actual_spend_gate(self):
        z=self.report['sword'][0]['config'];e=s.Encounter(z,s.c.SCENARIOS['boss_mobile'],123)
        e.charges=3;e.gain=3;e.expire=15;e.mana=z['evis']['cost']-1
        e.choose()
        self.assertEqual(e.spent,0)
        e.action=None;e.work=0;e.spend=0;e.mana=z['evis']['cost']+1
        e.choose()
        self.assertEqual(e.spent,3);self.assertEqual(e.charges,0)
        self.assertEqual(e.left,3*z['evis']['strikes'])
        self.assertEqual(e.action,'strike');self.assertAlmostEqual(e.spend,z['evis']['cost'])
    def test_report_nonempty(self):
        self.assertTrue(self.report['sword'])
        self.assertTrue(self.report['inhibitor'])

class TestCatalog(unittest.TestCase):
    def test_pinned_catalog(self):
        import dev17_charge_catalog as a
        j=json.load(open(s.ROOT/'charge_catalog_DEV0.17.json'))
        self.assertEqual(j,a.generate())
        self.assertTrue(any(r['id']=='EvisceratePlayer' and 'frenzy' in r['types'] for r in j['rows']))

if __name__=='__main__':unittest.main()
