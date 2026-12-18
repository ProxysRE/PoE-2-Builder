# DEV0.30 — конечный Ward, автоматизация Impale, Maligaro's Extraction
18.12.2026. Пользователь подтверждает доступность 150–160 Spirit; больше не штрафуем эту сумму как дефицит. Требуемые резервирования всё ещё проверяются, но Spirit не основной критерий. Веса прежние: 60/20/60/25/25.

## Изменения
- Конечный Runic Ward: 600, базовое постоянное восстановление 5%/сек, 30/сек. У Repulsion Wave расход 15, дополнительный сценарий 47 (если расходуется и проклятие), условный интервал 2.5s, у Manifestations расход 22 (сценарий L16), 5 запасённых uses, .5s восстановление, 10s lifetime с качеством, max 12. Нет автоматического восстановления на kill, нет бесплатного Ward. В holdout резерв 100 на защиту. Не моделируется фактический расход Ward на входящий урон, не оценена выживаемость.
- Repulsion/Manifestations создают Impale; прямой DPS их ударов не засчитывается. Minion Impale без бонусов игрока и без spectral inheritance. Частота 0.4/1 landed hits/s с каждого миньона — чувствительность, не измерение.
- Maligaro's Extraction отдельно: max 50 извлечённых Impale, группировка в клинки, ограничение 12 тиков/use в модели, попадание .5, задержка release/travel 0.15s, не даём бесплатно дополнительные снаряды. Истинная геометрия, темп и число клинков требуют проверки.
- Rage: 3/hit (условно), общий лимит прироста раз в .5s, decay после 4s, cap30, +1% more attack damage/Rage; Tacati 2% faster/Rage, сокращает длительность с сохранением total poison для фиксированного raw. Не учитывается конкуренция с Darkness. Rage III ускорение не включено; support compatibility и мана ещё не сверены полностью.
- Исправили устаревшее описание Brutality II из предыдущего research note: 1.0 даёт 30% gain as extra Physical, не запрещает Chaos. Не циклим gain-as эффекты. Гемы группируются по профилям; фактические support sockets/атрибуты ещё требуют итоговой проверки.
- Исправлены генераторы EK/WB: 2x/3x Impale magnitude (не 2.5/4). У Instilled Venom добавили 15% increased duration. WS меняется с 0.15s overhead, но отдельные 24 очка дерева пока не оптимизированы. Деревья Shadow и Ranger из DEV0.29, не готовые персонажи.
- Оптимизация opener сравнивает автогенерацию, ручные Ethereal Knives и Shroud + Knives. Старт без предварительно накопленных клинков.

## Источники
https://poe2db.tw/us/Runic_Ward
https://poe2db.tw/us/Repulsion
https://poe2db.tw/us/Verisium_Manifestations
https://poe2db.tw/us/Maligaros_Extraction
https://poe2db.tw/us/Brutality_II
https://poe2db.tw/us/Rage
https://poe2db.tw/us/Rage_III
https://poe2db.tw/Tacatis_Ire
https://poe2db.tw/us/Pathfinder
Существующие билды и подробности: DEV0.30_DAGGER_COMMUNITY_AUDIT_RU.md.

## Результаты
139 конфигураций ×4 +64 holdout ×8 =1068, 72 opener/cap sensitivity ×4 +64 holdout ×8 =800, 10 Pathfinder branch ×8 =80. Итого 1948 финальных прогонов без повторных технических; 296 unittest (8 новых).
Все сравнения номинальное оружие 608.2465 raw DPS; это не равная цена. Dagger level20, contact .8 orbit .65, bow typical (bow contact .95 и другая геометрия). 
- Infiltrator BV без автоматизации 177232/228386 (30s/120s).
- BV Swarm only 304703/388496.
- BV Swarm + Repulsion + Manifestations 407859/494802; 5s 14035, 15s 276609, от чистого старта. 600 Ward, 15 Repulsion cost, no defense reserve. 
- Maligaro shooter Swarm only 233273/298417; actual overlap unverified, это не окончательное ранжирование механик.
- Viper Strike + Bite first pass 93422/113878; данный вариант не учитывает весь набор Assassin и все поддержки.
- Pathfinder BV both doubled max poisons, half duration: 158816/191244; контроль с отключённым узлом в отдельной серии достигает 226634 (30s; 8 seeds), не оптимизирован дальше.
- Fubgun DEV0.28 typical L26: 469226 / 462208 / 461277 / 456432 (5/15/30/120s). L20: 325650 / 346737 / 371193 / 377808. Та же номинальная база, сценарии атаки различаются.
- Независимая чувствительность opener: выбран knives, group threshold3. С 100 Ward reserve и cost 47, at contact .8 threshold200k:
  * без arm extra extraction и без спектрального+poison combo, manifest .4: 20651/197774/286683/357420.
  * без arm extra, спектральное+poison combo, manifest .4: 25245/243182/335502/391110.
  * с arm extra и спектральным+poison combo, manifest .4: 32739/276446/413514/486013.
  * с arm extra и спектральным+poison combo, manifest 1: 29821/288626/395752/469578.
  Эти профили не являются доверительными интервалами. Geometry/ailment threshold/uptime сценарии из старых тестов остаются условными. 5-секундные окна важны, т.к. сильный steady-state не означает быстрые убийства. Переход на L20 позволяет относительное сравнение, но не реальную эффективность T15. 
- Старт без клинков медленный, preloading с предыдущих паков не оценивался. Не объявлять победителя по DPS. Пики 120s близки к ориентиру, короткие фазы сильно уступают.

## Дальше
1) Сравнить подготовленный Blade Vortex на входе в босса и чистый старт; отдельно уменьшить время накопления с сильными стартовыми ядами/Plague Bearer/Whispers of the Damned.
2) Проверить Weapon Set 2 для другого payoff, фактическое распределение 24 пассивок, Cinquedea/Amanamu, budget gear and supports.
3) Отдельно оценить clear (оба Herald, plague spread, projectile/chain, пакеты) по такому же приоритету 60. Assassin не отсечён. Не использовать непроверенные 50 снарядов в одну цель.
4) После исправлений полноценный контроль с Fubgun и реальные расценки. 
Никаких live DPS/PoB или цены не заявляем. В коде решения приняты как приближённые сценарии, включая стандартный набор отклонений прошлой версии.
