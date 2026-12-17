# DEV0.13 — кинжалы и двуручные мечи: конечная модель и контрольные ротации
17.12.2026. Срез данных PoB v0.26.0 / GGG 1.0.0, текущие описания механик проверены отдельно. Это исследовательская модель, не измеренный в клиенте DPS и не готовый гайд.

## Объём и подход
- 41 895 комбинаций отобранных оружейных аффиксов, шаблонов rare gear, маршрутов, обычных планов восхождения и ротации; 26 232 прошли проверку атрибутов, сопротивлений и ограничений модели.
- 23 восхождения представлены хотя бы одним валидным кандидатом на этом этапе. Динамические Blood Mage/Abyssal Lich и иные неполные/неподдерживаемые варианты остаются открыты. Использованы 2 существующих dagger-профиля и sword_2h_bleed. 140 комбинаций стадия/семейство/восхождение/ротация представлены в shortlist. Это не исчерпывающий перебор всех планов и supports.
- 1 680 предварительных испытаний на общих сценариях DEV0.10, 2 688 финальных, 1 104 чувствительности, 1 344 парных абляций и 288 отдельных испытаний 3×3; плюс 256 испытаний референсов арбалета. 42 финалиста.
- Проверены точные локальные rolls, типы оружия, 4/6 аффиксов, 108/113 пассивных очков, 8 восхождения, elemental resistance >=75 после -45 штрафа. Используются ранее собранные nonweapon rare gear templates. Основной камень 19/20, 4/5 supports, 0 quality. У арбалетов оставлена прежняя бюджетная версия с economy links на 90; экипировка не гарантированно равна по цене. В частности новая 90-ступень имеет 5 supports и L20, предыдущая может быть экономнее.
- Общие сценарии health, время, overkill, mana, movement/dodge из DEV0.10, пересчитаны арбалетные референсы DEV0.11 теми же seed. Перебор и holdout используют разные seeds. Не считать эти синтетические цифры in-game DPS/T15.

## Механики
Pestilent Volley: 0.6s задержка, нож в уже отравленной цели создаёт облако на 8s. Каждое сгенерированное облако расходуется максимум один раз. Взрыв L20 898% и 100% physical → fire; не может poison. Одновременно максимум один gas Necrotic Poison, самоперенос на исходного врага не засчитан без подтверждения. Не засчитаны бесплатный Virulent Burst и гарантированное наложение 6 ножей. 3 реализации детонатора:
1. Shroud + Explosive Retreat, 9s cooldown с CDR и Expert Planning при наличии; бомба появляется после входа в Stealth и взрывается через 2s. Reset на убийстве только при отсутствии Stealth и доступных uses. Учитывается геометрия, не бесплатная детонация.
2. Thunderous Leap со вторым обычным spear (L9, без урона второго оружия в расчёте), прибавлено 0.75s на смену туда/обратно, полная задержка.
3. Infiltrator Leave No Trace (только реальный allocated notable) превращает непостоянный огненный AoE в Detonator; Fireball L9, Rapid Casting II, 0.15s условное время полёта, 20% more урону детонируемого навыка. Не учтён собственный урон детонатора. Не заявляется проверенная игровая геометрия.

Perforate: три удара, затем дискретные drill hit через 0.15s, 2 ticks baseline, 1–4 чувствительность. Drill L20 50% с 400% more bleed magnitude; нормальный bleeding 30% physical premitigation/с, базово 8s по монстрам, 2× против движущихся/Aggravated. Ротация Haemorrhage расходует оставшийся пул, а не дублирует DoT; Rupture 0.1s, 200%/400% физического удара, Gore только по другим целям. Модель не начисляет Ready Stance, blood wave/sand disk, точные разные анимации трёх атак (консервативная общая длительность), повторные применения более слабого bleeding, dual wielding. Проверены duration inc/reduced, damage faster, poison stacks, crit bleed magnitude, ограничения Assassin/Pathfinder. Поддержки с less Hit Damage не переносятся повторно на ailment base.
 
