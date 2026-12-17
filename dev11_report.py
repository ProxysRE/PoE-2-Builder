"""Generate human-readable analysis from reproducible outputs."""
import json
from pathlib import Path
import dev10_rank as rank,gear_model as g,tree_plan as t
ROOT=Path(__file__).parent
rows=json.loads((ROOT/'crossbow_refinement_DEV0.11.json').read_text())
special=json.loads((ROOT/'special_crossbow_sensitivity_DEV0.11.json').read_text())
assert len(rows)==len(special['rows'])==8 and all('rain_extra_off' in r['sensitivity'] for r in rows)
prev=json.loads((ROOT/'comparison_DEV0.10.json').read_text())['rows']
counts={k:sum(r['counts'][k] for r in rows) for k in rows[0]['counts']}
rankings={}
for stage in ('maps','endgame_economy_links'):
    for tier in ('budget','ceiling'):
        rr=[{**a['optimized'],'results':a['results']} for a in rows if a['stage']==stage and a['tier']==tier]
        rankings[stage+'_'+tier]=rank.rank(rr,stage)
        if tier=='ceiling':
            rankings[stage+'_mixed_dev10_ceiling']=rank.rank(rr+[z for z in prev if z['kind']!='crossbow' and z['stage']==stage],stage)
for group in rankings.values():
    for r in group:
        if 'crossbow standard' in r['name']:
            kit=r['known_gem_cost'];kit['gems'][2]['level']=17;kit['minimum_ex']=round(3*rank.PRICE['greater_ex']+2*rank.PRICE['skill19_ex'],2)
            kit['minimum_div']=0;kit['unknown']=list(set(kit['unknown']+['level 17 gem']))
(ROOT/'ranking_DEV0.11.json').write_text(json.dumps(rankings,ensure_ascii=False,indent=2))
def k(x):return f'{x/1000:.1f}'
def d(x):return f'{x:.1f}'
def lev(z):return 85 if z['stage']=='maps' else 90
def label(z):return z['name'].split()[0]
def pc(x,y):return f'{100*(x/y-1):+.1f}%'
out=['# DEV0.11 — углублённый поиск арбалетчика (17.12.2026)','',
'## Цель и метод','',
'Вместо копирования гайдов оптимизируем уже прошедшие отсев Amazon (Huntress) и Witchhunter (Mercenary). Вес: 60 босс, 60 зачистка, 20 защита, 25 комфорт, 25 доступность. Цена обычной и специальной редкой экипировки неизвестна; 25 баллов не назначаются. Все результаты — симулятор, не PoB, не реальный замер T15.','',
f"Перебраны {counts['weapon']:,} вариантов оружия после проверки совместимости и атрибутов, {counts['support']} локальных замен поддержки, {counts['tree']} допустимых связных перестановок узла и {counts['gear']} перестановок обычных аффиксов. Это число конфигураций на последовательных стадиях, не независимый полный перебор декартова произведения. 8 финалистов, 8 исходных комплектов, по 8 сценариев и 12 отложенных seed (1 536 испытаний); 7 стресс-проверок × 8 × 12 (672), 12 ротаций на конфигурацию с выбором по 2 боссам, 5 дополнительных сценариев на спецбазе и 4 вероятности цепи (864 испытания). Отбор ограничен прокси-фильтром, локальным поиском и короткими сериями; финальный holdout не участвовал в отборе.",'',
'Уровень 85: 108 пассивов, оружие 4 мода (roll cap 60) либо 5 (cap 70). Уровень 90: 113 пассивов, 4 мода (cap 60) либо 6 (cap 82). Все варианты: камни базовых уровней 19/19/17, четыре поддержки в каждом, качество 20 (с отдельной проверкой Q0). Остальные предметы рассчитаны на уровень 85/90, не искусственно удешевлены вместе с оружием. Примеры аффиксов с целочисленным средним внутри доступного диапазона, не предложения торговли.','',
'## Результаты holdout','',
'Урон — средний effective encounter DPS в тыс./с (урон до убийства или за 60 секунд); зачистка — среднее число убитых модельных целей за 60 с. Мобильный босс HP 6 млн, окно уклонения 0.7 с каждые 3 с; трудный — HP 12 млн, окно 1 с каждые 3.5 с; предполагаемые покрытие и перекрытие соответственно 0.8/2 и 0.65/1. Плотная пачка 6×60 тыс. HP, редкая 3×120 тыс. HP. Не числа из игры.','',
'| Класс | Уровень | Модов оружия | База | Мобильный DPS | Трудный DPS | Плотная | Редкая | Δ мобильный к исходному | Защита к исходному |','|---|---:|---:|---|---:|---:|---:|---:|---:|---:|']
for r in rows:
    a=r['results'];b=r['baseline_results'];q=r['optimized']['q']
    out.append(f"| {label(r)} | {lev(r)} | {len(q['weapon']['mods'])} | {q['weapon']['base']} | {k(a['boss_mobile']['dps'])} | {k(a['boss_hard']['dps'])} | {d(a['pack_dense']['kills'])} | {d(a['pack_rare']['kills'])} | {pc(a['boss_mobile']['dps'],b['boss_mobile']['dps'])} | {rank.defense(q)/rank.defense(r['baseline']['q'])*100:.1f}% |")
