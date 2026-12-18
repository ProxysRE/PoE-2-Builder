# PoE 2 Build Optimizer — DEV 0.1: каталог и первичный структурный поиск

Дата среза: 17.12.2026. Целевая игра: Conquerors of Wraeclast, 1.0; дерево GGG 1.0.0, Path of Building 0.26.0. Совпадение всех параметров с серверными hotfix после 14 декабря ещё не доказано.

## Цель
Независимый поиск эндгейм-билда 90–95+: T15+ и боссы. Стеклянные пушки допустимы; бюджет скромный на старте разработки твинка, требуются дальнейшие стадии апгрейда. Приоритеты: boss 60, clear 60, availability 25, comfort 25, defence 20 (сумма 190). Прототип не оценивает DPS и не выдаёт готовый билд.

## Что сделано
- Получены первичные таблицы из PoB через GitHub и официальный экспорт GGG; зафиксированы пути и blob SHA в source_manifest.json.
- Сформирован структурный индекс index.json. 1247 записей камней: 587 не-support, 660 support; все grantedEffectId соотносятся с определениями. 1837 определений эффектов, 1834 уникальных ID. В исходниках дублируются два эффекта миньонов/спектров и SupportOisinsOathPlayer; текущий индекс при поиске по ID использует последнюю запись. Не считать дубликаты отдельными навыками.
- 5593 записи узлов (это не число реально распределяемых пассивов: есть вспомогательные и скрытые записи), 1326 notable (1066 без ascendancyId, 260 с ascendancyId), 38 keystones; 27 именованных восхождений в 10 классах. Marauder/Templar и незаполненные восхождения в официальном экспорте не считаются доступными.
- 1910 записей баз предметов; 435 статических записей уникальных предметов. Генерируемые уникальные предметы и исторические варианты требуют отдельной обработки. 6 файлов модов получены; counts.statCounts содержит грубый счётчик объявлений, не нормализованную таблицу аффиксов.
- screen.py реализует совместимость базовых тегов согласно postfix-логике CalcTools.lua. Tier > 0 — только первичный фильтр: не доказательство возможности добычи. 290 x 484 = 140360 пар; 37016 прошли структурную проверку. 93 записи навыков попали в список для ручного исследования по признакам мультихита, триггера, прокси, масштабирования и цепных эффектов. Это не рейтинг мощности.
- test_screen.py: 6 тестов прошли.
- hypotheses.py: первые сценарные оценки коэффициентов, не финальный DPS.

## Стартовые гипотезы (не рейтинг)
1. Master at Arms / Brinerot: Brinerot Arc при 20 уровне 187% base multiplier, cooldown 0.15 s; Deadly Current создаёт второй Conduit, даёт дополнительный chain; Lightning Strikes добавляет способ активации. Если каждый Conduit независим и попадает хотя бы раз, условный вклад двух дуг 24.93 нормализованных единиц среднего оружейного попадания в секунду до модификаторов. Если cooldown общий, 12.47. Нельзя считать 5 projectiles как 5 попаданий по боссу. Проверить время активации, shared cooldown, оружейные сеты, возможность удержать босса возле объектов и наличие бюджета восхождения. Сильная потенциальная связка clear + boss.
2. Infiltrator / Dart Traps + hazards: 116% на 20 уровне, 0.3 s cooldown, 6 stored uses, четыре снаряда. Expert Planning даёт дополнительное использование и 30% cooldown recovery (если применимо). Условная производительность при одном попадании на активацию: 3.87 оружейного эквивалента в секунду; при 30% recovery 5.03. Не предполагать 4 попадания, независимый recharge или бесконечные триггеры. Проверить фактическую скорость активации hazard и применение poison.
3. Shaman / Druidic Champion, Furious Wellspring: эффект more spell damage от текущей ярости; регенерация от maximum Rage и модификаторов восстановления маны; но навыки получают +5 Rage cost. Rageforged II — ещё 35% more при расходе 10 Rage с 30% шансом не расходовать. Изучить навыки с большим уроном за одно применение и длительными вторичными эффектами, чтобы поддерживать высокий текущий Rage. Сценарии ресурса не доказывают достижимость 100 Rage.
4. Oil Barrage: empowered канал содержит несколько последовательных снарядов, которые потенциально могут попадать по одной цели. В data имеется расход Power Charge каждые 1500 мс, нужно проверить снабжение зарядами в бою с боссом, время разгона 350% use time, попадания и реальные теги поддержки; не использовать автоматическое умножение на три.
5. Tempest Flurry + Tempest Bell: серия из нескольких ударов и отдельный Final Strike; Bell ограничен 10 hit и 0.3 s shockwave cooldown. Исследовать темп ударов, отдельные hit limits и взаимодействия восхождений. Не считать каждый быстрый удар колокола отдельной shockwave.

