import unittest
from dev37_screamheart_ab import *
class TestMaps(unittest.TestCase):
    def test_exact_baseline(self):
        v=next(x for x in BASE['skills'] if x['id'].endswith('SkillGemViperStrike'))
        self.assertEqual(len(v['support_skills']),5)
        self.assertTrue(v['support_skills'][-1]['id'].endswith('SupportGemMagnifiedEffectTwo'))
        self.assertEqual([sum(p.get('weapon_set',0)==i for p in BASE['passives']) for i in [1,2]],[24,24])
    def test_no_double_count(self):
        for name in ['Chaos Attunement','Close Combat II','Heavy Swing','Poison III']:
            self.assertEqual(support_ratio(name,1,1,1,0,1,1,0),1)
    def test_close(self):
        self.assertAlmostEqual(support_ratio('Close Combat II',1,1,1,.5,1,1,0),1.15)
        self.assertEqual(support_ratio('Close Combat II',3.5,1,1,.5,1,1,0),1)
    def test_poison(self):
        self.assertAlmostEqual(support_ratio('Poison III',1,1,1,.5,0,1,0),1)
    def test_attack_speed(self):
        self.assertAlmostEqual(support_ratio('Heavy Swing',1,1,1,1,0,1,1),1.215)
    def test_weapon(self):
        self.assertAlmostEqual(weapon(15,45,245,26,44,1.75,26)['pdps'],494.47125)
