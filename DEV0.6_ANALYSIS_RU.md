# DEV0.6 — сравнительная проверка арбалетчика и первая сборка-кандидат

Дата: 17.12.2026 UTC, снимок 1.0.0. Цели пользователя: 60 урон по боссам, 60 зачистка, 20 защита, 25 доступность, 25 удобство (190). У пользователя уже есть персонаж Deadeye ~90 уровня с Lightning Arrow и доступ к картам T15; новый билд должен ориентироваться на эндгейм, а не только на прохождение актов.

## 1. Вывод

Лучший **из трёх проверенных арбалетных восхождений в базовом сценарии** — Huntress → Amazon. Построена сборка на редких предметах: Stormblast Bolts + Explosive Shot для одиночной цели, Galvanic Rounds для пачек. Связка урона и восстановления ресурсов важнее максимального бумажного DPS. Это кандидат на новый твинк, а не заявление, что он превосходит все билды 1.0.0.

Причины:
- Penetrate превращает именно локальную точность арбалета в дополнительный физический урон атак. 600 accuracy даёт 150 среднего добавочного физического урона, который далее конвертируется навыками. Не считать прибавку 25% от полной точности персонажа.
- Critical Strike использует превышение вероятности попадания над 100%, прибавляя четверть превышения в процентных пунктах к шансу критического удара.
- Predatory Instinct + In for the Kill дают окно высокого урона и скорости. В текущей PoE2DB: 25% more узла и 20% more damage taken при видимой слабости; произведение 1.5. В старой wiki доля открытых слабостей составляет 45% HP. Это не 45% времени! Проверяется диапазон 0/22.5/45% HP, поскольку актуальная 1.0 доля отдельно не подтверждена, возможен перескок сегментов и условие видимости/Presence. Ускорение 40% increased применяется к выстрелам, не к перезарядке; это отдельное допущение.
- Witchhunter имеет реальные конкурентные преимущества: Culling Strike (уникальный враг ниже 5% HP), Witchbane и No Mercy (до 40% more при истощении концентрации) и Zealous Inquisition (взрывы трупов). Не назначать взрывам гарантированный процент зачистки без геометрии пачек. No Mercy: нормализованное время истощения 30% HP, затем 40% more по оставшимся до cull 65%; это сценарий непрерывных попаданий, не гарантированный бонус с начала боя. 35% increased hit damage против Low Life от малого узла не зачтены.
- Invoker получает 15% damage as extra lightning, игнор положительных сопротивлений **только критическими ударами**, больше Spirit и физическую защиту на основе Armour + Evasion (после 25% less evasion). Был проверен дополнительный маршрут с повышенным весом критов, он выбрал +105% increased crit damage bonus, но не победил текущий маршрут на заданном наборе оружия.

## 2. Сравнение на одинаковом бюджете числа аффиксов

В уровне 75/85/90 выделены соответственно 98/108/113 обычных пассивов при полном получении квестовых очков. У каждого 8 очков восхождения. Из DEV0.5 взяты связные маршруты с anchors; всем 100% increased crossbow reload speed. Общая броня/бижутерия между классами, на уровне 75 вместо ES prefix пояса один Strength suffix всем трём, иначе Mercenary не может надеть одинаковый арбалет; проверено распределение Strength/Dexterity/Intelligence. По уровням предметов и ограничениям префиксов/суффиксов просеяны 1530 допустимых сочетаний на 9 стадиях/восхождениях (с повторами между восхождениями, не 1530 различных типов предмета). Лучшая конфигурация выбиралась по геометрическому среднему двух показателей с одинаковым весом. Лееч-сuffix и +уровни projectile обязательны в этой оптимизации; отдельно проверены другие ресурсные suffix. Не глобальный максимум всех способов экипировки.

Базовый сценарий: 50% elemental resistance до penetration, физический множитель .75, условные 1800 evasion, ближняя точность; 5 Stormblast выстрелов, 2 взрыва попадают в босса за выстрел, все выбранные болты детонируют, 1 Explosive Shot; 0.75 s дополнительного времени; нет прямых impact Stormblast, no shock, no exposure, no herald. Galvanic — основной снаряд + 2 beam к разным целям (это не single-target DPS). Значения ниже в условных тысячах урона/с.

