# DEV0.35 — Amazon: аудит реальных сборок
18.12.2026. Цель: Amazon Eviscerate, строго два одноручных меча в атакующем наборе, второй сет разрешён для подготовки. Веса 60/20/60/25/25 (босс/защита/зачистка/доступность/удобство).
Источник: https://poe.ninja/poe2/builds/conquerorsofwraeclast?weaponmode=Dual+Sword&skills=Eviscerate&class=Amazon&sort=dps
20 экспортов PoB, у всех активен weaponSet=2, Greentusk x2 на сет 1. TotalDPS — номинальный прямой DPS при конфигурации экспорта, не замер боя. Из них 14 Agnar+Sacred Flame, 4 Agnar x2, 1 редкие двуручные мечи, 1 редкие одноручные мечи.
| Персонаж | TotalDPS (округл.) | Активное оружие |
|---|---:|---|
| 범부냥이 | 1654533 | Agnar + Sacred Flame |
| EnkSaxx | 978945 | Agnar + Sacred Flame |
| EpicMetalRock | 881475 | Agnar + Sacred Flame |
| LinhNhi_CoW | 656479 | Agnar + Sacred Flame |
| mukbangmukbangg | 504307 | Agnar + Sacred Flame |
| trusiki_fruktozki | 497386 | Agnar + Sacred Flame |
| Makaletta_ | 489016 | Agnar + Sacred Flame |
| Mookiiiiiii | 425423 | Agnar + Sacred Flame |
| AlphaAmazon | 411480 | Agnar + Sacred Flame |
| redawalker | 379258 | Agnar + Sacred Flame |
| XrosWorldCutting | 325404 | Agnar + Sacred Flame |
| ThunderAnya | 290786 | Agnar + Sacred Flame |
| Baked | 208329 | Agnar x2 |
| พี่มาแว้วววว | 198651 | Agnar x2 |
| rainbowfanxx | 175007 | Agnar + Sacred Flame |
| KalistaCM | 167580 | Agnar + Sacred Flame |
| Probitoe_otchko | 160732 | Agnar x2 |
| ConquerorsOfGugugaga | 145475 | Holy Longsword + Greatsword |
| maime_arailoey | 143999 | Kalguuran Shortsword + Molten Shortsword |
| qwekujhdsf | 138831 | Agnar x2 |

Контрольный профиль: https://poe.ninja/poe2/builds/conquerorsofwraeclast/character/basic-mai-d-7010/maime_arailoey
TotalDPS 143998.72, CombinedDPS 144109.92, AverageDamage 53246.62, Speed 2.70437, CritChance 9.575%, CritMultiplier 3.01, ManaCost 202, ManaPerSecondCost 546.28. Номинальный PoB не подтверждает устойчивость этого расхода.
Сет 2: Kalguuran Shortsword +4 melee, +609 accuracy, руны ещё +585 accuracy; Molten Shortsword +2 attack, +668 accuracy, руны ещё +300 accuracy, 7–170 lightning. Crown of Eyes передаёт increased/reduced spell damage атакам. Прямая механика accuracy через Amazon требует отдельного A/B теста с оружием обычного физического DPS. Eviscerate: Momentum, Close Combat II, Heightened Charges, Lightning Attunement, Life Leech III. Engage: Ancestral Advantage, Rapid Attacks II, Charge Profusion II, Ancestral Call II. Остальные активные/духовные: Rending Dash, Slicing Winds, Frenzied Riposte, Eternal Rage, Infernal Cry, Intimidate, Sandblast, Sniper’s Mark. 
Это не готовая рекомендация. Бюджет неизвестен, оружие corrupted с дорогими потенциально рунами; PoB конфигурации не нормализованы. Остальные 24 профиля не изучены. DEV0.28 сценарные 337k swords / 461k Fubgun не сравнивать напрямую с этими импортированными цифрами. Следующий шаг: нормализованный PoB, дерево двух наборов, урон 10/15/30с, проверка Frenzy, Rage, маны, фактического контакта и зачистки, альтернативы Crown of Eyes. 
dev35_amazon_reference.py — автономный импортёр экспортов (без запроса к сайту), консервативная классификация неизвестных баз. 5 синтетических тестов. Реальные XML проверены отдельно в браузере; новый Python-парсер на них пока не запускался.
