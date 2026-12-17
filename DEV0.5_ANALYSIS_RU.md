# DEV0.5 — межклассовый поиск и три новые механические связки
17.12.2026, 1.0.0c. Цель остаётся независимой: T15+ и boss/endgame при весах 60 boss, 60 clear, 25 доступность, 25 удобство, 20 защита (190 итого). Не ограничиваем обычные камни и оружие классовой тематикой. Восхождения, стартовые атрибуты, траектория дерева, требования навыков и типы оружия — реальные ограничения.

## 1. Системное расширение поиска
- Исправлена обработка пустой карты class overrides у Ranger/Sorceress; при замене пассивки учитывается isNotable из class-specific override.
- 8 профилей × 10 доступных классов × 3 стадии дерева (98/108/113 очков) = 80 последовательных connected routes. Плюс 40 альтернативных маршрутов без обязательных якорей для lightning crossbow, Storm Lance, sword, spell. Всего 120 маршрутов и 360 срезов.
- 27 записей восхождений в экспорте: 26 обычных с корнем и 1 альтернативная (Abyssal Lich, без собственного обычного графа в данном snapshot). 37 926 стандартных connected allocations до 8 ascendancy points и 4 378 уникальных наборов notable с минимальной стоимостью. Динамические варианты, hidden/free choices, unlockConstraint и особые правила не игнорируются при выдаче — исключены из автоматического перебора, отмечены отдельно. Master at Arms (Warband choices), Infiltrator (Grand Heist), Oracle (особые пути), Assassin (Coins), Abyssal Lich и другие dynamic mechanics нуждаются в специальной проверке. Для Infiltrator сохраняется ручная вариативная реализация DEV0.4.
- Все 120 деревьев проверены на связность, количество очков, уникальные ID и class overrides. 19 механически осмысленных наборов восхождения имеют проверяемые пути. Минимальный пакет не всегда 8 points; оставшиеся 2/4 — выбор, не подарок.
- score_features распознаёт spell/attack/cast, damage type, sword/dagger modifiers, shock, reload, cooldown и базовые защиты с отсечением неизвестных условий. Жёсткие якоря выбираются greedy-путём; свободный вариант может их пропустить. Произвольный heuristic proxy может быть >190: НЕ финальная оценка, НЕ DPS, НЕ глобальный оптимум. Он используется только внутри одного профиля и отдельно от цены, экипировочных требований и полного восхождения.

## 2. Сравнение стартов (обычное дерево, 113 очков)
|Профиль|Наиболее выгодные эвристически старты|Что важно|
|---|---|---|
|Fire/Frost trap|Shadow, Monk, Sorceress/Witch|Shadow впереди в обоих наборах; у Infiltrator специальные rearm/detonator mechanics, не переносить их на Monk.|
|Crossbow lightning, seeded|Huntress 302.27, Ranger 301.31, Shadow 297.70, Duelist 290.08, Mercenary 286.42|100% increased reload на каждом seeded-route; Mercenary стартует ближе к crossbow anchors (36 vs 40).|
|Crossbow lightning, free|Shadow 314.30, Ranger/Mercenary 313.26, Monk 313.02, Huntress 312.71|Свободные лидеры пропускают reload. Нельзя считать лучшими только по proxy: для Stormblast cycle важна перезарядка.|
|Storm Lance, free|Huntress 333.03, Ranger 332.93, Monk 326.63, Shadow 326.54; Sorceress 285.32|Stormweaver должен окупить потери дерева дополнительным limit и shock. Не автоматически лучший.|
|Lightning sword, free|Shadow 308.40, Monk 305.77, Ranger 305.20, Huntress 302.90, Sorceress 283.98|Sword + Sorceress допустим, но пока заметная цена пути.|
|Physical dagger|Ranger 285.18, Huntress 284.92, Monk 279.35, Shadow 278.85|Не включён impale supply/poison и spectral. Rune/gear и уникальные asc могут изменить вывод.|
|Lightning spell, free|Druid 313.67, Monk 310.60, Shadow 310.50, Sorceress 305.42|Shaman spell route достоин проверки; не рейтинг готовых билдов.|
Все node IDs и features — crossclass_routes.json, crossclass_routes_free.json. Для gear-loadout перекомпоновки необходимо заново определить атрибуты и аффиксы. Изученные в DEV0.4 комплекты не разрешено копировать на другой класс с сохранением Amazon Penetrate или прочих уникальных механик.