| Стадия | Восхождение | Условный босс | Условная пачка |
|---|---|---:|---:|
| 75 | Amazon | 37.8 | 68.3 |
| 75 | Witchhunter | 32.9 | 46.4 |
| 75 | Invoker | 29.4 | 65.1 |
| 85 | Amazon | 108.8 | 196.5 |
| 85 | Witchhunter | 89.4 | 129.7 |
| 85 | Invoker | 80.9 | 178.1 |
| 90 | Amazon | 191.5 | 353.7 |
| 90 | Witchhunter | 149.9 | 221.9 |
| 90 | Invoker | 137.3 | 307.9 |

Endgame на прежнем арбалете Amazon — Witchhunter 120.0/177.5, Invoker 109.9/246.3. Замена локальной accuracy на гибрид %phys+accuracy возвращает ~25% обеим альтернативам. Именно поэтому сравнение только на арбалете Amazon было бы некорректным.

Нормализация **только 120 offensive очков** между этими кандидатами (60 × значение/максимум каждого столбца):
- Amazon — 60 + 60 = 120.
- Witchhunter — 47.0 + 37.6 = 84.6.
- Invoker — 43.0 + 52.2 = 95.2.

Не прибавлять автоматически 70 оставшихся очков. Для доступности, удобства и защиты нужны реальные предложения rare экипировки, фактическое время зачистки/выживания и мана, а не произвольные 10-балльные оценки. Invoker имеет преимущество по физической защите и Spirit на общей экипировке: расчётное эффективное Armour 6829 против 2879 у Amazon, 144 Spirit против 100, life+ES 3319 против 3256; это не EHP и не сравнение оптимизированной защиты.

324 комбинации параметров на кандидата/стадию: overlap 1–3, detonation 50/100%, fraction HP weakness 0/22.5/45%, resistance 25/50/75%, evasion 1000/1800/3000, accuracy factor 1/.75. На уровне 90 Amazon на первом месте по условному боссу в 245/324 случаях, Witchhunter — в 79; по условному урону Galvanic в пачку Amazon 324/324. Это подсчёт равновесной сетки параметров, НЕ вероятность победы. Не учтены взрывы Witchhunter (особенно важно для зачистки), shock, конкретные боссы, разная геометрия, крит-синергии иных уникальных предметов. В расчёте для Amazon на уровне 90 при одном/двух/трёх взрывах выходит 98.6/191.5/284.4 условных тыс./с. Без слабостей — 80.8/156.8/232.9.

## 3. Сборка Amazon по стадиям

### Восхождение (все восемь очков, точные IDs в JSON)

Приоритет для актов и ранних карт: Critical Strike → Penetrate → Predatory Instinct → In for the Kill. Для самого раннего оружия с малыми accuracy rolls Penetrate слабее; не утверждается обязательный порядок. IDs 528,9294,35033,35187,41008,43095,46071,55796.

### Основные умения
На карте удерживаем Galvanic Rounds; не считаем beams по одной цели. Против босса 5 выстрелов Stormblast, переключение на Explosive Shot, детонация и повтор. В игре проверить сколько взрывов действительно задевают цель, сколько болтов детонируется и расход маны во время движения; менять число выстрелов в зависимости от размера и поведения босса. Время истечения болтов 10s; зарядный лимит 30. Не накапливать автоматически 15+ совпавших взрывов одним выстрелом. Использовать увороты между циклами.

| Умение | 3 support sockets | 4 support sockets (предпочтительно бюджетное) | 5 support sockets |
|---|---|---|---|
| Stormblast Bolts | Elemental Armament II; Lightning Attunement; Efficiency II | + Rapid Attacks II | + Magnified Area II |
| Galvanic Rounds | Elemental Armament II; Efficiency II; Lightning Attunement (базовый урон) или Oisín's Oath (ресурс) | Elemental Armament II; Lightning Attunement; Efficiency II; Oisín's Oath | + Rapid Attacks II |
| Explosive Shot | Efficiency II; Rapid Attacks II; Magnified Area II | + Nimble Reload | + Elemental Armament II |

