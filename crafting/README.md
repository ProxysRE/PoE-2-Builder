# Craft optimizer DEV0.3 — Conquerors reforging and economics

Assistant-operated Python module in the same repository as the build optimizer.
No frontend and no automatic trade actions. Python 3.10+; standard library only.

Run from repository root:

```sh
python -m crafting catalog
python -m crafting demo --trials 10000
python -m crafting adaptive
python -m crafting market
python -m unittest discover -s crafting -p "test_*.py" -v
```

## Contents and provenance (2026-12-26)

- `data/rings.json`: RePoE ring bases (28 records incl. special bases), 230 explicit prefix/suffix records (203 natural tiers / 31 groups; 22 desecrated; 5 conqueror/bloodmark). Only released game-data bases; release flag is not an acquisition guarantee. Two-Stone Ring names require the exact base ID.
- `data/weights_rings.json`: independent community estimates matched to natural modifiers by tier level/stat shape. 201 non-null estimates, including inferred estimates; two cast-speed weights unknown. RePoE spawn weight 1 is eligibility, **not** actual odds. Lower elemental/chaos increased-damage ranges disagree between sources; RePoE ranges retained and matches flagged. Do not treat community weights as GGG-verified.
- `data/currency_index.json`: 227 candidate currency records and game descriptions; discovery catalog, not 227 implemented mechanics.
- `engine.py`: state, caps, mutually exclusive modifier groups, ilvl, floors, rarity, fracture protection, exact per-operation probability and seeded draws.
- `planner.py`: compare fixed policies with early rejection, restart costs, Wilson confidence intervals, approximate median/P90/budget success, exact short policy enumeration. Inputs are explicit prices and target tier IDs, not prices from trade.
- `data/guaranteed_rings.json`: 30 ring-compatible currency rules (23 magic upgrades and 7 rare replacements), 8 local special affix IDs, evidence URL per rule. Ordinary essence results alias identical natural stat/group tiers; special IDs are semantic, not raw client IDs.
- `adaptive.py`: finite-budget exact search over caller-selected actions, with adaptive decisions and optional hard protection of good affixes. Maximizes success chance for budget and horizon; ties favor lower expected spend. Explicit state cap and no dropped branches. No global optimum beyond input action list.
- `quality.py`: known final catalyst state, cap 20/40/45 (+20 with Breach essence), explicit-mod unrounded magnitude ranges and additive/multiplicative sensitivity for Sovereign Alloy stacking. No assumed number of catalysts per operation, no implicit scaling.
- `test_engine.py`, `test_dev02.py`, `test_dev03.py`: 44 deterministic regression tests (including DEV0.3).

## DEV0.3 changes and external tool research

