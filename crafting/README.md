# Craft optimizer DEV0.1 — ring vertical slice

Assistant-operated Python module in the same repository as the build optimizer.
No frontend and no automatic trade actions. Python 3.10+; standard library only.

Run from repository root:

```sh
python -m crafting catalog
python -m crafting demo --trials 10000
python -m unittest crafting.test_engine -v
```

## Contents and provenance (2026-12-26)

- `data/rings.json`: RePoE ring bases (28 records incl. special bases), 230 explicit prefix/suffix records (203 natural tiers / 31 groups; 22 desecrated; 5 conqueror/bloodmark). Only released game-data bases; release flag is not an acquisition guarantee. Two-Stone Ring names require the exact base ID.
- `data/weights_rings.json`: independent community estimates matched to natural modifiers by tier level/stat shape. 201 non-null estimates, including inferred estimates; two cast-speed weights unknown. RePoE spawn weight 1 is eligibility, **not** actual odds. Lower elemental/chaos increased-damage ranges disagree between sources; RePoE ranges retained and matches flagged. Do not treat community weights as GGG-verified.
- `data/currency_index.json`: 227 candidate currency records and game descriptions; discovery catalog, not 227 implemented mechanics.
- `engine.py`: state, caps, mutually exclusive modifier groups, ilvl, floors, rarity, fracture protection, exact per-operation probability and seeded draws.
- `planner.py`: compare fixed policies with early rejection, restart costs, Wilson confidence intervals, approximate median/P90/budget success, exact short policy enumeration. Inputs are explicit prices and target tier IDs, not prices from trade.
- `test_engine.py`: deterministic regression tests.

## Operation coverage

| Operation | Status |
|---|---|
| Transmutation, Augmentation, Regal, Exalted, Chaos (normal/greater/perfect) | Modeled tier floors and eligible pool; assumed behavior where side selection unverified |
| Annul, directional annul/exalt/chaos | Modeled with appropriate omens (price input includes consumed omen); chaos direction controls removal |
| Omen of Greater Exaltation | Two sequential draws, ordinary independent omen use; no stacked omen assumption |
| Alchemy normal to rare | Four sequential draws; magic input not modeled |
| Fracturing Orb | Uniform selection among >=4 explicit mods, protects selected modifier in subsequent removal |
| Omen of Whittling | Lowest modifier level, uniform ties assumed |
| Normal/Greater Essence of Insulation | Two checked ring outcomes, magic -> rare; conservative required-level floor (not verified as actual essence ilvl restriction) |
| Desecration | Only conditional on known observed offered IDs; no invented reveal weights; Omen of Light removal |
| Other essences, perfect/corrupted essences, otherworldly reveal, catalysts and quality effects, recombination, runeforging, corrosion/corruption, activity-specific currency | Catalogued where present; further mechanics/probabilities needed; not proposed as executable recipes |

All generic removal weights and unforced prefix/suffix choice are model assumptions. The two explicit side models (weighted over all eligible tiers vs equal side split) and the missing weight scenarios (250/1000/2000) are sensitivity tests, not claims about the game. Default missing-weight policy refuses calculation. No guarantee of exact rolls within tier; no sale/salvage, current prices, item import or build-score bridge yet. No exhaustive route search yet: caller supplies candidate policies.

## Data / mechanics sources

- [RePoE PoE2 game data](https://github.com/repoe-fork/poe2/tree/master/data), mods blob d083ec77dce477758c4a23162573b0789b75cdb5.
- [Community ring modifier weights](https://poe2crafting.com/modifiers/rings).
- [Craft of Exile](https://www.craftofexile.com/) — independent crafting methodology; true weights not published.
- [PoE2DB Greater Essence of Insulation](https://poe2db.tw/us/Greater_Essence_of_Insulation).
- [PoE2DB Essence of Insulation](https://poe2db.tw/us/Essence_of_Insulation).
- [PoE2 Wiki Dextral Erasure](https://www.poe2wiki.net/wiki/Omen_of_Dextral_Erasure), [Dextral Annulment](https://www.poe2wiki.net/wiki/Omen_of_Dextral_Annulment).
- [PoE2 Wiki crafting currency](https://www.poe2wiki.net/wiki/Currency).
- [PoE2DB](https://poe2db.tw/us/) and game-data descriptions for activity currencies.

## Next milestones

1. Verified full ring essence matrix, perfect essence rules, activity/special currencies, and item-level/slot edge cases.
2. Conditional reveal, reroll, recombination and fracturing strategies with branching, salvage, dynamic policy search and bounded state expansion. Catalyst/quality and actual within-tier thresholds.
3. Dated exchange and trade quotes; price sensitivity; compare completed-item price with economic craft/restart risk.
4. Integration with the build audit: translate attribute/resistance/attack targets and score alternative rings; expand to amulets then armour and weapons.

The demo illustrates a target (T1/T2 flat cold attack damage, >=31% fire resist tier, >=12% all-elemental resist tier) and four candidate routes. Its currency costs are deliberately hypothetical, not a recommendation to craft or a current economic estimate.
