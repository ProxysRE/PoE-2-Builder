# DEV0.11 — углублённый поиск арбалетчика (17.12.2026)

## Цель и метод

Вместо копирования гайдов оптимизируем уже прошедшие отсев Amazon (Huntress) и Witchhunter (Mercenary). Вес: 60 босс, 60 зачистка, 20 защита, 25 комфорт, 25 доступность. Цена обычной и специальной редкой экипировки неизвестна; 25 баллов не назначаются. Все результаты — симулятор, не PoB, не реальный замер T15.

Перебраны 14,400 вариантов оружия после проверки совместимости и атрибутов, 667 локальных замен поддержки, 1119 допустимых связных перестановок узла и 579 перестановок обычных аффиксов. Это число конфигураций на последовательных стадиях, не независимый полный перебор декартова произведения. 8 финалистов, 8 исходных комплектов, по 8 сценариев и 12 отложенных seed (1 536 испытаний); 7 стресс-проверок × 8 × 12 (672), 12 ротаций на конфигурацию с выбором по 2 боссам, 5 дополнительных сценариев на спецбазе и 4 вероятности цепи (864 испытания). Отбор ограничен прокси-фильтром, локальным поиском и короткими сериями; финальный holdout не участвовал в отборе.

Уровень 85: 108 пассивов, оружие 4 мода (roll cap 60) либо 5 (cap 70). Уровень 90: 113 пассивов, 4 мода (cap 60) либо 6 (cap 82). Все варианты: камни базовых уровней 19/19/17, четыре поддержки в каждом, качество 20 (с отдельной проверкой Q0). Остальные предметы рассчитаны на уровень 85/90, не искусственно удешевлены вместе с оружием. Примеры аффиксов с целочисленным средним внутри доступного диапазона, не предложения торговли.

## Результаты holdout

Урон — средний effective encounter DPS в тыс./с (урон до убийства или за 60 секунд); зачистка — среднее число убитых модельных целей за 60 с. Мобильный босс HP 6 млн, окно уклонения 0.7 с каждые 3 с; трудный — HP 12 млн, окно 1 с каждые 3.5 с; предполагаемые покрытие и перекрытие соответственно 0.8/2 и 0.65/1. Плотная пачка 6×60 тыс. HP, редкая 3×120 тыс. HP. Не числа из игры.

| Класс | Уровень | Модов оружия | База | Мобильный DPS | Трудный DPS | Плотная | Редкая | Δ мобильный к исходному | Защита к исходному |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Amazon | 85 | 4 | Gemini Crossbow | 127.6 | 45.1 | 86.0 | 44.8 | +20.9% | 100.4% |
| Amazon | 85 | 5 | Gemini Crossbow | 157.3 | 57.0 | 103.9 | 50.9 | +49.0% | 100.4% |
| Witchhunter | 85 | 4 | Stout Crossbow | 125.7 | 34.6 | 125.8 | 54.5 | -0.8% | 94.3% |
| Witchhunter | 85 | 5 | Intricate Crossbow | 159.5 | 47.4 | 128.5 | 56.8 | +25.8% | 100.0% |
| Amazon | 90 | 4 | Gemini Crossbow | 147.8 | 53.9 | 112.8 | 54.0 | -17.5% | 90.8% |
| Amazon | 90 | 6 | Gemini Crossbow | 265.9 | 97.9 | 126.3 | 60.9 | +48.4% | 94.7% |
| Witchhunter | 90 | 4 | Gemini Crossbow | 180.8 | 56.6 | 130.3 | 53.8 | -13.3% | 91.2% |
| Witchhunter | 90 | 6 | Gemini Crossbow | 321.5 | 110.2 | 146.4 | 65.8 | +54.2% | 100.0% |

Весовая оценка в парном сравнении при одинаковом классе бюджета (максимум 165 баллов пока без цены):

| Уровень | Бюджет оружия | Witchhunter | Amazon |
|---:|---|---:|---:|
| 85 | budget | 151.8 | 143.9 |
| 85 | ceiling | 153.9 | 150.4 |
| 90 | budget | 156.9 | 144.5 |
| 90 | ceiling | 157.0 | 142.3 |

Witchhunter лидирует по суммарному баллу во всех четырёх случаях. В смешанной таблице сравнения с DEV0.10 (без пересчёта остальных механик, исключён Oisin) оба арбалетчика лидируют на 85 и 90 с экономными гнёздами; это лишь ориентир до пересчёта остальных кандидатов.

