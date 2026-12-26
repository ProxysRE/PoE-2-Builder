"""Reconcile numeric community tables with existing RePoE catalog; never infer missing weights."""
import json,re,html,hashlib,sys
from pathlib import Path
from collections import defaultdict
from .engine import Catalog,ARMOUR_CLASSES
from .import_jewellery import normalized

VARIANTS=('str','dex','int','str-dex','str-int','dex-int','str-dex-int')
def stat_key(text):
    return tuple(sorted(normalized(line) for line in text.splitlines() if normalized(line)))

def rows(page,section):
    a=re.search(r'<section[^>]*id="'+section+r'"[^>]*>(.*?)</section>',page,re.S)
    if a is None:return []
    out=[]
    for attrs,r in re.findall(r'<tr\b([^>]*)>(.*?)</tr>',a[1],re.S):
        cells=[html.unescape(re.sub('<[^>]+>','',re.sub(r'<br\s*/?>','\n',i))).strip() for i in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)]
        if cells:out.append((attrs,cells))
    return out

def extract_weights(c, pages):
    pool_weights={};report={};sources={}
    for pool,variant in zip(map(str,range(len(VARIANTS))),VARIANTS):
        slug=c.kind.replace('_','-')+'-'+variant
        path=pages/(slug+'.html')
        if not path.exists():continue
        # Derive the group from tags, don't assume importer iteration order.
        tagged={b['pool'] for b in c.bases.values() if variant.replace('-','_')+'_armour' in b['tags']}
        assert tagged=={pool},(c.kind,variant,tagged,pool)
        raw=path.read_bytes();page=raw.decode()
        assert 'Game data for patch 1.0.0' in page
        source='https://poe2crafting.com/modifiers/'+slug
        sources[pool]={'url':source,'sha256':hashlib.sha256(raw).hexdigest()}
        idx=defaultdict(list)
        for k in c.natural:
            if k in c.pools[pool]:
                m=c.mods[k];idx[m['side'],m['level'],stat_key(m['text'])].append(k)
        weights={};unmatched=[];ambiguous=[];placeholders=[]
        for side in ('prefix','suffix'):
            for attrs,row in rows(page,'normal-'+side):
                if len(row)==4: row=row+["1","unknown"]
                if len(row)!=6:raise ValueError((slug,row))
                tier,name,level,desc,weight,chance=row
                keys=idx[side,int(level),stat_key(desc)]
                if len(keys)!=1:
                    (ambiguous if keys else unmatched).append([side,level,desc,weight,keys]);continue
                k=keys[0]
                if k in weights:raise ValueError((slug,k))
                # 1 is an unknown placeholder in this community dataset.
                value=int(re.sub('[^0-9]','',weight))
                weights[k]={'weight':value if value>1 else None,'status':'community_estimate' if value>1 else 'unknown_source_placeholder','source_tier':int(tier[1:])}
                if value<=1:placeholders.append(k)
        pool_weights[pool]=weights
        missing=sorted(k for k in c.natural if k in c.pools[pool] and weights.get(k,{}).get('weight') is None)
        report[pool]={'variant':variant,'known':len(weights)-len(placeholders),'total':sum(k in c.pools[pool] for k in c.natural),'missing':missing,'unmatched_source':unmatched,'ambiguous_source':ambiguous,'placeholders':placeholders}
    # A missing pool or mismatch never inherits weights from another base.
    common={}
    for k in c.natural:
        applicable=[p for p,ids in c.pools.items() if k in ids]
        vals=[pool_weights.get(p,{}).get(k,{}).get('weight') for p in applicable]
        w=vals[0] if vals and vals[0] is not None and len(set(vals))==1 else None
        common[k]={'weight':w,'status':'community_consistent_all_pools' if w is not None else 'use_pool_specific'}
    return {'meta':{'source':'https://poe2crafting.com/modifiers','retrieved':'2026-12-26','warning':'community estimates; weights not shared across pools; source placeholder 1 treated as unknown','sources_by_pool':sources},'weights':common,'pool_weights':{p:{k:v['weight'] for k,v in w.items()} for p,w in pool_weights.items()},'audit':report}

