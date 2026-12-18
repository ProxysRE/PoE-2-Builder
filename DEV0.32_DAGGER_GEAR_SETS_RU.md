# DEV0.32: rare physical daggers and weapon set passives
## Method
15 connected layouts, 113 active passives each, 89/101/113 common and 24/12/0 disjoint specialization points. Only exact parsed stats, no keystones, no attr planning. Greedy search is not exhaustive; duplicate routes possible. Set1 knives/strike/bite, set2 extraction. Same weapon pair locked both sets. 0.15s swaps. Raw blade damage stored on creation; poison stats tested as creator vs current set (neither is confirmed); poison cap current, cap loss removes weakest excess Impales. Direct hits use active set. Existing approximation remains: generic damage scales raw, physical per-hand average, no exact individual hand alternation, no additional crit model. Minion Impale and support interactions remain DEV0.30 assumptions. 30s fresh boss, level 20; conservative: no Arm extra, no simultaneous spectral+poison enhancement, manifest rate 0.4; optimistic: Arm extra, combined enhancement, rate 1.0; both with finite Ward/47 cost, 100 floor. No actual boss life or T15 calibration.

Phys rare scenarios (RePoE mod table, 20% quality multiplicative, no runes): entry +122% phys, +12.5–22 flat, +15% AS; mid +144.5% phys, +20–35 flat, +49.5% hybrid phys, +21% AS; high +162% phys, +26–44.5 flat, +69.5% hybrid phys, +24% AS. Tier ranges are item affix scenarios, not measured market availability. Cinquedea base 15–45,1.75 APS; Parrying Dagger 14–49,1.8 APS. Pair mean raw, harmonic attack rate; Parrying name used as a high base comparator only, no parry action. Cinquedea extraction addition in set2 separately tested as 0/1/2, not verified stacking. No assumed +melee levels to Blade Vortex (no Melee tag).

## Tests and results
1128 screen/gear simulations + 2304 independent gear holdouts + 576 matched-throughput runs = 4008. 310 unittest passed.
113 common control, base raw 152.06 x 2 APS: 276k conservative; 413k optimistic on 650–661 seeds.
89-extract-extract: 311–326k conservative; 466–492k optimistic. Gen: inc308 speed50 impale54 poison173 duration129; extract: inc443 speed18 impale24 poison171 duration109. Both cap +2 poison, extra extract95%. Note defense stat sum66/96 vs 111 control; not EHP.
101-extract-gen: 297–314k conservative; 417–443k optimistic, defense stat126/96.
At matched nominal raw throughput 608.25 (seed 950–965), 89 common route:
| Additional extraction | conservative DPS30 | optimistic DPS30 |
|---|---|---|
|0|324–341k|478–505k|
|1|385–406k|568–600k|
|2|436–460k|666–705k|
With +1 conservative DPS5 29.6–29.8k, DPS15 249–256k. Fubgun DEV0.28 371k L20 /461k L26 typical DPS30, 326k/469k 5s. No victory at burst.
Mid affix scenario (per hand ~430–453 pDPS, combined 860–906, ~1.4–1.5x benchmark input, not equal price):
| 89 common, mixed pair | conservative DPS30 | optimistic DPS30 |
|---|---|---|
|2 Parrying bases, +0|459–482k|706–745k|
|1 Cinquedea + 1 Parrying, +1|555–585k|801–848k|
|2 Cinquedea, +1|537–565k|792–838k|
|2 Cinquedea, +2|600–632k|880–930k|
Entry mixed +1, snapshot 325k conservative /470k optimistic; mid 555/801k; high 728/1033k. Mixed base is safer if double Cin doesn't stack. High 30s DPS not evidence of affordability. Even mid mixed only 40.6k DPS5 conservative, 365k DPS15. Need fix ramp or play from carried blades. 
Next: exact live test for dual base, snapshot, Belmund's Bane generator with 5 Impales per hit, exact +level affixes, real market and EHP. Mapping of new gear/sets not tested; no final five-metric score.
## Sources
https://poe2db.tw/us/Impale
https://poe2db.tw/us/Daggers
https://poe2db.tw/us/Blade_Vortex
https://www.poe2wiki.net/wiki/Weapon
Pinned dev12_weapon_mods.json, tree_meta.json/index.json.
