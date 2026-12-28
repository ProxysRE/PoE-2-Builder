# DEV0.69 — два Dark Blade: выбор основного умения
Дата проверки: 2026-12-28. Сравнение уровня 20, одинаковые мечи, 20% качества Потрошения (на один удар больше за заряд), 0% остальных для базовой оценки.
Запуск: `python dev69_sword_skill_screen.py`, с дополнительными деревьями: `python dev69_sword_skill_screen.py --trees`.
Тесты: `python -m unittest test_dev69`. Выход: sword_skill_screen_DEV0.69.json. Старый приватный результат DEV0.68 опционален; не нужен для основного расчета. Не публикуется.

## Скрининг
1296 сценариев, 18 моделей прямых атак/комбинаций, всего 23328 относительных расчетов. 100% = базовый Sword Slash на тех же двух мечах, не PoB DPS. Все условия явные: APS 2.2/2.7/3.4, установка стойки, совпадение попаданий, 3/5 зарядов, подготовка 1.05–3.15 сек, доля попадания волн. Медиана не является статистикой реального боя. Не предполагаются бесплатные продления Потрошения после убийств. На Потрошение применен 50ms задержки каждого удара как гипотеза, не точная анимационная модель.

Cyclone 72% (локальная таблица старого PoB 56%), 330% attack speed, 35% less dual wield attack speed, оба меча; волны и диски отдельно. Sword Slash 312%, 130%, чередование, без маны. Skewer 281%, 70%, два отдельных попадания с 30% more, не считает weakness как срез жизни. Perforate stat 23 — код второй и третьей атаки, а НЕ 23 удара; drill ticks условно. Haemorrhage не получает фиктивный rupture с хаос базы. Bloodied Blade: два удара + main hand дополнительный при DW, доп время. Условные зоны, урон без попадания, ailments, различные коэффициенты типов, усиление шока, реальные затраты маны, время движения, защита, степени overlap не являются полностью вычисленными. Для Charged Slash не применено преобразование физического в молнию в относительной модели; оно будет необходимо в точном профильном прогоне.

Непрерывный прямой урон, нормализованная медиана: Eviscerate 289%, Skewer 126%, Cyclone Blood 104%, Sword Slash 100%, Cyclone Sand 89%, Charged Slash 81%, Cyclone 76%. Сценарии со стойкой не считаются постоянными. Отдельно каталог условий Rain of Steel, Blade Conduit, Sandblast, Shock and Awe, Seething Metal, Echoing Strikes, Slicing Winds, Rending Dash, Parry. Unique/2H-only не используются двумя Dark Blade. Не все перечисленные умения имеют полностью численную модель.

## Деревья
122 очка, 8 вариантов класса/восхождения (Deadeye, Titan, Master at Arms, Acolyte of Chayula, Pathfinder, Shaman, Amazon, Assassin), две политики защиты и две стратегии выбора якорей (обычная и Battle Trance+Unforgiving). Без бонусов frenzy inc/speed/cap, без условных Glory/rage, с Berserk и равными допущениями T2. Проверяются связность и бюджет. Бонусы самих восхождений не учтены, кроме 50% усиления малых пассивок Титана; Deadeye/Pathfinder потому идентичны. Индекс оружейного урона не DPS и не EHP, защитные веса условны. Деревья не готовы к импорту в игровой клиент без проверки требований статов, экипировки и ресурсов.

## Источники
https://poe2db.tw/us/Swords
https://poe2db.tw/us/Sword_Slash
https://poe2db.tw/us/Skewer
https://poe2db.tw/us/Cyclone
https://poe2db.tw/us/Eviscerate
https://poe2db.tw/us/Perforate
https://poe2db.tw/us/Haemorrhage
https://poe2db.tw/us/Charged_Slash
https://poe2db.tw/us/Bloodied_Blade
https://poe2db.tw/us/Sand_Scour
https://poe2db.tw/us/Gladiators_Prowess
https://poe2db.tw/us/Earthrend
https://poe2db.tw/us/Seething_Metal
https://poe2db.tw/us/Rain_of_Steel
https://poe2db.tw/us/Dark_Blade
https://poe2db.tw/us/Poison
https://poe2db.tw/us/Weaknesses
