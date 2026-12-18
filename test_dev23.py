import unittest
from dev23_ascendancies import *
class AscTests(unittest.TestCase):
    def sim(self,asc,**kw):return AscSim(AscConfig(asc=asc,source="none",**kw),0)
    def test_routes(self):
        rows=route_audit()
        self.assertEqual(len(rows),27)
        self.assertEqual(sum(r["status"]=="numeric partial" for r in rows),7)
        self.assertTrue(all(r["minimum_plan"]["points"]<=8 for r in rows if r["minimum_plan"]))
    def test_amazon_flat_not_aux(self):
        s=self.sim("Amazon",weapon_accuracy=160)
        self.assertEqual(s.hand_damage(),140)
        s.set="green";self.assertEqual(s.hand_damage(),30)
    def test_amazon_weakness(self):
        s=self.sim("Amazon",weakness_uptime=1,weapon_accuracy=0,base_crit=0,excess_hit_chance=0)
        s.contact_hit(0,100,"test")
        self.assertAlmostEqual(s.dmg,100*2*1.25*1.2)
    def test_crit_mark_one_roll(self):
        s=self.sim("neutral",base_crit=1)
        s.mark_target=0;s.mark_end=8
        s.contact_hit(0,100,"test")
        self.assertEqual(s.frenzy,3);self.assertEqual(s.crit_hits,1)
        self.assertAlmostEqual(s.dmg,200*(1+1.92))
    def test_warbringer_overbreak(self):
        s=self.sim("Warbringer",armour=3000)
        for _ in range(10):s.break_armour(0)
        self.assertEqual(s.remaining_armour(0),-3000)
        self.assertAlmostEqual(s.mitigated(0,100),156.25)
        s.advance(15);self.assertEqual(s.remaining_armour(0),3000)
    def test_witchhunter_concentration(self):
        s=self.sim("Witchhunter",boss_concentration_life=1000,base_crit=0)
        s.contact_hit(0,150,"test");self.assertEqual(s.concentration[0],0)
        x=s.dmg;s.contact_hit(0,150,"test");self.assertAlmostEqual(s.dmg-x,420)
    def test_deadeye_ledger(self):
        s=AscSim(AscConfig(asc="Deadeye",duration=30,family="prep",**LOAD),3);z=s.run()
        self.assertEqual(z["gained"],z["spent"]+z["expired"]+z["wasted"]+z["remaining"])
    def test_gemling_red_no_free_discount(self):
        c=AscConfig(asc="Gemling Legionnaire",**LOAD)
        self.assertAlmostEqual(c.cost("evis",85),85*1.2*.6*1.3*1.15)
    def test_all_class_ledgers(self):
        for a in ROUTES:
            z=AscSim(AscConfig(asc=a,duration=15,family="prep",**LOAD),1).run()
            self.assertEqual(z["gained"],z["spent"]+z["expired"]+z["wasted"]+z["remaining"])
if __name__=="__main__":unittest.main()
