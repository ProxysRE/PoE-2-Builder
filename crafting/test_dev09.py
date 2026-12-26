import unittest,random
from crafting.engine import Catalog,Engine,Operation,Affix,WeightProfile,InvalidOperation,UnknownWeights,load_jewel_pack
from crafting.jewel_classes import JEWEL_CLASSES
from crafting.quality import set_observed_quality,explicit_ranges
from crafting.jewels import radius_projection
from crafting.stats import bounds
from crafting.augments import catalogue,catalogues,compare,numeric_effect

class JewelTests(unittest.TestCase):
    def test_catalog_audit(self):
        for kind in JEWEL_CLASSES:
            c=Catalog(kind);a=load_jewel_pack()[kind]['weights']['audit']
            self.assertEqual(len(c.natural),a['matched'])
            self.assertEqual(a['unmatched_source'],[])
            self.assertTrue(all(v['weight'] is None for v in c.weights.values()))
        self.assertEqual(sum(len(Catalog(x).natural) for x in JEWEL_CLASSES),702)
    def test_limits_and_currency(self):
        c=Catalog('emerald');e=Engine(c,WeightProfile(1));i=c.make('Emerald',82)
        a=e.draw(i,Operation('transmute'),random.Random(1))
        b=e.draw(a,Operation('augment'),random.Random(1))
        self.assertEqual(len(b.affixes),2)
        r=e.draw(b,Operation('regal'),random.Random(1));r=e.draw(r,Operation('exalt'),random.Random(2))
        self.assertEqual(len(r.affixes),4);self.assertEqual(e.limits(r),{'prefix':2,'suffix':2})
        with self.assertRaises(InvalidOperation):e.exact(i,Operation('transmute','perfect'))
        with self.assertRaises(InvalidOperation):e.exact(r,Operation('exalt'))
        with self.assertRaises(UnknownWeights):Engine(c).exact(i,Operation('transmute'))
    def test_liquid(self):
        c=Catalog('emerald');e=Engine(c);i=c.make('Emerald',82,'rare',(Affix('JewelEvasion'),Affix('JewelAilmentEffect')))
        d=e.exact(i,Operation('liquid',force='Liquid Paranoia'))
        self.assertEqual(sorted(d.values()),[.5,.5])
        self.assertTrue(all(Affix('JewelAttackSpeed','essence') in t.affixes for t in d))
        with self.assertRaises(InvalidOperation):e.exact(i,Operation('essence',force='Liquid Paranoia'))
    def test_catalyst(self):
        c=Catalog('emerald');e=Engine(c);i=c.make('Emerald',82,'magic',(Affix('JewelAttackSpeed',rolls=(('attack_speed_+%',4),)),))
        q=set_observed_quality(e,i,'Refined Reaver Catalyst',20)
        self.assertAlmostEqual(explicit_ranges(e,q)['modifiers'][0]['stats'][0]['min'],4.8)
        with self.assertRaises(InvalidOperation):set_observed_quality(e,i,'Reaver Catalyst',20)
    def test_radius(self):
        c=Catalog('time_lost_emerald');e=Engine(c);i=c.make('Time-Lost Emerald',82,'rare',(Affix('JewelRadiusAttackDamage'),Affix('JewelRadiusAttackSpeed')))
        self.assertEqual(radius_projection(e,i,7,3)['additional_stats']['attack_damage_+%'],(7,14))
        self.assertEqual(radius_projection(e,i,7,3)['additional_stats']['attack_speed_+%'],(3,6))
        with self.assertRaises(InvalidOperation):bounds(e,i,'attack_damage_+%')
    def test_augment_catalogue(self):
        self.assertEqual(len(catalogues()),30)
        self.assertEqual(sum(len(x['entries']) for x in catalogues().values()),3357)
        c=catalogue('two-hand-swords')['entries']
        self.assertEqual(c["Farrul's Rune of the Hunt"]['bonded'],'+1 to Level of all Attack Skills')
        self.assertEqual(numeric_effect(c['Perfect Glacial Rune']['effect'])[0],{'flat_cold_avg':18})
    def test_sockets(self):
        f="Farrul's Rune of the Hunt";s="Saqawal's Rune of the Sky"
        r=compare('two-hand-swords',[None,None],{f:.1,s:.2},{'increased_attack_damage_against_rare_or_unique_enemies':1,'attack_skill_levels':30,'extra_cold_pct':2},.4,[0])
        self.assertEqual(r['results'][0]['slots'],(f,s))
        self.assertAlmostEqual(r['results'][0]['cost'],.3)
        self.assertEqual(r['results'][0]['effects']['attack_skill_levels'],1)
        self.assertTrue(all(t['slots']!=(f,f) for t in r['results']))
    def test_unknowns_and_lock(self):
        self.assertEqual(numeric_effect('8% chance to gain an additional random Charge when you gain a Charge')[0],{})
        c=catalogue('gloves-str')['entries'];locked=next(k for k,v in c.items() if v['locked'])
        r=compare('gloves-str',[locked],{'Glacial Rune':1},{'cold_res':1},1)
        self.assertEqual(r['results'][0]['slots'],(locked,))
if __name__=='__main__':unittest.main()
