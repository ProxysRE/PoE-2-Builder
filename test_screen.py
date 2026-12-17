import unittest
from screen import expression_matches, compatible, weighted_score, load

class TestTypes(unittest.TestCase):
    def test_or_remaining_stack(self):
        self.assertTrue(expression_matches(["Spell","Attack"], {"Attack"}))
    def test_explicit_and(self):
        self.assertFalse(expression_matches(["Attack","Hit","AND"], {"Attack"}))
        self.assertTrue(expression_matches(["Attack","Hit","AND"], {"Attack","Hit"}))
    def test_not(self):
        self.assertTrue(expression_matches(["Attack","Minion","NOT","AND"], {"Attack"}))
        self.assertFalse(expression_matches(["Attack","Minion","NOT","AND"], {"Attack","Minion"}))
    def test_gems(self):
        index=load(); byid={s["id"]:s for s in index["skills"]}
        self.assertTrue(compatible(byid["LightningArrowPlayer"],byid["SupportRapidAttacksPlayer"]))
        self.assertFalse(compatible(byid["LightningArrowPlayer"],byid["SupportAbidingHexPlayer"]))
        self.assertTrue(compatible(byid["LightningArrowPlayer"],byid["SupportRageforgedPlayerTwo"]))
    def test_weights(self):
        self.assertAlmostEqual(weighted_score(dict(boss=1,clear=1,availability=0,comfort=0,defence=0)),120/190)
    def test_crosswalk(self):
        index=load(); ids={s["id"] for s in index["skills"]}
        self.assertTrue(all(g["effect"] in ids for g in index["gems"]))
        self.assertEqual(len(index["asc"]),27)

if __name__=="__main__": unittest.main()
