# DEV0.33 — Belmund generator, cold ramp, cap and rune
## Mechanics and assumptions
- Belmund base 23–69 (mean46),1.4 APS; 250% phys roll, Q20 -> mean193.2, 270.48 nominal pDPS. Local five Impales on hit. Generator hands independently deterministic alternating per attempted hand-specific hit: Viper Strike/Bite hit both, EK projectiles distributed between hands. No local Impale from spectral EK (does not hit); no free local modifier on serpent; extract always on rare Cin+Parrying pair. Scope: unique is not tested in permanent same pair or map clear. Belmund heal not credited, no unique critical advantage credited (crit model remains unresolved). Local stack hypotheses 5 replace, 5+inherent add, off. Local chance/extraction on non-impaling hits remains inherited (no new claims).
- EK base 12 projectiles at level 20 *1.35 dual =16, corrected from 20 modelled before; no support socket allocated for extra projectiles. Existing WB approximation unused by selected policies. Both hands actual raw damage, harmonic APS, no extra crit. 
- Identical rare pair as control: mid Cinquedea+Parrying with 89 shared +24 each tree, extra Cin=1 conditional, conservative spectral/Arm interaction as DEV0.32. Lower/higher pDPS are affix scenarios not actual prices. Finite Ward, previous poison mechanics. Cold no preload. Rotation tested thresholds 3,5,8, blade target 8,14,24, curse 0/3/6s, bite-first, knives, conversion-priority, frontload. Selection training only; independent holdouts. No full curse or free preload.
- Matched comparison scales nominal raw throughput both sets to 608.2465 individually while keeping hand ratio and speed. Not equal item cost. Prior Fubgun 20 326/347/371k, 26 469/462/461k for 5/15/30s. Dagger level20 all.
- One shared rare Cinquedea of Amanamu dagger suffix +25 Impale cap, within 20–30 range. 3rd suffix after AS and prospective Essence skill level. Not present in double unique gen set; cap active in extract set. No simulated price/defense loss. 
- Rune opportunity: one socket each, both greater iron (+18% local phys) vs one extraction on Cin (+30% surpassing) and iron on other. Only one extraction rune, no bonded extra effects. Aggregate surpassing chance as inherited model assumption; unconfirmed if all sources apply to BV. No sockets corruption/free phys rune. 
- Essence of Battle +2 all attack skills on one-handed melee weapons confirmed; possibility +4 from two rare daggers with separately allocated suffixes, not yet simulated with accurate mana and gem levels. +melee not assumed on BV. 
## Simulations and result
2508 ramp runs +816 cap +864 rune =4188 final runs. unittest 318 (8 new).
Conservative holdout (1200–1211), mid gear, snapshot creator stats:
|gen|5s|15s|30s|first blade|overflow|
|rare legacy|37.2k|361.7k|542.6k|2.02s|0.9|
|rare frontload/6s curse delay|56.1k|360.5k|540.8k|1.23s|1.25|
|one Belmund legacy|34.2k|333.6k|458.3k|2.12s|74.8|
|two Belmund legacy|30.5k|250.2k|355.7k|2.20s|175.5|
Best rare frontload delayed curse improves 5s but not durable damage. In matched throughput sample 5/15/30 rare legacy 25/249/373k, rare frontload 38/248/372k, one Belmund frontload 36/246/348k, two best bite delay6 34/202/274k. No burst parity with Fubgun. Sensitivity rare conservative selection 22–42k/217–363k/356–548k as contact, swap and geometry vary. One 22–42/206–321/285–457, two 21–39/198–282/252–339. Neither 5+1 nor off local interaction rescues mid one/two in central scenario. Distinct pDPS, unique crit and sustain not included; not universal verdict.
Amanamu cap on one shared rare cut one-Belmund overflow 59.88->4.38 but DPS unchanged 456.46k (same policy, seeds, enough group count regardless of overflow). Two uniques cannot benefit while generating; rare overflow negligible. Do not spend precious suffix purely for this interaction in current route. 
Independent rune seeds 1600–1611, rare frontload+6s delay, conservative:
|gear|no runes|2 iron|extract+iron|
|entry|315–333k|341–360k|356–376k|
|mid|509–536k|541–569k|579–610k|
|high|692–730k|730–770k|747–787k|
Mid 5s 45/47–48/52–53k, 15s 329–336/349–357/366–375k. Compared same single socket allocation, extraction rune modest improvement (~7% vs two iron in mid frontload, less in high), not proven live. 
## Sources
https://poe2db.tw/us/Belmunds_Bane
https://mobalytics.gg/poe-2/database/weapons/belmunds-bane
https://exiledata.com/items/dagger/belmund-s-bane
https://poe2db.tw/us/Vipers_Bite
https://poe2db.tw/Ethereal_Knives
https://poe2db.tw/us/Impale
https://vaal.tools/mods/dagger/
https://poe2db.tw/us/Rune
https://poe2db.tw/us/Perfect_Essence_of_Battle
https://poe2db.tw/us/Blade_Vortex
https://poe2db.tw/Necrotic_Poison
## Next
Do not optimize only cold ramp. Test +2/+4 levels with accurate mana costs and suffix opportunity cost, rare vs unique on same price, map run with gear and specialized tree; investigate alternative burst payoff separate skill (Maligaro shooter or separate strong Poison) and independent EHP/ward under incoming damage. Need live geometry/stack checks and real market. No game-client results yet; no final score.
