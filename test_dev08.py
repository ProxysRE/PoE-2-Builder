import unittest,math,json
import dev08_casters as m,dev08_validation as sv
import tree_plan as t,gear_model as g,crossclass as cc,dev05_mechanics as d

class CasterComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((m.ROOT/'comparison_DEV0.8.json').read_text())
        cls.rows=cls.data['rows']
    def row(self,name='Oracle',arche='comet_bomb',st='endgame'):
        return max((x for x in self.rows if x['class']==name and x['archetype']==arche and x['stage']==st),key=lambda x:m.proxy(x['baseline']))
    def test_oracle_probability_and_bonus(self):
        for p in (0,.05,.2,.6,1):
            d1=m.distribution(p,2,True)
            self.assertAlmostEqual(sum(x[0] for x in d1),1)
            self.assertAlmostEqual(sum(w*(h-1) for w,h,c in d1),2*(p+.5*p*(1-p)),places=7)
            self.assertAlmostEqual(sum(w for w,h,c in d1 if c),float(p>0))
    def test_energy_cap_no_recursive(self):
        h={'distribution':[(1,1000000000,True)]}
        self.assertAlmostEqual(m.energy_rate(h,20,100,57,1,1),31.4)
        h={'distribution':[(1,500,False)]}
        self.assertEqual(m.energy_rate(h,20,100,57),0)
        x=self.row(arche='spark_coc')['baseline'];self.assertEqual(x['trigger']['capacity'],240)
        self.assertAlmostEqual(x['trigger_boss_upper'],x['energy_boss']/240)
    def test_exact_available_gear(self):
        for x in self.rows:
            q=x['character'];s=next(s for s in g.STAGES if s['name']==x['stage'])
            self.assertEqual(sum(len(it['mods']) for it in q['weapons']),s['mod_cap'])
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
            its=q['weapons']+list(self.data['gear_by_stage'][x['stage']].values())
            for it in its:
                self.assertLessEqual(len(it['mods']),s['mod_cap'])
                self.assertLessEqual(it['requirements'].get('level',0),s['level'])
                self.assertEqual(len(it['mods']),len({m1['group'] for m1 in it['mods']}))
                for mod in it['mods']:
                    self.assertTrue(g.eligible(mod,m.ordinary_base(g.B[it['base']])),(it['base'],mod['id']))
                    self.assertLessEqual(mod['level'],it['ilvl'])
                self.assertTrue(all(sum(mod['type']==kind for mod in it['mods'])<=3 for kind in ('Prefix','Suffix')))
            for it in q['weapons']:
                self.assertLessEqual(sum('SpellSkillGemLevel' in mod['group'] for mod in it['mods']),1)
                self.assertTrue(all(not ('SpellSkillGemLevel' in mod['group']) or mod['type']=='Prefix' for mod in it['mods']))
    def test_routes_and_sockets(self):
        recipes={'bone':[('bone','')],'spark_coc':[('spark',''),('comet','trigger')],'arc_orb':[('arc',''),('orb','')],'conduit':[('arc',''),('orb',''),('conduit','')],'comet':[('comet',''),('arc','')],'comet_bomb':[('comet',''),('arc',''),('living','')],'fireball':[('fireball','')]}
        for x in self.rows:
            q=x['character'];s=next(s for s in g.STAGES if s['name']==x['stage'])
            start,_,gr=t.class_tree(m.ASCSETS[x['class']][0])
            self.assertTrue(t.validate(gr,start,q['passive_ids']))
            self.assertEqual(len(q['passive_ids']),s['level']+23)
            root,ag,_,_=cc.asc_graph(m.v.ASC[x['class']]['id'])
            self.assertTrue(t.validate(ag,root,q['ascendancy']['ids']))
            self.assertEqual(len(q['ascendancy']['ids']),8)
            groups=[m.group(x['stage'],a,b) for a,b in recipes[x['archetype']]]
            self.assertTrue(all(g1['total_slots_used']<=3+g.STAGES.index(s) for g1 in groups))
            self.assertTrue(all(q['attrs'][k]>=z for k,z in d.support_req(groups).items()),(x['class'],x['archetype'],x['stage'],q['attrs'],d.support_req(groups)))
    def test_reservation_and_resource(self):
        for x in self.rows:
            q=x['character'];b=x['baseline'];spirit=100*x['archmage']
            if x['archetype']=='spark_coc':spirit+=math.ceil(100/(1.5 if x['class']=='Invoker' else 1))
            self.assertGreaterEqual(q['spirit'],spirit)
            self.assertLessEqual(b['boss_sustained'],b['boss']+1e-8)
            self.assertLessEqual(b['clear_sustained'],b['clear_three']+1e-8)
            if b.get('clarity'):self.assertGreaterEqual(q['spirit'],spirit+20)
        q=self.row()['character'];self.assertGreater(m.hit(q,'comet',arch=True)['cost'],m.hit(q,'comet')['cost'])
    def test_infusions_not_free(self):
        q=self.row()['character']
        a=m.cycle(q,'comet_bomb',True,threshold=100000)
        b=m.cycle(q,'comet_bomb',True,threshold=10**10)
        c=m.cycle(q,'comet',True)
        self.assertEqual(b['infusions'],0)
        self.assertAlmostEqual(b['boss'],c['boss'])
        self.assertGreater(a['cycle_s'],c['cycle_s'])
    def test_spark_energy_monte_carlo(self):
        x=self.row(arche='spark_coc');q=x['character'];a=sv.sim_coc(q,False,seconds=300,seed=5)
        self.assertGreaterEqual(a['triggers_s'],0)
        self.assertLess(a['triggers_s'],x['baseline']['trigger_boss_upper']*1.25)
    def test_mana_coverage(self):
        q=self.row()['character']
        self.assertLessEqual(m.mana_bound(100,2*q['regen'],q),50)
        self.assertAlmostEqual(m.mana_bound(100,q['regen']/2,q),100)
    def test_conduit_requires_shock(self):
        q=self.row(name='Stormweaver',arche='conduit')['character']
        x=m.cycle(q,'conduit',True,shock=0,overlap=3)
        y=m.cycle(q,'conduit',True,shock=.4,overlap=3)
        self.assertEqual(x['conduit_bolts'],1);self.assertEqual(y['conduit_bolts'],3)
        self.assertGreater(y['boss'],x['boss'])
    def test_refined_gear_ordinary_pool(self):
        for row in json.loads((m.ROOT/'oracle_refinement_DEV0.8.json').read_text())+json.loads((m.ROOT/'stormweaver_refinement_DEV0.8.json').read_text()):
            q=row['character'];s=next(x for x in g.STAGES if x['name']==q['stage'])
            self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
            self.assertGreaterEqual(q['res']['chaos'],(0,40,75)[g.STAGES.index(s)])
            for it in row['gear'].values():
                self.assertLessEqual(len(it['mods']),s['mod_cap'])
                tags=set(g.B[it['base']]['tags'])-{'genesis_tree_caster','genesis_tree_minion'}
                for mod in it['mods']:
                    self.assertGreater(next((v for k,v in zip(mod['keys'],mod['vals']) if k in tags),0),0)
    def test_budget_finite_slots(self):
        rows=json.loads((m.ROOT/'oracle_budget_DEV0.8.json').read_text())
        self.assertEqual(len(rows),12)
        for x in rows:
            self.assertEqual(x['perfect_needed'],sum(n==5 for n in x['support_slots'].values()))
            self.assertGreater(x['finite_boss'],0)
            self.assertLessEqual(x['curve']['clear_sustained'],x['curve']['clear_three'])
if __name__=='__main__':unittest.main()
