# DEV0.18 — луки: конечные заряды, дождь стрел, Barrage и Lightning Rod
18.12.2026. Срез данных 1.0; live hotfix отдельно не проверен.

## Реализовано
- 40 базовых финалистов (4 восхождения × 2 стадии × 5 политик: arrow/rod/barrage/rain/spiral), 16 refinements на 90 уровне, 8 вариантов оптимизации нескольких Rod. Master at Arms не попал в поиск: в данных у него только 2-очковый план, прежний 8-очковый фильтр исключает его; отдельно нужен валидатор трёх наборов.
- Обычные луки из Pareto frontiers DEV0.12, белый колчан с implicit, затем реальный редкий Broadhead Quiver с четырьмя проверенными affix groups (DamageWithBowSkills, PhysicalDamage, GlobalIncreaseProjectileSkillGemLevel, Dexterity), альтернативные связные деревья, mark level 7/16. Не измерена цена. Исправлена обработка bow-specific damage и Dex requirements в derive, не изменяя прежние семейства.
- Frenzy: метка даёт заряды только при завершённом потреблении, ограниченная ёмкость/истечение. Deadeye Avidity и Thrilling Chase, Tailwind на использовании. Нет бесплатных зарядов или гарантированного критического удара.
- Spiral Volley: максимум одно попадание по цели за применение, расход всех имеющихся зарядов, 100% more при расходе и 60% more за заряд, шанс удвоения эффекта. Полный контакт со всеми целями не гарантирован.
- Rain of Arrows: расход 1 заряда, +150% стрел, максимум одно активное дождевое поле, ограничение 0.12 s между успешными попаданиями по цели, частота падения и конечный запас. Реальная геометрия и ускорение charged rain неизвестны: параметризованы. Шаг 0.05 s консервативно округляет ограничения.
- Barrage: отдельная стоимость и cast, 2 повтора + 1 за заряд, less damage, ограничение CD с attack time, finite buff и repeats; только Lightning Arrow и Lightning Rod, занятость до конца repeats. Perpetual Charge и Heightened Charges по данным поддержки; не начисляется непроверенный refund от quality.
- Lightning Rod: максимум 10 (консервативный pinned cap), 8 срабатываний на стержень, 20 s длительность, CD 0.1 s, отдельная геометрия chain/contact, без рекурсии. Multishot II заменяет существующий support, 3 rods на применение с less damage/skill speed. Lightning Arrow одна цель + дополнительные beams на различных целях (прямой hit используется как приближение beam damage).
- 31 допустимая двухсетевая пара crossbow+bow: одно общее дерево, 0/8/16/24 specialised, одни атрибуты общих узлов и nonweapon gear/ascendancy, колчан только для лука. Раздельные boss/pack роли моделируются отдельными боями, не суммируются.

## Объём
12960 исходных комбинаций / 8680 допустимых; 3648 refinements / 3648 допустимых; 120 multi-rod / 120 допустимых; 80 пар / 31 допустимая. Числа учитывают попытки и повторяющиеся конфигурации, не уникальные билды. 960 screening + 5120 holdout + 512 sensitivity + 992 pairs + 768 refine screening + 2048 refine holdout + 480 rod screening + 1152 rod holdout + 576 refine sensitivity = 12608 боевых сценариев. 191 тест.

## Результаты (90, редкий колчан, обычные affix templates)
| Восхождение | Политика | Mobile boss DPS | Hard boss DPS | Dense kills/min | Rare kills/min |
|---|---|---:|---:|---:|---:|
| Witchhunter | Rain | 51211 | 32571 | 98.2 | 37.5 |
| Witchhunter | Rod | 48385 | 27837 | 86.5 | 31.5 |
| Witchhunter | Multi-Rod | 49174 | 28651 | 86.5 | 31.50 |
| Witchhunter | Barrage | 46946 | 26190 | 86.5 | 31.5 |
| Witchhunter | Spiral | 34727 | 21985 | 40.4 | 10.8 |
| Assassin | Rain | 43278 | 31628 | 71.4 | 32.6 |
| Deadeye | Rain | 36612 | 28136 | 71.6 | 30.8 |
| Amazon | Rain | 36580 | 26674 | 71.0 | 31.2 |

Rain Witchhunter: 51211 с меткой, 45717 без метки, 33574 один Lightning Arrow; диапазон 40286–72683 при synthetic contact и speed grid. Multi-Rod Witchhunter 49174 vs 48385 обычный Rod (+1.6%, разные группы/target count); диапазон 37137–69902. Barrage не универсальная прибавка в рассмотренной ротации. Deadeye Barrage 34263 vs 33358 Rod (+2.7% между конфигурациями); это не утверждение о всех Repeatable skills.

Лучшая найденная пара роли (Witchhunter, 16 специализированных очков, Rain) — 56051 bow boss vs 189659 crossbow boss на той же связке. Лучшая проверенная плотная зачистка bow в паре Witchhunter 94.5 vs 131.5 crossbow. На 85 у Amazon не найдено допустимых пар из ограниченной очереди. Никакого суммирования boss DPS разных оружий.
DEV0.17 Witchhunter Inhibitor 194295 / hard 55571 / dense 131.8 — прежний ориентир. Ни одна рассмотренная луковая конфигурация его не вытеснила.

## Существенные ограничения
Это НЕ доказательство слабости луков или Deadeye: отсутствуют Mirage Deadeye, Called Shots, иные генераторы (Combat Frenzy, pin/freeze/electrocute, kill-based), полноценные эффекты chain/projectile speed / quiver scaling / socketed runes, рыночная оптимизация, реальные размеры цели и анимации. Пассивный crit parser ограничен точными обычными формулировками, а узлы ascendancy, активирующие отдельные skills, не получили бесплатный урон. У Rain не начислен дополнительный quality damage из текущего web описания, если он отсутствует в закреплённом числовом наборе. Динамика shock упрощена (20%, без отдельного magnitude), repeat events и отложенные попадания могут продолжаться во время dodge, bolt/rod interactions приближённо. Не включены все луковые навыки, уникальные предметы, прочие классы или три набора. Полный 190-весовой рейтинг не обновлён: на screening условная нормировка boss 180k/clear 130 (равные веса), без новой оценки цены, удобства или защиты.
Следующий шаг: Power/Endurance-spenders, отдельный поиск настоящих генераторов, Master at Arms, потом калибровка моделей прежде чем окончательно отбрасывать семейства.
Пересчёт: python dev18_bows.py; python dev18_refine.py; python dev18_rods.py; python dev18_sensitivity.py; python -m unittest discover -v.