## Проверка механик

- Stormblast: 3 болта на использование, четыре на Gemini и гипотетическом Runemastered, не более 30 установленных, 10 с жизни, 0.15 с задержка, ни одного повторного детонирования. Геометрия взрывов — сценарная, не гарантированный shotgun. Подрыв Explosive Shot получает отдельные 30% more, Galvanic не получает. Один прямой удар на залп Stormblast, без фантазии о трёх прямых попаданиях.
- Galvanic: 70% физики в молнию у прямого снаряда, 100% у beam, 2 цепи; только потребление наземных болтов, без бесконечной рекурсии или бесплатных повторов по боссу. Клип, скорость и цена каждого выстрела учитываются. При неудачной цепи после трех попыток — Explosive Shot.
- Перезарядка с учётом скорости атак/перезарядки и отдельного фона для неактивных боеприпасов; Engraved добавляет боеприпас. Таймер округляется 0.05 с, разрешён фон во время уклонения; точное поведение при смене ammo и анимации не измерено.
- Крит и попадание бросаются per-hit; физическая mitigation фиксирована 25%, сопротивление врага 50%, evasion 1800. Shock 20% increased taken на 8 с, случай на удар по отношению к заданному ailment threshold; Lightning Exposure только после успешного шока, 20% на 8 с. Penetration не снижает сопротивление ниже нуля.
- На уровне Stormblast Impact 25 в выгрузке пропущен baseMultiplier: использован нижний известный коэффициент уровня 24 (0.94), стоимость оставлена точной. В документации версии 1.0 история говорит 632% Stormblast на 20, текущая таблица 347%; берём более низкий коэффициент PoB/таблицы, не экстраполируем patch history.
- Общие параметры меткости, статы жизни и модель leech удержания 25% — гипотезы; проверено отсутствие leech и более высокий ailment threshold. Урон навыка при слабом месте Amazon не применяется в основных босс-сценариях, только в favorable. Witchhunter учитывает conditional concentration, cull и ограниченное взрывание трупов, не гарантированный взрыв.
- Дополнительная площадь/проход снаряда через цели, Spirit, руны, сокеты, коррапты, аннойнты, живые AI врагов/скорость движения/контроль не смоделированы. Magnified Area сохраняется как возможный utility, но повышения покрытия от него нет в цифрах. Удобство и защита — прокси; урон входящих атак и вероятность смерти не симулированы.

## Специальная база (условный расчёт, не часть основного рейтинга)

PoE2DB: Runemastered Dyad Crossbow — 35–142 phys, 10% base crit, 1.55 APS, 0.5 s reload, +1 Rain projectile, уровень 65, 63 Str/Dex. Способ получения: Runeforging Double Vision Runeforged Dyad Crossbow + 2000 Verisium и Uhtred's Crest of the Chalice. В локальном закреплённом снимке PoB такой базы нет. Только подстановка этих базовых характеристик с теми же роллами, без вывода о легальности всех роллов, без учёта возможной сохранности/расхода модов при ковке, специальных сокетов и цен.

| Класс | Уровень | Модов исходного оружия | Мобильный DPS | Трудный DPS | Плотная пачка | Δ DPS относительно обычного | Galvanic лучший, p=0.6 / p=1 (тыс./с на обычном оружии) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Amazon | 85 | 4 | 148.4 | 54.6 | 100.6 | +16.3% | 111.7 / 110.2 |
| Amazon | 85 | 5 | 192.0 | 67.9 | 118.2 | +22.1% | 133.5 / 134.4 |
| Witchhunter | 85 | 4 | 217.9 | 67.0 | 140.6 | +73.4% | 113.7 / 111.4 |
| Witchhunter | 85 | 5 | 257.5 | 81.0 | 148.2 | +61.5% | 145.0 / 140.4 |
| Amazon | 90 | 4 | 171.7 | 63.1 | 125.3 | +16.1% | 131.0 / 127.7 |
| Amazon | 90 | 6 | 306.1 | 112.5 | 139.8 | +15.1% | 228.2 / 224.9 |
| Witchhunter | 90 | 4 | 205.5 | 67.3 | 133.1 | +13.6% | 160.5 / 157.8 |
| Witchhunter | 90 | 6 | 387.3 | 132.0 | 160.2 | +20.5% | 264.5 / 256.2 |

