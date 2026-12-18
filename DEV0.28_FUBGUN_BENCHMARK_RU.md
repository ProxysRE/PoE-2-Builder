# DEV0.28 — Fubgun Lightning Arrow Deadeye benchmark
18.12.2026. Сравнение механик, не расчёт реального персонажа или цена равных предметов.
Источник: https://mobalytics.gg/poe-2/builds/lightning-arrow-farmer-fubgun (Hybrid Endgame, экспорт 1.0).
159 уникальных записей в экспорте: 111 общих, 24 WS1, 24 WS2 (включая восхождение и атрибуты; не уровень 90).
Пассивки сопоставлены с PoB Community TreeData 1.0 по stringId. Указанная экипировка: Obliterator Bow, Volant Quiver, +6 уровней projectile attack, физический/электрический/холодный flat. 528.91 среднего сырого урона/выстрел с предполагаемым Q20, 1.15 APS; 608.25 сырого урона/с. Контроль: 152.06 raw на каждую руку, 2 APS, сумма 608.25; это не равная цена. Дополнительная физика Penetrate учитывается отдельно.
Было проведено условное моделирование LA/Rod/Tornado/двух Mirage, номинальное время 120/30с, armour 9000, res 30%, без убийств. 8 активаций на Rod, лимит 12 с Q20, максимум 2 за действие, finite tornado cap +2 Durability. Shock, beam overlap, Voltaic Mark/electrocute buff, mana, ближняя дистанция — сценарные параметры. Учитывается 85 маны и 0.85с на периодическую связку с меткой, 40% extra lightning при заданной вероятности покрытия, не полноценное моделирование buildup. Не выдавать за фактический DPS или данные Path of Building. Динамические jewels/rolls/runes, точные скорости/наведение Mirage и действие стрел в 3D не проверены. Herald kill эффекты выключены.
Сценарии mobile / typical / ideal: Bow contact .9/.95/1, rod overlap .5/.75/1, effective chains 2/4/8, mana recovery 95.4/160/1000; sword contact .65/.8/1, та же recovery. Ideal — намеренный верхний сценарий, не средний бой.
120с, равная условная сырая пропускная способность, тыс. DPS:
| Сценарий | Fubgun | Amazon Mark+Blood | Amazon Greentusk+Mark |
| -- | --: | --: | --: |
| mobile | 130 | 129 | 309 |
| typical | 456 | 189 | 427 |
| ideal | 1072 | 267 | 583 |
30с, typical: 461 / 173 / 337. Fubgun typical без подтверждённых rod procs от Mirage 276, без активной метки 370. Эти альтернативы не измерения. 250 raw на руку вместо 152 даёт прежней модели Amazon 286/646 тыс. в typical, но это на 64% больше сырой пропускной способности.
Greentusk yield=3 не проверен в игровом клиенте, 149 свапов/120 сек, 20% shock ground условный. Fervour исключён. Sword support/mana assumptions из DEV0.27 наследуются. Состав и цена реальной пары мечей, +уровни камней, динамические эффекты и точная проверка Evis должны быть следующим этапом. Map speed не оценена.
281 существующий unittest: OK; специальные тесты этого сценария ещё не написаны. Результаты benchmark_DEV0.28.json.
