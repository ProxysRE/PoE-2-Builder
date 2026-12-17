import unittest,json
from pathlib import Path
import gear_model as g
import combat_model as c
import tree_plan as tp
ROOT=Path(__file__).parent
LOADS=json.loads((ROOT/'gear_loadouts.json').read_text())
COMBAT=json.loads((ROOT/'combat_scenarios_DEV0.4.json').read_text())
class GearTests(unittest.TestCase):
 def test_all_nine_loadouts(self):
  self.assertEqual(len(LOADS),9)
  for q in LOADS:
   self.assertEqual(len(q['items']),9)
   self.assertFalse(any(q['attribute_deficit'].values()))
   self.assertFalse(any(q['stats']['resistance_deficit'].values()))
   self.assertEqual(len(q['attribute_choice_by_node_id']),sum(q['attribute_allocation'].values()))
 def test_mod_legal(self):
  for q in LOADS:
   for item in q['items'].values():
    mods=item['mods'];self.assertLessEqual(len(mods),q['stage']['mod_cap'])
    self.assertEqual(len({m['group'] for m in mods}),len(mods))
    for k in ('Prefix','Suffix'):self.assertLessEqual(sum(m['type']==k for m in mods),3)
    for m in mods:
     self.assertTrue(g.eligible(m,g.B[item['base']]),(item['base'],m['id']))
     self.assertLessEqual(m['level'],item['ilvl'])
 def test_local_recovery_not_pulse(self):
  for q in COMBAT:
   if 'timing' in q:
    t=q['timing'];self.assertGreater(t['throw_cdr_pct'],t['pulse_cdr_pct'])
    self.assertAlmostEqual(t['pulse_seconds'],2.5/(1+t['pulse_cdr_pct']/100))
 def test_penetration_floor(self):
  self.assertEqual(c.res_mult(50,90),1)
  self.assertEqual(c.res_mult(10,90,20),1.1)
 def test_mana_efficiency(self):
  for q in COMBAT:
   if q['profile']=='amazon_crossbow':
    m=q['damage']['mana_alternatives'];self.assertLess(m[1]['mana_per_second'],m[0]['mana_per_second'])
    self.assertLess(m[1]['regen_only_deficit_s'],m[0]['regen_only_deficit_s'])
 def test_defence_penalty(self):
  p=tp.PROFILES['trap_fire']
  self.assertEqual(tp.features({'name':'test','stats':['25% reduced [Armour], [Evasion] and [EnergyShield|Energy Shield]'],'attribute':False},p)['es'],-25)
 def test_conversion_no_old_type_arbitrary_bonus(self):
  self.assertEqual(g.stats(['Adds 12 to 20 Physical Damage to Attacks'])['added_physical'],16)
if __name__=='__main__':unittest.main()
