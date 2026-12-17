import unittest, copy
import dev14_forms as f
D=f.d.read('comparison_DEV0.14.json')
def sample(p):
    return next(x['character'] for x in D['rows'] if x['character']['policy']==p)
def enc(p,sc='boss_static'):
    q=copy.deepcopy(sample(p));q['hit']=1;q['crit']=0
    return f.Encounter({'kind':'dev14','q':q,'kernel':f.kernel(q)},f.common.SCENARIOS[sc],11)
class TestDev14(unittest.TestCase):
    def test_all_stages_and_policies(self):
        self.assertEqual({(x['character']['stage'],x['character']['policy']) for x in D['rows']},set(__import__('itertools').product(f.d.ST,f.PROFILES)))
    def test_candidate_constraints(self):
        for r in D['rows']:
            q=r['character'];w=q['weapon'];base=f.d.BASE[w['id']];mods=[f.d.MOD[i] for i in w['mod_ids']]
            self.assertTrue(all(f.d.ws.legal(x,base) for x in mods))
            self.assertEqual(len(mods),4 if q['stage']=='maps' else 6)
            self.assertEqual(len(set(x['group'] for x in mods)),len(mods))
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertGreaterEqual(min(q['res'][k] for k in ('fire','cold','lightning')),75)
            start,nodes,G=f.d.t.class_tree(q['class'])
            self.assertTrue(f.d.t.validate(G,start,q['passive_ids']))
            self.assertEqual(len(q['passive_ids']),f.d.ST[q['stage']][3])
            for gr in q['groups'].values():
                self.assertLessEqual(gr['support_count'],f.d.ST[q['stage']][4])
                self.assertTrue(all(x['applies_structurally_to'] for x in gr['supports']))
    def test_resource_conservation(self):
        for r in D['rows']:
            for z in [*r['results'].values(),*r['primary_only'].values(),*r['sensitivity'].values()]:
                self.assertGreaterEqual(z['mana_left'],0)
                self.assertLessEqual(z['extracted'],z['impales'])
                self.assertLessEqual(z['charges_spent'],z['charges_created'])
                self.assertLessEqual(z['rage_integral'],1800+1e-6)
    def test_no_free_blade(self):
        e=enc('viper');e.finish('vortex');self.assertEqual(e.blades,[])
        e.impales[0]=[100,200];e.finish('vortex')
        self.assertEqual(len(e.blades),1);self.assertEqual(e.impales[0],[100])
    def test_blade_expiry(self):
        e=enc('whirl');e.blades=[[8,1,False]];e.last_blade=0;e.time=30;e.resources();self.assertEqual(e.blades,[])
    def test_rage_cooldown_and_glory(self):
        e=enc('bear');e.gain(10);e.gain(10);self.assertEqual(e.rage,10)
        e.time=.5;e.gain(10);e.time=1;e.gain(10);e.time=1.5;e.gain(10)
        self.assertEqual(e.rage,30);self.assertEqual(e.glory,10)
        e.time=2;e.gain(100);self.assertEqual(e.glory,50)
        e.finish('calamity');self.assertEqual(e.glory,0);self.assertGreater(e.buff,e.time)
    def test_rage_decay(self):
        e=enc('bear');e.gain(30);e.time=6;e.resources();self.assertEqual(e.rage,20)
    def test_lunar_consumes_rage(self):
        e=enc('wolf');e.rage=30;e.finish('lunar')
        self.assertEqual(e.rage,0);self.assertAlmostEqual(e.buff,11*1.35)
    def test_devour_requires_corpses(self):
        e=enc('wyvern');e.finish('devour');self.assertEqual(e.charges,0)
        e.corpses=2;e.finish('devour');self.assertEqual(e.charges,2);self.assertEqual(e.corpses,0)
    def test_baseline_no_payoff(self):
        for r in D['rows']:
            for z in r['primary_only'].values():
                self.assertEqual(z['extracted']+z['buffs']+z['charges_spent'],0)
    def test_scenario_coverage(self):
        for r in D['rows']:self.assertEqual(set(r['results']),set(f.common.SCENARIOS))
if __name__=='__main__':unittest.main()