Все обычные support группы проверены по типам эффекта и семействам; Oisin's Oath выделен из Lineage (tier0, точный ID SupportOisinsOathPlayer); структурно подходит к Galvanic. Не ставить вторую копию на Stormblast в том же билде. Режимы стоимости и урона зависят от gem level. Lightning Exposure не зачтён в исходном числовом output, а в 5-link ресурсном варианте заменён Oisin. Это снижение реального потенциального дебаффа, даже если в модели урон почти не упал.

### Spirit — проверяемый план, НЕ включён в таблицу

Wind Dancer 30; Herald of Thunder 30 (проверить фактические убийства Shocked врагов, Herald не гарантирован); Clarity II 20 (50% increased mana regen) и Precision II 20 (50% increased accuracy), оба как supports к активным persistent buffs. Итого 100; можно использовать I версии (10+10) и оставлять запас. Добавить +5 Int и +5 Dex в требования поддержки. На уровне 85 с Oisin + Clarity нужен один дополнительный generic Int вместо Dex (15 Int минимум при этих support); следить за требованиями активных spirit gems, начинать с их gem level 10, повышать по мере доступной Dex. Альтернатива Herald, если Shock/проки нестабильны: иной defensive/utility spirit gem при соблюдении stat req, не покупать дорогой камень до проверки. Mana Remnants требует заметно больше Int; в расчёт не включён. Не дублировать глобально действующие persistent supports.

### Дерево и редкая экипировка

Точные node_ids, allocation_ids, распределение атрибутов в comparison_DEV0.6.json (rows, Amazon, maps/endgame, optimized или resource_variants/Oisin on Galvanic). Порядок node_ids образует связную последовательность; игровые отображения tree/PoB import ещё не проверены. Первыми планировались anchors Specialised Shots, Rapid Reload, Flash Storm, Full Salvo, маршрут через Reusable Ammunition. Далее — Remorseless, Short Shot, Careful Aim, Heavy Ammunition, Blur, Ricochet, Sand in the Eyes, Unexpected Finesse, Primal Instinct, Primal Sundering, Precision Salvo, позднее Surging Currents и Escape Velocity. Это рассчитанная последовательность, а не необходимость брать все эти узлы на любом оружии. Для реального запроса к торговле рекомендуется сначала 4 подходящих мода, затем улучшать.
- Уровень 75 Intricate Crossbow, lvl req73, ilvl73+ (ранний лимит уровней аффиксов сохранён): flat 22–37 physical; 122% increased local phys; +4 projectile skills; 7.5% mana leech (4 mods). Проверить фактический ilvl и доступность базы на рынке: модель поднимает ilvl до минимального требования базы, но оставляет низкий cap уровней аффиксов, не гарантирует источник или цену. Альтернатива Engraved/Stout с lower req, ниже throughput. 
- 85 Intricate Crossbow: adds 34–57 physical; 144% physical; hybrid 69% physical +162 accuracy; +4 projectile skills; 8.4% phys mana leech. Локальный pDPS ~571 до добавочного Amazon phys и колец.
- 90 Intricate Crossbow: adds 42–72 physical; 174% physical; +600 local accuracy; +5 projectile skills; 8.4% leech; 18% attack speed. Локальный pDPS ~651; Amazon добавочно 150 phys (не учитывается торговым pDPS). Это дорогой шестимодовый целевой предмет, не бюджетное обязательное требование. Для Witchhunter/Invoker вместо +600 accuracy оптимален гибридный phys%/accuracy в пределах модели.
- Броня: жизнь; elemental res до 75%; armor/evasion; ботинки 30% movement; chaos res постепенно. Death Mail на 75+ (armor/eva), Champion Helm, Cultist Gauntlets, Fortress Sabatons в примере. 
- Кольца: flat physical damage to attacks, mana regeneration, life, res, max mana. Ruby + Sapphire Ring в примере. Amulet: +projectile skills (2–3), life/mana, res. Belt: life/mana, res, необходимый Strength. Сохранить камни на 17–19 уровне до экономически разумного апгрейда.
- Мана: не покупать арбалет без реального % physical leech, если планируется Oisin. Модификатор % regen на кольцах не заменять без повторной проверки бюджета ресурса. Gear roll examples в JSON, не точное рыночное предложение.

