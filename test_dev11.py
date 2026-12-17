import unittest,copy,json,math
from pathlib import Path
import dev11_crossbow as x,dev11_optimize as o,dev06_compare as v,dev10_compare as m,gear_model as g,tree_plan as t,dev08_casters as caster
class Crossbow11(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        orig=next(r for r in m.candidates() if r['name']=='Amazon crossbow standard' and r['stage']=='maps')
        cls.row=o.derive(orig);cls.q=cls.row['q']
    def modified(self,idx,ns):
        q=copy.deepcopy(self.q);q['support_groups'][idx]=x.group(idx,tuple(ns));return q
    def test_quality_pen(self):
        a=copy.deepcopy(self.q);a['pen']['lightning']=0;q=copy.deepcopy(a);q['quality']=[0]*3
        self.assertGreater(x.hit(a,'blast')['expected'],x.hit(q,'blast')['expected'])
    def test_missing_impact_level(self):
        q=copy.deepcopy(self.q);q['skill_levels'][0]=25
        self.assertGreater(x.hit(q,'impact')['expected'],0)
    def test_attunement_and_pen(self):
        a=self.modified(0,['Lightning Attunement']);b=self.modified(0,['Lightning Attunement','Elemental Penetration'])
        a['pen']['lightning']=b['pen']['lightning']=0
        self.assertGreater(x.hit(b,'blast')['expected'],x.hit(a,'blast')['expected'])
    def test_mastery_level(self):
        q=self.modified(0,['Lightning Mastery']);self.assertEqual(x.active_level(q,0,'StormblastBoltsPlayer'),self.q['skill_levels'][0]+1)
    def test_shock_support(self):
        a=self.modified(0,['Shock']);self.assertEqual(x.hit(a,'blast')['shock_chance_mult'],2*x.hit(self.q,'blast')['shock_chance_mult'])
    def test_exposure(self):
        a=self.modified(0,['Lightning Exposure']);self.assertEqual(x.hit(a,'blast')['exposure_duration'],8)
        a['pen']['lightning']=0;a['quality']=[0]*3
        self.assertGreater(x.hit(a,'blast',exposed=True)['expected'],x.hit(a,'blast')['expected'])
    def test_rain(self):
        q=copy.deepcopy(self.q);q['weapon']['base']='Gemini Crossbow'
        self.assertEqual(x.projectiles(q),4);q['rain_extra']=False;self.assertEqual(x.projectiles(q),3)
    def test_clip_engraved(self):
        q=copy.deepcopy(self.q);a=x.quality_clip(q,0);q['weapon']['base']='Engraved Crossbow';self.assertEqual(x.quality_clip(q,0),a+1)
    def test_accuracy_penetrate(self):
        item=copy.deepcopy(self.q['weapon']);other=g.nonweapon_stat(self.row['gear'])
        aw=g.weapon_stats(item,other,'amazon_crossbow');bw=g.weapon_stats(item,other,'crossbow')
        self.assertAlmostEqual(aw['physical_mean']-bw['physical_mean'],.25*aw['weapon_local_accuracy'])
    def test_consumption_no_duplicate(self):
        e=x.Encounter(self.row,m.SCENARIOS['boss_mobile'],123);e.landed=[10]*5
        e.explode(2,True);self.assertEqual(len(e.landed),3);e.explode(10,True);self.assertEqual(len(e.landed),0);self.assertEqual(e.projectiles_detonated,5)
    def test_cap_30(self):
        e=x.Encounter(self.row,m.SCENARIOS['boss_static'],123);e.landed=[10]*29;e.inflight=[0];e.ongoing();self.assertEqual(len(e.landed),30)
    def test_chain_zero(self):
        r=copy.deepcopy(self.row);r['q']['rotation']={'shots':2,'method':'gal'}
        a=x.avg(r,{**m.SCENARIOS['boss_mobile'],'chain_probability':0},2);self.assertEqual(a['galvanic_chain_detonations'],0);self.assertGreater(a['ground_detonations'],0)
    def test_leech_full_phys_conversion(self):
        h=x.hit(self.q,'blast');self.assertEqual(h['normal']['physical'],0)
    def test_reproducibility(self):
        a=x.avg(self.row,m.SCENARIOS['boss_mobile'],1,5);b=x.avg(self.row,m.SCENARIOS['boss_mobile'],1,5);self.assertEqual(a,b);self.assertLessEqual(a['damage'],m.SCENARIOS['boss_mobile']['hp']+1e-5)
    def test_legal_saved(self):
        p=Path(__file__).parent/'crossbow_refinement_DEV0.11.json'
        if not p.exists():self.skipTest('run optimizer first')
        for r in json.loads(p.read_text()):
            q=r['optimized']['q'];cl=v.CANDIDATES[q['name']][0];root,_,graph=t.class_tree(cl)
            self.assertTrue(t.validate(graph,root,q['passive_ids']));self.assertEqual(len(q['passive_ids']),108 if q['stage']=='maps' else 113)
            self.assertTrue(all(q['attrs'][k]>=v for k,v in q['requirements'].items()))
            self.assertTrue(all(q['res'][k]>=75 for k in ('fire','cold','lightning')))
            self.assertEqual(len(q['weapon']['mods']),4 if r['tier']=='budget' else 5 if q['stage']=='maps' else 6)
            for it in [q['weapon'],*r['optimized']['gear'].values()]:
                self.assertEqual(len(set(a['group'] for a in it['mods'])),len(it['mods']))
                self.assertTrue(all(g.eligible(a,caster.ordinary_base(g.B[it['base']])) for a in it['mods']))
                self.assertTrue(all(sum(a['type']==z for a in it['mods'])<=3 for z in ('Prefix','Suffix')))
if __name__=='__main__':unittest.main()
