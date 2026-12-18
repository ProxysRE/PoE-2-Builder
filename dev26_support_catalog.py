"""Complete structural gem/support queue from pinned snapshot, including tier-zero.
A tag match is not proof of actual compatibility or acquisition. No hidden effects
are silently promoted to purchasable gems.
"""
import json,csv,collections
from pathlib import Path
from screen import compatible
import mode_math as mm
ROOT=Path(__file__).parent
def run():
    x,m=mm.read_data();sk={a['id']:a for a in x['skills']}
    meta={a['id']:a for a in json.loads((ROOT/'dev12_weapon_catalog.json').read_text())['skills']}
    supports=[a for a in x['gems'] if a['gemType']=='Support']
    act=[]
    for a in x['gems']:
        if a['gemType']=='Support':continue
        s=sk[a['effect']];t=set(s['types']);w=meta.get(s['id'],{}).get('weapon_types')
        if a['tier']==0 and (s['hidden'] or not (s['fromItem'] or a['name']=='Sword Slash')):continue
        if w and 'One Hand Sword' not in w:continue
        if t&{'ShieldSkill','Shapeshift'}:continue
        if 'HasReservation' in t or 'Persistent' in t:group='spirit'
        elif w and 'One Hand Sword' in w:group='explicit_sword'
        elif not w:group='weapon_unspecified'
        else:continue
        act.append((a,s,group))
    rows=[];summary=[]
    supmeta={}
    for b in supports:
        q=sk[b['effect']];r=m.get(q['id'])
        try:v=mm.evaluate(r,r['modes'][0]['id'],1) if r else {}
        except (ValueError,KeyError,StopIteration,TypeError):v={}
        f=v.get('fields',{})
        status='ordinary_tier' if b['tier']>0 else 'tier0_lineage_or_unverified'
        if q['hidden'] or q['fromItem']:status='hidden_or_item_effect_review'
        supmeta[b['id']]=dict(name=b['name'],id=b['id'],effect=b['effect'],family=b['family'],tier=b['tier'],
                              status=status,require=q['require'],exclude=q['exclude'],add=q['add'],
                              extra_spirit=f.get('spiritReservationFlat'),mana_multiplier_pct=f.get('manaMultiplier'),
                              stats=v.get('stats',q['constants']),stat_keys=q['statKeys'])
    for a,s,group in act:
        direct=[b for b in supports if compatible(s,sk[b['effect']])]
        added=collections.defaultdict(list)
        for b in direct:
            q=sk[b['effect']]
            if q['add']:added[tuple(sorted(set(q['add'])-set(s['types'])))].append(b)
        derived=collections.defaultdict(set)
        direct_ids={b['id'] for b in direct}
        for types,bs in added.items():
            if not types:continue
            t={**s,'types':list(set(s['types'])|set(types))}
            for b in supports:
                if b['id'] not in direct_ids and compatible(t,sk[b['effect']]):
                    derived[b['id']].update(y['id'] for y in bs if y['family']!=b['family'])
        for b in supports:
            if b['id'] not in direct_ids and not derived[b['id']]:continue
            q=supmeta[b['id']]
            outcome='direct' if b['id'] in direct_ids else 'after_type_add_candidate'
            rows.append(dict(skill=a['name'],skill_id=a['id'],group=group,support=b['name'],support_id=b['id'],family=b['family'],tier=b['tier'],status=q['status'],match=outcome,prereq=';'.join(sorted(derived[b['id']])) if outcome!='direct' else '',extra_spirit=q['extra_spirit'],mana_multiplier_pct=q['mana_multiplier_pct']))
        summary.append(dict(skill=a['name'],skill_id=a['id'],group=group,direct=len(direct),tier0=sum(b['tier']==0 for b in direct),derived=sum(bool(v) for v in derived.values())))
    with (ROOT/'support_pairs_DEV0.26.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (ROOT/'support_catalog_DEV0.26.json').write_text(json.dumps(list(supmeta.values()),ensure_ascii=False,separators=(',',':'))+'\n')
    (ROOT/'support_summary_DEV0.26.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('skills',len(act),'supports',len(supports),'screened',len(act)*len(supports),'pairs',len(rows),'groups',collections.Counter(a[2] for a in act),'match',collections.Counter(r['match'] for r in rows))
    for a in summary:
        if a['skill'] in ("Eviscerate","Cyclone","Gladiator's Prowess","Combat Frenzy","Herald of Blood","Sniper's Mark","Seething Metal","Attrition"):print(a)
if __name__=='__main__':run()
