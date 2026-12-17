import json,unittest,math
from pathlib import Path
import dev09_poison as p, dev09_minions as m,dev09_totems as b,dev09_wind as w
import tree_plan as t,gear_model as g,dev08_casters as caster,crossclass as cc

def rows(kind):
    d=json.loads(Path('comparison_'+kind+'_DEV0.9.json').read_text())
    return d if isinstance(d,list) else d['rows']

class Dev09(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=rows('poison');cls.m=rows('minion');cls.b=rows('totem');cls.w=rows('wind')
    def test_routes(self):
        rr=json.loads(Path('dev09_routes.json').read_text())+list(json.loads(Path('comparison_wind_DEV0.9.json').read_text())['routes'].values())
        self.assertEqual(len(rr),9)
        for route in rr:
            root,_,graph=t.class_tree(route['class'])
            for n,r in route['stages'].items():
                self.assertEqual(len(r['node_ids']),int(n));self.assertTrue(t.validate(graph,root,r['node_ids']))
    def test_character_requirements(self):
        for r in self.p+self.m+self.b+self.w:
            q=r['character'];self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
            self.assertEqual(len(q['passive_ids']),next(s['level'] for s in g.STAGES if s['name']==r['stage'])+23)
            self.assertEqual(len(q.get('asc',q.get('ascendancy'))['ids']),8)
    def test_ordinary_items(self):
        for f,rr in [('poison',self.p),('minion',self.m),('totem',self.b),('wind',self.w)]:
            for r in rr:
                q=r['character'];s=next(s for s in g.STAGES if s['name']==r['stage'])
                its=list(q.get('gear',{}).values())+([q['bow'],q['quiver']] if f=='poison' else [q['weapon']])
                for it in its:
                    self.assertLessEqual(len(it['mods']),s['mod_cap'])
                    self.assertEqual(len({mod['group'] for mod in it['mods']}),len(it['mods']))
                    for mod in it['mods']:
                        self.assertTrue(g.eligible(mod,caster.ordinary_base(g.B[it['base']])),(it['base'],mod['id']))
                        self.assertLessEqual(mod['level'],it['ilvl'])
                    self.assertTrue(all(sum(mod['type']==k for mod in it['mods'])<=3 for k in ('Prefix','Suffix')))
    def test_poison_resource(self):
        for r in self.p:
            q=r['character'];self.assertTrue(all(x['cost']>0 for x in p.build_skills(q).values()))
            self.assertTrue(0<=r['baseline']['mana_left']<=q['mana'])
            self.assertTrue(all(0<=x['gas_uptime']<=1.00001 for x in r['sensitivity']))
    def test_poison_zero_coverage(self):
        q=self.p[-1]['character'];self.assertEqual(p.sim(q,'growth',seconds=8,boss_coverage=0)['dps'],0)
    def test_poison_clear_proxy(self):
        q=self.p[-1]['character'];x=p.avg({**q,'ordinary_targets':True},'burst',seconds=3,boss_coverage=1)
        self.assertAlmostEqual(self.p[-1]['clear_three_3s'],3*x['poison_dps']+x['hits_dps'])
    def test_minion_spirit(self):
        for r in self.m:
            q=r['character'];self.assertLessEqual(q['count']*q['reserve'],q['spirit']-30)
            self.assertGreater((q['count']+1)*q['reserve'],q['spirit']-30)
            self.assertEqual(q['monster_level'],p.DATA['minion_level'][q['level']-1])
    def test_minion_uptime_and_presence(self):
        q=next(r['character'] for r in self.m if r['stage']=='endgame' and r['name']=='Lich' and r['kind']=='storm')
        self.assertAlmostEqual(m.output(q,uptime=.5)['dps'],m.output(q,uptime=1)['dps']*.5)
        self.assertLessEqual(m.output(q,presence=0)['dps'],m.output(q,presence=1)['dps'])
    def test_ballista_occupancy(self):
        for r in self.b:
            q=r['character'];self.assertLessEqual(r['baseline']['average_active'],q['cap']+1e-8)
            self.assertGreater(q['cost'],0)
            if q['name']=='Tactician':self.assertEqual(b.battle(q,player_rate=0)['dps'],0)
    def test_spell_totem_bounds(self):
        r=next(x for x in b.spell_bounds() if x['limit']==2 and x['spirit']==225 and x['power_spent']==3 and x['quality_duration_s']==0 and x['charge_generation_s']==1)
        self.assertAlmostEqual(r['charge_rate_full'],.75);self.assertAlmostEqual(r['mult_direct_spell_before_support_opportunity'],2.4);self.assertEqual(r['bond_cap'],3)
        self.assertEqual(len(b.spell_bounds()),256)
    def test_twister_shared_hit_limit(self):
        q=self.w[-1]['character'];self.assertEqual(w.cycle(q,hits=3),w.cycle(q,hits=10))
        self.assertEqual(w.cycle(q,coverage=0)['dps'],0)
    def test_feather_cooldown(self):
        q=next(x['character'] for x in self.w if x['name']=='Spirit Walker' and x['stage']=='endgame')
        self.assertGreaterEqual(w.cycle(q,feathers=3)['cycle_s'],8)
if __name__=='__main__':unittest.main()
