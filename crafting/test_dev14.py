import unittest
from dataclasses import replace
from crafting.engine import Catalog,Engine,Affix,InvalidOperation,UnknownWeights,Operation
from crafting.abyss import reveal_pool
from crafting.abyss_planning import verify_reversible,observed_options,adaptive_reveals,RevealMethod
from crafting.case_studies import observed
from crafting.planner import Goal,Requirement
from crafting.siphoner import project,explicit_threshold

class AbyssAndSiphoner(unittest.TestCase):
    def test_armour_faction_block(self):
        c,i=observed('body_armours');e=Engine(c);i=e.essence(i,'Greater Essence of Ruin')
        with self.assertRaises(InvalidOperation):reveal_pool(e,i,'suffix','Ancient Rib','Omen of the Sovereign')
    def test_jewel_cranium(self):
        c=Catalog('ruby');e=Engine(c);i=c.make('Ruby',82,'rare')
        pool=reveal_pool(e,i,'suffix','Preserved Cranium');self.assertTrue(pool)
        self.assertTrue(all(c.mods[k]['domain']=='misc' for k in pool))
        t=e.observed_desecration(i,[pool[0]],pool[0]);self.assertEqual(t.affixes[0].origin,'desecrated')
        self.assertEqual(e.exact(t,Operation('annul_light')),{i:1.})
        with self.assertRaises(InvalidOperation):reveal_pool(e,i,'suffix','Ancient Collarbone')
    def test_reversible(self):
        c,i=observed('body_armours');e=Engine(c);i=e.essence(i,'Greater Essence of Ruin')
        pool=verify_reversible(e,i,'suffix','Ancient Rib');self.assertIn('AbyssModBodyArmourUlamanSuffixDeflectDamagePrevented',pool)
        g=Goal((Requirement(frozenset({pool[0]})),))
        r=observed_options(e,i,'suffix','Ancient Rib',pool[:3],g)
        self.assertTrue(r[0]['goal_reached']);self.assertFalse(r[1]['goal_reached'])
        with self.assertRaises(InvalidOperation):observed_options(e,i,'suffix','Ancient Rib',[pool[0],pool[0]],g)
    def test_repeat_and_budget(self):
        m=RevealMethod('a',.25,2,3)
        r=adaptive_reveals([m],reset_cost=4,budget=5,max_attempts=1)
        self.assertAlmostEqual(r['probability'],.4375);self.assertEqual(r['expected_currency_units'],5)
        r=adaptive_reveals([m],4,8,2,repeat_verified=True)
        self.assertAlmostEqual(r['probability'],.4375);self.assertTrue(r['policy']['echo']);self.assertEqual(r['expected_currency_units'],5)
        r=adaptive_reveals([m],4,11,2,repeat_verified=True)
        self.assertAlmostEqual(r['probability'],.578125)
        self.assertLessEqual(r['expected_currency_units'],11)
        with self.assertRaises(InvalidOperation):adaptive_reveals([m],4,11,2)
    def test_echo_cost(self):
        m=RevealMethod('a',.25,2,3)
        r=adaptive_reveals([m],4,5,1,echo_payment='on_miss')
        self.assertAlmostEqual(r['expected_currency_units'],4.25)
    def siphoner_item(self):
        c=Catalog();e=Engine(c)
        i=c.make('Prismatic Ring',82,'rare',(Affix('ColdDamagePercent6',rolls=(('cold_damage_+%',38),)),Affix('ChaosResist6',rolls=(('base_chaos_damage_resistance_%',27),)),Affix('Strength6',rolls=(('additional_strength',26),))))
        return e,replace(i,corrupted=True)
    def test_siphoner_projection(self):
        e,i=self.siphoner_item();r=project(e,i,uniform_selection=True)
        x=explicit_threshold(r,'chaos_res',25)
        self.assertAlmostEqual(x['guaranteed_selection_mass'],2/3)
        self.assertAlmostEqual(x['possible_selection_mass'],2/3)
        cold=next(x for x in r['branches'] if x['siphoned']=='ChaosResist6')['explicit_ranges']['ColdDamagePercent6']['cold_damage_+%']
        self.assertEqual(cold,(38,44))
        self.assertIsNone(explicit_threshold(project(e,i),'chaos_res',25)['guaranteed_selection_mass'])
        self.assertGreater(project(e,i,upper='maximum')['branches'][0]['explicit_ranges']['Strength6']['additional_strength'][1],project(e,i,upper='range')['branches'][0]['explicit_ranges']['Strength6']['additional_strength'][1])
    def test_siphoner_refuses_unknown(self):
        e,i=self.siphoner_item()
        with self.assertRaises(UnknownWeights):project(e,replace(i,affixes=tuple(replace(x,fractured=True) for x in i.affixes)))
        with self.assertRaises(InvalidOperation):project(e,replace(i,corrupted=False))
if __name__=='__main__':unittest.main()
