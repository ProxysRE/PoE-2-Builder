import unittest,json,tempfile
from pathlib import Path
from crafting.multi_marks import candidates,order_sensitivity,vest_multi_case
from crafting.purchase_fallback import compare_buy_fallback,break_even_gap
from crafting.case_studies import observed
from crafting.engine import Engine,Affix,Operation,InvalidOperation
from crafting.finishing import ExactProtection,Finisher
from crafting.planner import Goal
from crafting.stats import StatRequirement
from crafting.quality import set_observed_armour_quality
from crafting.test_dev12 import Tiny,Target,State,actions

class MultiMark(unittest.TestCase):
    def setUp(self):
        c,i=observed('body_armours');self.e=Engine(c)
        self.base=self.e.essence(set_observed_armour_quality(self.e,i,20),'Greater Essence of Ruin')
        self.protect=(ExactProtection(self.base.affixes),)
        self.ids={a.id for a in self.base.affixes}
        self.s=self.e.add(self.e.add(self.base,Affix('LocalIncreasedEvasionRating6')),Affix('AttackerTakesDamage4'))
        self.g=Goal((StatRequirement(self.e,'local_evasion',2000),))
        self.specs=(('greater',3280,'Incurable Hide','prefix'),('perfect',46700,'Undying Hide','prefix'))
    def test_candidates(self):
        rows=list(candidates(self.e,self.s,self.specs,self.ids))
        self.assertEqual(len(rows),8)
        self.assertEqual(sum(len(x.op.marks)==2 for x in rows),4)
        for r in rows:self.assertTrue(all(k not in self.ids for k,_ in r.op.marks))
        self.assertEqual(max(x.cost for x in rows),93400)
    def test_order_and_lock(self):
        a=next(x for x in candidates(self.e,self.s,self.specs,self.ids) if x.cost==49980)
        result=order_sensitivity(self.e,self.s,a.op.marks,self.g,self.protect)
        self.assertEqual(len(result['scenarios']),2)
        self.assertLess(result['min_success'],result['max_success'])
        self.assertTrue(all(abs(x['success_probability']+x['failed_with_fracture_probability']-1)<1e-8 for x in result['scenarios']))
        for s in self.e.exact(self.s,a.op):
            self.assertEqual(sum(x.fractured for x in s.affixes),2)
            self.assertTrue(self.protect[0].reached(s))
            self.assertEqual(list(candidates(self.e,s,self.specs,self.ids)),[])
    def test_identical_order(self):
        a=next(x for x in candidates(self.e,self.s,self.specs,self.ids) if x.cost==6560)
        r=order_sensitivity(self.e,self.s,a.op.marks,self.g,self.protect)
        self.assertEqual(len(r['scenarios']),1);self.assertAlmostEqual(r['min_success'],.0938495056142115)
    def test_dynamic_search(self):
        f=Finisher(self.e,self.g,lambda s:candidates(self.e,s,self.specs,self.ids),self.protect)
        self.assertAlmostEqual(f.optimize(self.s,7000,2)['best']['success_probability'],.0938495056142115)
        self.assertAlmostEqual(f.optimize(self.s,4000,2)['best']['success_probability'],.05128205128205128)
    def test_cap(self):
        with self.assertRaises(OverflowError):list(candidates(self.e,self.s,self.specs,self.ids,cap=1))
    def test_bad_material(self):
        with self.assertRaises(ValueError):list(candidates(self.e,self.s,[('wrong',1,'Auric Gold',None)],self.ids))
    def test_break_even(self):
        self.assertEqual(break_even_gap(.656,.1),6.56);self.assertIsNone(break_even_gap(1,0))
    def test_buy_fallback(self):
        # direct 20-5 = 15; craft success .5, expected spend 3.5, failure sale 2.5 -> 11.
        r=compare_buy_fallback(Tiny(),Target(),State('start'),State('goal'),20,actions,lambda s:5,25,2)
        self.assertEqual(r['best']['action'],'first');self.assertEqual(r['best']['expected_net_completion_cost'],11)
        self.assertEqual(r['expected_saving_vs_buy_now'],4);self.assertEqual(r['craft_budget'],5)
        r=compare_buy_fallback(Tiny(),Target(),State('start'),State('goal'),20,actions,lambda s:5,24,2)
        self.assertEqual(r['best']['action'],'stop');self.assertEqual(r['best']['expected_net_completion_cost'],15)
        r=compare_buy_fallback(Tiny(),Target(),State('start'),State('goal'),20,actions,lambda s:5,19,2)
        self.assertEqual(r['required_reserve'],20)
    def test_bad_offer(self):
        with self.assertRaises(ValueError):compare_buy_fallback(Tiny(),Target(),State('start'),State('bad'),20,actions,lambda s:0,25,2)
    def test_request_multi_and_offer(self):
        from crafting.finish_request import run_finish_request
        data=Path(__file__).parent/'data';q=json.loads((data/'example_finish_request.json').read_text());q['price_book']=str((data/q['price_book']).resolve())
        q['item']['affixes'][-2]='LocalIncreasedEvasionRating6';q['protect_exact'].remove('LocalIncreasedEvasionRating11');q.update(max_marks=2,budget=.7)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'q.json';p.write_text(json.dumps(q));r=run_finish_request(p)['result'];self.assertAlmostEqual(r['best']['success_probability'],.0938495056142115)
            # Synthetic purchase quote, verified item meets target; no live trade pricing.
            from copy import deepcopy
            finished=deepcopy(q['item']);finished['affixes'][-2:]=['LocalIncreasedEvasionRating11','LocalIncreasedEvasionAndBase6']
            q['finished_offer']={'item':finished,'price':20,'source':'synthetic test','observed_at':'not market data'}
            q['terminal_quotes']={'fallback':{'price':1,'source':'synthetic test','observed_at':'not market data'}};q['budget']=20.7
            p.write_text(json.dumps(q));r=run_finish_request(p)['result'];self.assertEqual(r['reserved_for_purchase'],200000);self.assertLess(r['best']['expected_net_completion_cost'],190000)
if __name__=='__main__':unittest.main()