## Запуск (Python 3, без внешних пакетов)
    python screen.py
    python -m unittest -v test_screen.py
    python hypotheses.py

## Ограничения / следующий этап
- Полный PoB не запущен: прямое получение репозитория в текущей среде не прошло проверку TLS; отдельных исходников достаточно для каталога, не для выполнения всего движка. HeadlessWrapper.lua и Linux CI подтверждают возможность запуска, но локальный запуск ещё не проверен.
- Не использовать index.skills.constants для итогового DPS: одноимённые stat keys разных statSets сведены в словарь, последний вариант перезаписывает первый. Требуется полноценный парсер statSets/levels с привязкой к режиму навыка, качеству и версиям.
- Прямые пары не проверяют одновременное использование пяти support, изменяемые addSkillTypes/excludeSkillTypes, оружие, экипировку, семью support и ограничения meta/minion/trigger. Tier 0 (297 не-support записей) сохранены для предметных/ascendancy эффектов.
- Отсутствуют итоговые правила применимости аффиксов, симуляция навыков во времени, реальные цены и обязательный контроль ошибок опубликованного патча/PoB. Далее: нормализовать statSets, собрать механики из свежих hotfix, протестировать движок, построить кандидатов и бюджетные сценарии. Не сравнивать сконфигурированный DPS до выполнения этих проверок.

## DEV0.2 (17.12.2026)
См. DEV0.2_ANALYSIS_RU.md — числовой аудит и сценарии Infiltrator (Hazards и Gas Arrow), Brinerot, Siphoning Strike. Добавлены parse_tables.js, numeric_modes.jsonl, mode_math.py, candidate_scenarios.py, результаты и unit-тесты. Запуск из каталога: `python -m unittest discover -v`, `python mode_math.py`, `python candidate_scenarios.py`. Требуется лишь Python 3 (для пересборки raw Lua таблиц дополнительно Node.js и исходники соответствующего тега PoB). Номинальный поисковый экран не является таблицей DPS и не ранжирует полные билды. Сверка текущих хотфиксов частичная.

## DEV0.3 (17.12.2026)
См. DEV0.3_ANALYSIS_RU.md — пять кандидатов, их деревья, setup и ограничения, новые сценарии ловушек и Amazon. Пересобрать: `python tree_plan.py`, `python build_configs.py`, `python amazon_crossbow.py`, `python -m unittest discover -v`. Данные доступны без сети, для работы требуется Python 3. Выдача не является импортом PoB; реальные цены и механики требуют последующей проверки.

## DEV0.4 (17.12.2026)
См. DEV0.4_ANALYSIS_RU.md. Пересобраны деревья с учётом комбинированных штрафов защиты; 9 примеров редкой экипировки для трёх профилей, модель попаданий, маны и восстановления зарядов. Запуск: `python tree_plan.py && python build_configs.py && python gear_model.py && python combat_model.py && python -m unittest discover -v`. Варианты текущего и будущего патча разделены. 35 тестов проходят, но это не тест клиента; цена и фактическая зачистка пока не проверены.

## DEV0.5 (17.12.2026)
См. DEV0.5_ANALYSIS_RU.md. Межклассовая матрица: 120 маршрутов (360 стадий), 37 926 connected ordinary ascendancy allocations (4 378 наборов notable). Новые сценарии: Lightning crossbow Stormblast/Galvanic, Storm Lance Stormweaver, Whirling Blades/Blade Vortex, относительный TTK Witchhunter. Важно: найдено противоречие coefficients Stormblast/Galvanic между patch history и таблицей, использована консервативная таблица. Запуск: `python crossclass.py && python dev05_mechanics.py && python -m unittest discover -v`. 45 тестов. Не является PoB import или клиентским benchmark.

