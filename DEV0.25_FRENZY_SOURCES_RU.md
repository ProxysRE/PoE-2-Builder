# DEV0.25 — независимые источники Frenzy и их совместная работа

316 основных сценариев, 248 предметных, 84 сценария карты.
Всего 648 сценариев × 4 seed = 2592 прогона.
265 тестов unittest (12 новых). Синтетическая модель, не реальный DPS.
Обе руки — одноручные мечи; главная пара редких, Greentusk только на
втором сете. Без ручного parry. Настройки DEV0.24 сохранены.

## Механики
- Engage L1 (10 маны, 60% hit) против L20 (69 маны, 187% hit).
  Efficiency II, 1 либо 3 заряда за успешное применение — не подтверждённое
  поведение Greentusk. Обычная пачка теперь даёт 1, не 3.
  Взрыв Engage не включён, двойной proc не заявлен.
- Sniper's Mark: крит по помеченной цели, 3 на unique, 1 normal,
  6s CD, Efficiency II, Charge Profusion II (+30% шанс дополнительного
  заряда за событие; случайный другой заряд не моделируется).
- Blood Rage: 8s CD, расход 33 life, Rage полностью расходуется;
  5% surpassing per Rage; при 20–30 Rage обычно 1–2 charges.
  Short Temper даёт Rage после расходования Frenzy; Blood Rage сам
  не запускает эту петлю. Качество +10% добавочного заряда моделируется
  локально; +20% damage не включено.
- Elegant Hubris: Eternal Fervour 10% on hit, **не свободная пассивка**:
  позиция/seed, заменённые ноды и цена пока не проверены.
- Combat Frenzy + Pin: 30 Spirit, 6.1s CD, 12 landed physical hits
  на конкретной живой цели как условная модель Pin buildup (48 sensitivity).
  Pin на Slash и Cyclone; Cyclone теряет Rapid, отдельный socket
  необходим. Нет бесплатных зарядов от каждого hit и нет gain в Evis.
- Rending Dash: 30% cull normal (synthetic), 4.1s base CD, только
  реальное убийство, не даёт заряды по бесконечному HP босса.
  Варианты с дополнительным Frenzied Slicing пока не начисляют двойной
  grant. Урон Blood Loss не учтён. На карте priority policy применяет
  Dash только по низкому HP и при нужде в заряде.
- Idol of Kraityn: 15% extra; bonded cap +1 (условная экипировка).
  Opiloti's Soul Core of Assault: 50% дополнительный заряд;
  экипирован только во время активного сета. Проверена комбинация
  с +1 cap (источник cap не фиксирован), не две бесплатные коры.
  Шанс складывается с tree/Avidity, capped at 100%; точную
  взаимную механику нескольких источников надо проверить.
- Лимит Spirit Herald 30, Combat Frenzy 30, всего <= 100.
- Все 32 boss subsets и 64 map subsets на каждом из двух классов.
  Gain/consume/waste/expiry accounting, source attribution.
- 4 seed — скрининг, не статистический вывод с доверительным интервалом.

## Результаты
Amazon: Greentusk L1 602149 / 49.0 mana/s, L20 602939 / 67.6 mana/s;
  при 1 charge 380986. L1 + jewel 619194.
  Без Greentusk лучший базовый mark+jewel+pin 297001;
  mark+blood+jewel+pin 292680. Без jewel вариант mark+blood+pin с
  Core и +1 cap достигает 366416 (не доказанная доступность).
Deadeye: Greentusk L1 523217; при 1 charge 396061.
  Без Greentusk mark+blood+jewel+pin 300730.
Amazon с Green+Mark+Blood+Jewel+Pin при 1 charge: 465456;
  160.5 swaps / 120s против 227 у Green only. При 3 charge этот
  многокнопочный вариант хуже простого Green; не все синергии выгодны.
Все числа — normalized sustained boss DPS, а не реальные цифры.

Map kpm (Amazon): 2200 HP Evis + jewel 298.375;
  6600 HP Evis + jewel 251.5; 15000 HP Evis + mark+blood+jewel 225.25.
  Без Frenzy Cyclone на лёгких пачках лучше многих активных
  источников из-за расходов времени, но Evis kill-chain меняет рейтинг.
  Однотипные normal packs, нет редких монстров/механик, geometry proxy,
  не реальные карты T15. Ротация Evis prep + Sandblast использует тот же
  бюджет/дерево, не оптимизирована отдельно. Clear/boss dual policy
  реальна, но требуется отдельный поиск точек и камней.

## Remaining audit
Frenzied Riposte требует Parried и не поддерживает встроенный consume;
  один Greentusk off-hand с rare main или main с rare off-hand
  подлежит проверке в клиенте; нельзя гарантировать автоматический цикл.
Frenzied Slicing — gain при Dismember; Evis запрещает gain внутри itself.
  Rending Dash + support требует проверить двойной grant.
Mist Raven / The Auspex — cull only, расходует слот body armour,
  Raven's Flock staff исключает две 1H swords в основном сете.
Briskwrap — 25% chance on corpse consume every 3 s, map only realistically;
  Valako's Roar — при получении lightning hit, не надёжная стратегия.
Maraketh timeless +5% on kill, неизвестный unique jewel cold-res radius
  on kill, отдельный поиск; Grand Spectrum / Militant Faith minimum
  не считаются свободно расходуемыми charges.
Resonance переводит Endurance в Frenzy, но обычные Frenzy в Power.
  Нужно исследовать отдельную ротацию Endurance, не смешивать источники.
Oro's Sacrifice 2H sword, Cull the Weak/Disengage spear — не наш основной
  weapon set, могут быть отдельной веткой AUX с реальной ценой swap.
Oracle Prize of Hunt gated, отдельный класс; Charge Regulation
  расходует charges, Daresso's Defiance secondary defense, не генераторы.
Database flask affix без подтверждённого доступного предмета не учтён.
Assassin coins Avidity/Thrilling Chase требуют отдельной проверки.
Не исследованы все ветки, не ранжировали выживаемость и реальные цены.

## Источники
https://poe2db.tw/us/Frenzy_charge
https://poe2db.tw/us/Engage
https://poe2db.tw/us/Greentusk
https://poe2db.tw/us/Blood_Rage
https://poe2db.tw/us/Snipers_Mark
https://poe2db.tw/us/Combat_Frenzy
https://poe2db.tw/us/Pin_II
https://poe2db.tw/us/Charge_Profusion_II
https://poe2db.tw/us/Eternal_Fervour
https://poe2db.tw/us/Rending_Dash
https://poe2db.tw/us/Frenzied_Riposte
https://poe2db.tw/us/Dismember
https://poe2db.tw/us/Mist_Raven

Run: python dev25_sources.py; python dev25_gear.py; python dev25_map.py;
python -m unittest discover.
