import unittest
from dataclasses import replace
from crafting.engine import Catalog,Engine,WeightProfile,Affix,Operation,InvalidOperation,UnknownWeights
from crafting.abyss import reveal_pool
from crafting.stats import bounds,StatRequirement
from crafting.quality import set_observed_quality

class EquipmentTests(unittest.TestCase):
    def test_belts_weight_coverage(self):
        c=Catalog('belts');self.assertEqual(len(c.natural),140)
        self.assertTrue(all(c.weights[k]['weight']>0 for k in c.natural))
        e=Engine(c);i=c.make('Heavy Belt',82,'rare')
        d=e.exact(i,Operation('exalt','perfect'))
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(all(len(x.affixes)==1 for x in d))
    def test_belt_specific_life_essence(self):
        c=Catalog('belts');e=Engine(c);i=c.make('Heavy Belt',82,'magic',(Affix('FireResist6'),))
        result=e.essence(i,'Greater Essence of the Body')
        self.assertEqual(bounds(e,result,'life'),(120,139))
    def test_belt_offpool_attributes(self):
        c=Catalog('belts');e=Engine(c,WeightProfile(uniform_multi_essence=True))
        i=c.make('Heavy Belt',82,'magic',(Affix('IncreasedLife10'),))
        d=e.guaranteed_distribution(i,'Greater Essence of the Infinite')
        self.assertEqual(len(d),3)
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertNotIn('Dexterity6',c.natural)
        with self.assertRaises(InvalidOperation):e.add(replace(i,rarity='rare'),Affix('Dexterity6'))
    def test_armour_pool_isolation(self):
        for kind in ('body_armours','helmets','gloves','boots'):
            c=Catalog(kind);e=Engine(c,WeightProfile(missing_weight=1000))
            pure=next(b for b in c.bases.values() if 'str_armour' in b['tags'] and b['drop_level']<=82)
            dex=next(b for b in c.bases.values() if 'dex_armour' in b['tags'] and b['drop_level']<=82)
            i=c.make(pure['id'],82,'rare');j=c.make(dex['id'],82,'rare')
            x='LocalIncreasedEvasionRating1'
            self.assertNotIn(x,e.eligible(i));self.assertIn(x,e.eligible(j))
            with self.assertRaises(InvalidOperation):e.add(i,Affix(x))
            self.assertAlmostEqual(sum(e.exact(j,Operation('exalt','perfect')).values()),1)
    def test_armour_strict_unknown(self):
        c=Catalog('body_armours');e=Engine(c)
        with self.assertRaises(UnknownWeights):e.exact(c.make('Umbral Garb',82,'rare'),Operation('exalt'))
    def test_local_defence(self):
        c=Catalog('body_armours');e=Engine(c)
        i=c.make('Umbral Garb',82,'rare',(Affix('LocalIncreasedEvasionAndEnergyShield1'),))
        for k,base in [('local_evasion',248),('local_es',76)]:
            lo,hi=bounds(e,i,k)
            self.assertAlmostEqual(lo,base*1.15);self.assertAlmostEqual(hi,base*1.26)
            self.assertTrue(StatRequirement(e,k,base*1.1).reached(i))
        self.assertEqual(bounds(e,i,'local_armour'),(0,0))
    def test_quality_guard(self):
        for kind,name in [('belts','Heavy Belt'),('body_armours','Umbral Garb')]:
            c=Catalog(kind);e=Engine(c);i=c.make(name,82,'rare')
            with self.assertRaises(InvalidOperation):set_observed_quality(e,i,'Carapace Catalyst',20)
    def test_bone_class_and_pool(self):
        c=Catalog('body_armours');e=Engine(c);i=c.make('Umbral Garb',82,'rare')
        with self.assertRaises(InvalidOperation):reveal_pool(e,i,'prefix','Ancient Collarbone')
        self.assertTrue(all(c.allowed(i.base,k) for k in reveal_pool(e,i,'prefix','Ancient Rib')))
if __name__=='__main__':unittest.main()