out+=['','Весовая оценка в парном сравнении при одинаковом классе бюджета (максимум 165 баллов пока без цены):','',
'| Уровень | Бюджет оружия | Witchhunter | Amazon |','|---:|---|---:|---:|']
for stage in ('maps','endgame_economy_links'):
    for tier in ('budget','ceiling'):
        rr={a['name'].split()[0]:a['known_proxy_points'] for a in rankings[stage+'_'+tier]}
        out.append(f"| {85 if stage=='maps' else 90} | {tier} | {rr['Witchhunter']:.1f} | {rr['Amazon']:.1f} |")
out+=['','Witchhunter лидирует по суммарному баллу во всех четырёх случаях. В смешанной таблице сравнения с DEV0.10 (без пересчёта остальных механик, исключён Oisin) оба арбалетчика лидируют на 85 и 90 с экономными гнёздами; это лишь ориентир до пересчёта остальных кандидатов.','',
'## Проверка механик','',
'- Stormblast: 3 болта на использование, четыре на Gemini и гипотетическом Runemastered, не более 30 установленных, 10 с жизни, 0.15 с задержка, ни одного повторного детонирования. Геометрия взрывов — сценарная, не гарантированный shotgun. Подрыв Explosive Shot получает отдельные 30% more, Galvanic не получает. Один прямой удар на залп Stormblast, без фантазии о трёх прямых попаданиях.',
'- Galvanic: 70% физики в молнию у прямого снаряда, 100% у beam, 2 цепи; только потребление наземных болтов, без бесконечной рекурсии или бесплатных повторов по боссу. Клип, скорость и цена каждого выстрела учитываются. При неудачной цепи после трех попыток — Explosive Shot.',
'- Перезарядка с учётом скорости атак/перезарядки и отдельного фона для неактивных боеприпасов; Engraved добавляет боеприпас. Таймер округляется 0.05 с, разрешён фон во время уклонения; точное поведение при смене ammo и анимации не измерено.',
'- Крит и попадание бросаются per-hit; физическая mitigation фиксирована 25%, сопротивление врага 50%, evasion 1800. Shock 20% increased taken на 8 с, случай на удар по отношению к заданному ailment threshold; Lightning Exposure только после успешного шока, 20% на 8 с. Penetration не снижает сопротивление ниже нуля.',
'- На уровне Stormblast Impact 25 в выгрузке пропущен baseMultiplier: использован нижний известный коэффициент уровня 24 (0.94), стоимость оставлена точной. В документации версии 1.0 история говорит 632% Stormblast на 20, текущая таблица 347%; берём более низкий коэффициент PoB/таблицы, не экстраполируем patch history.',
'- Общие параметры меткости, статы жизни и модель leech удержания 25% — гипотезы; проверено отсутствие leech и более высокий ailment threshold. Урон навыка при слабом месте Amazon не применяется в основных босс-сценариях, только в favorable. Witchhunter учитывает conditional concentration, cull и ограниченное взрывание трупов, не гарантированный взрыв.',
'- Дополнительная площадь/проход снаряда через цели, Spirit, руны, сокеты, коррапты, аннойнты, живые AI врагов/скорость движения/контроль не смоделированы. Magnified Area сохраняется как возможный utility, но повышения покрытия от него нет в цифрах. Удобство и защита — прокси; урон входящих атак и вероятность смерти не симулированы.','',
'## Специальная база (условный расчёт, не часть основного рейтинга)','',
"PoE2DB: Runemastered Dyad Crossbow — 35–142 phys, 10% base crit, 1.55 APS, 0.5 s reload, +1 Rain projectile, уровень 65, 63 Str/Dex. Способ получения: Runeforging Double Vision Runeforged Dyad Crossbow + 2000 Verisium и Uhtred's Crest of the Chalice. В локальном закреплённом снимке PoB такой базы нет. Только подстановка этих базовых характеристик с теми же роллами, без вывода о легальности всех роллов, без учёта возможной сохранности/расхода модов при ковке, специальных сокетов и цен.",'',
'| Класс | Уровень | Модов исходного оружия | Мобильный DPS | Трудный DPS | Плотная пачка | Δ DPS относительно обычного | Galvanic лучший, p=0.6 / p=1 (тыс./с на обычном оружии) |','|---|---:|---:|---:|---:|---:|---:|---:|']
for z,s in zip(rows,special['rows']):
    a=s['special_results'];q=z['optimized']['q'];out.append(f"| {label(z)} | {lev(z)} | {len(q['weapon']['mods'])} | {k(a['boss_mobile']['dps'])} | {k(a['boss_hard']['dps'])} | {d(a['pack_dense']['kills'])} | {pc(a['boss_mobile']['dps'],z['results']['boss_mobile']['dps'])} | {k(s['gal_sensitivity']['0.6']['dps'])} / {k(s['gal_sensitivity']['1']['dps'])} |")
