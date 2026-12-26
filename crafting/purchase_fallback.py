"""One owned item, one comparable finished offer, optional craft then buy on failure.
No reliance on sale proceeds for budget and no automatic trade. Prices integer units.
"""
from math import isfinite
from .finishing import Finisher


def break_even_gap(cost,probability):
    if not isfinite(cost) or cost<0 or not isfinite(probability) or not 0<=probability<=1+1e-9:raise ValueError('invalid cost/probability')
    return cost/probability if probability>0 else None


def compare_buy_fallback(engine,goal,start,finished,offer_price,actions,liquidation,budget,horizon,protect=(),purchase_requirements=(),state_cap=100000):
    """Minimize expected net additional currency to end with target (craft or buy).
    Quote for finished item must satisfy the goal and explicit purchase requirements.
    Reserve full offer price upfront on all failure branches (conservative: no resale
    financing). liquidation is net quote for a *failed* intermediate state, in units.
    Returned expected costs conditional on offered item and resale actually available.
    """
    if any(type(x)!=int or x<0 for x in (budget,horizon,offer_price)) or offer_price==0:raise ValueError('invalid budget/horizon/offer price')
    engine.validate(start);engine.validate(finished)
    if not all(r.reached(start) for r in protect):raise ValueError('protected modifier missing')
    if not goal.reached(finished) or not all(r.reached(finished) for r in purchase_requirements):raise ValueError('finished offer fails comparable requirements')
    if goal.reached(start):return {'status':'already meets target','expected_net_cost':0,'probability_purchase':0.,'expected_gross_spend':0.}
    if budget<offer_price:return {'status':'cannot reserve finished purchase; use probability-only craft search','required_reserve':offer_price}
    def sale(s):
        q=liquidation(s)
        if not isfinite(q) or q<0:raise ValueError('invalid liquidation quote')
        return q
    def terminal(s):return offer_price if goal.reached(s) else sale(s)
    f=Finisher(engine,goal,actions,protect,terminal,state_cap)
    r=f.optimize(start,budget-offer_price,horizon)
    def row(x):
        p=x['success_probability'];gross=x['expected_spend']+(1-p)*offer_price
        return {**x,'probability_purchase':1-p,'expected_gross_spend':gross,
                'expected_failed_sale':x['expected_terminal_value']-p*offer_price,
                'expected_net_completion_cost':offer_price-x['expected_net_value']}
    best=row(r['best']);direct=offer_price-sale(start)
    return {'status':'comparison','best':best,'direct_purchase_net_cost':direct,'expected_saving_vs_buy_now':direct-best['expected_net_completion_cost'],
            'reserved_for_purchase':offer_price,'craft_budget':budget-offer_price,'gross_budget':budget,
            'alternatives':[row(x) for x in r['alternatives']], 'search':r,
            'scope':'one attempt then buy if failure; finished price and sale quotes assumed available; no resale financing, no repeated purchase or risk-free guarantee of trade execution'}