Galvanic в роли отдельного подрывателя не выбран ни в одном из восьми финалистов; все предпочли пять залпов Stormblast → Explosive Shot. Galvanic остаётся основой зачистки. Сравнение сделано только при заданной геометрии, ограничении 3 попыток и 2 цепей. Нельзя заключить, что любая другая реализация цепей слабее.

## Точная спецификация вариантов

### Amazon 85 / budget

- Оружие Gemini Crossbow, ilvl 78: Rain Skills fire an additional Projectile; Adds 26 to 45 Physical Damage; 144% increased Physical Damage; 49% increased Physical Damage; +110 to Accuracy Rating; +4 to Level of all Projectile Skills
- Атрибуты {'strength': 92.0, 'dexterity': 90.0, 'intelligence': 22}; HP 2719; ES 0; evasion 3500; armor 2515; mana 884; regen 82.4/s; resist до cap {'fire': 84.0, 'cold': 84.0, 'lightning': 92.0, 'chaos': 63.0}.
- Восхождение: Critical Strike (9294), In for the Kill (35187), Penetrate (41008), Predatory Instinct (55796)
- Уровни после аффиксов: [26, 26, 24]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Lightning Mastery
- Galvanic: Lightning Mastery, Lightning Attunement, Efficiency II, Rapid Attacks II
- Explosive Shot: Efficiency II, Rapid Attacks II, Fire Attunement, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.05 с, hard 0.65 с; изолированный шок выключен: -16.8%; leech off: -10.5%; quality 0: +0.0%; четвертый болт off: -25.3%.
- Остальная экипировка:
  - Body Armour: Death Mail — +189 to maximum Life; +138 to Armour; +130 to Evasion Rating; +33% to Cold Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance
  - Helmet: Champion Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +33% to Lightning Resistance; +33% to Cold Resistance; 96% increased Armour and Evasion
  - Gloves: Cultist Gauntlets — +149 to maximum Life; +33% to Lightning Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance; 15% increased Attack Speed
  - Boots: Fortress Sabatons — +149 to maximum Life; 30% increased Movement Speed; +33% to Fire Resistance; +33% to Lightning Resistance; 96% increased Armour and Evasion
  - Ring 1: Ruby Ring — +25% to Fire Resistance; +129 to maximum Life; Adds 12 to 22 Physical Damage to Attacks; 54% increased Mana Regeneration Rate; +157 to maximum Mana; Leech 6.5% of Physical Attack Damage as Mana
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; +129 to maximum Life; Adds 12 to 22 Physical Damage to Attacks; 54% increased Mana Regeneration Rate; +15% to all Elemental Resistances; Adds 2 to 53 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +157 to maximum Mana; +3 to Level of all Projectile Skills; +15% to all Elemental Resistances; 5% increased maximum Life
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +33% to Fire Resistance; +21% to Chaos Resistance
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

### Amazon 85 / ceiling

- Оружие Gemini Crossbow, ilvl 78: Rain Skills fire an additional Projectile; Adds 34 to 57 Physical Damage; 144% increased Physical Damage; 69% increased Physical Damage; +162 to Accuracy Rating; +4 to Level of all Projectile Skills; Leeches 8.4% of Physical Damage as Mana
- Атрибуты {'strength': 92.0, 'dexterity': 105.0, 'intelligence': 17.0}; HP 2719; ES 0; evasion 4323; armor 2515; mana 709; regen 80.2/s; resist до cap {'fire': 99.0, 'cold': 99.0, 'lightning': 107.0, 'chaos': 63.0}.
- Восхождение: Critical Strike (9294), In for the Kill (35187), Penetrate (41008), Predatory Instinct (55796)
- Уровни после аффиксов: [26, 26, 24]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Galvanic: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Explosive Shot: Efficiency II, Rapid Attacks II, Elemental Penetration, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.00 с, hard 0.00 с; изолированный шок выключен: -13.7%; leech off: +0.0%; quality 0: -5.4%; четвертый болт off: -22.4%.
- Остальная экипировка:
  - Body Armour: Death Mail — +189 to maximum Life; +138 to Armour; +130 to Evasion Rating; +33% to Cold Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance
  - Helmet: Champion Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +33% to Lightning Resistance; +33% to Cold Resistance; 96% increased Armour and Evasion
  - Gloves: Cultist Gauntlets — +149 to maximum Life; +33% to Lightning Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance; 15% increased Attack Speed
  - Boots: Fortress Sabatons — +149 to maximum Life; 30% increased Movement Speed; +33% to Fire Resistance; +33% to Lightning Resistance; 96% increased Armour and Evasion
  - Ring 1: Ruby Ring — +25% to Fire Resistance; +129 to maximum Life; 54% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +157 to maximum Mana; Adds 2 to 53 Lightning damage to Attacks
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; +129 to maximum Life; Adds 12 to 22 Physical Damage to Attacks; 54% increased Mana Regeneration Rate; +15% to all Elemental Resistances; Adds 2 to 53 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +3 to Level of all Projectile Skills; +15% to all Elemental Resistances; 5% increased maximum Life; 32% increased Critical Hit Chance
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +33% to Fire Resistance; +21% to Chaos Resistance
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