## 4. Мана — критический вывод и проверка ограничений

0.5.0 изменил leech: применяется лишь одна instance каждого ресурса одновременно, восстановление 1 s и ограничение учитываемого суммарного урона отдельного hit = 40k. Не складывать leech с 10 выстрелов. Обычный % физического урона почти бесполезен на полной конверсии Stormblast explosions и Galvanic beams. Oisin не даёт leech сам: меняет базу расчёта на elemental damage. Для расчёта одной representative normal-hit instance взяты 10/25/50/100% оставшейся эффективности после leech resistance. Это чувствительность, не реальные известные коэффициенты T15. Криты, перерывы, полное заполнение маны, бутылки и kills не скрыты под постоянным регеном.

| Amazon | Расход Galvanic mana/s | Regen/s | Эффект одной instance при 25% | Остаточный дефицит/s |
|---|---:|---:|---:|---:|
| Maps, стандарт | 190 | 95 | 16 | 79 |
| Maps, Oisin вместо Rapid Attacks | 172 | 96 | 144 | 0 |
| Endgame, стандарт | 301 | 112 | 23 | 165 |
| Endgame, Oisin вместо Lightning Exposure | 250 | 113 | 222 | 0 |
| Endgame, mana/kill вместо attack speed, без Oisin | 263 | 112 | 23 | 128 |

Последняя строка: ~40 mana per kill, требуется ≥3.2 kills/s для непрерывного огня в указанном сценарии; в паузах и на боссе ничего не даёт. На боссах Oisin на Galvanic **не делает** Stormblast elemental leech; базовый расчёт полного цикла 165 маны/с и regen 113/s. Нужны Clarity, mana flask, паузы управления, при необходимости переставить lineage на Stormblast для отдельных боёв и перепроверить зачистку. На 4-support бюджетном варианте 19/19/17 расход цикла 117/s, практически совпадает с regen 113/s без Clarity. Отдельно проверять фактический recovery cap, взрывы и эффективность leech в Т15+. Модель не гарантирует 100% ресурс.

## 5. Стоимость и порядок апгрейдов

Найдены свежие цены softcore Conquerors of Wraeclast (фан-сайт POE2WAY, данные состоявшихся сделок GGG Currency Exchange; это не оферты редкой экипировки):
- Oisín's Oath — 9.22 Exalted, 17.12 07:00 UTC, за сутки 4.69–9.22.
- Greater Jeweller's Orb — 3.77 Exalted, 17.12 09:00 UTC.
- Perfect Jeweller's Orb — 190 Exalted, 17.12 09:00 UTC.
- Uncut Skill Gem 19 — 25.2 Exalted, 17.12 01:00 UTC.
- Uncut Skill Gem 20 — 2.81 Divine, 17.12 07:00 UTC.

Предпочтительно 4 support sockets и gem levels Stormblast19 / Galvanic19 / Explosive17. Если покупаются 2 камня 19 + 3 Greater Jeweller + Oisin, только эти компоненты ~70.9 Exalted, не полная цена персонажа (не входят камень Explosive17, lesser sockets, support, spirit, rare items). Покупать необязательно всё разом, добытые камни можно использовать. Три Perfect стоят ~570 Exalted, три Uncut 20 — ~8.43 Divine; это дорогой апгрейд, а не старт. Не смешивать валюты без текущего курса.

На ОДНОМ endgame-оружии и броне с Oisin, 4 support sockets:
| Базовые уровни Storm/Galv/Explosive | Условный босс тыс./с | Урон пачке тыс./с | Мана босса/с |
|---|---:|---:|---:|
| 19/19/17 | 176.2 | 301.5 | 117 |
| 19/19/19 | 176.7 | 301.5 | 120 |
| 20/19/19 | 190.2 | 301.5 | 127 |
| 19/20/19 | 176.7 | 320.9 | 120 |
| 19/19/20 | 176.9 | 301.5 | 122 |
| 20/20/20, 5 support | 191.4 | 353.6 | 165 |

