"""Generate class-scoped socketable text rules from patch 1.0 community tables."""
import json,gzip,base64,hashlib,sys
from pathlib import Path
from .import_armour_tables import rows
SECTIONS=('rune','uniquerune','soulcore','idol','abyssaleye','bonded')

def build(bases,pages):
    byname={v['name']:v for v in bases.values() if v['item_class']=='SoulCore' and v['release_state']=='released'}
    pack={}
    for p in sorted(Path(pages).glob('*.html')):
        s=p.read_text();assert 'Game data for patch 1.0.0' in s
        entries={};unsupported=[]
        for section in SECTIONS[:-1]:
            for _,r in rows(s,section):
                name,desc=r[:2]
                b=byname.get(name)
                if not b or name in entries:
                    unsupported.append([section,name,desc]);continue
                entries[name]={'type':section,'effect':desc,'locked':'cannot be retrieved or replaced' in (b['properties']['description'] or ''),'bonded':None}
        for _,r in rows(s,'bonded'):
            name,desc=r[:2]
            if name in entries:entries[name]['bonded']=desc
            else:unsupported.append(['bonded',name,desc])
        pack[p.stem]={'entries':entries,'unsupported':unsupported,'source':'https://poe2crafting.com/modifiers/'+p.stem,'sha256':hashlib.sha256(s.encode()).hexdigest()}
    return pack
if __name__=='__main__':
    b,p,d=sys.argv[1:]
    pack=build(json.loads(Path(b).read_text()),p)
    Path(d).write_text(base64.b64encode(gzip.compress(json.dumps(pack,ensure_ascii=False,separators=(',',':')).encode(),mtime=0)).decode()+'\n')
    print(len(pack),sum(len(x['entries']) for x in pack.values()),sum(len(x['unsupported']) for x in pack.values()))
