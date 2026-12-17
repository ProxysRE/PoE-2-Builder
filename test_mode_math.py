import unittest
from mode_math import read_data, evaluate, spell_hit, weapon_rate_proxy
class TestModeMath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.rows=read_data()
    def test_oil_modes_remain_separate(self):
        base=evaluate(self.rows["OilBarragePlayer"],1,20)
        empowered=evaluate(self.rows["OilBarragePlayer"],3,20)
        self.assertEqual(base["fields"]["baseMultiplier"],2.81)
        self.assertEqual(empowered["fields"]["baseMultiplier"],3.12)
        self.assertNotIn("cannot_gain_power_charges_during_skill",base["stats"])
        self.assertEqual(empowered["stats"]["cannot_gain_power_charges_during_skill"],1)
    def test_constants_sum_and_zero(self):
        a=evaluate(self.rows["LightningArrowPlayer"],1,20)
        b=evaluate(self.rows["LightningArrowPlayer"],2,20)
        self.assertEqual(a["stats"]["active_skill_base_physical_damage_%_to_convert_to_lightning"],80)
        self.assertEqual(b["stats"]["active_skill_base_physical_damage_%_to_convert_to_lightning"],100)
        self.assertEqual(b["stats"]["lightning_arrow_maximum_number_of_extra_targets"],0)
    def test_cooldown_and_units(self):
        a=evaluate(self.rows["BrinerotArcingLightningPlayer"],1,20)
        self.assertAlmostEqual(a["fields"]["cooldown"],.15)
        self.assertEqual(a["fields"]["baseMultiplier"],1.87)
    def test_quality_truncated(self):
        a=evaluate(self.rows["OilBarragePlayer"],1,20,20)
        self.assertEqual(a["stats"]["skill_base_oil_exposure_-_to_total_elemental_resistance"],35)
    def test_support(self):
        a=evaluate(self.rows["SupportRageforgedPlayerTwo"],1,1)
        self.assertEqual(a["stats"]["support_rageforged_enraged_damage_+%_final"],35)
        self.assertEqual(a["stats"]["rage_skip_consume_chance_%"],30)
    def test_attack_rate(self):
        a=evaluate(self.rows["OilBarragePlayer"],3,20)
        self.assertAlmostEqual(weapon_rate_proxy(a),3)
    def test_invalid_level(self):
        with self.assertRaises(ValueError):evaluate(self.rows["SupportRageforgedPlayerTwo"],1,20)
    def test_number_of_modes(self):
        self.assertEqual(sum(len(x["modes"]) for x in self.rows.values()),2094)
if __name__=="__main__":unittest.main()