Ранний приоритет: оружие, кольца, резисты, 4 support sockets, Oisin. Затем уровни 19 Stormblast/Galvanic, Explosive17; далее отдельно Galvanic 20 для зачистки, Stormblast 20 для босса, либо улучшить арбалет, если цена/урон выгоднее. Explosive20 последним: основной его смысл детонатор, не прямой damage. Последний ряд дорогой endgame конфигурации не обещан на item stage maps или бюджетном арбалете.

## 6. Источники и оговорки

- Amazon: https://poe2db.tw/us/Revealing_Weaknesses (1.0, текущие 25% и 20%); https://www.poe2wiki.net/wiki/Predatory_Instinct (старое описание 45% HP; старая формулировка 50% не использована как дополнительный множитель).
- Witchhunter: https://www.poe2wiki.net/wiki/No_Mercy , https://www.poe2wiki.net/wiki/Concentration , https://www.poe2wiki.net/wiki/Culling_Strike
- Invoker: https://www.poe2wiki.net/wiki/Sunder_my_Enemies... , https://www.poe2wiki.net/wiki/Lead_me_through_Grace...
- Leech: https://poe2db.tw/us/Version_0.5.0 , https://poe2db.tw/us/Mana_Leech ; https://www.poe2wiki.net/wiki/Ois%C3%ADn%27s_Oath ; https://poe2db.tw/us/Lineage_Supports
- Active gem tables and documented discrepancy: https://poe2db.tw/us/Galvanic_Rounds ; https://poe2db.tw/us/Stormblast_Bolts — числовые таблицы PoB snapshot 1.0 на L20 1.09 и 3.47, а текст истории патча 1.90 и 6.32. Применяется таблица без умножения спорного коэффициента; требуется сверка с клиентом. Shock не кредитуется (в истории патча изменён, snapshot разнится).
- Spirits: https://poe2db.tw/us/Herald_of_Thunder ; https://poe2db.tw/us/Wind_Dancer ; https://poe2db.tw/us/Clarity ; https://poe2db.tw/us/Precision
- Рынок: https://www.poe2way.com/market/item/140 ; https://www.poe2way.com/market/item/27 ; https://www.poe2way.com/market/item/28 ; https://www.poe2way.com/market/item/110?league=Conquerors+of+Wraeclast ; https://www.poe2way.com/market/item/54 — проверять текущую лигу/цену непосредственно перед покупкой.
- source_manifest.json сохраняет первичные версии raw data. Кампания: сохранены прежние предположения о 5% life/mana, 30% defence, 25% regen, -45% elemental res после бонусов. Уточнить реальные выбранные награды. Урон и затраты моделируются по выбранным режимам эффектов, включая projectile/area flags; не подтверждены попадания и применимость всех модификаторов клиентом. Реальный hit chance далее дистанции, условные пассивы, оружие с иным составом урона, jewel/unique synergies, flask, механики shock, herald не полностью просчитаны. Расчёт приведён для сравнения, а не обещание DPS.

Важное ограничение проекта: сравнивали только 3 восхождения внутри одного механизма. В прежних стадиях остались ловушки, атакующие и магические комбинации. Пока не присваивать Amazon итоговый рейтинг по всем 190 очкам и не объявлять абсолютной метой. Требуется измерить в игре детонацию/overlap/ресурс, пересчитать с фактическими tooltip из 1.0 и сравнить с финалистами других механик.

## Файлы и воспроизводимость

dev06_compare.py, comparison_DEV0.6.json (1530 кандидатов, 2916 строк чувствительности, точная экипировка, узлы, 9 основных ячеек сравнений, ресурсные варианты и смешанные gem levels), test_dev06.py. Запуск: `python dev06_compare.py`, затем `python -m unittest discover -v`. 53 теста пройдены, в том числе 8 новых на легальные маршруты/моды, типы урона, Amazon accuracy, Invoker crit, cull и leech cap. Это проверка вычислений, не игровой benchmark.
