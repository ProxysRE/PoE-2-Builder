import unittest,json
from dev27_alternatives import *
from dev27_buried import calc
P=next(p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"]=="Huntress" and p["layout"]=="normal")
R=next(p for p in json.loads((ROOT/"resonance_trees_DEV0.26.json").read_text()) if p["class_"]=="Ranger" and p["layout"]=="resonance")
class TestAlt(unittest.TestCase):
    def test_exclusive_links(self):
        with self.assertRaises(ValueError):build(P,"boss",("mark",),charged_mark=True,lunar=True)
    def test_conversion_no_double_dip(self):
        s=AltSim(build(R,"boss",(),resonance=True),0)
        s.endurance(2);self.assertEqual(s.frenzy,2)
        s.gain(1,"mark");self.assertEqual(s.frenzy,2)
        s.block_gain=True;s.endurance(1);self.assertEqual(s.frenzy,2)
    def test_surpassing(self):
        s=AltSim(build(R,"boss",(),resonance=True),0)
        self.assertEqual(s.surpass(3.),3)
    def test_ground_expiry(self):
        s=AltSim(build(P,"boss",("mark",),charged_mark=True),0)
        s.ground_target=0;s.ground_end=6
        self.assertTrue(s.shocked(0));s.t=6;self.assertFalse(s.shocked(0))
    def test_eonyr_spirit_and_slot(self):
        with self.assertRaises(ValueError):build(P,"boss",("mark",),eonyr=True)
        c=build(P,"boss",("mark",),eonyr=True,cyclone_links=("eonyr","elemental"))
        self.assertEqual(c.reservation(),60);self.assertAlmostEqual(c.cost("cyclone",10),1.2*replace(c,cyclone_links=("eonyr",)).cost("cyclone",10))
    def test_no_free_buried(self):
        a=calc(6,1,.4,.5,20,True,True,.7)
        self.assertLessEqual(a["consumed"],a["created_total"])
        self.assertLessEqual(a["shots"],2*a["consumed"])
        self.assertEqual(a["spirit"],30)
    def test_ledger(self):
        s=AltSim(build(R,"boss",(),resonance=True,slash_links=("stun_charge",),duration=20),1)
        z=s.run()
        self.assertEqual(z["remaining"]+z["spent"]+z["expired"]+z["wasted"],z["generated"])
if __name__=="__main__":unittest.main()
