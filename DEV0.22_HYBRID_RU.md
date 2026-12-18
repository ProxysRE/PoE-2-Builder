# DEV0.22 — синергия Eviscerate, Gladiator's Prowess, Cyclone и поддержек

## Что сделано
DEV0.21 не учитывал защиту врагов и не моделировал конкуренцию навыков
за одни и те же Frenzy. DEV0.22 использует единый конечный симулятор:
два редких одноручных меча (100 физического урона/рука, 2 APS),
Greentusk как вспомогательный набор (условный выход 3 зарядов за Engage,
обе смены по 0.2с), 120с, мана 600 и recovery 30–60/с, ограничение
пяти поддержек/умение, условная броня врага 0/3000/9000. Обычная пачка
8 целей, здоровье 1100 или 2200, до трёх целей в радиусе, переход 0.65с.
Ни один параметр карты/босса не претендует на реальные T15 значения.

Проверено 312 основных конфигураций, 64 sensitivity по числу попаданий,
переполнению Wind Blades и источнику Frenzy. По 6 seed (2256 прогонов).
Дополнительно 80 парных конфигураций, каждая с боссом и картой на
одном loadout, 8 seed (1280 прогонов). Итого 3536 симуляций.
236 автоматических тестов, 13 новых. Все пройдены.

## Источники и поддержка
- https://poe2skills.com/support/eroding-sands — Eroding Sands 820 брони
  за попадание диском на уровне 20. Модель предполагает этот уровень.
- https://poe2db.tw/us/Armour_Break — 15с полностью сломанной брони,
  +25% increased получаемого физического урона от попаданий;
  обычные монстры получают x3 break. Не применяется к DoT.
- https://mobalytics.gg/poe-2/guides/lenek-how-armour-works-defence-guide
  — непроверенная в клиенте формула A/(A+10H), потолок 90%.
- https://poe2k.com/db/gems/supports/wind-blades — один клинок за hit,
  120% cost; https://poe2db.tw/us/Physical_Damage — 20% исходного
  физического попадания, максимум 10, автоактивация через 2с.
  Поведение на капе (замещать старый или пропускать) варьируется.
- https://poe2db.tw/us/Rending_Dash — немедленная активация с 375% more
  stored damage на уровне 20, 92 mana, CD 4.1 с до качества.
  Не моделируем culling, Blood Loss payoff, бонусные заряды от
  непрямых убийств и потенциальные дополнительные контакты.
- https://poe2k.com/db/gems/supports/sandstorm — +30% extra lightning
  для дисков; в модели 30% elemental resistance, не пытаться
  интерпретировать как реальный шанс Shock.
- https://poe2k.com/db/gems/supports/brutality-ii — в 1.0 30% damage
  as extra physical, 50% less elemental, cost x1.2. Для чистого
  физического профиля x1.3, с Sandstorm отдельное приближение.
- https://poe2k.com/db/gems/supports/efficiency-ii — 40% less cost.
- https://poe2k.com/db/gems/supports/perpetual-charge — 25% chance
  сохранять каждый заряд при расходовании, cost x1.3.
- https://poe2k.com/db/gems/supports/heightened-charges — 25% шанс
  двойной выгоды, cost x1.15.
- https://poe2k.com/db/gems/supports/rapid-attacks-ii — +20% increased
  attack speed (в модели других increased APS нет).
- https://poe2k.com/db/gems/supports/bloodlust — 30% more melee physical
  по bleeding target; не даёт самому накладывать bleeding.
- https://poe2db.tw/us/Weapon_Sets — два набора, допустима фиксация
  умений и Spirit на набор; здесь второй слот целиком заряжающий,
  не существует третьего слота под бесплатные мечи для зачистки.
- https://poe2k.com/db/gems/supports/rigwalds-ferocity — отдельный
  кандидат на будущую оптимизацию второй DPS специализации; lineage
  (нельзя дублировать), в текущем расчёте нет.

## Сравнение на одной экипировке, 8 seeds

