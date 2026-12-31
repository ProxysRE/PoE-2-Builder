import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from crafting.availability import (status,require_verified,CurrencyUnavailable,
                                   CURRENT_LEAGUE,LEGACY,check_action_omens)
from crafting.engine import Catalog,Engine,Operation,Affix,WeightProfile,InvalidOperation,UnknownWeights
from crafting.economics import PriceBook
from crafting.corruption import Target,distribution,socket_comparison
from crafting.request import run_request
from crafting.finish_request import run_finish_request

DATA=Path(__file__).parent/'data'
class AvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.c=Catalog()
        self.e=Engine(self.c,WeightProfile(1000))
        self.i=self.c.make('Amethyst Ring',82,'rare',(Affix('ColdDamagePercent6'),Affix('ChaosResist6')))

    def test_legacy_restriction(self):
        for name in LEGACY:
            self.assertEqual(status(name)['status'],'blocked')
            self.assertEqual(status(name,'Standard')['status'],'standard_only')
            self.assertEqual(status(name,'HC Conquerors of Wraeclast')['status'],'blocked')
            with self.assertRaises(CurrencyUnavailable):require_verified(name)
        self.assertEqual(status(' omen OF homogenising exaltation  ')['status'],'blocked')

    def test_unknown_not_available_and_evidence(self):
        self.assertEqual(status('invented currency')['status'],'unverified')
        self.assertEqual(status('Omen of Catalysing Exaltation')['status'],'observed_available')
        self.assertEqual(status('Perfect Exalted Orb')['status'],'observed_available')
        self.assertEqual(status('Perfect Exalted Orb','Standard')['status'],'unverified')
        with self.assertRaises(CurrencyUnavailable):require_verified('invented currency')

    def test_price_override_not_bypass(self):
        b=PriceBook(DATA/'prices_cow_2026-12-26.json',overrides={'Omen of Corruption':0.01})
        with self.assertRaises(CurrencyUnavailable):b.price('Omen of Corruption')
        with self.assertRaises(CurrencyUnavailable):b.cost([('Omen of Corruption',1)])

    def test_exact_draw_reject_legacy_and_unknown_effect(self):
        for calc in (lambda op:self.e.exact(self.i,op),lambda op:self.e.draw(self.i,op,random.Random(1))):
            with self.assertRaisesRegex(InvalidOperation,'Standard-only'):calc(Operation('exalt',omens=('Omen of Homogenising Exaltation',)))
            with self.assertRaises(UnknownWeights):calc(Operation('exalt',omens=('Omen of Catalysing Exaltation',)))
        with self.assertRaises(UnknownWeights):
            Engine(self.c,WeightProfile(1000),league='Standard').exact(self.i,Operation('exalt',omens=('Omen of Homogenising Exaltation',)))

    def test_material_omen_must_match_model(self):
        with self.assertRaisesRegex(ValueError,'not encoded'):
            check_action_omens(Operation('exalt'),['Omen of Catalysing Exaltation'])
        check_action_omens(Operation('exalt',side='prefix'),['Omen of Sinistral Exaltation'])

    def test_corruption_legacy(self):
        t=Target('two-hand-swords','unique',82,2)
        with self.assertRaisesRegex(InvalidOperation,'Standard-only'):distribution(t,omen=True,assume_categories=True)
        self.assertEqual(distribution(t,omen=True,assume_categories=True,league='Standard')['extra_socket'],1/3)
        r=socket_comparison(t,5,.05,1,{'no_change':3,'unique_reroll':2,'enchant':4,'extra_socket':0})
        self.assertIn('omen_unavailable',r);self.assertNotIn('omen',r)

    def test_requests_reject_before_search(self):
        for filename,func in (('example_purchase_request.json',run_request),('example_finish_request.json',run_finish_request)):
            d=json.loads((DATA/filename).read_text());d['price_book']=str(DATA/d['price_book'])
            d['actions'][0]['currencies']=['Omen of Homogenising Exaltation']
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/'r.json';p.write_text(json.dumps(d))
                with self.assertRaisesRegex(CurrencyUnavailable,'Standard-only'):func(p)
