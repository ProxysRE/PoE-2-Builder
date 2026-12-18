import unittest
from dev34_dagger_payoff import Payoff,one,mana,BITE_COST
from dev33_dagger_ramp import route,gear
from dev32_dagger_gear_sets import config,pair
class PayoffTests(unittest.TestCase):
 def make(self,link=1,area=False,jagged=False):
    h,_=gear('rare');r=route();a=config(r['gen_stats'],**pair(*h));b=config(r['extract_stats'],**pair(*h),cin_extra=1)
    return Payoff(a,b,1,h,'direct',3,8,3,link,area,False,.5,20,'ek',jagged)
 def test_mana_levels(self):
    self.assertEqual(mana('ViperStrikePlayer',24),53);self.assertEqual(BITE_COST[24],85)
    self.assertAlmostEqual(mana('MaligarosPerfectionPlayer',24,True),2546/60)
 def test_extract_no_double_scaling(self):
    a=self.make();a.imp=[(100,8,True),(50,8,False)]
    a.stat['impale_added']=2
    g,raw=a.dmg_extract(2,100,'test')
    self.assertEqual(len(g),2);self.assertEqual(raw,150);self.assertEqual(a.stat['impale_extracted'],2)
    self.assertEqual(a.dmg['impale_explosion'],42) # 60 chaos * .7
 def test_poison_link(self):
    a,b=self.make(1),self.make(0)
    for x in (a,b):
        x.imp=[(1000,8,True)];x.stat['impale_added']=1;x.landed=lambda *a:True
        x.strike_hit(x.hands[0],100,'strike',2,1)
    self.assertGreater(a.reg[-1][0],b.reg[-1][0]);self.assertEqual(a.dmg,b.dmg)
 def test_area_separate(self):
    a=self.make(area=True);a.imp=[(100,8,True)];a.dmg_extract(1)
    self.assertEqual(len(a.nec),1);self.assertEqual(a.nec[0][3],'blackvenom')
 def test_shard_cap(self):
    a=self.make(jagged=True);a.imp=[(100,8,True)]*30;a.dmg_extract(30)
    self.assertEqual(len(a.shards),21)
 def test_shooter_no_preload(self):
    a=self.make();self.assertEqual(a.shoot_blades,0);self.assertFalse(a.blades)
    r=one(45,policy='shoot',level=24);self.assertLessEqual(r['shoot_hits'],r['shoot_blades'])
 def test_finite_mana_and_ward(self):
    r=one(32,policy='directshoot',level=24,recovery=40,link=1,generator='wb',jagged=True)
    self.assertGreaterEqual(r['mana_end'],0);self.assertGreaterEqual(r['ward'],100-1e-8)
if __name__=='__main__':unittest.main()
