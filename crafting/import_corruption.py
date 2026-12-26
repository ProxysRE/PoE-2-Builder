"""Reconcile class-specific Vaal and Sacrifice tables with raw mod records."""
import base64,gzip,json,sys,hashlib
from pathlib import Path
from collections import defaultdict
from .import_armour_tables import rows,stat_key

def build(mods,pages):
    idx=defaultdict(list)
    for k,m in mods.items():
        if not m.get('text'):continue
        sect='corrupted' if m['generation_type']=='corrupted' else 'corruption-upgrade' if k.startswith('CorruptionUpgrade') else None
        if sect and m['domain'] in ('item','misc'):
            idx[sect,m['domain'],stat_key(m['text'])].append(k)
    output={}
    for path in sorted(Path(pages).glob('*.html')):
        page=path.read_text();assert 'Game data for patch 1.0.0' in page
        slug=path.stem
        domain='misc' if slug in ('ruby','emerald','sapphire','diamond') or slug.startswith('time-lost-') else 'item'
        p={'source':'https://poe2crafting.com/modifiers/'+slug,'sha256':hashlib.sha256(page.encode()).hexdigest()}
        for sec in ('corrupted','corruption-upgrade'):
            records=[]
            for _,r in rows(page,sec):
                tier,level,desc=r[:3]
                keys=idx[sec,domain,stat_key(desc)]
                # Ambiguous (e.g. local versus global) stays unresolved, not guessed.
                k=keys[0] if len(keys)==1 else None
                records.append({'text':desc,'level':int(level),'id':k,'candidates':keys,'stats':mods[k]['stats'] if k else None,'groups':mods[k]['groups'] if k else None,'weight':None})
            p[sec]=records
        output[slug]=p
    return output
if __name__=='__main__':
    m,p,d=sys.argv[1:]
    out=build(json.loads(Path(m).read_text()),p)
    Path(d).write_text(base64.b64encode(gzip.compress(json.dumps(out,ensure_ascii=False,separators=(',',':')).encode(),mtime=0)).decode()+'\n')
    print(len(out),[(s,sum(len(x[s]) for x in out.values()),sum(r['id'] is not None for x in out.values() for r in x[s])) for s in ('corrupted','corruption-upgrade')])
