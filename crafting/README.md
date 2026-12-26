# Craft optimizer (planned)
Same repository, separate Python module. Assistant-operated, no frontend.
The build optimizer supplies desired affixes, minimum tiers, budget, attributes and resistances.
The craft planner returns ranked legal sequences, cost distribution (mean, median, P90), chance of reaching each acceptable target, salvage/restart branches and price inputs.
Do not conflate an unverified recipe with a valid operation.

## Requirements
- Versioned PoE2 affix pool with item bases, ilvl, tags, weights, prefix/suffix groups, tiers, mod exclusions.
- Source/evidence per operation, league/patch, applicability, and transitions. Include normal and tiered currency, essences, omens, fractures, desecration/abyss, activity currencies, runeforging, recombination where applicable, catalysts and corruption.
- Explicit state: base, ilvl, rarity, prefix/suffix occupancy, fractures, locks, special mods, quality, sockets, corrupted/sanctified.
- Exact weighted enumeration for tractable steps; seeded simulation for large trees. Missing weights/unknown mechanics must be flagged, not imputed silently.
- User-supplied exchange/trade quotes with timestamp; sensitivity if missing. Compare buy vs craft and include failed attempts.
- First vertical slice: craft rings for attribute/resistance/flat cold targets and feed candidate ring into build audit. No automatic market transactions.

Status: design only. No craft recipes or transition rules implemented yet.