- [POE2_HTC algorithm](https://github.com/Dboire9/POE2_HTC/blob/main/docs/ALGORITHM.md): finite state policy search, recovery, purchase alternatives, price/success frontier. We implemented our own finite-horizon repeat/restart economic solver rather than cloning its code/UI. For a given completion value, minimize expected net expense minus reward times success probability; bisect the reward to find the lowest conditional expected cost per success. Unlike the full MDP, search is horizon-limited and uses an explicit action list. Sale inputs must be valid and below base price to avoid profitable-failure arbitrage; no estimated resale prices are silently fabricated.
- [Craft of Exile weights](https://www.craftofexile.com/weightings): actual weights are inferred by testing legacy recombination, and trade sampling for non-recombinable bases. [Craft of Exile](https://www.craftofexile.com/?game=poe2) recommends exact calculation with independent mass simulation checks.
- [PoE2Craft](https://poe2craft.com/) and [PoE2Crafting guide](https://poe2crafting.com/guides/poe2-reforging-bench-forgemarks): modern Forgemark mechanics. [Public emulator](https://github.com/huythinh2507/poe2crafting) for feature coverage and validation concepts; no source code copied.
- [Patch 0.5.0](https://www.poe2wiki.net/wiki/Version_0.5.0): recombinator disabled; [updated guide](https://mobalytics.gg/poe-2/guides/crafting-expedition) confirms removal. No active recombination action in this league. Old calculator Vaal Works is historical, not a basis for a current recipe.
- [Minimum modifier level](https://poe2db.tw/Minimum_Modifier_Level): corrected tier floor: retain the highest eligible tier of a family when all its tiers are below floor, but reject operation when item level itself is below floor. Modifier type approximated by side/group. The patch confirms 44/70, 35/50; do not use old 55 minimum from another planner.
- [Crafted slot patch](https://poe2.top/patch-notes/detail/3932540/content-update-0.5.0-%25E2%2580%2594-path-of-exile-2-return-of-the-ancients): only one crafted modifier plus one desecrated. Reject new guaranteed crafting while a crafted modifier exists; player may remove it first. [Fractured modifier text](https://poe2db.tw/us/Fractured_Modifiers) excludes desecrated mods from fractures; require four fracturable modifiers. Special base magic cap now derives from base's prefix/suffix allowance.
- `forging.py`: apply several selected marks to normal modifiers in a single atomic bench reveal, same-side replacement, multiple fractures protected. [Forgemarks](https://poe2db.tw/us/Forgemarks), [1.0 guide](https://poe2crafting.com/guides/poe2-reforging-bench-forgemarks), [level constraints](https://exilenexus.com/poe2/forgemarks?view=marks). Vermilion Gold max ilvl64; Auric/Eternal minimum mod level 35/50; no marks on fractured items. Multi-mark order is explicit scenario; exact enumeration limited to 50k states, simulation for larger. Upgrading Sanguar Oil (formerly Crimson Silver) <=35, only if next tier permitted under modeled ilvl. Bloodvial of Rithva pool 5 from game data, probability unknown; observed result only. [Bloodvial](https://wikily.gg/path-of-exile-2/currency/bloodvial-of-rithva). Marking crafted/desecrated mods not modeled. Reforging has no separate unresolved-mark item state; no interaction between marking and reveal.
- `economics.py` and `data/prices_cow_2026-12-25.json`: 10 dated publicly retrieved softcore currency exchange quotes, no zero default for unpriced material; manual user overrides. Snapshot, not live API. Each quote source/time recorded; base and resale inputs not market quotes. Example 82-ilvl ring shows Vermilion unavailable, Auric 2.4 div for ~4.35% conditional chance and Eternal 5.14 div for ~6.10%; hypothetical 10-div base/0 or 8-div failed resale changes cheapest repeat strategy (Eternal vs Auric). Reforging locks failures so no reforge retry on same item.
- Conditional observed desecration now handles full items if actual randomly removed affix is explicitly supplied. Does not calculate reveal/removal probability.

## Operation coverage

| Operation | Status |
|---|---|
| Transmutation, Augmentation, Regal, Exalted, Chaos (normal/greater/perfect) | Modeled tier floors and eligible pool; assumed behavior where side selection unverified |
| Annul, directional annul/exalt/chaos | Modeled with appropriate omens (price input includes consumed omen); chaos direction controls removal |
| Omen of Greater Exaltation | Two sequential draws, ordinary independent omen use; no stacked omen assumption |
| Alchemy normal to rare | Four sequential draws; magic input not modeled |
| Fracturing Orb | Uniform selection among >=4 explicit mods, protects selected modifier in subsequent removal |
| Omen of Whittling | Corrected: Chaos Orb removes lowest modifier level and adds a new modifier; uniform ties assumed |
| Lesser/normal/greater ring essences | 23 named currencies. Fire, cold, lightning, chaos resistance, rarity, life, mana and attribute outcomes (Greater Body is not ring-compatible); multi-attribute odds require opt-in scenario |
| Perfect/Corrupted Essences & alloys | Mind, Hysteria, Breach, Abyss Mark, Runic, Swift and Sovereign: rare replacement, Crystallisation restrictions, full target side handling, existing group blocks, Breach fractured |
| Catalysts | Known final quality, cap and explicit range projection only |
| Desecration | Conditional on observed options only; Mark replaced on same side, mutually exclusive with desecrated mod; Omen of Light removal |
| Forgemarks | Normal/Greater/Perfect ring gold, conditional upgrading, multi-fracture; Bloodvial observed only |
| Recombination | Disabled in current league; not offered |
| Otherworldly/reveal odds, runeforging, fluxes, corrosion/corruption, other activity-specific currency | Further mechanics/probabilities needed; not proposed as executable recipes |

All generic removal weights and unforced prefix/suffix choice are model assumptions. The two explicit side models (weighted over all eligible tiers vs equal side split) and the missing weight scenarios (250/1000/2000) are sensitivity tests, not claims about the game. Default missing-weight policy refuses calculation. No guarantee of exact rolls within tier; dated currency snapshots and user-quoted salvage are now supported by the economic solver; no live trade integration, item import or build-score bridge yet. Adaptive bounded search is now available; full combinatorial search, automatic price updates, item price estimation and build integration remain pending. Normal essence aliases use natural item-tier levels for Whittling; true essence-specific item-level restrictions not established. Character required level is not treated as minimum item level. Multi-output essence probabilities are conditional on legal applications, not probability of an error/failed application; same-group exclusions and uniform removal are assumptions. Special stat keys in the new registry are semantic, not verified client keys. Exact within-tier rolls, catalyst consumption, combined quality/Sovereign formula and rounding need validation.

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

1. Verify remaining essence-specific item levels and attribute probability, abyss reveal tiers/weights, otherworldly outcomes, catalysts and other activity currency.
2. Expand adaptive/economic search with cross-base purchase comparison, conditional reveal, fluxes, fracturing and quantitative within-tier thresholds.
3. Expand dated exchange quotes into refreshable snapshots; item import and user trade prices; compare completed-item price with economic craft/restart risk.
4. Integration with the build audit: translate attribute/resistance/attack targets and score alternative rings; expand to amulets then armour and weapons.

The demo illustrates a target (T1/T2 flat cold attack damage, >=31% fire resist tier, >=12% all-elemental resist tier) and four candidate routes. Its currency costs are deliberately hypothetical, not a recommendation to craft or a current economic estimate.

## DEV0.2 source additions

- [Ring modifier table (special groups and ilvl)](https://poe2db.tw/us/Rings), [essence and alloy index](https://poe2db.tw/us/Essence).
- [Swift Alloy](https://poe2db.tw/us/Swift_Alloy), [Sovereign Alloy](https://poe2db.tw/us/Sovereign_Alloy), [Essence of the Breach](https://poe2db.tw/us/Essence_of_the_Breach).
- [Essence of the Abyss mechanics](https://www.poe2wiki.net/wiki/Essence_of_the_Abyss), [Mark](https://poe2db.tw/us/Mark_of_the_Abyssal_Lord).
- [Full target side for perfect essences](https://mobalytics.gg/poe-2/profile/lolcohol/guides/essence-guide-poe-2), [Crystallisation supports alloys in 1.0](https://vaal.tools/currency/1-0-preview/omen_of_dextral_crystallisation/).
- [Omen of Whittling](https://www.poe2wiki.net/wiki/Omen_of_Whittling), [Catalysts](https://poe2db.tw/us/Catalysts), [Quality](https://www.poe2wiki.net/wiki/Quality).

Historical DEV0.2 test example (before the tier-floor and crafting corrections; not current odds): with existing cold, fire resist and dexterity protected and a weak third suffix, the bounded search chooses Perfect Chaos + Whittling, then can add a suffix, repeat Whittling or stop based on actual outcome. Estimated success chance 3.936% with one operation or 8.327% with two, at hypothetical budgets 20/40 price units; expected added spend 20/28.192 units. These are conditional model results, not current prices or proven true odds.
