import unittest,json
import dev07_alternatives as a
import gear_model as g
import tree_plan as t
import crossclass as cc

class Alternatives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((a.ROOT/'comparison_DEV0.7.json').read_text())
    def row(self,name,stage='endgame'):
        return next(r for r in self.data['spear']+self.data['trap'] if r['name']==name and r['stage']==stage)
    def test_distance(self):
        self.assertAlmostEqual(a.accfactor(2),1)
        self.assertAlmostEqual(a.accfactor(5),1-.9*3/7)
        self.assertAlmostEqual(a.accfactor(9),.1)
    def test_lance_overwrite(self):
        self.assertEqual(a.active_lances([(0,3),(.5,3)],3,1), (0,3))
        self.assertEqual(a.active_lances([(0,2)],3,2), (4,2))
    def test_weaver_limits_and_finite_stock(self):
        rows=a.weaver_layouts(3,(1,1),(2.,4.),2.,4)
        self.assertEqual(rows[0]['sequence'],[0,1])
        self.assertTrue(all(r['first']+r['second']<=3 for r in rows))
        self.assertEqual(rows[-1]['sequence'],[0,1,0])
        self.assertGreaterEqual(rows[-1]['setup_s'],2.9)
    def test_spear_sensitivity(self):
        q=self.row('Amazon')['character']
        x=a.spear_cycle(q,det_hits=1)
        y=a.spear_cycle(q,det_hits=3)
        self.assertGreater(y['boss'],x['boss'])
        self.assertLess(y['boss'],3*x['boss'])
        self.assertLessEqual(x['active_lances_at_detonation_or_cap'],x['cap'])
        self.assertGreater(x['clear_six'],x['clear_three'])
    def test_stormweaver_limit(self):
        q=self.row('Stormweaver')['character']
        self.assertEqual(a.spear_cycle(q)['cap']-a.spear_cycle(q,limit_bonus=False)['cap'],2)
        q=self.row('Invoker')['character']
        self.assertEqual(a.spear_cycle(q)['cap'],a.spear_cycle(q,limit_bonus=False)['cap'])
    def test_gear_routes_and_budget(self):
        for r in self.data['spear']+self.data['trap']:
            q=r['character']; stage=next(s for s in g.STAGES if s['name']==r['stage'])
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
            cl=a.SPEAR_ASC[r['name']][0] if q['weapon_type']=='spear' else 'Shadow'
            root,_,gr=t.class_tree(cl)
            self.assertTrue(t.validate(gr,root,q['passive_ids']))
            self.assertEqual(len(q['passive_ids']),stage['level']+23)
            gear=self.data['gear_by_stage'][q['weapon_type']]
            items=gear[q['profile']][r['stage']] if q['weapon_type']=='trap' else gear[r['stage']]
            for it in list(items.values())+[q['weapon']]:
                self.assertLessEqual(len(it['mods']),stage['mod_cap'])
                self.assertGreaterEqual(it['ilvl'],it['requirements'].get('level',0))
                self.assertEqual(len(it['mods']),len({m['group'] for m in it['mods']}))
                for m in it['mods']:
                    self.assertTrue(g.eligible(m,g.B[it['base']]),(r['name'],it['base'],m['id']))
                    self.assertLessEqual(m['level'],it['ilvl'])
            self.assertTrue(all(grp['total_slots_used']<=3+g.STAGES.index(stage) for grp in q['support_groups']))
    def test_trap_group_correct_and_cap(self):
        for r in self.data['trap']:
            q=r['character'];x=r['baseline']
            self.assertIn('Weaver',q['support_groups'][0]['group'])
            if r['name']=='trap_frost':
                self.assertIn('FreezingTrapPlayer',q['support_groups'][0]['effects'])
                self.assertNotIn('ShrapnelTrapPlayer',q['support_groups'][0]['effects'])
            self.assertLessEqual(len(x['layout']['sequence']),q['trap_limit'])
            self.assertLessEqual(x['layout']['setup_s'],8)
        row=self.row('trap_fire');self.assertEqual(row['baseline']['limit'],9)
        self.assertEqual(row['limit_affix_comparison']['False']['baseline']['limit'],7)
    def test_trap_clear_cdr_separate_from_pulse(self):
        r=self.row('trap_fire');x=r['baseline'];y=r['limit_affix_comparison']['False']['baseline']
        self.assertAlmostEqual(x['pulse_s'],y['pulse_s'])
        self.assertGreater(x['recharge_s'][1],y['recharge_s'][1])
        self.assertGreater(x['boss'],y['boss'])
        self.assertGreater(x['clear_three_burst_10s'],x['clear_three_sustained'])
    def test_no_kills_baseline(self):
        r=self.row('trap_fire');q=r['character']
        x=a.trap_cycle(q);y=a.trap_cycle(q,kill_uses_s=.5)
        self.assertEqual(x['kill_recharge_per_skill_s'],0)
        self.assertAlmostEqual(y['boss'],x['boss'])
        self.assertGreater(y['clear_three_sustained'],x['clear_three_sustained'])
if __name__=='__main__':unittest.main()