## 3. Новый кандидат первого приоритета — Stormblast Bolts + Galvanic Rounds (арбалет)
Навык Stormblast кладёт 3 болта за выстрел, до 30 активных, 10s duration. Галванические выстрелы теперь могут подрывать болты цепной молнией; обычный Detonator (Explosive Shot) даёт explosion ещё 30% more. Не считать каждый chain повторным hit по боссу. Ссылка: https://poe2db.tw/us/Stormblast_Bolts и https://poe2db.tw/us/Galvanic_Rounds. Важное расхождение: в 1.0 patch history заявлено 632% explosion / 190% Galvanic на L20, но таблица PoE2DB и PoB v0.26.0 дают 347% / 109%. Использую совпадающую табличную версию 3.47/1.09; не подменяю её более выгодной цифрой и не экстраполирую patch prose на L28.
 
Роль: Galvanic — быстрый clear/шок/возможные chain detonations на группе; Stormblast + Explosive Shot — накопленный boss burst, при сильной плотности врагов проверить hybrid route с Galvanic. Единая физическая основа на арбалете конвертируется навыками. Не менять оружие. Базовый Amazon из DEV0.4: Critical Strike, Penetrate, Predatory Instinct, In for the Kill — ровно 8 очков.

### Предлагаемый набор навыков (заменяет старые Rapid/AP/HVR группы)
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II; затем Rapid Attacks II; затем Magnified Area II (проверить фактическую область взрыва и разброс). Сравнить Concentrated Area только вместе с замером overlap, а не считать +30% more без штрафа к площади.
- Galvanic: Elemental Armament II, Lightning Attunement, Efficiency II; затем Rapid Attacks II; потом Lightning Exposure (20% Mana Multiplier, exposure не начислен в модели).
- Explosive Shot: Efficiency II, Rapid Attacks II, Magnified Area II; затем Nimble Reload; затем Elemental Armament II.
- На 75/85/90 соответственно 3/4/5 supports. В каждой группе проверены family и структурная применимость к одному из эффектов; суммарные требования поддержек проходят на ранее собранных 9 предметах Amazon. Не проверен in-client drop/craft сокетов, рыночная цена, точная применимость к каждому statSet. При дополнении Rapid Shot/духа заново проверять суммарные требования.
- Приоритет физ. урона/accuracy оружия, +level projectile skills (проверить выдачу эффективных уровней ammo), attack speed, mana regen, сопротивлений и MS согласно DEV0.4. Для Witchhunter accuracy больше НЕ даёт added physical: заново выбрать prefix set.

### Условное сравнение с Rapid Shot на прежней экипировке
Та же модель оружия, дерева и сопротивлений (enemy lightning 50%, физическая mitigation 25%; pen по дереву), 5 применений Stormblast и 1 Explosive Shot, 0.75s дополнительной задержки, обе перезарядки, 100% успешного подрыва уже геометрически попадающих взрывов, 0% shock, прямые landing hits от Stormblast не начислены. Эффективные уровни 23/26/28 из старой экипировки; отдельно рассчитаны уровни камней без бонусов. Числа условные, не игровой DPS.
|Стадия|0 взрывов/выстрел|1|2|3|Мана/s|Реген/s|
|---|---:|---:|---:|---:|---:|---:|
|75|947|14257|27566|40876|68.31|52.65|
|85|2386|38570|74754|110938|96.30|103.01|
|90|4750|68207|131664|195121|161.70|126.70|
На 90 Rapid Shot + Riven при 2s setup и 10s окне имел условно 122077 урона/s без решения деф. маны. Отсюда порог Stormblast ~1.85 успешных blast hits/shot из 3 (при указанных условиях), на 85 ~1.76, на 75 ~2.00. Если реально попадает лишь один, Rapid выигрывает на боссе. При удвоении overlap — лучший компромисс. Не считать 3/3 стандартом. Galvanic для одиночного пакета имеет условные дополнительные цели 0/1/2, мана/s на L23/26/28 117.55/176.85/291.03 (deficit 64.9/73.84/164.33) при этих supports; длительный Galvanic всё ещё требует восстановления маны. 0 и 20% shock в сценариях, отдельные эффективные уровни, delay 0.25/0.75, 2/5/8 shots, frac 0.5/1. Галванический single shot >2 подорванных подходящих болтов требует специального теста, помечено. Не применять несколько раз бонус 30% от Detonator: только к взрывам, которые он активировал.
 
