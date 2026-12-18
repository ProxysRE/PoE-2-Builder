import unittest,json
from dev26_support_sim import *
from dataclasses import replace
P=next(p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"]=="Huntress" and p["layout"]=="normal")
class LinkTests(unittest.TestCase):
    def c(self,ss=("mark",),**kw):return config(P,"boss",ss,**kw)
    def test_spirit(self):
        with self.assertRaises(ValueError):self.c(("mark","blood","pin"),attrition=True,clarity=True)
    def test_eternal_rage_regenerates(self):
        s=LinkSim(self.c(("blood",),eternal_rage=True),1)
        s.advance(3);self.assertAlmostEqual(s.rage,15)
        s.advance(5);self.assertEqual(s.rage,30)
    def test_clarity_clock(self):
        s=LinkSim(self.c(clarity=True),1);s.mana=0;s.advance(1)
        self.assertAlmostEqual(s.mana,s.c.mana_recovery+15)
    def test_mark_twice(self):
        s=LinkSim(self.c(eternal_mark=True,weapon_crit=1.),1)
        self.assertTrue(s.mark())
        s.contact_hit(0,100,"slash")
        self.assertEqual(s.mark_target,0)
        s.contact_hit(0,100,"slash")
        self.assertIsNone(s.mark_target);self.assertEqual(s.mark_procs,2)
    def test_cdr_cost(self):
        a,b=[LinkSim(self.c(mark_cdr=x),1) for x in (False,True)]
        a.mark();b.mark()
        self.assertLess(b.mark_cd,a.mark_cd)
        self.assertGreater(b.mana_spent,a.mana_spent)
    def test_lunar_gating(self):
        s=LinkSim(self.c(lunar=True),1);s.gain(1,"mark")
        self.assertTrue(s.moon_ready)
        s.contact_hit(0,100,"slash")
        self.assertEqual(s.moons,1);self.assertFalse(s.moon_ready)
    def test_no_free_lunar(self):
        s=LinkSim(self.c(lunar=True),1);s.block_gain=True;s.gain(1,"mark")
        self.assertFalse(s.moon_ready)
    def test_rigwald_slot(self):
        s=self.c(rigwald=True)
        self.assertNotIn("bloodlust",s.evis_links)
        self.assertLessEqual(len(s.evis_links)+1,5)
    def test_link_budget(self):
        s=self.c(("mark","blood"),mark_cdr=True,eternal_mark=True,lunar=True,attrition=True,clarity=True)
        self.assertEqual(s.reservation(),80)
        z=LinkSim(s,2).run();self.assertEqual(z["spirit"],80)
if __name__=="__main__":unittest.main()