### Witchhunter 85 / budget

- Оружие Stout Crossbow, ilvl 78: Adds 26 to 45 Physical Damage; 144% increased Physical Damage; 49% increased Physical Damage; +110 to Accuracy Rating; +4 to Level of all Projectile Skills
- Атрибуты {'strength': 81.0, 'dexterity': 106.0, 'intelligence': 27.0}; HP 2553; ES 0; evasion 3789; armor 2515; mana 1059; regen 119.9/s; resist до cap {'fire': 99.0, 'cold': 99.0, 'lightning': 107.0, 'chaos': 63.0}.
- Восхождение: Witchbane (3704), Zealous Inquisition (37078), No Mercy (46535), Pitiless Killer (61973)
- Уровни после аффиксов: [26, 26, 24]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Galvanic: Elemental Armament II, Lightning Attunement, Efficiency II, Elemental Penetration
- Explosive Shot: Elemental Armament II, Rapid Attacks II, Magnified Area II, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.00 с, hard 0.00 с; изолированный шок выключен: -16.0%; leech off: +0.0%; quality 0: -5.6%; четвертый болт off: +0.0%.
- Остальная экипировка:
  - Body Armour: Death Mail — +189 to maximum Life; +138 to Armour; +130 to Evasion Rating; +33% to Cold Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance
  - Helmet: Champion Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +33% to Lightning Resistance; +33% to Cold Resistance; 96% increased Armour and Evasion
  - Gloves: Cultist Gauntlets — +149 to maximum Life; +33% to Lightning Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance; 15% increased Attack Speed
  - Boots: Fortress Sabatons — +149 to maximum Life; 30% increased Movement Speed; +33% to Fire Resistance; +33% to Lightning Resistance; 96% increased Armour and Evasion
  - Ring 1: Ruby Ring — +25% to Fire Resistance; Adds 12 to 22 Physical Damage to Attacks; 54% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +157 to maximum Mana; Adds 2 to 53 Lightning damage to Attacks
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; +129 to maximum Life; 54% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +157 to maximum Mana; Adds 2 to 53 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +157 to maximum Mana; +3 to Level of all Projectile Skills; +15% to all Elemental Resistances; 5% increased maximum Life
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +33% to Fire Resistance; +21% to Chaos Resistance
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

### Witchhunter 85 / ceiling

