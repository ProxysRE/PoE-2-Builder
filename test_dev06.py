import unittest,json,math,copy
import dev06_compare as v
import gear_model as g
import crossclass as cc
import tree_plan as t

class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((v.ROOT/'comparison_DEV0.6.json').read_text())
        cls.rows=cls.data['rows']
        v.CRIT_ROUTE=cls.data['invoker_crit_route']
    def row(self,name,stage='endgame'):
        return next(x for x in self.rows if x['name']==name and x['stage']==stage)
    def test_exact_ascendancies_and_routes(self):
        for r in self.rows:
            q=r['optimized']['character'];a=q['ascendancy']
            root,graph,_,_=cc.asc_graph(v.ASC[r['name']]['id'])
            self.assertEqual(len(a['ids']),8)
            self.assertTrue(t.validate(graph,root,a['ids']))
            cl=v.CANDIDATES[r['name']][0];start,_,gr=t.class_tree(cl)
            self.assertTrue(t.validate(gr,start,q['passive_ids']))
            self.assertEqual(len(q['passive_ids']),next(s['level'] for s in g.STAGES if s['name']==r['stage'])+23)
    def test_legal_requirements_and_mods(self):
        for r in self.rows:
            s=next(s for s in g.STAGES if s['name']==r['stage'])
            for q in [r['shared']['character'],r['optimized']['character']]+[x['character'] for x in r['resource_variants']]:
                self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
                for it in [q['weapon'],*self.data['shared_nonweapon_items'][r['stage']].values()]:
                    self.assertLessEqual(len(it['mods']),s['mod_cap'])
                    self.assertGreaterEqual(it['ilvl'],it['requirements'].get('level',0))
                    self.assertEqual(len(it['mods']),len({m['group'] for m in it['mods']}))
                    self.assertTrue(all(sum(m['type']==kind for m in it['mods'])<=3 for kind in ('Suffix','Prefix')))
                    for m in it['mods']:
                        self.assertTrue(g.eligible(m,g.B[it['base']]))
                        self.assertLessEqual(m['level'],it['ilvl'])
    def test_amazon_only_weapon_accuracy(self):
        a=self.row('Amazon')['shared']['character'];w=self.row('Witchhunter')['shared']['character']
        self.assertEqual(a['weapon'],w['weapon'])
        self.assertAlmostEqual(a['weapon_stats']['physical_mean']-w['weapon_stats']['physical_mean'],a['weapon_stats']['weapon_local_accuracy']*.25)
        self.assertGreater(v.hit_crit(a,1800)[1],v.hit_crit(w,1800)[1])
    def test_invoker_res_applies_only_to_crit(self):
        q=copy.deepcopy(self.row('Invoker')['optimized']['character']);q['pen']['lightning']=0
        group=q['support_groups'][0]
        a=v.hit(q,group,{'lightning':1},1,True,True,res=50)
        self.assertAlmostEqual(a['critical']['lightning']/a['normal']['lightning'],2*(1+v.hit_crit(q,1800)[2]))
        b=v.hit(q,group,{'lightning':1},1,True,True,res=-20)
        self.assertAlmostEqual(b['critical']['lightning']/b['normal']['lightning'],1+v.hit_crit(q,1800)[2])
    def test_boss_models(self):
        for n in ('Amazon','Witchhunter','Invoker'):
            q=self.row(n)['optimized']['character']
            a=v.cycle(q,weakness=0,overlap=1);b=v.cycle(q,weakness=.45,overlap=1);c=v.cycle(q,weakness=.45,overlap=3)
            self.assertGreater(c['boss_equivalent'],b['boss_equivalent'])
            if n=='Amazon':self.assertGreater(b['boss_equivalent'],a['boss_equivalent'])
            else:self.assertEqual(b['boss_equivalent'],a['boss_equivalent'])
            if n=='Witchhunter':self.assertGreater(a['boss_equivalent'],a['boss_base'])
    def test_oisin_once_and_mana_instance_cap(self):
        for r in self.rows:
            for z in r['resource_variants']:
                q=z['character'];o=z['output']
                lineage=[s for group in q['support_groups'] for s in group['supports'] if s['tier']==0]
                self.assertEqual(len(lineage),int(q['oisin']))
                for s in o['mana_leech_sensitivity']:
                    for k in ('physical_instance_per_s','oisin_instance_per_s'):
                        self.assertLessEqual(s[k],40000*q['mana_leech_pct']/100*s['remaining_fraction']+1e-8)
                self.assertGreaterEqual(z['residual_clear_deficit_at_25pct'],0)
    def test_stage_and_budget(self):
        for stage in ('entry','maps','endgame'):
            row=self.row('Amazon',stage)
            self.assertEqual(len(row['sensitivity']),324)
            self.assertGreater(row['candidate_count'],0)
        q=self.row('Amazon')['socket_budget_ladder']
        self.assertEqual(len(q),12)
        self.assertTrue(all(x['effective_level']==x['uncut_gem_level']+8 for x in q))
    def test_damage_tags(self):
        texts=['20% increased Projectile Damage','25% increased Area Damage','10% increased Physical Damage','30% increased Elemental Damage with Attacks','25% increased Damage against Enemies that are on Low Life']
        self.assertEqual(v.inc_damage(texts,'lightning',True,True),75)
        self.assertEqual(v.inc_damage(texts,'lightning',False,True),50)
        self.assertEqual(v.inc_damage(texts,'physical',False,True),30)

if __name__=='__main__':unittest.main()
