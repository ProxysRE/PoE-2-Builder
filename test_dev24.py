import unittest,json
from dev24_sword_tree import *
from dev24_tree_combat import TreeConfig,TreeSim,config

class TreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans=json.loads((ROOT/"sword_trees_DEV0.24.json").read_text())
    def test_all_class_starts(self):
        self.assertEqual({p["class_"] for p in self.plans},set(CLASSES))
    def test_all_connectivity_budgets_features(self):
        for p in self.plans:
            start,nodes,g=class_tree(p["class_"]);common=set(p["common"])
            self.assertEqual(start,p["start"])
            self.assertEqual(len(common),len(p["common"]))
            fs={k:parse_node(v) for k,v in nodes.items()}
            self.assertEqual(dict(summed(fs,common)),p["common_features"])
            for s in p["sets"]:
                ids=s["ids"]
                self.assertEqual(len(ids),len(set(ids)))
                self.assertFalse(common&set(ids))
                self.assertLessEqual(len(ids),p["specific"])
                self.assertEqual(len(common)+len(ids),p["total"])
                self.assertTrue(validate(g,start,common|set(ids)))
                self.assertEqual(dict(summed(fs,common|set(ids))),s["features"])
                self.assertEqual(s["allocation_ids"],[nodes[k]["allocation_id"] for k in ids])
                self.assertEqual(s["features"]["cap"],1)
            self.assertEqual(len(p["sets"]),3 if p["layout"]=="master" else 2)
    def test_1h_dual(self):
        n={"stats":["12% increased Damage with Swords","8% increased Attack Speed while Dual Wielding","40% increased Damage with Two Handed Weapons","30% increased Critical Damage Bonus with One Handed Melee Weapons"]}
        self.assertEqual(parse_node(n),Counter({"inc":12.,"speed":8.,"crit_bonus":30.}))
    def test_conditional_not_unconditional(self):
        n={"stats":["35% increased Damage if you've consumed a Frenzy Charge in the past 8 seconds","40% increased Critical Damage Bonus against Enemies with Fully Broken Armour","30% increased Attack Damage against Bleeding Enemies"]}
        f=parse_node(n)
        self.assertEqual(f["inc"],0);self.assertEqual(f["frenzy_inc"],35)
        self.assertEqual(f["broken_crit"],40);self.assertEqual(f["bleed_inc"],30)
    def test_cost_efficiency_division(self):
        c=TreeConfig(tree={"eff":50,"channel_eff":25},evis_links=("efficiency",))
        self.assertAlmostEqual(c.cost("evis",85),85*.6/1.5)
        self.assertAlmostEqual(c.cost("cyclone",49.28),49.28/1.75)
    def test_rage_no_free_uptime(self):
        c=TreeConfig(tree={"rage_on_hit":5},base_crit=0,weapon_crit=0,gear_inc_damage=0,source="none")
        s=TreeSim(c,0);s.contact_hit(0,100,"test");self.assertEqual(s.rage,0)
        s.last_spent=s.t;s.contact_hit(0,100,"test");self.assertEqual(s.rage,5)
        s.contact_hit(0,100,"test");self.assertEqual(s.rage,5)
        s.advance(.5);s.contact_hit(0,100,"test");self.assertEqual(s.rage,10)
    def test_shared_cap_and_charge_ledger(self):
        for p in self.plans:
            c=config(p,"boss",250,9000,0,30)
            self.assertEqual(c.cap,4)
            self.assertEqual(c.tree.get("cap"),c.aux_tree.get("cap"))
            from dataclasses import replace
            z=TreeSim(replace(c,duration=15),0).run()
            self.assertEqual(z["gained"],z["spent"]+z["expired"]+z["wasted"]+z["remaining"])
    def test_tree_stat_conditional_damage(self):
        c=TreeConfig(tree={"inc":100,"frenzy_inc":50},weapon_crit=0,gear_inc_damage=0,source="none")
        s=TreeSim(c,0);s.contact_hit(0,100,"test");self.assertAlmostEqual(s.dmg,200)
        s.last_consumed=s.t;s.contact_hit(0,100,"test");self.assertAlmostEqual(s.dmg,450)
if __name__=="__main__":unittest.main()