- Оружие Intricate Crossbow, ilvl 78: 12% reduced Movement Speed Penalty from using Skills while moving; Adds 34 to 57 Physical Damage; 144% increased Physical Damage; 69% increased Physical Damage; +162 to Accuracy Rating; +4 to Level of all Projectile Skills; Leeches 8.4% of Physical Damage as Mana
- Атрибуты {'strength': 86.0, 'dexterity': 111.0, 'intelligence': 17.0}; HP 2706; ES 0; evasion 3789; armor 2515; mana 709; regen 80.2/s; resist до cap {'fire': 99.0, 'cold': 99.0, 'lightning': 107.0, 'chaos': 63.0}.
- Восхождение: Witchbane (3704), Zealous Inquisition (37078), No Mercy (46535), Pitiless Killer (61973)
- Уровни после аффиксов: [26, 26, 24]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Galvanic: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Explosive Shot: Efficiency II, Rapid Attacks II, Elemental Penetration, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.00 с, hard 0.00 с; изолированный шок выключен: -15.8%; leech off: +0.0%; quality 0: -6.8%; четвертый болт off: +0.0%.
- Остальная экипировка:
  - Body Armour: Death Mail — +189 to maximum Life; +138 to Armour; +130 to Evasion Rating; +33% to Cold Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance
  - Helmet: Champion Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +33% to Lightning Resistance; +33% to Cold Resistance; 96% increased Armour and Evasion
  - Gloves: Cultist Gauntlets — +149 to maximum Life; +33% to Lightning Resistance; 96% increased Armour and Evasion; +21% to Chaos Resistance; 15% increased Attack Speed
  - Boots: Fortress Sabatons — +149 to maximum Life; 30% increased Movement Speed; +33% to Fire Resistance; +33% to Lightning Resistance; 96% increased Armour and Evasion
  - Ring 1: Ruby Ring — +25% to Fire Resistance; +129 to maximum Life; Adds 12 to 22 Physical Damage to Attacks; 54% increased Mana Regeneration Rate; +15% to all Elemental Resistances; Adds 2 to 53 Lightning damage to Attacks
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; +129 to maximum Life; Adds 12 to 22 Physical Damage to Attacks; 54% increased Mana Regeneration Rate; +15% to all Elemental Resistances; Adds 2 to 53 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +157 to maximum Mana; +3 to Level of all Projectile Skills; +15% to all Elemental Resistances; 5% increased maximum Life
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +33% to Fire Resistance; +21% to Chaos Resistance
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

### Amazon 90 / budget

- Оружие Gemini Crossbow, ilvl 82: Rain Skills fire an additional Projectile; Adds 26 to 45 Physical Damage; 144% increased Physical Damage; 49% increased Physical Damage; +110 to Accuracy Rating; +4 to Level of all Projectile Skills
- Атрибуты {'strength': 207.0, 'dexterity': 150.0, 'intelligence': 42}; HP 2858; ES 0; evasion 3997; armor 2879; mana 1172; regen 118.6/s; resist до cap {'fire': 104.0, 'cold': 104.0, 'lightning': 122.0, 'chaos': 75.0}.
- Восхождение: Critical Strike (9294), In for the Kill (35187), Penetrate (41008), Predatory Instinct (55796)
- Уровни после аффиксов: [26, 26, 24]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Galvanic: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Explosive Shot: Elemental Penetration, Rapid Attacks II, Magnified Area II, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.00 с, hard 0.00 с; изолированный шок выключен: -15.0%; leech off: +0.0%; quality 0: +0.0%; четвертый болт off: -23.2%.
- Остальная экипировка:
  - Body Armour: Death Mail — +237 to maximum Life; +160 to Armour; +151 to Evasion Rating; +43% to Cold Resistance; 105% increased Armour and Evasion; +25% to Chaos Resistance
  - Helmet: Gladiatorial Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +43% to Lightning Resistance; +43% to Cold Resistance; 96% increased Armour and Evasion; +25% to Chaos Resistance
  - Gloves: Blacksteel Gauntlets — +149 to maximum Life; +78 to Armour; +71 to Evasion Rating; +43% to Lightning Resistance; 96% increased Armour and Evasion; +25% to Chaos Resistance; +32 to Strength
  - Boots: Blacksteel Sabatons — +149 to maximum Life; 35% increased Movement Speed; +43% to Fire Resistance; +43% to Lightning Resistance; 96% increased Armour and Evasion; +32 to Strength
  - Ring 1: Ruby Ring — +25% to Fire Resistance; Adds 15 to 27 Physical Damage to Attacks; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +172 to maximum Mana; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; Adds 15 to 27 Physical Damage to Attacks; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +172 to maximum Mana; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +184 to maximum Mana; +3 to Level of all Projectile Skills; 7% increased maximum Life; +32 to Strength; 37% increased Critical Damage Bonus
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +43% to Fire Resistance; +35 to Strength
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

### Amazon 90 / ceiling

