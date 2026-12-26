import random,unittest
from dataclasses import replace
from crafting.engine import Catalog,Engine,Operation,Affix,InvalidOperation
from crafting.case_studies import observed,vest_case,amulet_case,safe_apply
from crafting.stats import bounds
from crafting.quality import set_observed_armour_quality
class Dev11(unittest.TestCase):
    def setUp(self):
        self.c,self.i=observed('body_armours')
        self.e=Engine(self.c)
        self.r=self.e.essence(self.i,'Greater Essence of Ruin')
    def test_observed(self):
        self.assertAlmostEqual(bounds(self.e,self.i,'local_evasion')[0],1058.76)
        self.assertEqual(bounds(self.e,self.i,'base_deflection_rating_%_of_evasion_rating'),(25,25))
        self.assertAlmostEqual(bounds(self.e,set_observed_armour_quality(self.e,self.i,20),'local_evasion')[0],1270.512)
    def test_double_exact_equivalence(self):
        op=Operation('exalt','greater',side='prefix')
        d=self.e.exact(self.r,Operation('double_exalt','greater',side='prefix'))
        seq={}
        for mid,p in self.e.exact(self.r,op).items():
            for final,q in self.e.exact(mid,op).items():seq[final]=seq.get(final,0)+p*q
        self.assertEqual(d.keys(),seq.keys())
        for s in d:self.assertAlmostEqual(d[s],seq[s])
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(all(set(self.r.affixes)<=set(t.affixes) and len(t.affixes)==5 for t in d))
        self.assertEqual(len(d),341)
    def test_double_capacity(self):
        r=self.e.draw(self.r,Operation('exalt',side='prefix'),random.Random(1))
        with self.assertRaises(InvalidOperation):self.e.exact(r,Operation('double_exalt',side='prefix'))
        with self.assertRaises(InvalidOperation):self.e.draw(r,Operation('double_exalt',side='prefix'),random.Random(1))
    def test_observed_case(self):
        result=vest_case(upgrades=('Greater Essence of Ruin',),tiers=('greater',))
        row=result['policies'][0]
        self.assertAlmostEqual(row['expected_currency_divine'],.0876)
        self.assertAlmostEqual(row['thresholds']['2000']['guaranteed_tier'],.09384950561421153,places=4)
        self.assertEqual(row['chaos_res_min'],16)
        self.assertAlmostEqual(row['maximum_possible'],2683.368)
    def test_amulets(self):
        c,i=amulet_case('Gold Amulet');e=Engine(c)
        self.assertEqual(bounds(e,i,'rarity'),(32,32))
        self.assertEqual(bounds(e,i,'cold_res'),(17,17))
        c,i=amulet_case('Solar Amulet');e=Engine(c)
        self.assertEqual(bounds(e,i,'spirit'),(14,14))
        self.assertEqual(bounds(e,i,'energy_shield_percent'),(48,48))
    def test_unsafe(self):
        with self.assertRaises(InvalidOperation):
            safe_apply(self.e,self.i,{(self.r,0):1},Operation('annul'),1,set(self.i.affixes))
if __name__=='__main__':unittest.main()
