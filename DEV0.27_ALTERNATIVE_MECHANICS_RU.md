# DEV0.27 — Shock, Resonance, Buried Blades
Дата: 18.12.2026. Два одноручных меча, лейтгейм. Веса пользователя неизменны (60/20/60/25/25). Не готовый билд/PoB.

## Запуски
- dev27_alternatives.py: 480 уникальных конфигураций, 1920 синтетических боёв (4 seed). Eonyr + Elemental Armament II: поправлен множитель затрат до 120%, повторно вычислены затронутые строки.
- dev27_mark_sensitivity.py: 72 конфигурации, 432 боя (6 seed). Дополнительная проверка также обновляет метку в Cyclone при исчерпании ground.
- dev27_buried.py: 432 детерминированных расчёта ресурсов и времени, НЕ полноценные бои.
- 281 unittest: OK. 7 новых тестов.
Числа DPS и KPM — исключительно сравнительные показатели модели; 120 секунд, бессмертный босс, одинаковая условная броня 9000, базовый удар меча 250, а не реальные T15. Нет расчёта фактической цены и выживаемости игрока. Сырые CSV генерируются тремя программами; summary содержит выборку, не все строки.

## 1. Charged Mark
Заменяет Lunar Bombardment в метке, 6 сек Shocked Ground при АКТИВАЦИИ, а не при наложении. Shock 20% increased damage taken, не требует молнии в основных мечах. В симе физический урон умножается после брони, DOT/молния отдельно. Реальная длительность пребывания босса в области неизвестна. Coverage=0.5 означает половина успешных активаций создаёт эффективную площадь, не ровно половина времени дебаффа. Отдельно проверена доля попадающих атак 65%. Без гипотетического самоцвета и Greentusk рост 318829 -> 374348 (100% контакта/coverage), 188763 -> 198170 (65% контакта); 0 свапов. Mark + Blood + hypothetical Fervour: 419134 -> 495395; Greentusk + Mark 764748 -> 888715 (146 свапов за 120 сек). 6-seed расчёты; Greentusk yield=3 условен. Первое решение для реального теста: Charged Mark вместо Lunar на боссе. На карте выигрыша не выявлено, на однородных мелких пактах.
Lunar профиль и Charged Mark совпадают по остальным камням и Spirit. В сборке без Greentusk и Fervour: Mark Efficiency II, Charge Profusion, Eternal Mark, CDR II, Charged Mark, Blood Rage, Rage link, Attrition, Herald. 60 Spirit. Не утверждаем готовую доступность всех сокетов/атрибутов.

## 2. Berek's Grip / Eonyr
Cyclone получает 50% extra corresponding element, Berek гарантирует lightning coating без земли. Eviscerate не wind: кольцо ему ничего не даёт. Бонус к Cyclone считать отдельно, Brutality II 50% less elemental, не накидывать 50% поверх Brutality. В модели Berek с потерей 10% rare-hit даёт ~146579 boss DPS против ~129k без кольца в Cyclone, но в разы слабее Eviscerate. Цена кольца, резисты, реальные аффиксы не проверялись. Eonyr's Thunder запретит Shock, даст Electrocution и небольшое 15%-of-life взрывы. Combat Frenzy 30 Spirit, 6.1s ICD at L20. Сценарии порогов 1500/6000/24000 не являются формулами игры; поддержка якорной молнии от Cyclone, без free proc. На слабых паках цель часто умирает до Electrocution. Нужен отдельный элементальный билд с деревом/оружием, прежде чем исключить эту механику вообще. Земля/покрытие и Shock после удара модели — упрощения, не замеры игры.

## 3. Resonance
Использованы 8 реальных 113-point маршрутов DEV0.26 из Huntress/Ranger/Warrior/Mercenary (с/без Cranial Impact). Extra-charge Frenzy не переносится на Endurance: chance rolls ДО conversion (GGG 0.4 patch). Нативные источники Frenzy отключены. Enduring Impact II: 15% surpassing per monster power = 3 заряда на Heavy Stun unique power20; Break Endurance 10% = 2 на Fully Break unique. Armour Break III/II retired in 1.0; Break Endurance активная замена, сама не даёт старых 20% break amount. Eroding Sands / Warbringer фактически моделируют break; преобразование происходит только на поддерживаемом ударе, а не каждый hit. Важно, что Eviscerate блокирует генерацию. Порог heavy stun и recovery 5/15 секунд — только sensitivity (без подтверждённого босса). Amazon лучший условный результат 259715, Deadeye 249512, ниже Mark+Blood даже без jewel. Нет оснований сейчас брать этот keystone, но stun-specialist или корректная модель стана ещё могут изменить вывод. KPM на слабых паках для ряда resonance строк высок лишь от базовых атак без генерации; не считать доказательством работы связки.

## 4. Galvanising Blades II / Seething Metal
Earthrend допустим с одноручными мечами, занимает отдельное действие; Blade Plunge требует двуручный меч (исключён). Galvanising Blades II 4% more melee weapon damage per blade near 2m max 5 (20% more); Seething Metal пожирает те же blades за 30 Spirit. 8 sec срок buried, 18 sec floating, cap11 Q20; при max CDR 30% quality +40% support 0.85 blades/s; Multishot II два доп. projectile -> 100% surpass gain extra floating, -25% projectile damage; 3.27 base coeff. Теоретический предел ~5.42 equivalent hand damage/sec (Brutality II) до contact/затрат на действие; не бесплатные попадания. При 1 blade/готовящей кнопке и 50% overlap сценарий основной атаки 20 coeff/s: best without Seething 96.6% baseline; with Seething 96.9% baseline, ещё 30 spirit. При 5 blades и 100% overlap результат намного выше, но число blades на действие Ready и геометрия НЕ подтверждены, это optimistic bound. Rain of Steel: 40 Glory, 200% power per heavy stun, 15+4 blades; может дать сильное окно Galvanising на боссе, требует проверки стана и расположения. Конфликт механик расхода/баффа не игнорируется.

## Sources
https://poe2db.tw/us/Charged_Mark
https://poe2db.tw/us/Cyclone
https://poe2db.tw/us/Bereks_Grip
https://poe2db.tw/us/Eonyrs_Thunder
https://poe2db.tw/us/Combat_Frenzy
https://poe2db.tw/us/Resonance
https://poe2k.com/db/gems/supports/break-endurance
https://poe2k.com/db/gems/supports/enduring-impact-ii
https://poe2k.com/db/gems/supports/armour-break-iii
https://poe2k.com/db/gems/supports/elemental-armament-ii
https://poe2db.tw/us/Earthrend
https://poe2db.tw/us/Seething_Metal
https://poe2db.tw/us/Rain_of_Steel
https://poe2k.com/db/gems/supports/galvanising-blades-ii
https://mobalytics.gg/poe-2/guides/shock