## DEV0.6 (17.12.2026)
См. DEV0.6_ANALYSIS_RU.md: сравнение Amazon, Witchhunter и Invoker с арбалетом, 1530 проверенных доступных комбинаций оружия внутри заданных групп, 2916 сценариев чувствительности, 8-point ascendancy unlocks, исправлено понимание leech (одна instance) и добавлен бюджетный ресурсный вариант Oisín's Oath. Приведены цены реально проверенных валютных сделок по камням и орбам, но не rare gear. Первая рабочая спецификация сборки-кандидата для раннего и позднего эндгейма. `python dev06_compare.py && python -m unittest discover -v` — 53 теста. Числа условны, не PoB import и не подтверждённый игровой DPS.

## DEV0.7 (17.12.2026)
См. DEV0.7_ANALYSIS_RU.md: Storm Lance/Explosive Spear/Lightning Spear (Amazon, Invoker, Stormweaver) и Infiltrator Weaver + Izaro (Poison/Fire и Freezing/Concussive). Реализованы FIFO лимит копий/ловушек, наличие зарядов, восстановление, задержки, раздельные глобальный CDR Izaro/локальный CDR бросков и чувствительность к перекрытию. 8 520 комбинаций и 5 616 сценариев, 62 проверки. `python dev07_alternatives.py && python -m unittest discover -v`. Условная сравнительная математика, не финальный рейтинг или измеренный DPS. Полные варианты в comparison_DEV0.7.json.

## DEV0.8 (17.12.2026)
См. DEV0.8_ANALYSIS_RU.md — заклинания, 337 553 проверенных комбинаций класс/стадия/оружие в прокси-отборе, 216 вариантов после числового сравнения, 7992 сценария чувствительности. Нормализованные caster базы, 6 маршрутов, модель Inevitable Critical Hits с аддитивным штрафом, CoC с cap энергии, Comet + Living Bomb с конечным учётом маны и инфузии. Дополнительно refined Oracle и Stormweaver на обычных rare affixes, бюджет гнёзд. Запуск см. в отчёте. 73 теста, не live DPS, реальные цены полноценной экипировки и измеренный clear speed не установлены.

## DEV0.9 (17.12.2026)
См. DEV0.9_ANALYSIS_RU.md: Gas Arrow + Toxic Growth/Poisonburst (Pathfinder/Assassin/Amazon), базовые скелеты (Infernalist/Lich/Tactician), конечная модель Siege Ballista и границы Spell Totem, Twister + Whirling Slash. 28 650 проверенных конфигураций и 3 388 сценариев, 9 маршрутов, 85 тестов. Разные прокси зачистки не подменяют единый рейтинг. Точные сборки в comparison_*_DEV0.9.json, ограничения и команды запуска в отчёте. Не PoB import и не измеренный DPS.

## DEV0.10 (17.12.2026)
См. DEV0.10_ANALYSIS_RU.md: единые PvE-сценарии с конечным HP, маной, уклонением, перемещением между пачками, фоновыми reload, расчёт overkill, уточнение Witchhunter/Arc/Stormblast. 40 конфигураций, 32 варианта прокачки камней, 460 конфигурация-сценариев (5 520 испытаний) и 60 границ Decay; 100 unit tests. Весовая таблица 165 proxy points, 25 доступности не присвоены без rare prices. json comparison_DEV0.10 / ranking_DEV0.10 / crossbow_ladder_DEV0.10. Запуск скриптов указан в отчёте. Не PoB import, не измеренный DPS.

## DEV0.11 (17.12.2026)
См. DEV0.11_ANALYSIS_RU.md: пер-hit расчёт Stormblast/Galvanic/Explosive Shot, Shock/Exposure/качество/перезарядка, проверка rain-имплисита Gemini, 14 400 вариантов оружия, 667 замен поддержки, 1 119 перестановок дерева и 579 вариантов экипировки. 8 финалистов на уровнях 85/90 с независимым holdout и условная внешняя база Runemastered Dyad. 115 unit tests. Witchhunter выигрывает парное сравнение с Amazon; не измеренный DPS, не подтверждённая цена rare gear. Запуск: python dev11_optimize.py; python dev11_special.py; python dev11_report.py; python -m unittest discover -v.

