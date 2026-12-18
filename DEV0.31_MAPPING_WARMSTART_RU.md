# DEV0.31 — зачистка пачек, перенос клинков и единый профиль Spirit
18.12.2026. Сохраняем пользовательские веса 60/20/60/25/25, 150–160 Spirit не штрафуется как дефицит. Все числа — результаты моделирования, не реальные замеры T15, не PoB, не доказанная цена.

## Метод
Отдельная многотаргетная модель. 8 пачек по 12 целей, 1 редкий противник в каждой четвертой (8x HP), часть magic (1.75x HP), условные normal HP 12k/36k, окна между пачками 1.2/3.5s, геометрия, вероятностные попадания/соседство, ограниченные ресурсы, максимальный бой с пачкой 25s. Неизвестны фактические HP, плотность/распределение, скорость перемещения, реальные map mods, мобов в одной карте и skill AoE coverage. KPM означает kills/min в наших условных пачках, НЕ напрямую сравнивать с предыдущими моделями зачистки (арбалет/медведь/лук).
- Blade Vortex: 65% slower disintegration on normal/magic -> 0.35 условных единиц износа за удар, редкие и босс 1, 50 max, 30s без новых клинков -> исчезновение. Число контактов за оборот и диапазон геометрии сценарные. Создание клинков с corpse только если нечего извлекать из живых; не считаем corpse-blades Poison-enhanced, пока не проверено. Извлечение spectral вызывает локальные взрывы. 
- Herald of Plague переносит только активные обычные яды, каждому яду один подходящий сосед, lineage не попадает повторно в ранее затронутую цель; не переносит Necrotic Poison, обновление полной длительности — допущение. 
- Herald of Blood в Strike benchmark: Midnight Dirk ambush даёт bleed, учитываем накопленный Blood Loss и взрыв, без автоматического наложения bleed каждым ударом. Viper Strike/Ancestral Call approximated, навыки/поддержки не оптимизированы; Assassin ещё не сравнивался полноценно.
- Whispers: 0.8s use, 6s cooldown, 10s link quality, 25% chaos damage -> life loss другим linked targets, 10% less per target capped 50%, без рекурсии и без self-copy; 59% gain-as chaos for empowered attacks (приближенно), power counts approximate, поддержка channelling/длительность эффекта на blade не подтверждены. 
- Ward finite, remnants on kills, pickup instant and cap 600 approximated (overflow not granted). 100 floor for protection; actual intake damage not modeled.
- Warm boss: переносим только реально оставшиеся blades с остатком durability и age, mana, Ward, Rage, minions и cooldowns. Новый босс чистый: нет старых ядов, Impale, Wither и linked; 31s без создания новых клинков => 0 blades. Переход/подготовка входит в отдельный расход времени. Нет бесплатного переключения loadout: сравнение warm только у профилей с both automation. Cold matched seed/opener (knives), gems 20, no preset Rage. 
- В одном наборе 150/180 Spirit проверены альтернативные резервирования, не добавлены бесплатные защитные ауры. Blasphemy nominal 60, manifests/swarm/herald/remnants по 30. 
- Поправили ошибку теста модели self-copy Whispers: источник исключён из linked others, результаты пересчитаны.

## Источники
https://poe2db.tw/us/Blade_Vortex
https://poe2db.tw/us/Herald_of_Plague
https://poe2db.tw/us/Herald_of_Blood
https://poe2db.tw/us/Midnight_Dirk
https://poe2db.tw/us/Spreading_Ailments
https://poe2db.tw/us/Necrotic_Poison
https://poe2db.tw/us/Whispers_of_the_Damned
https://poe2db.tw/us/Monster_Power
https://poe2db.tw/us/Plague_Bearer (не моделируется в этой версии)

## Результаты
Mapping 128 profiles*4 +32 holdouts*8 +8 warm*8*(map + warm + cold) =960 runs.
Harvest 24*8*(map+boss)=384.
Hybrid 24*8 map +12*8*(map+warm boss)=384.
Итого 1728 финальных моделирований (без дублей корректировки).
Тесты: 305 unittest, 9 новых.

Mapping holdout (с Whispers, среднее KPM по 8 сценариям): auto BV 123.64, Herald+Manifestations+Swarm+Remnants 128.68, Swarm+Herald 126.35, Viper Strike+Herald of Plague/Blood 88.92. Все разрешили пачки в модельных time caps; разброс ~62-187 KPM; это не итоговое сравнение способностей зачистки. Отдельно в screen Whispers повышал среднюю эффективность auto 110->117.9, herald 118.4->125.6, strike 70.4->86.1 KPM; эффект gain-as требует верификации.
Warm start full automation: 1s transit, optimistic 8 carried / 56 hit budget; cold 5s 35.2k, warm 5s 176k; 15s 311k ->414k; 30s 416k ->483k. Conservative (no simultaneous spectral enhancement and no arm extra, low manifest rate) ~7.5 blades/41 budget; 5s 25k ->78k, 15s 206k ->250k, 30s 291k ->321k. 5s transit optimistic 159k/398k/486k; 15s 127k/356k/433k; 31s 36k/306k/423k (0 blades, slight player resources difference). Not comparable to 5s Fubgun directly without geometry assumptions.
Harvest corpse 0.6/1.5/3s: quantity grows to ~10/19/27, but poison-enhanced quality not guaranteed; after counting prep time, 1.5/3s generally lose short-window DPS. In conservative 1s travel +0.6s harvest improves adjusted 5s from 96k to 107k, but long-window damage decreases. No blanket recommendation to stop after each pack; optional brief final preparation, when viable.

Same continuous loadout comparison, independent seeds:
| Profile | Spirit nominal | mean KPM | Ward after map |
|---|---:|---:|---:|
| auto: Swarm, Manifestations, Blasphemy/Repulsion, Remnants | 150 | 124.3 | 555 |
| autoherald: replace Remnants with Herald of Plague | 150 | 130.9 | 201 |
| all: auto + Herald | 180 | 129.8 | 563 |
1s transit, 30s boss optimistic 476/484/489k; conservative 324/329/341k. Other seed/geometry ranges, no price equivalence. Without Remnants the 150 Spirit version often arrives with low Ward (129–151 in central holdout vs ~580–590), so cannot treat increased clear as free; 180 Spirit potentially buys both effects if reasonable gear. No forced choice at this stage.

## Next
- Optimize actual dual weapon set passives and first 5–15s boss payoff; Cinquedea/Amanamu, Plague Bearer, manual ramp with stronger impales; confirm exact support compatibility and affix prices. 
- Validate other ascendancy paths including Assassin and Whispers channelling mechanics. 
- Actual complete budget gear/evasion/ES/life and sustained input damage model; runic ward is shared protective resource, not a pure mana pool.
- Compare Fubgun on same multi-enemy scenario (not older unrelated KPM), evaluate score across all 5 categories only then.
