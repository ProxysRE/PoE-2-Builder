import unittest,json
from pathlib import Path
import tree_plan as t
import crossclass as x
import dev05_mechanics as m
ROOT=Path(__file__).parent
class TestCrossClass(unittest.TestCase):
    def test_playable_only(self):
        self.assertEqual(len(x.C),10);self.assertNotIn('Templar',x.C);self.assertNotIn('Marauder',x.C)
        for cl in x.C:self.assertTrue(t.class_tree(cl)[0])
    def test_routes(self):
        rows=[q for file in ('crossclass_routes.json','crossclass_routes_free.json') for q in json.loads((ROOT/file).read_text())]
        self.assertEqual(len(rows),120)
        graphs={cl:t.class_tree(cl) for cl in x.C}
        for q in rows:
            start,nodes,g=graphs[q['class']]
            for size,s in q['stages'].items():
                ids=s['node_ids'];self.assertEqual(len(ids),len(set(ids)));self.assertEqual(len(ids),int(size))
                self.assertTrue(t.validate(g,start,ids))
                self.assertEqual(s['allocation_ids'],[nodes[i]['allocation_id'] for i in ids])
    def test_asc_paths(self):
        cat=json.loads((ROOT/'ascendancy_routes.json').read_text())
        self.assertEqual(len(cat),27)
        for a in cat:
            root,g,exc,_=x.asc_graph(a['id'])
            for p in a['plans']:
                self.assertLessEqual(len(p['ids']),8)
                self.assertEqual(len(p['ids']),p['points'])
                self.assertTrue(t.validate(g,root,p['ids']))
                self.assertFalse(set(p['ids'])&set(exc))
    def test_spell_not_attack(self):
        a={'name':'test','stats':['20% increased [Spell] Damage','20% increased Attack Damage','15% increased Cast Speed','15% increased Attack Speed'],'attribute':False}
        spell=x.score_features(a,x.PROFILES['lightning_spell']);atk=x.score_features(a,x.PROFILES['crossbow_lightning'])
        self.assertEqual(spell['boss_inc'],20); self.assertEqual(spell['speed'],15)
        self.assertEqual(atk['boss_inc'],20); self.assertEqual(atk['speed'],15)
    def test_pen_no_phys(self):
        a={'name':'test','stats':['20% increased Physical Damage'],'attribute':False}
        self.assertEqual(x.score_features(a,x.PROFILES['storm_lance'])['boss_inc'],0)
class TestScenarios(unittest.TestCase):
    def test_double_shock(self):
        self.assertAlmostEqual(m.shock_mult(.2,True,2),1.3)
        self.assertAlmostEqual(m.shock_mult(.2,True,1),1.15)
    def test_lance_finite(self):
        a,_=m.lance_sim(.5,1,3,6,.8);b,_=m.lance_sim(.5,1,5,6,.8);self.assertEqual(a,b)
        c,_=m.lance_sim(1,1,3,6,.8);d,_=m.lance_sim(1,1,5,6,.8);self.assertGreater(d,c)
        self.assertLessEqual(d,5/.8)
    def test_mana_budget(self):
        data=json.loads((ROOT/'mechanics_DEV0.5.json').read_text())
        for q in data['crossbow']['groups']:
            self.assertTrue(all(q['attributes'][k]>=v for k,v in q['support_req'].items()))
    def test_bolt_cap(self):
        data=json.loads((ROOT/'mechanics_DEV0.5.json').read_text())
        for q in data['crossbow']['rows']:
            self.assertLessEqual(q['available_explosion_hits'],min(30,3*q['storm_shots']))
            if q['method']=='Galvanic' and q['available_explosion_hits']>2:self.assertTrue(q['requires_unverified_mass_chain'])
    def test_supply_conservation(self):
        for q in m.blade_data()['rows']:
            self.assertLessEqual(q['blades_per_cycle']*q['impales_per_blade'],q['generator_impales'])
if __name__=='__main__':unittest.main()