## DEV0.12 (17.12.2026)
См. DEV0.12_ANALYSIS_RU.md: 290 активных камней, 27 восхождений, 53 838 структурных кандидатов в очереди, 685 ID баз, 955 940 комбинаций выбранных групп обычных аффиксов, 11 043 локальных числовых оценок, 450 маршрутных пар и 197 010 проверок комбинаций ordinary notable. 238 конечных ресурсных сценариев и 133 теста. Это широкий предварительный отбор, не завершённый глобальный рейтинг. Локальный Git и CI подготовлены. Запуск новых стадий: `python dev12_catalog.py && python dev12_weapon_screen.py && python dev12_routes.py && python dev12_synergy_bounds.py && python -m unittest discover -v`.

## DEV0.13 (17.12.2026)
См. DEV0.13_ANALYSIS_RU.md. Кинжалы Viper Strike / Pestilent Volley / Shroud, Leap или Fireball Infiltrator и меч Perforate / Haemorrhage. 41 895 комбинаций, 26 232 прошли ограничения, 42 финалиста, 1 344 контрольные абляции, 288 независимых grid-испытаний. Усложнённые ротации обычно проигрывают прямым в boss-сценарии. Сохранять альтернативы, не считать локальный результат глобальным победителем. Пересчёт: `python dev13_melee.py && python dev13_ablation.py && python -m unittest discover -v`.

## DEV0.14 (17.12.2026)
См. DEV0.14_ANALYSIS_RU.md — пять ротаций Blade Vortex/Impale и bear, wolf, wyvern. 46 506 комбинаций, 25 300 допустимых, 46 финалистов, 5 920 сценариев включая абляции, 23 восхождения. Конечные запасы клинков, Rage/Glory, power charges и paid channels; отдельный INT gear template. Witchhunter bear приблизился к арбалету на dense clear, но уступил на боссах. Расчёт: `python dev14_forms.py && python -m unittest discover -v`.

## DEV0.15 (18.12.2026)
См. DEV0.15_ANALYSIS_RU.md — общие/раздельные деревья 0/8/16/24, согласованные generic attributes, одинаковая nonweapon gear/ascendancy, locked weapon mark и bear/crossbow. 496 попыток сборок, 325 допустимых, 3779 сценариев, 166 тестов. Три набора пока только валидатор, не итоговая оптимизация Master at Arms; snapshot метки — отдельная чувствительность. Запуск: `python dev15_weapon_sets.py && python -m unittest discover -v`.

## DEV0.16 (18.12.2026)
См. DEV0.16_ANALYSIS_RU.md — конечные Elemental Weakness и Sniper's Mark + Charge Regulation, снаряжение с INT, 0/8/16/24 очков, абляции сохранения эффекта, 9186 сценариев и 174 теста. Curse выгоден ситуативно; Amazon +6% mobile boss с regulation, Witchhunter +0.7% (модельные оценки). Запуск: `python dev16_utility.py && python -m unittest discover -v`.

## DEV0.17 (18.12.2026)
См. DEV0.17_ANALYSIS_RU.md — Eviscerate на отдельном мече, Charge Inhibitor вместо существующей поддержки, конечные Frenzy, 67 числовых charge-режимов. 1960 sword attempts, 1319 допустимых; 336 допустимых support swaps, 6347 сценариев, 182 теста. Witchhunter Stormblast Inhibitor +4.3% mobile boss, но хуже rare packs; меч не окупается. Пересчёт: `python dev17_charge_catalog.py && python dev17_spenders.py && python dev17_inhibitor_extend.py && python -m unittest discover -v`.

## DEV0.18 (18.12.2026)
См. DEV0.18_ANALYSIS_RU.md — Lightning Arrow/Rod, Barrage, Rain of Arrows, Spiral Volley, конечные Frenzy, редкие колчаны, 31 допустимая crossbow/bow role pair, 12608 сценариев, 191 тест. Rain наиболее перспективен среди рассмотренных луковых моделей; не глобальный рейтинг луков. Пересчёт: `python dev18_bows.py && python dev18_refine.py && python dev18_rods.py && python dev18_sensitivity.py && python -m unittest discover -v`.