out+=['','Galvanic в роли отдельного подрывателя не выбран ни в одном из восьми финалистов; все предпочли пять залпов Stormblast → Explosive Shot. Galvanic остаётся основой зачистки. Сравнение сделано только при заданной геометрии, ограничении 3 попыток и 2 цепей. Нельзя заключить, что любая другая реализация цепей слабее.','',
'## Точная спецификация вариантов','']
for z in rows:
    q=z['optimized']['q'];a=z['results']
    out += [f"### {label(z)} {lev(z)} / {z['tier']}",'',
        f"- Оружие {q['weapon']['base']}, ilvl {q['weapon']['ilvl']}: "+'; '.join(g.lines(q['weapon'])),
        f"- Атрибуты {q['attrs']}; HP {q['life']:.0f}; ES {q['es']:.0f}; evasion {q['evasion']:.0f}; armor {q['armour']:.0f}; mana {q['mana']:.0f}; regen {q['regen']:.1f}/s; resist до cap {q['res']}.",
        "- Восхождение: "+', '.join(t.NS[i]['name']+' ('+i+')' for i in q['ascendancy']['notable_ids']),
        f"- Уровни после аффиксов: {q['skill_levels']}; Mastery добавляет ещё +1 где установлен."]
    for name,gr in zip(('Stormblast','Galvanic','Explosive Shot'),q['support_groups']):out.append(f"- {name}: "+', '.join(x['name'] for x in gr['supports']))
    out.append(f"- Пять залпов + подрыв, боссы: ожидание маны {a['boss_mobile']['mana_wait_s']:.2f} с, hard {a['boss_hard']['mana_wait_s']:.2f} с; изолированный шок выключен: {pc(z['sensitivity']['no_ailments']['dps'],a['boss_mobile']['dps'])}; leech off: {pc(z['sensitivity']['leech_0']['dps'],a['boss_mobile']['dps'])}; quality 0: {pc(z['sensitivity']['quality_0']['dps'],a['boss_mobile']['dps'])}; четвертый болт off: {pc(z['sensitivity']['rain_extra_off']['dps'],a['boss_mobile']['dps'])}.")
    out.append('- Остальная экипировка:')
    for slot,it in z['optimized']['gear'].items():out.append(f"  - {slot}: {it['base']} — "+'; '.join(g.lines(it)))
    out+=['- Пассивы, порядок распределения, варианты характеристик: полный JSON crossbow_refinement_DEV0.11.json (поля passive_ids, allocation_ids, attribute_choices). Не клиентский PoB-код.','']
out+=['## Источники и повторение','',
'- Закреплённый PoB v0.26.0 + GGG tree 1.0.0 (см. source_manifest.json).',
'- https://poe2db.tw/us/Stormblast_Bolts — числовая таблица, лимит/версия, детонация.',
'- https://poe2db.tw/us/Galvanic_Rounds — связка, режимы.',
'- https://poe2db.tw/us/Gemini_Crossbow и https://poe2db.tw/us/Runemastered_Dyad_Crossbow — имплисит и отдельная база.',
'- https://poe2db.tw/us/Crossbow_Reloading — пассивная перезарядка.',
'- https://poe2db.tw/us/Lightning_Damage — shock.',
'- https://poe2db.tw/us/Accuracy — Penetrate Amazon.',
'','Запуск: python dev11_optimize.py; python dev11_special.py; python dev11_report.py; python -m unittest discover -v. 115 unit tests.','',
'Следующие шаги: проверить реальную механику Stormblast на Rain и коэффициенты версии, стоимость специальной базы и обычных 4–6-модовых редких арбалетов, а также полностью пересчитать альтернативы Comet с учётом той же детализации. Пока рабочая рекомендация — Witchhunter, не окончательно доказанный лучший билд всей игры.']
(ROOT/'DEV0.11_ANALYSIS_RU.md').write_text('\n'.join(out)+'\n')
(ROOT/'screen_DEV0.11.txt').write_text('\n'.join([f"{z['name']} {z['stage']} {z['tier']} {z['counts']} {z['optimized']['q']['weapon']['base']} boss={k(z['results']['boss_mobile']['dps'])}k hard={k(z['results']['boss_hard']['dps'])}k dense={d(z['results']['pack_dense']['kills'])}" for z in rows])+'\n')
