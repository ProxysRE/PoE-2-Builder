import unittest,random
from dataclasses import replace
from crafting.engine import Catalog,Engine,Affix,Operation,WeightProfile,InvalidOperation,UnknownWeights
from crafting.quality import explicit_ranges,set_observed_quality
from crafting.corruption import Target,catalogues,catalogue,distribution,enchant_chance,economics,socket_comparison,sacrifice_removal
from crafting.sockets import artificer,prepare_max,ordinary_limit
from crafting.forging import applicable_materials

class Dev10(unittest.TestCase):
    def setUp(self):
        self.c=Catalog('emerald');self.e=Engine(self.c,WeightProfile(1,uniform_multi_essence=True))
        self.i=self.c.make('Emerald',82,'rare',(Affix('JewelEvasion'),Affix('JewelAttackSpeed'),Affix('JewelAilmentEffect'),Affix('JewelCooldownSpeed')))
    def test_contempt(self):
        d=self.e.exact(self.i,Operation('liquid',force='Potent Liquid Contempt'))
        self.assertAlmostEqual(sum(d.values()),1)
        for t in d:
            self.assertEqual(len(t.affixes),4);self.assertEqual(sum(self.e.limits(t).values()),5)
            self.assertEqual(sum(a.fractured for a in t.affixes),1)
            a=next(a for a in t.affixes if a.fractured)
            with self.assertRaises(InvalidOperation):self.e.remove(t,a)
            x=self.e.draw(t,Operation('exalt'),random.Random(1))
            self.assertEqual(len(x.affixes),5)
            with self.assertRaises(InvalidOperation):self.e.exact(x,Operation('reforge',marks=((next(z.id for z in x.affixes if not z.fractured),'Raw Bloodstone'),)))
    def test_contempt_strict_unknown(self):
        with self.assertRaises(UnknownWeights):Engine(self.c).exact(self.i,Operation('liquid',force='Potent Liquid Contempt'))
    def test_ferocity(self):
        d=self.e.exact(self.i,Operation('liquid',force='Potent Liquid Ferocity'))
        t=next(t for t in d if Affix('CraftedJewelSuffixEffect','essence') in t.affixes)
        a=next(x for x in t.affixes if x.id=='CraftedJewelSuffixEffect')
        a=replace(a,rolls=(('local_non_unique_item_explicit_suffix_mod_magnitudes_+%',50),))
        t=replace(t,affixes=tuple(sorted(a if x.id==a.id else x for x in t.affixes)))
        q=set_observed_quality(self.e,t,'Refined Reaver Catalyst',20)
        lo=next(x for x in explicit_ranges(self.e,q)['modifiers'] if x['mod']=='JewelAttackSpeed')
        self.assertEqual(lo['stats'][0]['max'],6.8)
        hi=next(x for x in explicit_ranges(self.e,q,'multiplicative')['modifiers'] if x['mod']=='JewelAttackSpeed')
        self.assertEqual(hi['stats'][0]['max'],7.2)
    def test_forge_class_gating(self):
        self.assertEqual(applicable_materials('emerald'),{'Raw Bloodstone'})
        with self.assertRaises(InvalidOperation):self.e.exact(self.i,Operation('reforge',marks=(('JewelEvasion','Eternal Gold'),)))
        d=self.e.exact(self.i,Operation('reforge',marks=(('JewelEvasion','Raw Bloodstone'),)))
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(all(sum(a.fractured for a in t.affixes)==1 for t in d))
        self.assertIn('Undying Hide',applicable_materials('body_armours'))
        self.assertIn('Sovereign Iron',applicable_materials('two_hand_swords'))
    def test_data(self):
        cs=catalogues();self.assertEqual(len(cs),60)
        self.assertEqual(sum(len(x['corrupted']) for x in cs.values()),598)
        self.assertEqual(sum(len(x['corruption-upgrade']) for x in cs.values()),566)
        self.assertTrue(any(r['id']=='CorruptionJewelCorruptedBloodImmunity1' for r in catalogue('ruby')['corrupted']))
    def test_vaal_omen(self):
        t=Target('two-hand-swords','unique',82,2)
        with self.assertRaises(UnknownWeights):distribution(t)
        self.assertEqual(distribution(t,assume_categories=True)['extra_socket'],.25)
        self.assertEqual(distribution(t,omen=True,assume_categories=True,league="Standard")['extra_socket'],1/3)
        j=Target('ruby','unique',82)
        self.assertEqual(distribution(j,assume_categories=True)['ineffective'],.25)
        self.assertEqual(distribution(j,omen=True,assume_categories=True,league="Standard")['ineffective'],1/3)
        self.assertNotIn('no_change',distribution(j,omen=True,assume_categories=True,league="Standard"))
    def test_architect(self):
        t=Target('rings','rare',82,corrupted=1,enchants=('CorruptionAllResistances1',))
        self.assertEqual(distribution(t,'architect'),{'destroy':.5,'enchant':.5})
        with self.assertRaises(InvalidOperation):distribution(t)
        with self.assertRaises(InvalidOperation):distribution(replace(t,corrupted=2),'architect')
        with self.assertRaises(UnknownWeights):enchant_chance(t,{'CorruptionIncreasedMana1'},'architect')
    def test_economics(self):
        t=Target('two-hand-swords','unique',82,2)
        r=socket_comparison(t,5,.05,1,{'no_change':3,'unique_reroll':2,'enchant':4,'extra_socket':0},30,league='Standard')
        self.assertAlmostEqual(r['plain']['net_cost_per_success'],11.2);self.assertAlmostEqual(r['omen']['net_cost_per_success'],12.15)
        self.assertGreater(r['omen']['success_probability'],r['plain']['success_probability'])
        x=economics({'destroy':.5,'enchant':.5},{'destroy':0,'enchant':1},{'destroy':0,'enchant':0},10,1,22)
        self.assertEqual(x['net_cost_per_success'],22);self.assertEqual(x['success_within_gross_budget'],.75)
    def test_sockets(self):
        t=Target('two-hand-swords','unique',82,1)
        self.assertEqual(ordinary_limit('spears'),1)
        self.assertEqual(prepare_max(t,.05)['state'].sockets,2)
        with self.assertRaises(InvalidOperation):artificer(replace(t,corrupted=1))
        with self.assertRaises(InvalidOperation):artificer(replace(t,sockets=2))
        self.assertEqual(artificer(replace(t,sockets=2),known_cap=3).sockets,3)
    def test_sacrifice(self):
        c=Catalog('rings');e=Engine(c)
        i=replace(c.make('Prismatic Ring',82,'rare',(Affix('ColdDamagePercent6'),Affix('ChaosResist6'))),corrupted=True)
        t=Target('rings','rare',82,corrupted=1,enchants=('CorruptionAllResistances1',))
        d=sacrifice_removal(e,i,t,"Kamasa's Orb of Sacrifice")
        self.assertEqual(list(d.values()),[.5,.5])
        with self.assertRaises(InvalidOperation):sacrifice_removal(e,i,replace(t,enchants=()),"Kamasa's Orb of Sacrifice")
        with self.assertRaises(InvalidOperation):sacrifice_removal(e,i,t,"Yugul's Orb of Sacrifice")
if __name__=='__main__':unittest.main()