## Результат (сценарные единицы DPS / kills за 60s)
Лучший по mobile boss внутри каждой политики, не финальный глобальный рейтинг.
| Ступень | Кандидат | Mobile | Hard | Dense kills | Mobile при удалении payoff |
|---|---|---:|---:|---:|---:|
| 85 | Chayula Shroud/Volley | 23368 | 13611 | 23.8 | 22397 |
| 85 | Assassin Leap/Volley | 13524 | 11224 | 20.6 | 19153 |
| 85 | Infiltrator Fireball/Volley | 12048 | 6323 | 22.8 | 19571 |
| 85 | Smith of Kitava Perforate/Haemorrhage | 37205 | 33444 | 35.4 | 47221 |
| 85 | Amazon crossbow (reference) | 128385 | 44961 | 84.9 | — |
| 85 | Witchhunter crossbow (reference) | 123750 | 32868 | 127.6 | — |
| 90 | Invoker Shroud/Volley | 50689 | 33788 | 40.8 | 56928 |
| 90 | Assassin Leap/Volley | 29739 | 24651 | 37.4 | 41287 |
| 90 | Infiltrator Fireball/Volley | 21733 | 13480 | 38.6 | 52013 |
| 90 | Smith of Kitava Perforate/Haemorrhage | 91414 | 77249 | 56.9 | 105163 |
| 90 | Amazon crossbow (reference) | 147756 | 53318 | 112.4 | — |
| 90 | Witchhunter crossbow (reference) | 186334 | 55946 | 129.4 | — |

Абляция одинаковой экипировки/маршрута/seed: на 90 Viper Strike без Volley повышает mobile DPS у лучших вариантов Shroud 50689→56928, Leap 29739→41287, Fireball 21733→52013; но снижает плотную зачистку. Perforate без Haemorrhage на том же Smith 91414→105163 mobile, 77249→94699 hard, 56.9→63 dense. Это контрпример гипотезе "чем выше коэффициент связки, тем лучше билд": окупаемость действий важнее. 
Независимая сетка 3×3 на лучших 90-м финалистах (одинаковый mobile сценарий): Shroud 43.1–54.6k; Leap 18.8–41.8k; Fireball 12.9–38.6k; sword 55.2–120.4k. На разных осях варьируются (knife_overlap 1/2/3, detonation_coverage .4/.75/1) или (drill ticks 1/2/4, движущаяся доля 0/.5/1). Это допущения, не игровые замеры.

Вывод: **пока не выбирать dagger detonation как основной билд**; сохранить как потенциальную специализированную зачистку с другими supports, улучшенной геометрией/zero-swap или новой связкой. Two-hand bleed имеет реальный сценарный шанс на hard boss, но проигрывает арбалету по зачистке. Перепроверить Perforate как самостоятельное направление с Ready Stance, Aggravate, Blood Sacrament, defensive build. Не исключать все мечи/кинжалы; Blade Vortex и Impale, формы талисмана и прочие семейства не прошли это углубление.

## Что НЕ учтено
Ряд сильных условных asc nodes, skill quality, сокеты, руны, точные geometry/hit timings, offhand/dual wield, активные spirit, curses/exposure, реальные rare prices, уникальные предметы (Shankgonne: возможная альтернативная детонация, потеря Sprint и rare boots; не оценена), альтернативные support combinations. Smith of Kitava назван по обычным маршрутам, специальное Smithing body-armour ограничение не используется; не весь asc power реализован. Отдельно проверять фактическую доступность предметов. Полные 190 баллов пользовательской шкалы не присвоены, поскольку выживаемость, удобство и цены не измерены на равных.
 
## Источники и запуск
- https://poe2db.tw/us/Pestilent_Volley ; https://poe2db.tw/us/Viper_Strike ; https://poe2db.tw/us/Shroud ; https://poe2db.tw/us/Explosive_Retreat ; https://poe2db.tw/us/Necrotic_Poison
- https://poe2db.tw/us/Infiltrator ; https://poe2db.tw/us/Fireball ; https://poe2db.tw/us/Perforate ; https://poe2db.tw/us/Haemorrhage ; https://poe2db.tw/us/Bleeding ; https://poe2db.tw/us/Ruptured_Bleeding ; https://poe2db.tw/us/Poison
- https://poe2db.tw/us/Shankgonne для будущей альтернативы. Точные исходные числовые таблицы в source_manifest.json.

```sh
python restore_data.py           # только Git checkout, восстановление snapshot
python dev13_melee.py
python dev13_ablation.py
python -m unittest discover -v
```
Структурированные результаты: comparison_DEV0.13.json, ablation_DEV0.13.json. Результаты всех 42 финалистов включают конкретные предметы и node IDs, но не полноценный PoB import.
