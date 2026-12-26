import unittest,random
from crafting.engine import Catalog,Engine,WeightProfile,Operation,Affix,InvalidOperation,UnknownWeights
from crafting.flux import observed_flux
from crafting.abyss import reveal_pool,reveal_chance
from crafting.planner import Goal,Requirement
from crafting.purchase import example,Offer,compare_offers

class Dev04(unittest.TestCase):
    def setUp(self):
        self.c=Catalog(); self.e=Engine(self.c,WeightProfile(1000))
    def item(self,*ids,ilvl=82):
        return self.c.make("Sapphire Ring",ilvl,"rare",tuple(Affix(k) if isinstance(k,str) else k for k in ids))
    def test_flux_one(self):
        s=self.item("FireResist8","LightningResist7","AddedColdDamage8")
        op=Operation("flux",force="Chilling Flux")
        d=self.e.exact(s,op)
        self.assertEqual(len(d),2); self.assertAlmostEqual(sum(d.values()),1)
        self.assertTrue(all(len(x.affixes)==3 and d[x]==.5 for x in d))
        self.assertEqual({a.id for x in d for a in x.affixes if a.id.startswith("ColdResist")},{"ColdResist7","ColdResist8"})
        self.assertIn(self.e.draw(s,op,random.Random(1)),d)
    def test_flux_existing(self):
        with self.assertRaises(InvalidOperation):
            self.e.exact(self.item("FireResist8","ColdResist8"),Operation("flux",force="Chilling Flux"))
    def test_flux_fracture(self):
        s=self.item(Affix("FireResist8",fractured=True),"LightningResist7","AllResistances5")
        t=next(iter(self.e.exact(s,Operation("flux",force="Chilling Flux"))))
        self.assertIn(Affix("FireResist8",fractured=True),t.affixes)
        self.assertIn(Affix("ColdResist7"),t.affixes)
        self.assertIn(Affix("AllResistances5"),t.affixes)
    def test_flux_void(self):
        s=self.item("FireResist8")
        with self.assertRaises(UnknownWeights): self.e.exact(s,Operation("flux",force="Void Flux"))
        t=observed_flux(self.e,s,"Void Flux","FireResist8","ChaosResist6")
        self.assertEqual(t.affixes,(Affix("ChaosResist6"),))
    def test_abyss_faction(self):
        s=self.item("AddedColdDamage8","FireResist6")
        pool=reveal_pool(self.e,s,"suffix","Ancient Collarbone","Omen of the Blackblooded")
        self.assertTrue(all("Kurgal" in k for k in pool))
        k="AbyssModArmourJewelleryKurgalSuffixColdChaosResistance"
        self.assertIn(k,pool)
        g=Goal((Requirement(frozenset({k})),))
        weights={x:1 for x in pool}
        with self.assertRaises(UnknownWeights):reveal_chance(self.e,s,g,"suffix","Ancient Collarbone",None,"Omen of the Blackblooded")
        v=reveal_chance(self.e,s,g,"suffix","Ancient Collarbone",weights,"Omen of the Blackblooded",reroll=True)
        self.assertAlmostEqual(v["chance"],min(3,len(pool))/len(pool))
        self.assertAlmostEqual(v["chance_with_echoes"],1-(1-v["chance"])**2)
        q=reveal_chance(self.e,s,g,"suffix","Ancient Collarbone",weights,"Omen of the Blackblooded",rule="iid")
        self.assertAlmostEqual(q["chance"],1-(1-1/len(pool))**3)
    def test_abyss_level(self):
        with self.assertRaises(InvalidOperation):reveal_pool(self.e,self.item("AddedColdDamage8"),"suffix","Gnawed Collarbone")
        with self.assertRaises(UnknownWeights):reveal_pool(self.e,self.item("AddedColdDamage8"),"suffix","Altered Collarbone")
    def test_abyss_no_open_side(self):
        s=self.item("AddedColdDamage8","FireResist6","Dexterity8","LifeRegeneration1")
        with self.assertRaises(InvalidOperation):reveal_pool(self.e,s,"suffix","Ancient Collarbone")
    def test_purchase(self):
        x=example(); r=x["ranked"][0]
        self.assertEqual(x["best"],"magic cold + allres")
        self.assertEqual(r["net_cost_per_success"],15.)
        self.assertEqual(r["max_base_price_vs_finished"],22.)
        self.assertEqual(x["frontier"],["magic cold + allres"])
        self.assertEqual(len(x["ranked"]),4)
    def test_provenance(self):
        s=self.item("AddedColdDamage8")
        with self.assertRaises(ValueError):compare_offers(self.e,Goal(()),[Offer("x",s,1.,"","")],(),1)
    def test_request(self):
        from crafting.request import run_request
        from pathlib import Path
        x=run_request(Path(__file__).parent/"data"/"example_purchase_request.json")
        self.assertEqual(x["best"],"blue candidate")
        self.assertEqual(x["snapshot"],"2026-12-26")
        self.assertEqual(x["ranked"][0]["net_cost_per_success"],15.)
    def test_mass_and_echoes_without_omen(self):
        s=self.item("AddedColdDamage8","FireResist6")
        pool=reveal_pool(self.e,s,"suffix","Ancient Collarbone")
        k="AbyssModArmourJewelleryKurgalSuffixColdChaosResistance"
        g=Goal((Requirement(frozenset({k})),))
        v=reveal_chance(self.e,s,g,"suffix","Ancient Collarbone",{k:1. for k in pool},reroll=True)
        self.assertAlmostEqual(v["chance"],3/len(pool))
        self.assertAlmostEqual(v["chance_with_echoes"],1-(1-v["chance"])**2)
    def test_quantity(self):
        from crafting.economics import PriceBook
        from pathlib import Path
        p=PriceBook(Path(__file__).parent/"data"/"prices_cow_2026-12-25.json")
        with self.assertRaises(ValueError):p.cost([("Chaos Orb",-1)])
