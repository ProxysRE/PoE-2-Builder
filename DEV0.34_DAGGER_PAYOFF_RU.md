# DEV0.34 — separate boss payoff and gem levels with finite mana
## Changes and constraints
- New payoff simulator with distinct policies: BV, Maligaro shooter, shooter once then BV, direct Viper Strike extraction, shooter once then direct. Same rare mid Cin+Parrying pair, one iron rune and one extraction rune; 89+24+24 tree from DEV0.32. No live support compatibility claim for full setup. No extra unique or weapon required. No free priming. 30s pure cold boss, 600 mana initial/cap, Ward finite.
- Impale adds stored damage to extracting hit, physical or chaos depending on spectral. Prevent double counting: direct physical component and physical stored damage share armour mitigation, spectral explosion is separate 60% chaos; normal poison eruption separate 20% phys with Festering Wounds 8s (1.0.0B). Black Venom area poison/Neurotoxin tooltip inconsistent, tested separately as a sensitivity (no new poison by default). Direct extracted damage contribution to poison tested 0, 0.5, 1, not verified in client. No extra scaling to stored direct hit; only possible poison magnitude contribution at application. Viper Strike quality and Deadly II: 2.2*1.5*2 magnitude, .7 hit multiplier, .7 dual-wield multiplier; no Swift Affliction bonus for poison. Direct hit Excision, global arm extra, Cin +1 and surpassing chance as assumptions (no claim precise stacking on either hand). Existing conservative shared supports/generic damage and orbit approximations retained; direct strike/bite/serpent hand-specific raw. Virulent Burst only one paid .6s shroud proxy and bounded 7 melee uses in optional ambush sensitivity; trigger one per landed hand, secondary overlap unverified, no permanent priming. No crit investment or chance model.
- Generator corrected Q20: EK 12+3 projectiles, 35% more while dual wield, 100% more Impale magnitude times quality 50% more (3x). DEV0.33 omitted the quality modifier; its correction to 12 projectile base was not Q20-correct. WB 20+5, same dual +35%, 200% more Impale magnitude times quality 100% more (6x); independent overlap 0.2/0.35/0.5; no extra Darkness projectiles. Neither projectile is guaranteed to hit boss with every knife. Main default .35. 
- Jagged Edge: Q20, level20, 30 spirit replaces previous 30 spirit Remnants, no kill recovery assumed in cold boss. Up to 21 shards, 3.5 average additional phys for melee per shard, lifetime 12s including Q20; stack cap enforced; no extra direct damage to BV or projectile skills. Adds to strike and bite, not separately to their projectiles/nova/serpent. Exact shard availability/refresh unverified. 
- Gem levels 20/22/24: Perfect Essence of Battle real dagger suffix +2 attack skills. One or two essence suffixes; no free other suffix bonuses assumed. Actual level costs from pinned level data, Viper's Bite cost from PoE2DB table (63/73/85), support cost factors inherited explicit proxies. For Maligaro's Extraction granted level fixed20 unless tested independently with level scaling. Skill cost 31.5 -> 42.43/s level20->24 before modifiers. Mana recovery effective 40-160/s, not a measured character. Resource accounting exact for model actions, actual support efficiencies uncertain. No claim cost/market equality.
## Results
2828 payoff screen/hold/uncertainty runs +1920 generator/Jagged +1728 fixed link hypothesis +504 recovery curve =6980 final simulations. 325 unittest passed (7 new). 
Central generator holdout, mid gear, lv24, link1 (conditional), 160 recovery, 2200–2211:
| policy | DPS5 | DPS15 | DPS30 |
|---|---:|---:|---:|
| shoot (EK) |53k|274k|372k|
| hybrid (EK) |60k|545k|745k|
| vortex (WB) |68k|614k|803k|
| direct (WB) |83k|641k|972k|
Direct with link0 different selected policy EK ~285k L24; fixed WB policy at independent 2400–2411 link0/.5/1: 200/582/965k with same raw/mana/rotation; 5s 30/48/66k. Vortex fixed WB same conditions 699/744/789k. 
Matching 608.2465 nominal weapon throughput (NOT equal price): direct WB L24 link1 660k 30s, 43.6k 5s, 432k 15s; vortex WB link0 L24 467k/33.7k/336k; direct L20 link1 551k/36k/361k, vortex L20 link0 402k/28.5k/289k. Fubgun 20 326/347/371k, 26 469/462/461k. Both dagger routes remain far behind reference early burst.
Same fixed policy independent 2500–2511 mid gear, L24 full link, mana recovery 40/60/80/100/120/140/160:
direct DPS30:335/570/889/976/976/976/976k; blocked actions 143/89/29/0/0/0/0. At160 ~3185 cost in 30s (~106/s).
BV DPS30:333/497/611/753/820/820/820k; blocked 123/85/54/27/1/0/0. At160 ~3812 cost in 30s (~127/s).
For direct at level20 vs24 806->965k (20% improvement) with link1, same seed; fixed BV link0 602->699k (~16% increase). Level24/160 and no budget price reality. Two +2 suffixes worthwhile pending trade and sustain.
Direct WB vs EK with Jagged off/on in separate seed comparison: EK602/652k, WB925/959k. One optional Jagged buff gives modest extra with WB, not required. Spirit 150 possible by replacing Remnants, loss of recovery may harm mapping; 180 permits both if affordable. 
## Sources
https://poe2db.tw/us/Maligaros_Extraction
https://poe2db.tw/us/Viper_Strike
https://poe2db.tw/us/Vipers_Bite
https://poe2db.tw/us/Ethereal_Knives
https://poe2db.tw/us/Whirling_Blades
https://poe2db.tw/us/Poison
https://poe2db.tw/us/Impale
https://poe2db.tw/us/Infiltrator
https://poe2db.tw/us/Spectral_Impale
https://poe2db.tw/us/Jagged_Edge
https://poe2db.tw/us/Perfect_Essence_of_Battle
https://poe2db.tw/Festering_Wounds
https://poe2db.tw/Deadly_Poison_II
https://www.reddit.com/r/pathofexile2builds/comments/1yltn4s/imo_the_best_way_to_play_daggers_update_flayrs_10/
https://mobalytics.gg/poe-2/builds/path-of-evening-poison-dagger-infiltrator
## Next
Do not claim 1m live or final strongest. Need in-game verification of unscalable stored damage contribution to poison on same mob with/without Impale, exact additional extraction and geometry, actual mana recovery sources, gear costs/attributes and defenses. Continue on new direct WB hit/poison focused tree and supports, compare mapping with shared build. User prioritizes boss/clear 60 each; still no valid total weighted score. 
