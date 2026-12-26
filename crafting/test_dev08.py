import unittest
from crafting.engine import Catalog,Engine,Operation,Affix,WeightProfile,InvalidOperation,UnknownWeights
from crafting.weapon_classes import PACK_INDEX
from crafting.stats import bounds,StatRequirement
from crafting.weapon_stats import weapon_sheet
from crafting.quality import set_observed_weapon_quality
from crafting.abyss import reveal_pool

class WeaponTests(unittest.TestCase):
    def test_all_catalogs_and_rules(self):
        for kind in PACK_INDEX:
            c=Catalog(kind)
            self.assertTrue(c.bases and c.natural)
            for p in c.pools.values():self.assertTrue(p<=c.mods.keys())
            for r in c.guaranteed.values():self.assertTrue(set(r['mods'])<=c.mods.keys())
            self.assertEqual(set(c.weights),set(c.natural))
    def test_dagger_distribution(self):
        c=Catalog('daggers');e=Engine(c);i=c.make('Ornate Knife',82,'rare',(Affix('LocalIncreasedPhysicalDamagePercent8'),))
        d=e.exact(i,Operation('exalt','perfect',side='prefix'))
        self.assertAlmostEqual(sum(d.values()),1)
        self.assertAlmostEqual(sum(p for t,p in d.items() if Affix('LocalAddedPhysicalDamage9') in t.affixes),0.008865248226950355)
    def test_sword_unknown_not_inferred(self):
        c=Catalog('two_hand_swords');i=c.make('Greatsword',82,'rare')
        with self.assertRaises(UnknownWeights):Engine(c).exact(i,Operation('exalt','perfect'))
        self.assertAlmostEqual(sum(Engine(c,WeightProfile(1000)).exact(i,Operation('exalt','perfect')).values()),1)
    def test_sword_essence_deterministic_without_weights(self):
        c=Catalog('two_hand_swords');e=Engine(c);i=c.make('Greatsword',82,'magic',(Affix('LocalIncreasedAttackSpeed8'),))
        t=e.essence(i,'Greater Essence of Abrasion')
        self.assertIn(Affix('LocalAddedPhysicalDamageTwoHand7','essence'),t.affixes)
    def test_class_specific_perfect_essence(self):
        for kind,base,mod in [('two_hand_swords','Greatsword','EssenceAttackSkillLevel2H1'),('daggers','Ornate Knife','EssenceAttackSkillLevel1H1')]:
            c=Catalog(kind);e=Engine(c);i=c.make(base,82,'rare',(Affix('LocalIncreasedAttackSpeed8'),))
            t=e.essence(i,'Perfect Essence of Battle')
            self.assertIn(Affix(mod,'essence'),t.affixes)
    def test_caster_tag_pool(self):
        c=Catalog('wands');e=Engine(c)
        key='GlobalFireSpellGemsLevelWeaponPrefix1'
        self.assertNotIn(key,e.eligible(c.make('Withered Wand',82,'rare')))
        self.assertIn(key,e.eligible(c.make('Searing Wand',82,'rare')))
        with self.assertRaises(InvalidOperation):e.add(c.make('Withered Wand',82,'rare'),Affix(key))
    def test_physical_weapon_sheet(self):
        c=Catalog('two_hand_swords');e=Engine(c);i=c.make('Greatsword',82,'rare',(Affix('LocalAddedPhysicalDamageTwoHand9'),Affix('LocalIncreasedPhysicalDamagePercent8'),Affix('LocalIncreasedAttackSpeed8')))
        t=set_observed_weapon_quality(e,i,20)
        lo,hi=bounds(e,t,'weapon_pdps')
        self.assertAlmostEqual(lo,740.9556);self.assertAlmostEqual(hi,874.22976)
        self.assertTrue(StatRequirement(e,'weapon_pdps',740).reached(t))
        self.assertEqual(bounds(e,t,'weapon_edps'),(0,0))
    def test_cold_native_base_quality_not_physical(self):
        c=Catalog('two_hand_swords');e=Engine(c)
        b=next(b['id'] for b in c.bases.values() if any('base_damage_is_cold' in s['id'] for s in b['implicit_stats']))
        i=c.make(b,82,'rare');t=set_observed_weapon_quality(e,i,20)
        self.assertEqual(bounds(e,t,'weapon_cold_avg'),(121.5,121.5))
        self.assertEqual(bounds(e,t,'weapon_pdps'),(0,0))
    def test_bones_class(self):
        c=Catalog('daggers');e=Engine(c);i=c.make('Ornate Knife',82,'rare')
        with self.assertRaises(InvalidOperation):reveal_pool(e,i,'prefix','Ancient Collarbone')
        self.assertTrue(reveal_pool(e,i,'prefix','Ancient Jawbone'))
    def test_not_skill_dps(self):
        c=Catalog('wands');e=Engine(c);i=c.make('Withered Wand',82,'rare')
        with self.assertRaises(InvalidOperation):weapon_sheet(e,i)
if __name__=='__main__':unittest.main()