### Альтернатива восхождения — Witchhunter
У него два законных пакета:
1. Witchbane, No Mercy, Pitiless Killer, Zealous Inquisition — ровно 8 points; концентрация, до +40% more при истощении, cull и chance to explode на зачистке.
2. Pitiless Killer, Judge, Jury, and Executioner, Zealous Inquisition — 6 points; открывающий удар (5–30% life), cull, explode; остаётся 2 pts, не добавлять Sorcery Ward без расчёта его потери armour/evasion.
См. https://poe2db.tw/us/Concentration, https://poe2db.tw/us/Decimating_Strike, https://poe2db.tw/us/Witchhunter. Сравнение TTK при линейном No Mercy и непрерывных попаданиях, без пауз >5s: H / базовый DPS. При cull 5% (сценарий, не утверждение порога) No Mercy ramp первые 30% HP и +40% оставшегося времени => 0.71664 исходного TTK. Значит если Witchhunter сохраняет >71.7% raw output эталона без cull/extra more, он может его обогнать. Decimating package 0.65–0.90 TTK при том же предположении cull. Не сравнивать эту величину с Amazon Weakness/conditional speed, не учтёнными в старом расчёте; сначала новая экипировка/точный boss target. Обе ветки не складывать. Zealous Inquisition (10% шанс, 20% undead/demon, 100% life physical explosion) потенциально улучшает clear, но это не гарантированная цепь; нужны зачистка и attribution. 
На следующий этап: отдельные бюджетные/средние/высокие комплекты Witchhunter, Invoker, Amazon под одно и то же оружие и реальные trade-price input. 
 
## 4. Stormweaver с копьём — Storm Lance + Lightning Spear
Storm Lance L20 обычная 0.91 W за pulse, 0.8s период, 6s жизнь, 3 lodged spear cap. Charged вариант 1.02 W, 0.2s, 1.5s, детонация 5.31 W (не ×16 beams). Качество +1 к cap, Asc Multiplying Squalls +2 elemental limit потенциально повышает cap 3→5 или 4→6 с Q20. При этом требуется 4 points в branch Tempest Caller + Multiplying Squalls (Tempest Caller triggers spells-only). Ещё 4 на Strike Twice + Shaper of Storms = ровно 8.
Счётчик Strike Twice: при base 20% Shock, два дебаффа по 15% дают 30% increased damage taken, то есть 1.30/1.20 = 1.0833, а при одном 15% — хуже обычного. Не автоматически +50% DPS. 
Симуляция обычных копий на 120s (20s warmup), 1-2 размещённых копья за cast, 0.5–1.5 cast/s, oldest removed при лимите, первый bolt после интервала, при совпадении замены и pulse более консервативный порядок. Не начисляет direct projectile, charged detonation, chain-возвраты по боссу, shock если не применён, другой урон или попадания вне радиуса. Сценарий одного копья/cast, Q0, без Overabundance:
|Cast/s|3 cap W/s|5 cap W/s|
|---:|---:|---:|
|0.5|3.185|3.185|
|0.75|2.73|4.7775|
|1.0|2.73|5.46|
|1.5|2.73|5.46|
Относительная выгода зависит от placement cadence и тайминга первого pulse; результат при ровном периоде отражает фазу дискретной модели. Перебор Overabundance II (+1 limit, 40% less duration) показывает tradeoff, не безусловный апгрейд. Combat Frenzy alone на L20 не чаще 1 заряда в 6.1s перед quality/extra-generation; постоянная charged rotation раз в секунду не обеспечивается. Нужна отдельная генерация (например, электрошок/заморозка/Pin или иной фактически применимый источник). Lightning Spear как clear, Storm Lance на boss; проверить на карте с фактическим размещением. Источники: https://poe2db.tw/us/Storm_Lance, https://poe2db.tw/us/Stormweaver, https://poe2db.tw/us/Combat_Frenzy и https://www.poe2wiki.net/wiki/Shock.
Решение: перспективный эксперимент, но пока не ставить впереди Huntress без проверки геометрии, темпа, +limit и заряда. На свободном дереве start Sorceress проигрывает Huntress, преимущество asc должно окупить это.

