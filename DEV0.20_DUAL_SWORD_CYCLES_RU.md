# DEV0.20 — первые конечные ротации двух одноручных мечей

18 декабря 2026. Сохраняем требования DEV0.19. Это локальный математический эксперимент, не реальный DPS, не готовое дерево, не цены и не рейтинги полной сборки.

## Модель
dev20_sword_cycles.py: одна шкала времени для атак, маны, зарядов, обмена наборов, истечения баффов, накопления Wind Blades, откатов и синтетических целей. 156 обычных строк + 168 строк чувствительности, каждая по 16 seeds, 5184 прогона. 13 тестов новой модели, все 213 тестов проекта пройдены.
- Сравнение при двух условных редких мечах по 100 физического урона за попадание каждой рукой, 2 APS, уровень камня 20, качество 20 (без полного дерева/экипировки). Greentusk в сценарии имеет 30% урона редкого меча, варьируется 20-50%. Это входной параметр, не реальный рыночный pDPS.
- Мана 600, восстановление 30/60/120 в секунду, контакт 75/100%. Переключение 0.1/0.2/0.4 с за переход. 120 секунд и отдельные 600-секундные проверки. Модель не учитывает анимации реальной игры, входящий урон, полные цены, защиту, критический множитель, доп. Parried damage, взрывы Engage, сокеты, tree/ascendancy trade-offs.
- Eviscerate: коэффициент 2.65 на руку, 140% базы скорости, 480% more на повторных ударах; 4 удара на заряд с 20 quality; первый удар медленный как предположение; +5% за предыдущий удар линейно (сверено со снимком модели DEV0.17). Блокируется получение Frenzy на весь skill-use. Kill extension только при фактической смерти обычного врага в игрушечной карте. Каждая рука может промахнуться. Не начисляем вторую руку при смерти цели от первой.
- Wind: 20% до защиты, кап 10, двухсекундный таймер. Rending Dash x4.75 для накопленного, own hit 2.17 одним эквивалентом руки (точная hand semantics неизвестна), откат 4.1/1.3, время атаки учтено. Не выдаём заряд за убийство отсроченным Wind Blades, которое не было прямым убийством Dash. Варируем пересечение волны и замену стаков. Низко оценённый режим: обновляем Slicing после истечения; не кредитуем +flat damage, дополнительное продление при раннем обновлении и двойное масштабирование. Вся модель сравнивает только отдельные базовые циклы.
- Сравнение источников Frenzy: Sniper's Mark (6 сек, крит как условие, 3 заряда на боссах / 1 на обычном), Combat Frenzy (условный доступный proc freeze/electrocute/pin, не автоматический от физического удара; 30 Spirit), Blood Rage + Rage II (5 Rage за melee hit, не чаще 0.5 с; трата Rage, 33 life, 8 s cd; Surpassing Chance), Elegant Hubris: Eternal Fervour (10% on hit, не учтены цена и поиск seed), Greentusk либо постоянно в руках, либо вспомогательный набор с двумя редкими мечами для DPS. Yield Greentusk 1 или 3 условно; порядок хитов требует теста. Заряды истекают после 15 с, предел 3-5. Генерация сверх капа отбрасывается.
- Проверены 10/25/35% сохранения при расходовании (35% — гипотеза сложения 10% качества и 25% Perpetual Charge, не подтверждение stacking). При варианте поддержки только spender получает 130% cost multiplier; не начисляем бонусы альтернативного support socket. Два отдельные шанс-ветки удвоения benefits: 25% Heightened Charges, 50% Deadeye Thrilling Chase (в том профиле также 50% chance extra on gain/Avidity). Не складываем без проверки.
- Игрушечная карта: 8 обычных целей по 1100 HP, 0.65 s переход между пачками. Filler имеет 1-3 контакта. Это только проверка реакции на kills и overlap; не реальные T15. Crit на Sword Slash/прочие direct hits — событие для генерации, не бонус урона.

## Главный контроль: изолированный босс
120 секунд, 2 APS, мана +60/сек, контакт 100%, 3 max Frenzy, сохранение 10%, условный Greentusk yield=3:
| Источник | Eviscerate норм. ед/сек | Wind норм. ед/сек |
|---|---:|---:|
| Sniper's Mark | 1949.1 | 1220.5 |
| Combat Frenzy | 1131.2 | 1290.3 |
| Eternal Fervour | 1369.2 | 1272.0 |
| Blood Rage + Rage II | 1294.4 | 1470.8 |
| Greentusk постоянно | 1131.4 | 376.3 |
| Greentusk + swap на rare/rare | 3565.1 | 1217.8 |
Sword Slash baseline 808.6 (no supports/stance/crit, 1 target).

Eviscerate+swap в том же профиле 600s: 3422.7 vs 3565.1 за 120s, восстановление маны ограничивает sustained output (60.83 spent/s с начальным запасом). Смена +30 маны/с и 75% контакта даёт 1672.5; +120 и full contact 4227.3. Варьирование yield и swap cost: при прочих выбранных условиях и 1 charge -> 1800-2227; при 3 -> 3420-3653. Не считайте это игровыми DPS.
Deadeye proxy на 3 charges +50% double +50% extra charge: 5887.6 против 3565.1 (с теми же условными мечами, без cost of foregoing других узлов восхождения). Это обосновывает отдельную проверку Deadeye, не выбор восхождения. 25% double proxy: 4699.2, не учитывает конкурирующую поддержку. С реальным деревом вывод может поменяться.
Wind path более экономна по мане; Rage источник даёт 1470.8, 87.0% uptime против mark 89.5%, но Rage itself повышает удары; не сравнивать как законченное построение. Нужна реализация Cyclone и других источников hit density, раннего обновления, духа/поддержек; иначе рано отбрасывать Wind.

## Источники и проверка
- https://poe2db.tw/us/Eviscerate, https://poe2db.tw/us/Engage, https://poe2db.tw/us/Greentusk, https://poe2db.tw/us/Sword_Slash
- https://poe2db.tw/us/Slicing_Winds, https://poe2db.tw/us/Rending_Dash, https://poe2db.tw/us/Pre-mitigation_Damage
- https://poe2db.tw/us/Snipers_Mark, https://poe2db.tw/us/Combat_Frenzy, https://poe2db.tw/us/Blood_Rage, https://poe2db.tw/us/Rage, https://poe2db.tw/us/Rage_II
- https://poe2db.tw/us/Eternal_Fervour, https://poe2db.tw/us/Deadeye, https://poe2db.tw/us/Heightened_Charges, https://poe2db.tw/us/Perpetual_Charge, https://poe2db.tw/us/Frenzied_Riposte (новая гипотеза, не симулирована)
- https://www.poe2wiki.net/wiki/Charge ; https://mobalytics.gg/poe-2/profile/thatsrealneato/builds/greentusk-eviscerate-master-at-arms-the-most-anime-build-ever (проверяем заявленный механический эффект, не переносим билд).
Pinned PoB numerical modes cross-check Eviscerate, Engage, Rending Dash, Slicing Winds, Rage II. Различия версии 1.0.0c и игровая проверка по-прежнему нужны.

Следующее: реальные sword base stats и два набора с легальным распределением очков; отдельные class route candidates (Deadeye, Master at Arms, Amazon, Witchhunter, etc.); полный выбор supports/Spirit и внешних механик, Cyclone/Perforate и item-granted. Новый расчёт не исключает остальные 8 ветвей или восхождения. Выводы только условные.
Запуск: python dev20_sword_cycles.py ; python -m unittest test_dev20 -v
