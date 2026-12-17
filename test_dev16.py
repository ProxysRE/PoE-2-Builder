import unittest,copy
import dev16_utility as f
D=f.d.read('comparison_DEV0.16.json')
class TestDev16(unittest.TestCase):
    def validate(self,c):
        m=c['tree'];a=m['shared']+m['set1'];b=m['shared']+m['set2'];cl=m['class_name'];x,y=c['attribute_assignments']
        self.assertIsNotNone(f.w.model(cl,a,b,24,m['points']))
        self.assertEqual(set(x),f.w.generic(cl,a));self.assertEqual(set(y),f.w.generic(cl,b))
        self.assertTrue(all(x[i]==y[i] for i in set(x)&set(y)))
        for q in (c['q'],c['secondary']):
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertGreaterEqual(min(q['res'][k] for k in ('fire','cold','lightning')),75)
        self.assertEqual(c['q']['ascendancy'],c['secondary']['ascendancy'])
    def test_have_curse_and_charge(self):
        self.assertTrue(D['curses']);self.assertTrue(D['charges'])
    def test_legal_curses(self):
        for r in D['curses']:
            c=r['config'];self.validate(c);p=c['curse'];self.assertGreaterEqual(c['secondary']['attrs']['intelligence'],f.CURSE_REQ[p['level']]);self.assertEqual(p['monster_level_cap'],0)
            for it in c['gear'].values():
                self.assertEqual(len({m['group'] for m in it['mods']}),len(it['mods']))
                self.assertLessEqual(max(sum(m['type']==k for m in it['mods']) for k in ('Prefix','Suffix')),3)
    def test_rarity_and_delay(self):
        c=D['curses'][0]['config'];e=f.CurseEncounter(c,f.common.SCENARIOS['boss_static'],11)
        e.finish('curse');self.assertEqual(e.enemy_resistance(0),50)
        e.sc=e.sc|{'curse_contact':1};e.time=c['curse']['delay']+.001;e.ongoing()
        self.assertAlmostEqual(e.enemy_resistance(0),50-.5*c['curse']['base_reduction']*(1+c['curse']['effect_b']/100))
        e.sc=e.sc|{'hexproof':True};self.assertEqual(e.enemy_resistance(0),50)
    def test_curse_level_cap(self):
        e=f.CurseEncounter(copy.deepcopy(D['curses'][0]['config']),f.common.SCENARIOS['boss_static'],11)
        e.curse['monster_level_cap']=78;e.sc=e.sc|{'monster_level':82}
        self.assertFalse(e.curse_eligible())
    def test_curse_conservation(self):
        for r in D['curses']:
            for z in r['results'].values():
                for label,row in z.items():
                    self.assertLessEqual(row['curse_applications'],row['curse_completed']*6)
                    self.assertLessEqual(row['curse_completed'],row['curse_casts'])
                    self.assertGreaterEqual(row['mana_left'],0)
                    if label in ('none','loss'):self.assertEqual(row['curse_applications'],0)
    def test_charge_conservation_and_spirit(self):
        for r in D['charges']:
            c=r['config'];self.validate(c)
            for q in (c['q'],c['secondary']):self.assertGreaterEqual(q['spirit'],c['reg']['spirit'])
            for z in r['results'].values():
                for label,row in z.items():
                    self.assertAlmostEqual(row['charges_actual_gained'],row['charges_spent']+row['charges_expired']+row['charges_remaining'])
                    self.assertLessEqual(row['charges_remaining'],c['reg']['cap'])
                    self.assertGreaterEqual(row['mana_left'],0)
                    if label in ('none','mark_only'):self.assertEqual(row['charges_spent'],0)
    def test_charges_no_free_gain(self):
        r=D['charges'][0]['config'];e=f.ChargeEncounter(r,f.common.SCENARIOS['boss_static'],11);e.time=11;e.regulate();self.assertEqual(e.spent,0)
        e.charges=2;e.expire=30;e.time=20;e.regulate();self.assertEqual(e.charges,1)
        e.time=31;e.regulate();self.assertEqual(e.charges,0);self.assertEqual(e.expired,1)
    def test_curse_parser(self):
        z=f.curse_stats(['3% increased [Curse] [BuffMagnitude|Magnitudes]','10% faster [Curse] Activation','40% increased [Curse] Duration'])
        self.assertEqual(z,{'effect':3,'activation':10,'duration':40})
if __name__=='__main__':unittest.main()
