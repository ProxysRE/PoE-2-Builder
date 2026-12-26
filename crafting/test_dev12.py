import unittest
from dataclasses import dataclass,replace
from crafting.finishing import Finisher,ExactProtection,vest_actions,UNITS
from crafting.adaptive import Action
from crafting.engine import Operation,Affix,Engine,UnknownWeights
from crafting.case_studies import observed
from crafting.economics import PriceBook
from crafting.quality import set_observed_armour_quality
from crafting.stats import StatRequirement
from crafting.planner import Goal
from pathlib import Path

@dataclass(frozen=True)
class State:
    name:str
    affixes:tuple=()
class Target:
    def reached(self,s):return s.name=='goal'
class Tiny:
    def validate(self,s):return s
    def exact(self,s,op):
        if op.kind=='unknown':raise UnknownWeights('missing estimate')
        if op.kind=='risky':return {State('goal',s.affixes):.9,State('bad'): .1}
        if op.kind=='first':return {State('good',s.affixes):.5,State('bad',s.affixes):.5}
        return {State('goal',s.affixes):1.}

def actions(s):
    if s.name=='start':return (Action('first',Operation('first'),2),)
    if s.name=='good':return (Action('second',Operation('second'),3),)
    return ()
class Finishing(unittest.TestCase):
    def test_budget_and_adaptation(self):
        f=Finisher(Tiny(),Target(),actions)
        self.assertEqual(f.optimize(State('start'),4,2)['best']['action'],'stop')
        r=f.optimize(State('start'),5,2)
        self.assertEqual(r['best']['success_probability'],.5)
        self.assertEqual(r['best']['expected_spend'],3.5)
        self.assertEqual(r['next_decisions']['second']['probability'],.5)
        self.assertEqual(r['next_decisions']['stop']['probability'],.5)
    def test_strict_protection(self):
        mod=Affix('x',rolls=(('x',5),));p=ExactProtection((mod,))
        self.assertTrue(p.reached(State('x',(replace(mod,fractured=True),))))
        self.assertFalse(p.reached(State('x',(replace(mod,rolls=()),))))
        f=Finisher(Tiny(),Target(),lambda s:(Action('risky',Operation('risky'),1),),[p])
        r=f.optimize(State('start',(mod,)),1,1)
        self.assertEqual(r['best']['action'],'stop');self.assertIn(('risky','protected modifier at risk'),r['blocked'])
    def test_terminal_value_stop(self):
        # Success reward is not enough to compensate for loss of salvage + spend.
        values={'start':10,'good':8,'bad':9,'goal':12}
        f=Finisher(Tiny(),Target(),actions,terminal_value=lambda s:values[s.name])
        r=f.optimize(State('start'),5,2);self.assertEqual(r['best']['action'],'stop')
        self.assertEqual(r['best']['expected_net_value'],10)
        values['goal']=30
        r=f.optimize(State('start'),5,2);self.assertEqual(r['best']['action'],'first')
        self.assertEqual(r['best']['expected_net_value'],16)
    def test_unknown_not_optimum(self):
        f=Finisher(Tiny(),Target(),lambda s:(Action('unknown',Operation('unknown'),1),))
        r=f.optimize(State('start'),1,1)
        self.assertFalse(r['complete_for_proposed_actions']);self.assertTrue(r['unknown'])
    def test_cap(self):
        f=Finisher(Tiny(),Target(),actions,state_cap=1)
        with self.assertRaises(OverflowError):f.optimize(State('start'),5,2)
    def test_vest_dynamic_marks(self):
        c,i=observed('body_armours');e=Engine(c)
        i=e.essence(set_observed_armour_quality(e,i,20),'Greater Essence of Ruin')
        protect=(ExactProtection(i.affixes),)
        data=Path(__file__).parent/'data';book=PriceBook(data/'prices_cow_2026-12-26.json');old=PriceBook(data/'prices_cow_2026-12-25.json')
        factory=vest_actions(e,book,old,protect)
        s=e.add(e.add(i,Affix('LocalIncreasedEvasionRating11')),Affix('AttackerTakesDamage4'))
        self.assertFalse(any('exalt' in a.label for a in factory(s)))
        self.assertEqual(len([a for a in factory(s) if a.op.kind=='reforge']),4)
        good=next(a for a in factory(s) if a.label=='Incurable Hide: AttackerTakesDamage4')
        d=e.exact(s,good.op);self.assertTrue(all(protect[0].reached(t) for t in d))
        self.assertTrue(all(any(x.fractured for x in t.affixes) for t in d))
        self.assertTrue(all(not any(a.op.kind=='reforge' for a in factory(t)) for t in d))
        g=Goal((StatRequirement(e,'local_evasion',2000),))
        r=Finisher(e,g,factory,protect).optimize(s,5000,1)
        self.assertGreater(r['best']['success_probability'],0)
        self.assertLessEqual(r['best']['expected_spend'],5000)
    def test_request(self):
        from crafting.finish_request import run_finish_request
        result=run_finish_request(Path(__file__).parent/'data'/'example_finish_request.json')
        self.assertAlmostEqual(result['result']['best']['success_probability'],4/13)
        self.assertEqual(result['result']['best']['action'],'greater hide: AttackerTakesDamage4')
        self.assertEqual(result['result']['best']['expected_spend'],3280)
    def test_request_quoted_stop(self):
        from crafting.finish_request import run_finish_request
        import tempfile,json
        data=Path(__file__).parent/'data';request=json.loads((data/'example_finish_request.json').read_text())
        request['price_book']=str((data/request['price_book']).resolve())
        def quote(p):return {'price':p,'source':'synthetic test','observed_at':'not market data'}
        request['terminal_quotes']={'target':quote(1.1),'fallback':quote(1.)}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'q.json';p.write_text(json.dumps(request));r=run_finish_request(p)['result']
            self.assertEqual(r['best']['action'],'stop')
            request['terminal_quotes']['target']=quote(5.)
            p.write_text(json.dumps(request));r=run_finish_request(p)['result']
            self.assertEqual(r['best']['action'],'greater hide: AttackerTakesDamage4')
    def test_cost_rounding(self):
        from crafting.finish_request import units,ROUND_FLOOR,ROUND_CEILING
        self.assertEqual(units(.01111,ROUND_FLOOR),111)
        self.assertEqual(units(.01111,ROUND_CEILING),112)
if __name__=='__main__':unittest.main()
