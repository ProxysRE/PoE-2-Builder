import unittest
from dev69_sword_skill_screen import attack,screen

class ScreenTest(unittest.TestCase):
    def test_equal_pair(self):
        self.assertEqual(attack(2,2,hands=.5),2)
        self.assertEqual(attack(2,2),4)
    def test_cyclone_live(self):
        v=screen(2.7,.8,0,3,2.1,1,0)
        self.assertAlmostEqual(v['Cyclone'],.72*2.7*3.3*.65)
    def test_conditional_zero(self):
        v=screen(2.7,.8,0,3,2.1,1,0)
        self.assertEqual(v['Perforate (drill scenario)'],v['Perforate (strikes)'])
        self.assertLess(v['Cyclone + Blood'],v['Cyclone'])
        self.assertLess(v['Sword Slash + Ready'],v['Sword Slash'])
    def test_setup_cost(self):
        a=screen(2.7,.8,1,5,1.05,1,.35)
        b=screen(2.7,1.2,1,5,3.15,1,.35)
        self.assertGreater(a['Eviscerate'],b['Eviscerate'])
        self.assertGreater(a['Sword Slash + Ready'],b['Sword Slash + Ready'])
    def test_no_phantom_hits(self):
        self.assertAlmostEqual(attack(2.81,2.7,.7,less=1.30),2.81*2.7*.7*1.3)
if __name__=='__main__':unittest.main()
