import unittest
from dataclasses import replace
from crafting.engine import Catalog,Engine,Operation,Affix,WeightProfile,InvalidOperation,UnknownWeights,ARMOUR_CLASSES
from crafting.stats import bounds
from crafting.quality import set_observed_armour_quality
from crafting.import_armour_tables import stat_key

class ArmourTablesTests(unittest.TestCase):
    def test_all_standard_pools_match(self):
        for kind in ARMOUR_CLASSES:
            c=Catalog(kind)
            for pool in map(str,range(6)):
                self.assertEqual(set(c.pool_weights[pool]),{k for k in c.natural if k in c.pools[pool]})
    def test_strict_boots_and_helmet(self):
        for kind,name in [('boots','Wanderer Shoes'),('helmets','Brigand Mask')]:
            c=Catalog(kind);e=Engine(c);i=c.make(name,82,'rare')
            d=e.exact(i,Operation('exalt','perfect',side='prefix'))
            self.assertAlmostEqual(sum(d.values()),1)
    def test_unpublished_weight_never_inherited(self):
        c=Catalog('body_armours');e=Engine(c)
        b=next(b['id'] for b in c.bases.values() if b['pool']=='7')
        i=c.make(b,82,'rare')
        with self.assertRaises(UnknownWeights):e.exact(i,Operation('exalt'))
        # A known modifier elsewhere provides no evidence for a new pool.
        self.assertAlmostEqual(sum(Engine(c,WeightProfile(1000)).exact(i,Operation('exalt')).values()),1)
    def test_guaranteed_ids_and_pool(self):
        for kind in ARMOUR_CLASSES:
            c=Catalog(kind)
            for r in c.guaranteed.values():self.assertTrue(all(k in c.mods for k in r['mods']))
        c=Catalog('body_armours');e=Engine(c)
        b=next(b['id'] for b in c.bases.values() if b['pool']=='7')
        i=c.make(b,82,'magic',(Affix('FireResist6'),))
        with self.assertRaises(InvalidOperation):e.essence(i,'Greater Essence of the Body')
    def test_enhancement_offpool_legal_only_as_essence(self):
        c=Catalog('body_armours');e=Engine(c);i=c.make('Umbral Garb',82,'magic',(Affix('FireResist6'),))
        t=e.essence(i,'Greater Essence of Enhancement')
        self.assertEqual(t.affixes[1].origin,'essence')
        self.assertAlmostEqual(bounds(e,t,'local_es')[0],76*1.68)
        with self.assertRaises(InvalidOperation):e.add(replace(i,rarity='rare'),Affix('LocalIncreasedArmourAndEvasionAndEnergyShield5'))
    def test_class_specific_body_essence(self):
        for cls,base,expected in [('boots','Wanderer Shoes',(100,119)),('body_armours','Umbral Garb',(120,139))]:
            c=Catalog(cls);e=Engine(c)
            t=e.essence(c.make(base,82,'magic',(Affix('FireResist6'),)),'Greater Essence of the Body')
            self.assertEqual(bounds(e,t,'life'),expected)
    def test_boots_hysteria(self):
        c=Catalog('boots');e=Engine(c)
        i=c.make('Wanderer Shoes',82,'rare',(Affix('FireResist6'),Affix('ColdResist6')))
        d=e.exact(i,Operation('essence',force='Essence of Hysteria'))
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(all(Affix('MovementVelocity5','essence') in item.affixes for item in d))
    def test_armour_quality_and_ward(self):
        c=Catalog('body_armours');e=Engine(c);i=c.make('Umbral Garb',82,'rare')
        t=set_observed_armour_quality(e,i,20)
        self.assertAlmostEqual(bounds(e,t,'local_es')[0],76*1.2)
        self.assertAlmostEqual(bounds(e,t,'local_evasion')[0],248*1.2)
        with self.assertRaises(InvalidOperation):set_observed_armour_quality(e,i,21)
        b=next(b for b in c.bases.values() if 'ward' in b['properties'] and b['pool']=='5')
        i=c.make(b['id'],max(82,b['drop_level']),'rare',(Affix('AlloyLocalWardIncreasePercent1','essence'),))
        t=set_observed_armour_quality(e,i,20)
        self.assertAlmostEqual(bounds(e,t,'local_ward')[0],b['properties']['ward']['min']*1.24*1.2)
    def test_stat_line_order(self):
        self.assertEqual(stat_key('+(40–50) to Evasion\n(39–42)% increased Evasion'),stat_key('(39-42)% increased Evasion\n+(40-50) to Evasion'))
if __name__=='__main__':unittest.main()
