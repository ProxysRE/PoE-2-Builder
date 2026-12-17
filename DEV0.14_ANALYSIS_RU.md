# DEV0.14 — конечные модели Blade Vortex и форм талисмана
Срез 17.12.2026, числа из ранее закреплённого PoB/GGG snapshot, правила механик дополнительно проверены на PoE2DB. Не готовый билд и не измеренный T15 DPS.

## Метод
Пять фиксированных политик: Viper+Impale/Vortex, Whirling Blades/Vortex, Maul/Walking Calamity, Shred/Lunar Blessing и Rend/Flame Breath/Devour. Для каждого профиля проверены выбранные ordinary weapon fronts, rare armour templates (для талисманов дополнительно шаблон Oracle с ES и INT), стандартные маршруты дерева 108/113 очков, 8 очков восхождения, требования оружия, 4/6 weapon affixes, 4/5 support slots, 75% elemental res после штрафа. Уровень камней 19/20, неизмеренная распространённость оружия/камней; innate attacks считаются на соответствующем уровне без бонуса уровней. Whirling Blades использует четыре структурно допустимых поддержки и на 90. Сохранён лучший по прокси представитель каждого stage/policy/ascendency, затем финалисты по boss mobile или dense clear. Все конечные тесты на общих сценариях DEV0.10, парная абляция на том же снаряжении/seed; independent holdout seeds для финалистов.

## Что моделируется
- Impale: 30% физического premit hit, Whirling генерирует один с 200% more magnitude, Viper использует support Impale. До 20 стеков на цели, один извлекается за платное действие Vortex, сильнейший. Добавочный физический урон извлечения не масштабируется повторно. 50 максимум клинков, 8 попаданий на L20, обычные/магические цели расходуют 35% durability; каждый клинок отдельный таймер. Базовая геометрия 1.5 оборота/с (540 градусов/с в snapshot), вероятность контакта .75 × общая coverage; не доказано, что каждый оборот даёт попадание. Клинок снятый с отравленной цели имеет 6× poison magnitude, но не извлекает Impale сам. Не моделируется извлечение из трупов, постоянный weapon blade, двойное оружие, Festering Wounds/взрыв poison, crit/magnitude modifiers Impale, spectral/electrified blades, множественное извлечение с помощью внешних модификаторов. Каждое извлечение оплачивает startup+action+recovery в 3.5 attack times: консервативная дискретизация, непрерывный channel может быть быстрее. Belmund's Bane (5 impales per hit) не включён, отдельно проверить override cannot impale и цену.
- Rage: 30 максимум, 1% more attack damage/стек, 5/s спад после 4s без gain, gate .5s на hit-gain. Maul даёт 5 innate +5 support (проверочная гипотеза аддитивного gain), wolf/wyvern по 5 от support. Calamity оплачивает 50 glory из сверхлимитного Rage, без предварительной зарядки. 10s+35% support, 5 Rage/s, 30% extra fire. Отдельные small/large meteors; частота зависит от количества противников, 2s запрет на повторный large hit. Контакт .3 × coverage, чувствительность .15/.3/.5. Не учитываются получение rage от входящего урона или внешних источников, а также накопление glory во время buff.
- Wolf: шесть действий Shred с режимами 1,1,2,2,2,3 (финал 2 hits), нет бесплатных ледяных осколков или freeze. Lunar Blessing тратит накопленный rage и ману, длительность 5s + .2s за rage (35% support), реальный 22s cooldown с CDR. Лунный луч запускается от успешного hit раз в 1s, до 5 других различных целей, задержка .95s + .2s между лучами; бонус cold из точной таблицы уровня.
- Wyvern: Rend без ресурсов, расход power charge на 10s charged Rend или empowered Flame Breath, не одновременно. Devour только на реально оставшемся трупе текущей пачки, оплачивает mana/use time; до 3 corpses/charges, нет free charge на боссе. Flame Breath оплачивает полную mana заранее, startup 4 use times, 4s free channel, фактическое попадание отключено в dodge windows; 6s cooldown после канала (консервативно), не начисляется продление на rage, compounding ignite, cull/Wing Blast генерация или charge от внешних источников. Ограничения намеренно дают нижнюю оценку отдельных компонентов, не строгую нижнюю границу полного игрового DPS, потому что геометрия тоже условна.
- Убраны неподдерживаемые negative asc effects как в DEV0.13; обычные узлы с точно распознанными stats и прежние accuracy/crit/cull effects. Не начисляется Spirit, curses, exposure, penetration, shock, runes/quality, внешнее оружие. Новые ветки и уникальные предметы не объявлены отсеянными.

