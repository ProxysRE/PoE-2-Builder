"""Index explicit charge mechanics in pinned numeric modes (not exhaustive: implicit
skill descriptions and mechanics without charge tokens require manual review)."""
import json,re,collections
from pathlib import Path
ROOT=Path(__file__).parent
TYPES=('frenzy','power','endurance')
def generate():
    out=[];counts=collections.Counter()
    for line in (ROOT/'numeric_modes.jsonl').read_text().splitlines():
        r=json.loads(line)
        for i,m in enumerate(r['modes'],1):
            tokens=sorted(set(m.get('stats',[])+[a[0] for a in m.get('constantStats',[])]))
            matches=[k for k in tokens if any(re.search(fr'{t}_charge|{t}_power|{t}_charged|{t}_charges|{t}_endurance|power_{t}|{t}_or_endurance_charges',k) for t in TYPES) or re.search('consume.*charge|requires.*charge|gain.*charge',k) and 'charge' in k and 'cooldown' not in k]
            # Do not confuse shield/movement "charge" with character charge resources.
            matches=[k for k in matches if any(t in k for t in TYPES) or 'charge_type' in k]
            if not matches:continue
            groups=[t for t in TYPES if any(t in k for k in matches)]
            counts.update(groups)
            out.append(dict(id=r['id'],name=r.get('name'),mode=i,weapons=r.get('weapons',[]),types=groups,tokens=matches,source=r['source'],status='numeric token; inspect actual description before credit'))
    return {'scope':'explicit tokens in pinned numeric mode table; includes supports, child and monster modes; not a legal player-skill count','counts':dict(counts),'rows':out}
if __name__=='__main__':
    data=generate();(ROOT/'charge_catalog_DEV0.17.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(len(data['rows']),data['counts'])