- Оружие Gemini Crossbow, ilvl 82: Rain Skills fire an additional Projectile; Adds 42 to 72 Physical Damage; 174% increased Physical Damage; +600 to Accuracy Rating; +5 to Level of all Projectile Skills; Leeches 8.4% of Physical Damage as Mana; 18% increased Attack Speed
- Атрибуты {'strength': 207.0, 'dexterity': 180.0, 'intelligence': 27.0}; HP 2980; ES 0; evasion 4942; armor 2879; mana 960; regen 116.3/s; resist до cap {'fire': 104.0, 'cold': 104.0, 'lightning': 122.0, 'chaos': 75.0}.
- Восхождение: Critical Strike (9294), In for the Kill (35187), Penetrate (41008), Predatory Instinct (55796)
- Уровни после аффиксов: [27, 27, 25]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Galvanic: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Explosive Shot: Efficiency II, Rapid Attacks II, Magnified Area II, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.00 с, hard 0.00 с; изолированный шок выключен: -16.1%; leech off: +0.0%; quality 0: -4.2%; четвертый болт off: -21.9%.
- Остальная экипировка:
  - Body Armour: Death Mail — +237 to maximum Life; +160 to Armour; +151 to Evasion Rating; +43% to Cold Resistance; 105% increased Armour and Evasion; +25% to Chaos Resistance
  - Helmet: Gladiatorial Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +43% to Lightning Resistance; +43% to Cold Resistance; 96% increased Armour and Evasion; +25% to Chaos Resistance
  - Gloves: Blacksteel Gauntlets — +78 to Armour; +71 to Evasion Rating; +43% to Lightning Resistance; 96% increased Armour and Evasion; +25% to Chaos Resistance; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Boots: Blacksteel Sabatons — +149 to maximum Life; 35% increased Movement Speed; +43% to Fire Resistance; +43% to Lightning Resistance; 96% increased Armour and Evasion; +32 to Strength
  - Ring 1: Ruby Ring — +25% to Fire Resistance; +129 to maximum Life; Adds 15 to 27 Physical Damage to Attacks; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; +129 to maximum Life; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +172 to maximum Mana; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +184 to maximum Mana; +3 to Level of all Projectile Skills; 7% increased maximum Life; +32 to Strength; 37% increased Critical Hit Chance
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +43% to Fire Resistance; +35 to Strength
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

### Witchhunter 90 / budget

- Оружие Gemini Crossbow, ilvl 82: Rain Skills fire an additional Projectile; Adds 26 to 45 Physical Damage; 144% increased Physical Damage; +4 to Level of all Projectile Skills; 18% increased Attack Speed
- Атрибуты {'strength': 216.0, 'dexterity': 116.0, 'intelligence': 52}; HP 2878; ES 0; evasion 3520; armor 2693; mana 1193; regen 151.2/s; resist до cap {'fire': 104.0, 'cold': 104.0, 'lightning': 122.0, 'chaos': 75.0}.
- Восхождение: Witchbane (3704), Zealous Inquisition (37078), No Mercy (46535), Pitiless Killer (61973)
- Уровни после аффиксов: [26, 26, 24]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Galvanic: Elemental Penetration, Lightning Attunement, Efficiency II, Rapid Attacks II
- Explosive Shot: Efficiency II, Rapid Attacks II, Supercritical, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.00 с, hard 0.00 с; изолированный шок выключен: -12.5%; leech off: +0.0%; quality 0: -19.1%; четвертый болт off: -20.7%.
- Остальная экипировка:
  - Body Armour: Death Mail — +237 to maximum Life; +160 to Armour; +151 to Evasion Rating; +43% to Cold Resistance; 105% increased Armour and Evasion; +25% to Chaos Resistance
  - Helmet: Gladiatorial Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +43% to Lightning Resistance; +43% to Cold Resistance; 96% increased Armour and Evasion; +25% to Chaos Resistance
  - Gloves: Blacksteel Gauntlets — +149 to maximum Life; +43% to Lightning Resistance; 96% increased Armour and Evasion; +25% to Chaos Resistance; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Boots: Blacksteel Sabatons — +149 to maximum Life; 35% increased Movement Speed; +43% to Fire Resistance; +43% to Lightning Resistance; 96% increased Armour and Evasion; +32 to Strength
  - Ring 1: Ruby Ring — +25% to Fire Resistance; Adds 15 to 27 Physical Damage to Attacks; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +172 to maximum Mana; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; Adds 15 to 27 Physical Damage to Attacks; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +172 to maximum Mana; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +184 to maximum Mana; +3 to Level of all Projectile Skills; 7% increased maximum Life; +32 to Strength; 64% increased Mana Regeneration Rate
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +43% to Fire Resistance; +35 to Strength
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

### Witchhunter 90 / ceiling