## Результат
{'attempted': 46506, 'legal': 25300, 'screen': 1176, 'final': 2944, 'ablation': 1104, 'sensitivity': 696}; 46 финалистов, 23 восхождения, 196 stage/policy/ascendency shortlist.

| Ступень | Политика | Восхождение | Mobile DPS | Hard DPS | Dense kills | Mobile без payoff | Dense без payoff |
|---|---|---|---:|---:|---:|---:|---:|
| 85 | viper | Assassin | 7191 | 5794 | 14.2 | 9247 | 31.8 |
| 85 | whirl | Assassin | 2444 | 1826 | 6.8 | 1034 | 3.2 |
| 85 | bear | Tactician | 20007 | 14862 | 87.1 | 14759 | 59.8 |
| 85 | wolf | Smith of Kitava | 15477 | 11833 | 59.9 | 11832 | 51.1 |
| 85 | wyvern | Infernalist | 15736 | 11663 | 60.0 | 9499 | 41.5 |
| 90 | viper | Invoker | 20235 | 17340 | 36.6 | 24586 | 57.8 |
| 90 | whirl | Acolyte of Chayula | 4976 | 3583 | 16.9 | 1843 | 7.6 |
| 90 | bear | Assassin | 45017 | 34051 | 111.1 | 33138 | 79.6 |
| 90 | wolf | Assassin | 38520 | 28596 | 99.4 | 25803 | 83.8 |
| 90 | wyvern | Assassin | 40968 | 30834 | 91.8 | 29461 | 81.9 |

На 90 Witchhunter bear — 122.1 dense kills, 35236 mobile, 26968 hard; Fungal Talisman, Assassin gear template. Invoker wolf 101.2 dense, Amazon wyvern 94.5 dense. DEV0.13 референсы в тех же сценариях: Witchhunter crossbow 186334/55946/129.4, Amazon 147756/53318/112.4. Сравнение не эквивалентно по цене. Наиболее перспективная новая форма по картам — bear; на boss-приоритете ни одна из пяти исследованных ротаций не обгоняет арбалет. Viper + Vortex пока проигрывает Viper без Vortex на том же gear, Whirling Blades улучшился с Vortex, но абсолютный результат низок. Calamity/Lunar/Flame Breath повышают boss и dense показатели относительно своих primary-only контролей.

Чувствительность mobile 90: Viper/Vortex 19.2–20.9k, Whirling/Vortex 4.3–5.0k, bear 37.3–51.1k. Не доказательство глобальной оптимальности или непривлекательности других форм: есть непроверенные источники зарядов, freeze/ignite, уникальные предметы, alternative supports и spirit/ascendancy mechanics. Полные 190 points не назначены без измеренного defence, comfort и trade data. Следующий этап: углубить bear clear/rare gear и оставшиеся механики mace/quarterstaff/spear/weapon swap; отдельная проверка Belt/unique sources.

Запуск: python dev14_forms.py; python -m unittest discover -v. Сохранено comparison_DEV0.14.json (конкретное gear, weapon mods, passive/asc IDs, ресурсные счётчики, абляции, sensitivities). Источники в source_manifest.json.
