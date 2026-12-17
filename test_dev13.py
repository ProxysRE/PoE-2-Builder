import unittest, copy, math
import dev13_melee as d
D=d.read('comparison_DEV0.13.json')
def sample(fam,pol=None):
    return next(x['character'] for x in D['rows'] if x['character']['family']==fam and (pol is None or x['character']['policy']==pol))
def enc(fam,pol=None,sc=None):
    q=sample(fam,pol)
    return d.Encounter({'name':q['name'],'kind':'dev13','q':q,'kernel':d.kernel(q)},sc or d.common.SCENARIOS['boss_static'],11)
class TestDev13(unittest.TestCase):
    def test_exact_skill_owners(self):
        for k in ('viper','volley','shroud'):
            self.assertEqual(d.cat.META[d.PROPS[k][0]]['weapon_types'],['Dagger'])
        self.assertIn('Two Hand Sword',d.cat.META['PerforatePlayer']['weapon_types'])
    def test_fireball_requires_leave_no_trace(self):
        for r in D['rows']:
            q=r['character']
            if q['policy']=='fireball':
                self.assertIn('52001',q['asc']['notable_ids'])
        self.assertIsNone(d.cat.META['FireballPlayer']['weapon_types'])
        self.assertIn('Fire',d.cat.SK['FireballPlayer']['types'])
    def test_all_item_eligibility(self):
        for r in D['rows']:
            q=r['character'];w=q['weapon'];base=d.BASE[w['id']];mods=[d.MOD[i] for i in w['mod_ids']]
            self.assertEqual(base['status'],'ordinary_candidate')
            self.assertEqual(len(mods),4 if q['stage']=='maps' else 6)
            self.assertEqual(len(set(x['group'] for x in mods)),len(mods))
            self.assertLessEqual(sum(x['type']=='Prefix' for x in mods),3)
            self.assertTrue(all(d.ws.legal(x,base) for x in mods))
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertGreaterEqual(min(q['res'][k] for k in ('fire','cold','lightning')),75)
    def test_connected_routes(self):
        for r in D['rows']:
            q=r['character'];start,nodes,G=d.t.class_tree(q['class'])
            self.assertTrue(d.t.validate(G,start,q['passive_ids']))
            self.assertEqual(len(q['passive_ids']),d.ST[q['stage']][3])
    def test_all_reference_scenarios(self):
        self.assertTrue(D['crossbow_reference'])
        for r in D['rows']+D['crossbow_reference']:
            self.assertEqual(set(r['results']),set(d.common.SCENARIOS))
    def test_support_slots_and_structural_compatibility(self):
        for r in D['rows']:
            q=r['character']
            for k,gr in q['groups'].items():
                self.assertLessEqual(gr['support_count'],d.ST[q['stage']][4])
                self.assertTrue(all(x['applies_structurally_to'] for x in gr['supports']))
    def test_bleed_pool_conservation(self):
        for r in D['rows']:
            if r['character']['family']!='sword_2h':continue
            for z in list(r['results'].values())+list(r['sensitivity'].values()):
                self.assertLessEqual(z['bleed_drained_pool'],z['bleed_applied_pool']+1e-6)
    def test_cloud_conservation(self):
        for r in D['rows']:
            if r['character']['family']!='dagger':continue
            for z in list(r['results'].values())+list(r['sensitivity'].values()):
                self.assertLessEqual(z['clouds_created'],6*z['volley_uses']+1e-6)
                self.assertLessEqual(z['clouds_consumed'],z['clouds_created']+1e-6)
    def test_poison_required_for_cloud(self):
        e=enc('dagger');e.q=copy.deepcopy(e.q);e.k=copy.deepcopy(e.k);e.k['volley']['hit']=1;e.knife_events=[(0,0)]
        e.ongoing()
        self.assertEqual(e.cloud_count,0)
        e.poison[0]=[(10,100,False)];e.knife_events=[(0,0)];e.ongoing()
        self.assertEqual(e.cloud_count,1)
    def test_one_cloud_consumed_once(self):
        e=enc('dagger');e.clouds=[(8,0,100)];e.cloud_count=1;e.detonate(1);e.detonate(1)
        self.assertEqual(e.consumed,1)
    def test_no_self_cloud_without_assumption(self):
        e=enc('dagger');e.clouds=[(8,0,100)];e.ongoing()
        self.assertEqual(e.dot_damage,0)
    def test_bomb_delay(self):
        e=enc('dagger','shroud');e.clouds=[(8,0,100)];e.finish('shroud')
        self.assertEqual(e.bombs,[2])
        e.ongoing();self.assertEqual(e.consumed,0)
    def test_spear_requirement_and_delay(self):
        q=sample('dagger','leap');b=d.BASE[q['secondary']['id']]
        self.assertEqual(b['family'],'spear');self.assertGreater(d.skill(q,'leap')['duration'],.75)
    def test_parse_negative_duration(self):
        x=d.ailment_rules(['20% reduced poison duration','targets can be affected by +1 of your poisons at the same time','bleeding you inflict deals damage 5% faster'])
        self.assertEqual(x,{'poison_duration':-20,'poison_stacks':1,'bleeding_faster':5})
    def test_ablation_and_independent_grid(self):
        a=d.read('ablation_DEV0.13.json')
        self.assertEqual(len(a['rows']),len(D['rows']))
        self.assertEqual(len(a['independent_grid']),36)
        for row in a['rows']:
            for z in row['results'].values():
                if row['ablation']=='viper_only':self.assertEqual(z['volley_uses'],0)
                else:self.assertEqual(z['ruptured_base_pool'],0)
    def test_finite_encounter_totals(self):
        for r in D['rows']:
            for z in r['results'].values():
                self.assertGreaterEqual(z['mana_left'],0)
                self.assertAlmostEqual(z['hit_damage']+z['dot_damage'],z['damage'],places=4)
                self.assertLessEqual(z['active_s'],60.05)
if __name__=='__main__':unittest.main()
