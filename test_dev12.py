import unittest, csv, collections, math
import dev12_catalog as c
import dev12_weapon_screen as w
import dev12_routes as r
import dev12_synergy_bounds as b
from pathlib import Path
C=c.LOAD('coverage_DEV0.12.json')
W=c.LOAD('weapon_screen_DEV0.12.json')
R=c.LOAD('routes_DEV0.12.json')
B=c.LOAD('synergy_bounds_DEV0.12.json')
class BroadCoverage(unittest.TestCase):
    def test_all_gems(self):
        self.assertEqual({g['id'] for g in c.GEMS},{s['gem_id'] for s in C['skills']})
        self.assertEqual(len(C['skills']),290)
    def test_complete_cross_class_queue(self):
        expected={(s['gem_id'],a['family'],asc['id']) for s in C['skills'] for a in s['families'] for asc in c.ASC}
        with open(Path(c.ROOT)/'coverage_queue_DEV0.12.csv',newline='') as f:
            rows=list(csv.DictReader(f))
        actual={(x['gem_id'],x['family'],x['asc_id']) for x in rows}
        self.assertEqual(len(rows),len(actual))
        self.assertEqual(actual,expected)
        self.assertTrue(all(x['status']=='queued' for x in rows))
    def test_explicit_equipment_restrictions(self):
        by={s['name']:s for s in C['skills']}
        for name,expected in [('Haemorrhage',{'sword_1h','sword_2h'}),('Blade Vortex',{'dagger'}),('Pestilent Volley',{'dagger'}),('Walking Calamity',{'talisman'})]:
            self.assertEqual({a['family'] for a in by[name]['families']},expected)
        self.assertNotIn('axe',c.FAMILIES)
        self.assertNotIn('flail',c.FAMILIES)
    def test_trigger_links(self):
        by={s['effect']:s for s in C['skills']}
        self.assertIn('WalkingCalamityMeteorPlayer',by['WalkingCalamityPlayer']['effects'])
        self.assertIn('WolfLunarBlessingBeamAttackPlayer',by['WolfLunarBlessingPlayer']['effects'])
    def test_unique_metadata_ids_and_special(self):
        ids=[a['id'] for a in C['bases']]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertLess(len(set(a['name'] for a in C['bases'])),len(ids))
        special=[a for a in C['bases'] if a['name']=='Runemastered Dyad Crossbow']
        self.assertTrue(special)
        self.assertTrue(all(x['status']=='runeforging_separate' for x in special))
        self.assertTrue(any(x['weapon']['AttackRateBase']==1.55 and x['weapon']['PhysicalMax']==142 for x in special))
    def test_ordered_mod_weight(self):
        self.assertFalse(w.legal({'keys':['a','b'],'vals':[0,100]},{'tags':['a','b']}))
        self.assertTrue(w.legal({'keys':['a','b'],'vals':[0,100]},{'tags':['b']}))
    def test_every_frontier_legal(self):
        bases={a['id']:a for a in C['bases']};mods={a['id']:a for a in w.M}
        stages={a['name']:a for a in w.STAGES}
        for row in W['base_frontiers']:
            a=bases[row['base_id']];stage=stages[row['stage']]
            self.assertEqual(a['status'],'ordinary_candidate')
            for item in row['frontier']:
                ms=[mods[i] for i in item['mod_ids']]
                self.assertEqual(len(ms),stage['cap'])
                self.assertEqual(len({m['group'] for m in ms}),stage['cap'])
                self.assertLessEqual(sum(m['type']=='Prefix' for m in ms),3)
                self.assertLessEqual(sum(m['type']=='Suffix' for m in ms),3)
                self.assertTrue(all(w.legal(m,a) and m['level']<=stage['roll_cap'] for m in ms))
    def test_trigger_never_rated_as_independent_attack(self):
        triggered=0
        for row in W['skill_nominal_modes']:
            for m in row['modes']:
                tags=set(c.SK[m['effect']]['types'])
                if tags&{'Triggered','TriggeredByTrap','InbuiltTrigger'}:
                    triggered+=1
                    self.assertIsNone(m['best_nominal_rate'])
        self.assertGreater(triggered,0)
    def test_sword_and_dagger_fallback(self):
        rows=[m for row in W['skill_nominal_modes'] if row['effect'] in {'HaemorrhagePlayer','PestilentVolleyPlayer'} for m in row['modes']]
        self.assertTrue(rows)
        self.assertTrue(any('attack_type_fallback_empty_mode_flags' in m['best_raw_hit']['mode_flags'] for m in rows))
    def test_all_passive_routes_and_connectivity(self):
        pairs={(x['profile'],x['class']) for x in R['routes']}
        self.assertEqual(pairs,{(x,y) for x in r.PROFILES for y in r.cc.C})
        for row in R['routes']:
            start,nodes,G=r.graph_for(row['class']);G={k:set(v) for k,v in G.items()}
            self.assertEqual(row['start'],start)
            old=set()
            for count,stage in sorted(row['stages'].items(),key=lambda x:int(x[0])):
                ids=stage['node_ids']
                self.assertEqual(len(set(ids)),int(count))
                self.assertTrue(old<=set(ids))
                self.assertTrue(r.t.validate(G,start,ids))
                self.assertEqual(stage['allocation_ids'],[nodes[i]['allocation_id'] for i in ids])
                old=set(ids)
    def test_all_asc_shortlists_no_dynamic_nodes(self):
        rows=R['ascendancy_shortlists']
        self.assertEqual(len(rows),45*27)
        for row in rows:
            self.assertTrue(all(not set(p['ids'])&set(row['dynamic_nodes_deferred']) for p in row['shortlist']))
            self.assertTrue(all(p['points']<=8 for p in row['shortlist']))
    def test_minion_generic_damage_not_counted(self):
        z=r.features('minion_army','test',('15% increased Spell Damage','20% increased Critical Hit Chance','30% increased Damage'),False)
        self.assertEqual(z['boss_inc'],0)
        self.assertEqual(z['crit'],0)
    def test_rupture_conserves_pool(self):
        for row in B['scenarios']['rupture']:
            self.assertAlmostEqual(row['initial_pool_assumed'],row['total_pool_accounted'])
            self.assertTrue(all(v['delivered_bleed']<=row['initial_pool_assumed']+1e-10 for v in row['timeline']))
    def test_vortex_resource_bound(self):
        for row in B['scenarios']['blade_vortex']:
            self.assertLessEqual(row['impale_consumption_per_second'],row['impales_generated_per_second_assumed'])
            self.assertLessEqual(row['blade_creation_per_second_ceiling'],row['extraction_actions_per_second_assumed'])
    def test_breath_consumption_and_uptime(self):
        self.assertEqual(b.breath(30,5,False)['rage_cost_per_second_after_free_window'],6)
        self.assertEqual(b.breath(30,5,True)['rage_cost_per_second_after_free_window'],3)
        for row in B['scenarios']['flame_breath']:
            self.assertLessEqual(row['uptime_if_cd_from_end'],row['uptime_if_cd_from_start'])
            self.assertLessEqual(row['uptime_if_cd_from_start'],1)
    def test_lunar_single_boss_beam_limit(self):
        for row in B['scenarios']['lunar_blessing']:
            self.assertLessEqual(row['uptime_ceiling'],1)
            self.assertLessEqual(row['single_target_beam_coefficient_per_second_ceiling'],2.35)
    def test_pestilent_clouds_finite(self):
        self.assertRaises(AssertionError,b.pestilent,7,.5,.5,.5,0)
        self.assertEqual(b.pestilent(6,.5,.5,.5,0)['explosion_coefficient_per_cycle'],6*8.98)
    def test_walking_no_initial_glory(self):
        self.assertEqual(b.walking(2,1,20)['small_meteor_events'],0)
        self.assertEqual(b.walking(2,1,20)['large_meteor_events'],0)
if __name__=='__main__':unittest.main()