def extract_guarantees(c,pages,raw_mods):
    idx=defaultdict(list)
    for k,m in raw_mods.items():
        if m.get('generation_type') in ('prefix','suffix') and m.get('text'):
            idx[m['generation_type'],stat_key(m['text'])].append(k)
    inputs=defaultdict(lambda:defaultdict(set))
    specials={};unsupported=[]
    mark=Catalog('rings')
    for pool,variant in zip(map(str,range(len(VARIANTS))),VARIANTS):
        path=pages/(c.kind.replace('_','-')+'-'+variant+'.html')
        if not path.exists():continue
        for sec,kind in [('essence','upgrade'),('perfect-essence','replace')]:
            for _,r in rows(path.read_text(),sec):
                name,side,desc=r[:3];side=side.lower()
                if name=='Essence of the Abyss':
                    keys=['Crafted:AbyssMark:'+side]
                    specials[keys[0]]=mark.mods[keys[0]]
                elif name.endswith('Essence of the Infinite'):
                    tier={'Lesser Essence of the Infinite':2,'Essence of the Infinite':4,'Greater Essence of the Infinite':6}[name]
                    keys=[a+str(tier) for a in ('Strength','Dexterity','Intelligence')]
                    for key in keys:
                        attr=key.rstrip('0123456789')
                        assert stat_key(raw_mods[key]['text'])==stat_key(desc.replace('Strength, Dexterity or Intelligence',attr))
                else:
                    matches=idx[side,stat_key(desc)]
                    known=[k for k in matches if k in c.natural]
                    special=[k for k in matches if k.startswith(('Essence','Alloy'))]
                    keys=known or special or matches
                    if len(keys)!=1:
                        unsupported.append({'pool':pool,'name':name,'description':desc,'matches':keys});continue
                for key in keys:
                    inputs[name][(kind,key)].add(pool)
                    if (key not in c.mods or c.mods[key]["domain"]=="crafted") and key not in specials:
                        m=raw_mods[key]
                        specials[key]=dict(id=key,domain='crafted',side=m['generation_type'],groups=m['groups'],level=m['required_level'],essence_only=True,stats=m['stats'],tags=m['implicit_tags'],type=m['type'],text=m['text'])
    rules={}
    for name,pairs in inputs.items():
        kinds={kind for kind,key in pairs}
        assert len(kinds)==1
        rules[name]={'kind':next(iter(kinds)),'mods':sorted(key for kind,key in pairs),'pools_by_mod':{key:sorted(v) for (kind,key),v in pairs.items()},'source':'https://poe2crafting.com/modifiers/'+c.kind.replace('_','-')+'-*'}
    return {'meta':{'note':'source table + exact RePoE stat match; rules limited to documented pools; random notable outcome not modeled'},'rules':rules,'special_mods':specials,'unsupported':unsupported}

def main(pages,dest,raw_mods_path=None):
    for kind in sorted(ARMOUR_CLASSES):
        c=Catalog(kind);d=extract_weights(c,Path(pages))
        (Path(dest)/('weights_'+kind+'.json')).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
        if raw_mods_path:
            g=extract_guarantees(c,Path(pages),json.loads(Path(raw_mods_path).read_text()))
            g['meta']['raw_mods_sha256']=hashlib.sha256(Path(raw_mods_path).read_bytes()).hexdigest()
            (Path(dest)/('guaranteed_'+kind+'.json')).write_text(json.dumps(g,ensure_ascii=False,separators=(',',':'))+'\n')
            print(kind,'guaranteed',len(g['rules']),'unsupported', sorted({x['name'] for x in g['unsupported']}))
        for p,a in d['audit'].items():
            print(kind,p,a['known'],a['total'],'unmatched',len(a['unmatched_source']),'ambiguous',len(a['ambiguous_source']),'placeholders',len(a['placeholders']))
            if a['unmatched_source']:print('  unmatched sample',a['unmatched_source'][:2])
            if a['missing']:print('  missing sample',a['missing'][:4])
if __name__=='__main__':main(*sys.argv[1:])
