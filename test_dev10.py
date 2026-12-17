import unittest,math,json,copy
import dev10_compare as m,dev10_rank as rank,dev08_casters as caster
class Dev10(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=m.read('comparison_DEV0.10.json');cls.rows=cls.data['rows'];cls.ranking=m.read('ranking_DEV0.10.json')
    def row(self,name='Oracle Comet',stage='endgame'):
        return next(x for x in self.rows if x['name']==name and x['stage']==stage)
    def test_scenario_count(self):
        self.assertEqual(len(self.rows),40)
        self.assertEqual(len(self.data['scenarios']),8)
        self.assertTrue(all(set(r['results'])==set(m.SCENARIOS) for r in self.rows))
    def test_mana_finite(self):
        for r in self.rows:
            for a in r['results'].values():
                self.assertGreaterEqual(a['mana_left'],-1e-6);self.assertLessEqual(a['mana_left'],r['q']['mana']+1e-6)
                self.assertGreaterEqual(a['spent_mana'],0)
    def test_damage_capped_by_health(self):
        for r in self.rows:
            for k,sc in m.SCENARIOS.items():
                a=r['results'][k]
                if 'n' not in sc:self.assertLessEqual(a['damage'],sc['hp']+1e-5);self.assertGreaterEqual(a['ttk'],.05)
                else:
                    self.assertLessEqual(a['packs']*sc['n'],a['kills']+1e-5)
                    self.assertGreaterEqual(a['damage']+1e-5,a['kills']*sc['hp'])
                    self.assertLessEqual(a['damage'],(a['kills']+sc['n'])*sc['hp']+1e-5)
    def test_overkill_not_transferred(self):
        row=self.row();e=m.Encounter(row,m.SCENARIOS['pack_medium'],1)
        e.deal(0,200000);self.assertEqual(sum(e.hp),120000);self.assertEqual(e.total,60000);self.assertEqual(e.kills,1)
    def test_dodge_time(self):
        r=self.row();sc={**m.SCENARIOS['boss_mobile'],'hp':10**10,'dodge':3}
        x=m.Encounter(r,sc,1).run();self.assertEqual(x['damage'],0);self.assertEqual(x['actions'],0)
    def test_arc_projectile_flag(self):
        r=self.row();q=copy.deepcopy(r['q']);a=caster.hit(q,'arc',arch=True)['mean']
        for k in q['damage_inc']:
            if k.endswith(', True)'):q['damage_inc'][k]+=100
        self.assertGreater(caster.hit(q,'arc',arch=True)['mean'],a)
    def test_orb_limit_remnant(self):
        r=self.row('Stormweaver Arc');e=m.Encounter(r,m.SCENARIOS['boss_static'],1)
        e.orb_left=6
        for _ in range(6):e.orb_hit()
        self.assertEqual(e.orb_left,0);self.assertEqual(e.inf,1);self.assertEqual(e.remnants,[3.0])
        e.time=2.95;e.ongoing();self.assertEqual(e.inf,1)
        e.time=3;e.ongoing();self.assertEqual(e.inf,2)
    def test_background_reload(self):
        e=m.Encounter(self.row('Amazon crossbow standard'),m.SCENARIOS['boss_static'],1)
        e.storm_clip=1;e.finish('bolt');self.assertEqual(e.storm_clip,0);self.assertIn('storm',e.reload_due)
        e.time=e.reload_due['storm'];e.reload_background();self.assertEqual(e.storm_clip,e.clip)
        e.time=11;e.ongoing();self.assertEqual(e.bolts,0)
    def test_cull_threshold_before_hit(self):
        e=m.Encounter(self.row('Witchhunter crossbow standard'),m.SCENARIOS['boss_static'],1)
        e.hp[0]=e.initial*.051;e.deal(0,e.initial*.002)
        self.assertGreater(e.hp[0],0);e.deal(0,1);self.assertEqual(e.hp[0],0)
    def test_minion_autonomy(self):
        e=m.Encounter(self.row('Lich storm minions'),{**m.SCENARIOS['boss_mobile'],'dodge':3},5);x=e.run()
        self.assertGreater(x['damage'],0);self.assertEqual(x['actions'],0)
    def test_rank_weights_unknown(self):
        for stage,rs in self.ranking['rankings'].items():
            for r in rs:
                self.assertIsNone(r['availability']);self.assertGreaterEqual(r['known_proxy_points'],0);self.assertLessEqual(r['known_proxy_points'],165+1e-8)
                self.assertAlmostEqual(r['interval_possible_190'][1]-r['known_proxy_points'],25)
                self.assertAlmostEqual(r['known_proxy_points'],r['boss']+r['clear']+r['defense']+r['comfort']['total'])
    def test_economy_gem_cost(self):
        h=rank.kit(self.row());l=rank.kit(self.row(stage='endgame_economy_links'))
        self.assertGreater(h['minimum_ex'],l['minimum_ex']);self.assertEqual(l['minimum_div'],0)
        self.assertEqual([x['level'] for x in l['gems']],[19,19,17])
    def test_ordinary_gear_and_requirements(self):
        for r in self.rows:
            q=r['q'];s=next(x for x in m.g.STAGES if x['name']==q['stage'])
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
            its=list(r['gear'].values())+(q.get('weapons') or ([q['bow'],q['quiver']] if 'bow' in q else [q['weapon']]))
            for it in its:
                self.assertLessEqual(len(it['mods']),s['mod_cap'])
                self.assertTrue(all(m.g.eligible(a,caster.ordinary_base(m.g.B[it['base']])) for a in it['mods']),it['base'])
    def test_ladder(self):
        rr=m.read('crossbow_ladder_DEV0.10.json');self.assertEqual(len(rr),32)
        for r in rr:
            self.assertEqual(len(r['slots']),3);self.assertEqual(len(r['results']),4)
            self.assertGreaterEqual(r['minimum_ex'],0)
    def test_decay_budget(self):
        for r in self.ranking['decay_bounds']:
            self.assertLessEqual(r['enhanced_time_fraction']*r['decay_consumption'],r['decay_inflow']*r['decay_generation_multiplier_relative_to_consumption']+1e-6)
            self.assertLessEqual(r['enhanced_time_fraction'],r['channel_fraction'])
if __name__=='__main__':unittest.main()
