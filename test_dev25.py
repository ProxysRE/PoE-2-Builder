import unittest,json
from dataclasses import replace
from dev25_sources import *
P=next(p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"]=="Huntress" and p["layout"]=="normal")
class MultiTests(unittest.TestCase):
    def config(self,ss=(),**kw):return make(P,"boss",ss,**kw)
    def test_no_source(self):
        z=MultiSim(self.config(),0).run()
        self.assertEqual(z["generated"],0)
    def test_blood_without_rage(self):
        s=MultiSim(self.config(("blood",)),0)
        self.assertFalse(s.blood())
        self.assertEqual(s.life_spent,0)
    def test_blood_spends_rage(self):
        s=MultiSim(self.config(("blood",)),0);s.rage=30
        self.assertTrue(s.blood());self.assertEqual(s.rage,0)
        self.assertEqual(s.life_spent,33);self.assertGreater(s.frenzy,0)
        self.assertFalse(s.blood())
    def test_blocked_gain(self):
        s=MultiSim(self.config(("jewel",),jewel_chance=1),0)
        s.block_gain=True;s.contact_hit(0,200,"evis")
        self.assertEqual(s.generated,0)
    def test_pin_budget(self):
        with self.assertRaises(ValueError):self.config(("pin",),spirit_budget=30)
    def test_pin_needs_hit(self):
        s=MultiSim(self.config(("pin",),pin_hits=1,contact=0),0)
        s.contact_hit(0,200,"slash")
        self.assertEqual(s.pin_events,0)
    def test_pin_cooldown(self):
        s=MultiSim(self.config(("pin",),pin_hits=1),0)
        s.contact_hit(0,100,"slash");n=s.generated
        self.assertGreater(n,0);s.contact_hit(0,100,"slash")
        self.assertEqual(s.generated,n)
    def test_engage_low_cost(self):
        a,b=[MultiSim(self.config(("green",),engage_level=l),0) for l in (1,20)]
        a.engage();b.engage()
        self.assertLess(a.mana_spent,b.mana_spent)
        self.assertEqual(a.swaps,2);self.assertEqual(b.swaps,2)
    def test_dash_no_boss(self):
        s=MultiSim(self.config(("dash",)),0)
        self.assertFalse(s.dash())
    def test_map_yield(self):
        self.assertEqual(make(P,"map",("green",)).green_yield,1)
    def test_ledger(self):
        c=self.config(("green","mark","blood","jewel","pin"),duration=30)
        for i in range(3):
            z=MultiSim(c,i).run()
            self.assertEqual(z["generated"],z["wasted"]+z["spent"]+z["remaining"]+z["expired"])
            self.assertEqual(z["generated"]-z["wasted"],sum(z["gain_"+x] for x in SOURCES))
    def test_charge_core_active_set(self):
        c=self.config(("jewel",),gear_extra=.5)
        s=MultiSim(c,0)
        self.assertEqual(s.set,"damage")
        s.gain(1,"jewel");self.assertGreaterEqual(s.generated,1)
if __name__=="__main__":unittest.main()
