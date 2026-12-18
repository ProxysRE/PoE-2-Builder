# DEV0.23 — выбор восхождения для двух мечей (частичный скрининг)
Цель не поменялась: T15+, веса 60 boss/60 clear/20 survival/25 gear/25 comfort,
без ручного парирования. Общая механика DEV0.22: Gladiator → Eviscerate
по боссу, Cyclone/Sandblast по карте. Eroding Sands, Perpetual Charge,
Brutality II, Efficiency II, Bloodlust, Heightened Charges, Herald of Blood.
В этой версии на Cyclone тестируется Sandstorm вместо Wind Blades/Dash.
Два редких меча для урона и Greentusk/Engage либо Sniper's Mark для Frenzy.

## Модель
Сценарии: 100 и 250 условного физического урона на руку, 2 базовых APS,
100% increased damage, 25% increased speed, 15% crit chance, 200% крит.,
3000/9000 гипотетической брони, 2200 HP обычных мобов, 120s, 60 маны/с.
Это одинаковая КАЛИБРОВОЧНАЯ гипотеза, не уровень 90 и не легальный
оптимизированный tree каждого класса. Crit roll теперь общий с Mark;
+77% increased critical DAMAGE BONUS (+15% quality) у Mark учтён без
повторного применения. Герои не имеют бесплатных уникальных предметов.

Все 27 восхождений в аудите. Семь частично численно реализованных,
их требуемые узлы существуют в стандартных допустимых <=8 pts маршрутах
прикреплённого снимка PoB. Недостающие или нечисленные узлы, малые
узлы восхождения, динамические ветки и различный старт дерева не оценены.

- Deadeye: Avidity, Thrilling Chase, Gathering Winds (6 pts).
  50% дополнительный заряд при получении; 50% двойной эффект Frenzy,
  совместное сложение 25% Heightened Charges — гипотеза/сценарий.
  Tailwind фиксирован 5 stacks из-за отсутствия входящих атак; 0–10 sensitivity.
- Amazon: Critical Strike, Penetrate, Predatory Instinct, In for the Kill (8).
  +25% локальной accuracy меча к flat phys, 160 accuracy/20% excess
  hit (условно); 45% жизни противника занимает Weakness, временное
  окно 50% приблизительно; +25% more и 20% more taken, 40% increased
  speed. Обычная пачка без Rare, бонус слабостей только в boss.
- Witchhunter: Witchbane, No Mercy, Zealous Inquisition (6).
  Концентрация 30% условной boss HP 300000; 0–40% more, на карте 10%
  взрывов по соседям с физическим уроном 100% максимума HP. Culling,
  Decimating Strike и 100 weapon set points не оценены.
- Warbringer: Anvil's Weight, Imploding Impacts (4). 10% фактического
  hit damage как break, отрицательная броня до -base. Точная формула
  negative armour не подтверждена; бонус 0–50% в sensitivity, 25%
  при полном overbreak в главном профиле. Не считать точным DPS.
- Gemling: Integrated Efficiency + Gem Studded (4). По цвету каждой
  поддержки: 20% increased damage/6% speed/20% crit increase
  (предполагаемый base crit 5%). В текущем loadout большинство red,
  blue cost discount не начислен. Остальные эффекты не оценены.
- Titan: Hulking Form (4, включая Colossal Capacity). +50% от условной
  части малых общих пассивок (60% increased damage, 20% inc speed).
- Assassin: Reaper's Touch (2), 15% more против Unique. Без накопления
  Reaper's Touch, Mark и Soul Contracts.

## Результат
128 основных сценариев, 46 sensitivity, по 6 seed — 1044 симуляции.
Доп. 18 сценариев cap 3/4/5, 8 seed — 144. Итого 1188.
245 автоматических тестов (9 новых), прошли.

Сценарий: rare_hit=250, armour=9000, cap=3, green_swap.
| Восхождение | Условный boss DPS | Убийств/мин |
|---|---:|---:|
| Neutral | 44003 | 167.08 |
| Deadeye | 69266 | 169.25 |
| Amazon | 72032 | 172.33 |
| Witchhunter | 61689 | 178.42 |
| Gemling Legionnaire | 61326 | 176.08 |
| Warbringer | 55336 | 167.00 |
| Titan | 52036 | 174.58 |
| Assassin | 50692 | 167.08 |

Средняя относительная эффективность в четырёх matched scenarios
(не итоговый рейтинг) по boss/clear, green_swap:
Deadeye 1.561/1.012; Amazon 1.789/1.045; Witchhunter 1.398/1.074;
Gemling 1.386/1.043; Warbringer 1.249/1.016; Titan 1.173/1.038;
Assassin 1.151/1.000.

Генерация Greentusk в 1 заряд вместо 3: при HP 2200, armour 9000,
rare_hit 250 — Deadeye 55868, Amazon 49874, neutral 32623.
Вариант Sniper's Mark исключает смены оружия, но более медленный
генератор. Он пока без поддержек и без отдельной Mark специализации.

## Увеличение cap
Дополнительная одинаковая экипировка не доказана: cap 4/5 имеет
альтернативную стоимость. Установив условно 3, 4, 5 charges:
| Asc | cap=3 | cap=4 | cap=5 |
|---|---:|---:|---:|
| Deadeye | 69109 | 95306 | 124046 |
| Amazon | 70471 | 91668 | 111937 |
| Neutral | 45152 | 60881 | 73701 |

Если Greentusk не даёт нужного числа зарядов, Deadeye может выиграть
за счёт Avidity. Нельзя считать 5 charges бесплатными: Fervour +1,
Darkray Vectors +1, glove corruption или bonded Idol of Kraityn +1;
предметы занимают слоты и рыночные цены не проверены.

## Master at Arms — важный неоценённый кандидат
Manifold Master существует за 2 pts, даёт третий weapon set, 6 новых
weapon set passive points путём конверсии обычных, свободный выбор
оружейного mastery на каждом наборе. Третья специализация позволяет
развести rare swords для boss/clear и Greentusk. Уникальные преимущества
не сравнивать с выдуманным x1.3. Мастери Ruin (strike splash),
Pinpoint (movement penalty), Consideration (Spirit), Conviction
(physical hit lucky — зависит от фактического диапазона).
Динамические Warband и Formative Years, Sand of the Dunes и другие
ветки требуют отдельной реконструкции. Сохранить для полноценного поиска.
Witchhunter Weapon Master (100 points) тоже требует отдельной модели
деревьев. Ни один класс окончательно не отсеян.

## Источники
https://poe2db.tw/us/Deadeye
https://poe2db.tw/us/Amazon
https://poe2db.tw/us/Revealing_Weaknesses
https://poe2db.tw/us/Witchhunter
https://poe2db.tw/us/Warbringer
https://poe2db.tw/us/Armour_Break
https://poe2db.tw/us/Gemling_Legionnaire
https://poe2db.tw/us/Titan
https://poe2db.tw/us/Assassin
https://poe2db.tw/us/Master_at_Arms
https://poe2db.tw/us/Snipers_Mark
https://poe2db.tw/us/Frenzy_charge

Ограничения: нет достоверных реальных значений armour/HP, нет
оптимального tree, экипировки, класса-специфических support layouts,
фактических распределений damage range/crit/accuracy; углового движения,
геометрии, входящего урона, Spirit (кроме Herald), требований атрибутов,
цен, не реализован весь эффект перечисленных восхождений. Engage
как вспомогательная атака остаётся упрощённой. Score 190 не рассчитан.

Запуск: python dev23_ascendancies.py ; python dev23_cap.py ;
python -m unittest discover.