- Оружие Gemini Crossbow, ilvl 82: Rain Skills fire an additional Projectile; Adds 42 to 72 Physical Damage; 174% increased Physical Damage; 77% increased Physical Damage; +187 to Accuracy Rating; +5 to Level of all Projectile Skills; Leeches 8.4% of Physical Damage as Mana; 18% increased Attack Speed
- Атрибуты {'strength': 211.0, 'dexterity': 176.0, 'intelligence': 27.0}; HP 3156; ES 0; evasion 4942; armor 2879; mana 779; regen 94.4/s; resist до cap {'fire': 121.0, 'cold': 121.0, 'lightning': 96.0, 'chaos': 75.0}.
- Восхождение: Witchbane (3704), Zealous Inquisition (37078), No Mercy (46535), Pitiless Killer (61973)
- Уровни после аффиксов: [27, 27, 25]; Mastery добавляет ещё +1 где установлен.
- Stormblast: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Galvanic: Elemental Armament II, Lightning Attunement, Efficiency II, Rapid Attacks II
- Explosive Shot: Elemental Armament II, Rapid Attacks II, Magnified Area II, Nimble Reload
- Пять залпов + подрыв, боссы: ожидание маны 0.00 с, hard 0.00 с; изолированный шок выключен: -15.1%; leech off: -0.2%; quality 0: -3.4%; четвертый болт off: -22.8%.
- Остальная экипировка:
  - Body Armour: Death Mail — +237 to maximum Life; +160 to Armour; +151 to Evasion Rating; +43% to Cold Resistance; 105% increased Armour and Evasion; +25% to Chaos Resistance
  - Helmet: Gladiatorial Helm — +169 to maximum Life; +94 to Armour; +86 to Evasion Rating; +43% to Lightning Resistance; +43% to Cold Resistance; 96% increased Armour and Evasion; +25% to Chaos Resistance
  - Gloves: Blacksteel Gauntlets — +149 to maximum Life; +78 to Armour; +71 to Evasion Rating; 96% increased Armour and Evasion; +25% to Chaos Resistance; +32 to Strength; 15% increased Attack Speed
  - Boots: Blacksteel Sabatons — +149 to maximum Life; 35% increased Movement Speed; +43% to Fire Resistance; +43% to Lightning Resistance; 96% increased Armour and Evasion; +32 to Strength
  - Ring 1: Ruby Ring — +25% to Fire Resistance; +129 to maximum Life; Adds 15 to 27 Physical Damage to Attacks; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Ring 2: Sapphire Ring — +25% to Cold Resistance; +129 to maximum Life; Adds 15 to 27 Physical Damage to Attacks; 64% increased Mana Regeneration Rate; +15% to all Elemental Resistances; +32 to Strength; Adds 2 to 65 Lightning damage to Attacks
  - Amulet: Pearlescent Amulet — +8% to all Elemental Resistances; +149 to maximum Life; +184 to maximum Mana; +3 to Level of all Projectile Skills; +17% to all Elemental Resistances; 7% increased maximum Life; +32 to Strength
  - Belt: Fine Belt — Has 2 Charm Slot; Flasks gain 0.3 charges per Second; +169 to maximum Life; +114 to maximum Mana; +43% to Fire Resistance; +35 to Strength
- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.

## Источники и повторение

- Закреплённый PoB v0.26.0 + GGG tree 1.0.0 (см. source_manifest.json).
- https://poe2db.tw/us/Stormblast_Bolts — числовая таблица, лимит/версия, детонация.
- https://poe2db.tw/us/Galvanic_Rounds — связка, режимы.
- https://poe2db.tw/us/Gemini_Crossbow и https://poe2db.tw/us/Runemastered_Dyad_Crossbow — имплисит и отдельная база.
- https://poe2db.tw/us/Crossbow_Reloading — пассивная перезарядка.
- https://poe2db.tw/us/Lightning_Damage — shock.
- https://poe2db.tw/us/Accuracy — Penetrate Amazon.

Запуск: python dev11_optimize.py; python dev11_special.py; python dev11_report.py; python -m unittest discover -v. 115 unit tests.

Следующие шаги: проверить реальную механику Stormblast на Rain и коэффициенты версии, стоимость специальной базы и обычных 4–6-модовых редких арбалетов, а также полностью пересчитать альтернативы Comet с учётом той же детализации. Пока рабочая рекомендация — Witchhunter, не окончательно доказанный лучший билд всей игры.
