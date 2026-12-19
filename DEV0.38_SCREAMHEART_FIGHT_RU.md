# DEV0.38 — первый условный симулятор босса для Screamheart Maps
20.12.2026. Сохранённый Maps DEV0.37 без изменений. 18 сценариев * 180 seed = 3240 боёв 30 с. Time step <=25ms. Не Path of Building, не подтверждённый игровой DPS.

## Проверенные механики и источники
- Гайд: https://mobalytics.gg/poe-2/builds/screamhearts-shadow-daggers-build-guide — WB вне скрытности, накопление Impale, Shroud, Viper Strike. Повторять после извлечения.
- https://pathofmuffins.com/mechanics/impale — 30% физического premit hit, база 20 stacks, извлечение сильнейшего; способность накладывать исключает извлечение.
- https://pathofmuffins.com/mechanics/spectral-impale — stored добавляется как unscalable Chaos, отдельный взрыв 60% stored.
- https://pathofmuffins.com/mechanics/poison — 20% базы physical+chaos/с, 4 с; отдельный взрыв не считается ядом.
- https://pathofmuffins.com/passives/ascendancy/ascendancyshadow2notable1_ — spectral, Neurotoxin; https://pathofmuffins.com/mechanics/neurotoxin — debuff +20% chaos damage taken лишь после заполнения порога; иммунитет 12с после окончания.
- https://poe2db.tw/us/Maligaros_Perfection — +1 извлечение, выбор Grand Heist в экспорте не указан, центральный сценарий предполагает его.
- https://pathofmuffins.com/passives/shadow_impale5__ — Torturer's Thrill +4% impale magnitude per extraction last 8s max 40%.
- https://pathofmuffins.com/mechanics/darkness — 2% more per darkness, cap 30; https://poe2source.com/learn/poe2/items/gems/eclipse — во время Eclipse атаки учитывают максимальную тьму; длительность приближённо ускоряющийся расход, условие 100 Glory.
- Свойства камней из локального numeric_modes.jsonl и index.json. WB level26 111% damage, 25 проектов Q20 и 35% more while dual-wield, +200% more impale, +0.6s. VS level24 281%, два отдельных hits с 30% less, Viper 170% more poison с Q20 по mode table. Excision +1. Escalating Poison +1 cap/-20% duration, Deadly Poison II +100% more poison/-30% hit, Swift Affliction II +30% ailment/-10% duration. Grim Bargain +3 darkness/s after crit, 27% effective spent. Без трупов, без бесплатных флаконов, без урона Herald of Blood в изоляции.

## Результат (медианы, условные)
| Сценарий | 5s total | 10s total | 15s total | 30s total |
|---|---:|---:|---:|---:|
| Central | 33812 | 939731 | 2128229 | 5902430 |
| Low overlap | 13260 | 27889 | 837243 | 2042420 |
| High overlap | 390105 | 1778484 | 4048202 | 9474235 |
| Cinquedea pair | 42027 | 1537490 | 4070714 | 10320565 |
| Extraction doesn't contribute to poison | 33812 | 219603 | 457454 | 1162748 |
| Only first cycle | 33812 | 906485 | 917886 | 917886 |
| Close Combat II | 33812 | 954390 | 2154131 | 5967330 |
| Chaos Attunement | 33812 | 952609 | 2148527 | 5954915 |

Центр: первый VS после подготовки 5.86 с, p10–p90 4.75–5.86с; 30с ~197k DPS; peak poison ~407k/s; 85% mean total poison. 15s 142k avg; 10s 94k avg. 25% overlap of shots => ~7.5 successful hits per WB, max impales 25. Условное полное истощение флакона 400 маны, 5927 total spent, 4067 recovered from leech, zero wait; при 500 mana, 25 regen, 3% leech and no flask wait 2.85s median. Расчёт mana costs 254 WB, 76 VS по допущенным уровням. Не считать флакон/лич подтверждённым бюджетом персонажа.

## Неизвестные и дальнейшая работа
- Экспорт содержит 24/24 weapon-set passives, но полное отображение строк на graph ids ещё не готово. Поэтому +200% generator, +150% payoff, +100% impale, +150% poison, +40% APS и другие дерево/крит/cap/extraction — сценарные входы, не измеренные статы билда. Низкий/высокий tree сценарии дают кратный разрыв.
- Offhand1 «copy stats», Offhand2 без аффиксов: оба оружия моделируются с допущением копии; set1, set2, split сравниваются, не утверждается наличие таких конкретных предметов. Ring2, jewels, rune, actual level/quality не известны. Crit local vs global, overlapping shots, hit accuracy, base damage scaling, exact leech/cooldowns, stack cap per source, nova extraction/ambush, Deadly Poison behavior and Eclipse drain are approximations. Armour modeled as fixed reduction, no dynamic armour formula. No actual boss life, phases, stun/AI, dodge behavior, Blade Vortex boss path (not in guide's boss rotation), incidental shroud hits, bleed, BV mapping and clear. No verified runic ward choice or actual spirit capacity; assume Grim Bargain active. Unscalable extraction not scaled again by hit damage; model contribution to poison separately toggleable.
- 3,240 simulated fights, not 3,240 in-game tests; 8 unit tests verify code invariants only. Results JSON full assumptions and distribution.
- Next: decode passive IDs via 1.0 tree source; obtain real character/weapon stats or combat recording; count WB hits, observe VS extraction count and poison duration; verify mana. Then optimize generator weapons and first combo, then compare supports. No class/weapon change. Frozen original remains intact. Do not use in a direct Fubgun DPS comparison before calibration.
