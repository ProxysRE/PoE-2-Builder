import unittest
from candidate_scenarios import pulse_rate,dart_pulses,gas_rate,siphon_rate
class ScenarioTests(unittest.TestCase):
    def test_spear(self):
        self.assertAlmostEqual(pulse_rate(1,.38),.788256)
        self.assertAlmostEqual(pulse_rate(5,.78),5.08368)
    def test_early_uptime(self):
        self.assertAlmostEqual(pulse_rate(5,.38,early_fraction=.25,uptime=.8),pulse_rate(5,.38)*.64)
    def test_dart_charge_cap(self):
        r=dart_pulses(2.5,2.5,70,0,6)
        self.assertEqual(r["dart_activations"],6)
    def test_dart_recharge(self):
        r=dart_pulses(5,2.5,70,0,6)
        self.assertEqual(r["dart_activations"],12)
        r=dart_pulses(2,1,70,0,6)
        self.assertEqual(r["dart_activations"],9)
    def test_gas_no_overlap_assumed(self):
        self.assertLess(gas_rate(3,1,1.5,1.2),gas_rate(1,1,1.5,1.2))
    def test_gas_asc(self):
        self.assertAlmostEqual(gas_rate(1,1,1.5,1.2)/gas_rate(1,1,1.5,1.2,leave_no_trace=False),1.2)
    def test_siphon(self):
        self.assertAlmostEqual(siphon_rate(0,1,1),1.17)
        self.assertGreater(siphon_rate(.5,1,1),siphon_rate(.25,1,1))
if __name__=='__main__':unittest.main()