60 mana/s, coverage 100%, overlap 85%, броня 3000, HP обычной цели 1100.

| Босс | Карта | DPS по боссу | Убийств/мин | Смены/мин на карте |
|---|---|---:|---:|---:|
| Eviscerate | Eviscerate | 3646.92 | 179.0 | 42.875 |
| Gladiator→Evis | Gladiator→Evis | 8262.84 | 142.875 | 45.6875 |
| Eviscerate | Cyclone | 3646.92 | 127.375 | 8.75 |
| Gladiator→Evis | Cyclone | 8262.84 | 127.375 | 8.75 |
| Gladiator→Cyclone→Evis | Cyclone | 6502.95 | 127.375 | 8.75 |

Для брони 9000 и HP 2200, прочие параметры те же:
- Evis/Evis — 2076.84 DPS, 55.125 убийств/мин.
- Gladiator→Evis / Gladiator→Evis — 8113.05, 63.375.
- Gladiator→Evis / Cyclone — 8113.05, 77.9375.

Не следует понимать рост DPS как рост от одного камня: смена
ротации, поддержек, расхода зарядов, Slaying potential убитых мобов
и источника Bleeding меняется совместно. При нулевой броне в
6-seed screening Evis rapid 5924.56, prep 6428.76 (прибавка 8.5%),
а не более чем двукратная. Высокая чувствительность к A/H означает
необходимость калибровки на реальном персонаже и реальной цели.

Условный набросок общей ротации:
- Main: два редких физ. меча. Eviscerate: Brutality II, Efficiency II,
  Perpetual Charge, Heightened Charges, Bloodlust.
- Gladiator's Prowess: Efficiency II, Eroding Sands, Perpetual Charge.
- Cyclone: Brutality II, Efficiency II, Rapid Attacks II, Eroding Sands,
  Wind Blades. Sandblast: Brutality II, Efficiency II, Eroding Sands.
  Rending Dash: Brutality II, Efficiency II.
- Herald of Blood: 30 Spirit. Не учтены стоимость оставшихся
  Spirit умений и требования характеристик.
- Aux: Greentusk / Engage; условный генератор зарядов без ручного parry.
  Распределение двух комплектов пассивок пока не решено.
- Для босса: Eviscerate после Gladiator, обновлять подготовку раз в
  6с (пока эвристика, требует оптимизации). Для карты Cyclone и
  ситуационный Evis (в текущем парном расчёте карта строго Cyclone).
  Выбираем также Evis-only или Cyclone-only по характеристикам карты.
- Профиль Cyclone без Wind Blades / Dash, с Sandstorm быстрее в некоторых
  сценариях. На следующем этапе обязательно сравнить эти альтернативы.

Относительная средняя сумма 60*DPS/DPS_Evis + 60*KPM/KPM_Evis по
16 сценариям (база Evis/Evis=120): prep/prep 230.32, prep/Cyclone 239.40,
hybrid/Cyclone 201.07. Это **не финальный рейтинг** из 190; survival,
gear cost и comfort не оценены. Нормализация к слабому контролю
может преувеличивать разницу; показатели даны и в исходных единицах.

## Ограничения
Не моделируются актуальные item damage, реальный armour/HIT, урон
восхождений, скилл-дерево, crit damage, истинный шанс попадания,
сопротивления (кроме условного lightning), cull, stun, Blood Loss
payoff, реальные размеры площади/диски, dash travel, цена оружий,
доступность поддержки/Spirit и реальные анимации. Perpetual плюс
качество принято складывать; проверить в игре. Длительность и
радиус диска, частота попадания обоими мечами и Greentusk yield
остаются условными. Никакой вывод о реальном T15 не доказан.

## Как повторить
python dev22_hybrid.py
python dev22_pair.py
python -m unittest discover

Дальше: альтернативные активные умения/charge sources, оптимизация
момента Gladiator и Evis, фактическое дерево/weapon set allocation,
восхождения, gear, Spirit и защитные слои.
