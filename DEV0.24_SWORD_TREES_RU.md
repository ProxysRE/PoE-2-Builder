# DEV0.24 — дерево и оружейные специализации для двух одноручных мечей

## Цель
Сохранены два настоящих одноручных меча в DPS наборах, без ручного parry;
T15+, веса 60 boss/60 clear/20 survival/25 доступность/25 удобство.
Прежнее ядро Gladiator→Eviscerate на боссе и Cyclone/Sandblast на карте,
Greentusk/Engage или Sniper's Mark для Frenzy.

## Деревья
Использован закреплённый экспорт GGG 1.0.0 из index.json и tree_meta.json.
10 стартовых классов, 14 layouts, 22 запуска поиска (2 варианта для
приоритетных классов). В каждом активном дереве 113 очков (уровень 90,
24 очка за кампанию; ни одного редкого endgame boon не начислено).
Обычные классы: 89 shared + до 24 на каждый набор. Master at Arms:
83 shared + до 30 на каждый из трёх наборов (6 конвертированных очков
не дополнительные очки). Witchhunter: 13 shared + до 100 на набор
как ограниченный вариант из возможных; 100 конвертированных очков
не добавляются к общему 113. Узлы присутствующие в каждом наборе
перенесены в shared; поэтому реальное число shared часто >89.

Каждый набор связен от старта, все IDs уникальны, class-specific
allocation_id и override stats учтены. Fervour и Savagery присутствуют
в каждом активном наборе. Нельзя получить дополнительный максимум
зарядов только в вспомогательном наборе и сохранить его при смене.
Ключевые Short Temper, Frenetic, общие ноды one-hand/dual wield.
Условные бонусы выделены отдельно. Исключены masteries, keystones,
unlock/dynamic paths и неподдержанные опасные штрафы. Не утверждается
глобальный оптимум, импорт в PoB/клиент и итоговая легальность атрибутов
не проверены. Режим greedy с двумя эвристиками (длина пути, порядок
якорей); не exhaustive, параметры поиска выбраны мной.

Примеры распределения 113:
- Ranger, Deadeye: 95 общих + 18 damage + 18 utility (не 131 очко).
- Huntress, Amazon: 95 общих + 18 damage + 18 utility.
- Duelist, Master at Arms: 87 common + 26 в каждом из 3 наборов.
- Mercenary, Witchhunter mark_split: 95 common + 18 boss/18 map.
  Большое число одинаковых узлов в двух ветках показывает слабость
  текущей эвристики: дополнительный бюджет ещё не использован выгодно.
  Не трактовать как доказанное отсутствие пользы Weapon Master.

Снимок Amazon main: 295% unconditional increased damage, 135% после
расходования Frenzy, 55% attack/skill speed, 5% after Frenzy,
45% increased crit bonus, 31% cost efficiency, 118% mana regen,
Fervour +1 cap, Savagery +20% extra charge. 38 свободных +5 атрибутов
(190 flexible), фиксированные +25 Str/+20 Dex/+10 Int вне базовых.
Не все 295% применимы одинаково к любому будущему skill; физическая
dual sword ротация — входное допущение. Не распределены flexible
attributes, не оценена стоимость дерева по выживанию; life/defence
ноды не сопоставлены с реальными защитными характеристиками.

## Система времени
DEV0.24 tree combat заменяет общие assumed tree mods на рассчитанные
фичи: damage/speed/crit/cost, cap, chance дополнительного заряда,
длительность, сохранение, Rage. Frenzy buffs 8с от consume, Short
Temper 4с от реально spent, 5 Rage per melee hit с ICD 0.5с,
естественное затухание; не начисляется 30 Rage на старте.
Не все условные фичи реализованы (например mana on kill, accuracy,
life leech, armour/crit chance on armour break, map recent kills,
Sand Disk AoE). AoE не переводится в гарантированное число попаданий.
Стоимость через 1/(1+efficiency), отдельная стоимость Mark/Engage.
Два меча по условному 250 base phys/рука, 2 APS, gear calibration:
8% weapon crit, 50% increased crit, 25% increased damage, 15% speed.
600 base mana, 30 mana/s base regeneration масштабируется tree,
30 external recovery/s условно (не бесплатный verified leech).
На utility attack учитываются его дерево, cost, speed, chance
доп. Frenzy, но постоянная регенерация рассчитана от main.
Не учтены снятие/снимок buffs от swap в клиенте и все реальные
рейдовые модификаторы. Не начислены мастерства Master at Arms
или отдельные динамические ветки; класс Duelist здесь нейтральный.
Witchhunter, Titan и прочие частичные class effects DEV0.23.

120 сценариев role/boot cap/armour по 6 seeds — 720 simulations.
24 sensitivity на Greentusk yield=1/3, base recovery=15/30,
raw hit=100/250 по 6 — 144. Итого 864. 253 automated tests (8 new),
проходят. Node route generation отдельна от числа combat runs.

## Сравнение
Основной профиль 250 hit, armour 9000, pack HP 2200, cap=4
(3 base + Fervour), no extra boot cap. Результаты не DPS персонажа:
| Класс / Layout | условный boss DPS | убийств/мин |
|---|---:|---:|
| Amazon | 609912 | 226.42 |
| Deadeye | 524164 | 224.08 |
| Witchhunter / Greentusk | 364412 | 238.75 |
| Assassin | 423559 | 220.42 |
| Warbringer | 343134 | 220.25 |
| Titan | 318359 | 225.25 |
| Master at Arms (только дерево) | 309051 | 216.92 |
| Witchhunter (две DPS специализации, Mark) | 127444 | 220.42 |
| Deadeye (две DPS специализации, Mark) | 156014 | 215.92 |
| Amazon (две DPS специализации, Mark) | 177241 | 223.33 |

Главный результат: при 1 Frenzy/Engage вместо 3 Amazon 382394,
Deadeye 400536; порядок изменился. При условных пяти charges
Amazon 676664, Deadeye 629033. Ни один класс не отсеян.
Average Rage at hits ~29 у короткой активной ротации с Greentusk,
не гарантия в реальном бою. На обычной пачке capped clear
завышает ценность скорости; нет времени на механику T15.
В целом высокая модельная мощность зависит от assumed yield,
доступной маны, фактического оружия и AoE coverage. Не обещать DPS.

## Источники
https://mobalytics.gg/poe-2/guides/0-5-campaign-checklist-stats-rewards-skillpoints-and-more
https://poe2db.tw/us/Weapon_Set_Passive_Skill_Points
https://poe2db.tw/us/Master_at_Arms
https://poe2db.tw/us/Witchhunter
https://poe2db.tw/us/Frenzy_charge
https://poe2db.tw/us/Rage
https://www.poe2wiki.net/wiki/Efficiency

Запуск:
python dev24_sword_tree.py
python dev24_tree_combat.py
python dev24_sensitivity.py
python -m unittest discover
В репозитории компактный sword_trees_DEV0.24.json сохраняет точные
node IDs, allocation IDs и features всех layouts. Полные tooltips
реконструируются из index.json при запуске.

## Дальше
Нужно калибровать base swords, affixes/accuracy/crit, реальные
цены и доступность; собрать минимум защитных слоёв, остаток Spirit,
реализовать предметные и независимые источники Frenzy. Обязательно
проверить Greentusk с 1 и 3 зарядами в клиенте прежде чем финально
решить между Amazon/Deadeye. Оптимизировать Master at Arms и
Witchhunter с альтернативными навыками/деревьями, а не только
против невыгодной mark-ротации. Проверить ветки остальных классов,
разные крит/некрит режимы, камни поддержки, пассивки под AoE.