## 5. Dagger: Whirling Blades → Blade Vortex
Whirling Blades выпускает 20 projectile, которые способны попадать по одной цели, impale on hit и +200% more Impale magnitude (сверить live). Это подача Impale, а Blade Vortex (Attack, не Spell, blade hits cannot impale/extract) собирает лезвия и продолжает крутить их после каналинга. L20 0.21 W, 8 hits before disintegrating; Q20 +2 hits и +30% more per additional extraction в добавление к base +100% more per extra. Spectral blades gain 50% chaos, Electrified 50% lightning, Poisoned blades poison with 500% more magnitude (ещё не моделируется). Excision +1 extraction, Shuriken/Lasting Anguish дают chance ещё; max stacks 20 по умолчанию. Хиты, которые могут inflict Impale, не extract в 1.0 — отдельная подача и потребление принципиальны. 
Источники: https://poe2db.tw/us/Whirling_Blades, https://poe2db.tw/us/Blade_Vortex, https://poe2db.tw/us/Impale, https://poe2db.tw/us/Excision. В PoEDB есть ошибочно размеченный rotation ("every 540 seconds"), raw stat blade_vortex_blade_rotation_degrees_per_second=540; не умножаю число blades на 540.
Проверенные варианты: Infiltrator Target Maligaro's Workshop (spectral) + Expert Planning + Stolen Sight 6pt; Pathfinder 8pt poison/deflection/stability, но double limit c half duration — не гарантирует 2x damage; Amazon 6pt flat physical/accuracy/weakness. Проверить, действительно ли источник Impale spectral или electrified и соответствующий тип лезвия, точную атрибуцию poison, не брать Pure Brutality на blended blades. Модель finite impale supply варьирует 1/3/6/10 генерируемых Impales, 1–3 consumed/blade, channel rate, 25/50/100% landed blade hits, отдельно physical + chaos. Не считаю все 20 Whirling Blades попаданиями. 
Решение: высокий потенциальный потолок и мобильный damage over time после канала, но сложнее и менее подтверждённая зачистка; вторая очередь тестирования.

## 6. Что дальше и контроль качества
- Закончить сравнительный практический билд для Stormblast: отдельные классовые комплекты, реальные trade ranges (не подставлять произвольные divine prices), проверка PoB/client effective levels и weapon tags.
- Для карты: одну связку Galvanic, затем Galvanic+Stormblast; время до зачистки одинаковых групп, число попаданий, выстрелов, пауз, mana sustain, число ручных skill actions. Отдельно проверять massive chain vs Explosion Shot.
- Для босса: Stormblast 1/2/5 выстрелов и один Detonator при одинаковом размере/позиции; число подорванных, доля реально попавших, mana/time. Повторить на движущемся боссе и сравнить с Rapid; objective TTK, не tooltip. Witchhunter concentration reset/cull после фаз. 
- Параллельные кандидаты в списке: Fire/Frost trap остаются (следить за заявленными buffs и фактическим патчем); Stormweaver, spectral Blade Vortex, Shaman. Не переносить прогнозы будущего патча в live.
- По 190-балльным весам окончательный рейтинг НЕ выставлен — ещё нет сопоставимой стоимости и реального clear/TTK в клиенте. Пороговые сценарии вместо обещаний DPS.
- Запуск: Python 3, `python crossclass.py` (обычно порядка минуты), `python dev05_mechanics.py`, `python -m unittest discover -v`. 45 unit tests, включая связность ordinary ascendancy и деревьев, требования support, finite ammo/impale, Shock, spell/attack qualification. Они проверяют расчёты и данные, не игру.
