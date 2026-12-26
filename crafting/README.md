# Craft optimizer DEV0.6 — Belts and base-specific armour pools

Assistant-operated Python module in the same repository as the build optimizer.
No frontend and no automatic trade actions. Python 3.10+; standard library only.

Run from repository root:

```sh
python -m crafting catalog
python -m crafting catalog --item-class amulets
python -m crafting ring-case
python -m crafting compare --request crafting/data/example_amulet_request.json
python -m crafting demo --trials 10000
python -m crafting adaptive
python -m crafting market
python -m crafting purchase
python -m crafting compare --request crafting/data/example_purchase_request.json
python -m unittest discover -s crafting -p "test_*.py" -v
```

## DEV0.6 (2026-12-26)

- Five equipment classes added. Each released raw base record is associated with its eligible modifier pool by first matching RePoE spawn tag; spawn eligibility is **not** a probability. Some raw base records are special variants / unique-exclusive, so catalog membership is not proof of trade availability or ordinary craftability.
- Belts: 20 base records, 169 eligible explicit mod records, 140 ordinary tiers with all community weight rows matched to game-data levels/ranges, 28 named guaranteed currency rules scoped to belts. Sources: [belt tier and essence table](https://poe2crafting.com/modifiers/belts), [RePoE](https://repoe-fork.github.io/poe2/). Essence of Insanity adds its modifier but actual corruption/enchantment outcome is not implemented. Multi-attribute and Abyss Mark odds require an explicit scenario. Ordinary charm slot rolls are not captured by the raw implicit list; do not infer charm capacity from this catalog.
- Body armours: 376 base records / 323 natural tiers, helmets 264 / 285, gloves 205 / 295, boots 197 / 250. Eight distinct pools per class. These classes support raw affix eligibility, constraints, ordinary currency, conditional desecration and forging; numeric weights not established, so default calculations **refuse** rather than assume uniform odds. Explicit missing_weight is only a sensitivity scenario. Special essence and alloy recipes not verified yet; not offered for armour.
- Local defence goals: `local_armour`, `local_evasion`, `local_es` use the base values plus local flat modifiers and local additive percentage including hybrid groups, with quality-zero unrounded bounds. Not final character-level defences or actual tooltip rounding. Armour quality/socket scaling and standard belt charm slot roll/quality support not yet implemented; no jewellery catalysts on belts or armour.
- Rib vs Collarbone class restrictions for conditional Abyss reveal, base-specific validation for named and Bloodforged modifiers and Sanguar Oil upgrade.
- Reproducible extraction: `python -m crafting.import_equipment BASES_JSON MODS_JSON crafting/data/source_belt_tiers.json crafting/data`. Armour JSON catalogs are stored as deterministic gzip/base64 text and decoded by the engine (standard library only). Raw base variant IDs are accepted; ambiguous names require their IDs.
- CLI: `python -m crafting catalog --item-class belts` (or body_armours, helmets, gloves, boots). JSON comparison requests support these classes and local defence goals. Regression suite: 76 tests passing.
- Next: verify per-armour-pool weight estimates and class-specific guaranteed currency applicability, quality and rune sockets; then weapon bases and affix pools, import/trade and build-score integration.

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

## DEV0.5 changes (2026-12-26)

- Class-scoped `Catalog("rings")` (default) or `Catalog("amulets")`; one shared engine, no mixing incompatible mod pools. 28 released amulet bases, 212 natural tiers (81 prefixes / 131 suffixes, 34 types / 30 mutually exclusive group sets), 31 named desecrated and 9 Bloodforged mods. Raw RePoE 1.0.1.2.2 [datamined data](https://repoe-fork.github.io/poe2/) and [community weights](https://poe2crafting.com/modifiers/amulets). 210 estimated weights; two unknown Cast Speed weights, source placeholder 1 rejected. Six spell-damage ranges disagree with the older table: match by type/level, retain the exact RePoE range and flag weight join. Source hash in dataset. Three Runemastered Veridical Chain variants are distinct IDs; ambiguous name is rejected. Lament/Portent/Absent base affix caps implemented; granted skill variant not modeled. No runeforging process, anoint or corruption-feature calculations yet.
- `import_jewellery.py`: reproducible offline raw-base/mod extractor and strict tier-table join. It checks every base's actual spawn-tag eligibility; refuses a class-wide pool if a base's pool differs. Raw spawn weight is eligibility only. Inputs: RePoE base_items.min.json, mods.min.json, and structured community rows (side, level, text, weight, family, tier). Example: `python -m crafting.import_jewellery bases.json mods.json rows.json crafting/data`. Source rows are numerical tier records, not a live feed.
- 31 amulet-compatible guaranteed currency rules; 24 magic-upgrade rules, 7 distinct rare-replacement currencies. Reuse shared attribute/resistance/life/mana rules, add Greater Essence of the Body, class-specific Perfect Essence of Enhancement, Perfect Essence of the Infinite, Hysteria life recoup and Runic Alloy percentage ward. No ring-specific Swift Alloy or Perfect Mind on amulets. See [amulet essence table](https://poe2crafting.com/modifiers/amulets), [Hysteria](https://poe2db.tw/us/Essence_of_Hysteria), [Runic Alloy](https://poe2db.tw/us/Runic_Alloy).
- Fixed minimum-modifier-level fallback and upgrading Forgemark family identity: separate mod type and shared exclusion group matter (e.g. all ordinary amulet skill level types mutually exclusive, but each has its own tier progression).
- `Affix.rolls` and `Item.implicit_rolls`: optional observed **raw pre-quality** values, validated against game-data ranges and preserved when an unrelated affix changes or a fracture is applied. New rolls remain unresolved intervals. Quality projection now respects observed raw explicit rolls (unrounded; implicit scaling still not modeled).
- `stats.py`: additive raw-stat ranges, known-roll exact values, aliases for individual resistances (includes all-elemental and dual-resistance), attributes (includes all attributes), life/mana/spirit, evasion/ES, melee skill levels, rarity and cold damage. `StatRequirement` works with all existing planners. Guaranteed means the entire possible tier range meets the requirement; possible means its upper bound reaches the target. Neither implies an exact probability of rolling a specific value. All calculations raw, before catalysts, percentage attribute scaling, final character multipliers/caps. Unknown effects and implicit skill grants require separate modeling.
- JSON request supports `item_class`, numeric `goal` entries such as `{"stat":"spirit","minimum":60,"mode":"guaranteed"}`, numerical protection, `other_gear` contributions and `character_targets` (subtract supplied additive contributions excluding candidate item), observed `rolls` and `implicit_rolls` dictionaries. Existing tier-ID goals and files remain compatible.
- User ring Brimstone Turn control (`python -m crafting ring-case`): ilvl82, Prismatic +8 all res, +38% cold, +27% chaos, +26 strength. Strength assumed crafted from Greater Infinite but not confirmed. Target raw +20 to each elemental resistance and preservation of other rolls: 1.937%, 3.922%, 5.614% on modeled directed normal/greater/perfect exalt respectively. Target +24 to each: modeled perfect suffix gives 0% guaranteed tier success and 2.807% possible tier success; exact within-tier chance unknown. No spending recommendation or item price quote.
- Amulet demo: illustrative +3 melee, >=100 life, >=60 spirit contribution, with 100 Spirit from other gear (hypothetical, not the current character export). Solar base with actual +13 implicit and 47–50 explicit spirit guarantees 60–63. If implicit is +10 it guarantees only 57, even if the same tier. With hypothetical base 12 div and Greater Body 3 div, 15 div guaranteed conditional on starting quote vs 25 div finished. A cheaper blue base with +10 spirit fails guarantee within this recipe horizon. This is a functional test, not market pricing.
- 68 regression tests (12 new). Next: belts, armor/weapon-specific affix and crafting rules; measured reveal odds / Otherworldly; quantitative character integration and actual quotes.

## DEV0.4 changes (2026-12-26)

- `purchase.py`: compare several independently quoted white, blue, rare and finished starts. A fixed recipe can be included for a cheap white start while adaptive search handles the other entries. Rank expected repeat cost per successful item and Pareto frontier against single-attempt success probability. Given a finished-item quote, calculate the maximum price for an adaptive start by maximizing completion value minus expected crafting expense. This ceiling assumes fixed failed resale, repurchasable equivalents and the listed actions/horizon. No automatic purchasing or market scraping. Hard protection filters unavailable starting states. Unknown weights/state limit are reported as unresolved, not as impossible.
- `request.py`, `data/example_purchase_request.json`: assistant-operated JSON input, explicit league/realm/unit, target tier sets, per-offer source and observation time, positive material counts, dated currency book or explicitly sourced price. Offers can include fracture flags, corruption and known quality. Fixed recipes have separate named prices and are not compared as globally optimized.
- `flux.py`: current 1.0 rules convert one randomly selected eligible natural elemental resistance to another, no duplicate target group, no alteration of fractured affixes. Ordinary elemental same-tier mapping only; equal selection among eligible mods is an assumption. If hybrid, crafted or unverified tier mapping is involved, do not claim exact odds. Void Flux observed result only (different chaos tier ladder). Integrated with exact/draw and both planners for supported operations. [1.0 published notes mirror](https://cadiro.app/patches/poe2-1-0-0-conquerors-of-wraeclast/), [updated guide](https://github.com/S-Borkowski/ExilePact2/blob/main/docs/crafting-helper/crafting-mechanics.md). Do not use the older all-resistance conversion text in 0.5 wiki.
- `abyss.py`: build an eligible reveal pool for a specified side and optionally an observed removal/Mark, ordinary + named mods, three bone types and three faction omens. Faction-only pool is a scenario based on faction omen descriptions, not an experimentally verified 1.0 draw algorithm. Caller supplies every eligible weight; exact conditional goal-hit probability under independent or distinct-id draws. Echoes scenario models an independent full redraw after a miss; reports reroll usage, not assumed currency consumption. No default real odds, no full-item removal probability, no automatic integration into economic planner yet. [Bone levels](https://poe2db.tw/Item_Rarity), [desecrations](https://poe2db.tw/us/Desecrated_Modifiers), [faction omen](https://www.poe2wiki.net/wiki/Omen_of_the_Liege), [Echoes](https://www.poe2wiki.net/wiki/Omen_of_Abyssal_Echoes). Altered Collarbone and its [16 otherworldly ring options](https://poe2db.tw/us/Altered_Collarbone) explicitly unresolved; need group/level/relative probability verification.
- Regression tests: 56 passing including 12 added DEV0.4 cases. Standard Python CLI checked.
- Demonstration (all item and action prices hypothetical, not market recommendations): white 1 div start fixed recipe ~7646.13 div per expected success; rare 6 div start ~201.09; magic 12 div start + guaranteed essence 3 div = 15 div; ready item 25 div. The maximum blue base price against that finished alternative is 22 div. Different recipe choices or real prices may change the result.
- Example Abyss sensitivity: for an 82-ilvl rare ring with flat cold/fire resist, conditional Kurgal suffix pool contains six options including cold+chaos resist. Equal weights, three draws: 42.13% with replacement or 50% distinct; independent Echoes retry: 66.51% or 75%. These are **hypothetical scenarios**, not measured odds, and omit the random side/removal and any actual price.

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
| Desecration | Observed choice and scenario reveal odds; Mark replaced on same side, Omen of Light removal; no exact actual weights or full-item removal probability |
| Resistance Fluxes | Single ordinary elemental conversion, no duplicate target, Void observed only |
| Forgemarks | Normal/Greater/Perfect ring gold, conditional upgrading, multi-fracture; Bloodvial observed only |
| Recombination | Disabled in current league; not offered |
| Otherworldly/reveal odds, runeforging, hybrid/Void flux mapping, corrosion/corruption, other activity-specific currency | Further mechanics/probabilities needed; not proposed as executable recipes |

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
2. Expand adaptive/economic search with quantitative within-tier thresholds, integrate scenario reveal into adaptive policy and support additional starting states.
3. Expand dated exchange quotes into refreshable snapshots; item import and automatic trade listing ingestion; extend the existing manual completed-item comparison.
4. Integration with the build audit: translate attribute/resistance/attack targets and score alternative rings; expand to amulets then armour and weapons.

The demo illustrates a target (T1/T2 flat cold attack damage, >=31% fire resist tier, >=12% all-elemental resist tier) and four candidate routes. Its currency costs are deliberately hypothetical, not a recommendation to craft or a current economic estimate.

## DEV0.2 source additions

- [Ring modifier table (special groups and ilvl)](https://poe2db.tw/us/Rings), [essence and alloy index](https://poe2db.tw/us/Essence).
- [Swift Alloy](https://poe2db.tw/us/Swift_Alloy), [Sovereign Alloy](https://poe2db.tw/us/Sovereign_Alloy), [Essence of the Breach](https://poe2db.tw/us/Essence_of_the_Breach).
- [Essence of the Abyss mechanics](https://www.poe2wiki.net/wiki/Essence_of_the_Abyss), [Mark](https://poe2db.tw/us/Mark_of_the_Abyssal_Lord).
- [Full target side for perfect essences](https://mobalytics.gg/poe-2/profile/lolcohol/guides/essence-guide-poe-2), [Crystallisation supports alloys in 1.0](https://vaal.tools/currency/1-0-preview/omen_of_dextral_crystallisation/).
- [Omen of Whittling](https://www.poe2wiki.net/wiki/Omen_of_Whittling), [Catalysts](https://poe2db.tw/us/Catalysts), [Quality](https://www.poe2wiki.net/wiki/Quality).

Historical DEV0.2 test example (before the tier-floor and crafting corrections; not current odds): with existing cold, fire resist and dexterity protected and a weak third suffix, the bounded search chooses Perfect Chaos + Whittling, then can add a suffix, repeat Whittling or stop based on actual outcome. Estimated success chance 3.936% with one operation or 8.327% with two, at hypothetical budgets 20/40 price units; expected added spend 20/28.192 units. These are conditional model results, not current prices or proven true odds.
