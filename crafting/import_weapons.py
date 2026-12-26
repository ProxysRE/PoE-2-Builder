"""Build compact equipment packs from raw game data and class-scoped community tables.
Raw spawn values establish eligibility only; unknown/ambiguous weights stay unknown.
"""
import json,gzip,base64,hashlib,sys
from pathlib import Path
from collections import defaultdict
from .weapon_classes import PACK_GROUPS
from .import_armour_tables import rows,stat_key

def fmt(k,v):
    return dict(id=k,domain=v['domain'],side=v['generation_type'],groups=v['groups'],level=v['required_level'],essence_only=v.get('is_essence_only'),stats=v['stats'],tags=v['implicit_tags'],type=v['type'],text=v.get('text',''))

def build_class(kind,cls,b,m,allmods,page,mark):
    slug=kind.replace('_','-')
    bases=[];pools={};pool_lookup={};tag_lookup={};raw={}
    for k,v in b.items():
        if v['item_class']!=cls or v['domain']!='item' or v['release_state']!='released':continue
        tags=tuple(v['tags'])
        if tags not in tag_lookup:
            ids=tuple(x for x,a in allmods.items() if next((w['weight'] for w in a['spawn_weights'] if w['tag'] in tags),0)>0)
            if ids not in pool_lookup:
                pool_lookup[ids]=str(len(pools));pools[pool_lookup[ids]]=ids
                raw.update({x:allmods[x] for x in ids})
            tag_lookup[tags]=pool_lookup[ids]
        stats=[s for i in v['implicits'] for s in m[i]['stats']]
        def slots(side):return 3+sum(s['max'] for s in stats if s['id']=='local_maximum_'+side+'es_allowed_+')
        bases.append(dict(id=k,name=v['name'],tags=v['tags'],implicits=v['implicits'],drop_level=v['drop_level'],implicit_stats=stats,prefix_limit=slots('prefix'),suffix_limit=slots('suffix'),pool=tag_lookup[tags],properties={k:x for k,x in v['properties'].items() if x is not None}))
    natural={k:v for k,v in raw.items() if v['domain']=='item' and not v.get('is_essence_only')}
    idx=defaultdict(list)
    for k,v in natural.items():
        if v.get('text'):idx[v['generation_type'],v['required_level'],stat_key(v['text'])].append(k)
    weights={k:{'weight':None,'status':'unknown'} for k in natural};unmatched=[];seen=set()
    assert 'Game data for patch 1.0.0' in page
    for side in ('prefix','suffix'):
        for attrs,row in rows(page,'normal-'+side):
            if len(row) not in (4,6):raise ValueError((slug,row))
            tier,name,level,desc=row[:4]
            keys=idx[side,int(level),stat_key(desc)]
            if len(keys)>1:
                named=[k for k in keys if natural[k]['name']==name]
                if len(named)==1:keys=named
            if len(keys)!=1 or keys[0] in seen:
                unmatched.append({'side':side,'level':int(level),'text':desc,'candidates':keys});continue
            k=keys[0];seen.add(k)
            w=int(''.join(x for x in row[4] if x.isdigit())) if len(row)==6 else None
            weights[k]={'weight':w if w and w>1 else None,'status':'community_estimate' if w and w>1 else 'unknown_source_placeholder' if w is not None else 'source_no_weight','source_tier':int(tier[1:])}
    # The source supplies a class table, not a per-base weight table.
    # Within this class, positive estimated weights are applied only to eligible mods.
    raw_index=defaultdict(list)
    for k,v in m.items():
        if v.get('generation_type') in ('prefix','suffix') and v.get('text'):
            raw_index[v['generation_type'],stat_key(v['text'])].append(k)
    inputs=defaultdict(lambda:defaultdict(set));specials={};unsupported=[]
    for sec,mode in [('essence','upgrade'),('perfect-essence','replace')]:
        for _,r in rows(page,sec):
            name,side,desc=r[:3];side=side.lower()
            if name=='Essence of the Abyss':
                keys=['Crafted:AbyssMark:'+side]; specials[keys[0]]=mark[keys[0]]
            elif name.endswith('Essence of the Infinite'):
                tier={'Lesser Essence of the Infinite':2,'Essence of the Infinite':4,'Greater Essence of the Infinite':6}[name]
                keys=[a+str(tier) for a in ('Strength','Dexterity','Intelligence')]
                assert all(stat_key(m[k]['text'])==stat_key(desc.replace('Strength, Dexterity or Intelligence',k.rstrip('0123456789'))) for k in keys)
            else:
                matches=raw_index[side,stat_key(desc)]
                known=[k for k in matches if k in natural]
                special=[k for k in matches if k.startswith(('Essence','Alloy'))]
                keys=known or special or matches
                if len(keys)!=1:
                    unsupported.append({'name':name,'text':desc,'candidates':keys});continue
            for key in keys:
                if key not in raw and key not in specials:
                    a=fmt(key,m[key]);a.update(domain='crafted',essence_only=True);specials[key]=a
                # Class-specific crafted-only results and documented attribute essence are allowed.
                # Natural alias outcomes are restricted by base tags, except attribute guarantee.
                applicable=set(pools) if key not in natural or name.endswith('Essence of the Infinite') else {p for p,ids in pools.items() if key in ids}
                if applicable:inputs[name][mode,key].update(applicable)
    rules={}
    for name,pairs in inputs.items():
        modes={mode for mode,key in pairs};assert len(modes)==1
        rules[name]={'kind':next(iter(modes)),'mods':sorted(key for mode,key in pairs),'pools_by_mod':{key:sorted(v) for (mode,key),v in pairs.items()},'source':'https://poe2crafting.com/modifiers/'+slug}
    return {'catalog':{'bases':bases,'pools':pools,'mods':[fmt(k,v) for k,v in raw.items()]},'weights':{'weights':weights,'audit':{'unmatched_source':unmatched,'source_rows':len(seen)+len(unmatched),'matched':len(seen),'known':sum(v['weight'] is not None for v in weights.values())}},'guaranteed':{'rules':rules,'special_mods':specials,'unsupported':unsupported},'source':{'url':'https://poe2crafting.com/modifiers/'+slug,'html_sha256':hashlib.sha256(page.encode()).hexdigest()}}

def main(bases,mods,pages,dest):
    b=json.loads(Path(bases).read_text());m=json.loads(Path(mods).read_text())
    allmods={k:v for k,v in m.items() if v['domain'] in ('item','desecrated','conquerors') and v['generation_type'] in ('prefix','suffix')}
    dest=Path(dest);mark=json.loads((dest/'guaranteed_rings.json').read_text())['special_mods']
    for i,group in enumerate(PACK_GROUPS):
        pack={'meta':{'retrieved':'2026-12-26','source':'https://repoe-fork.github.io/poe2/','raw_bases_sha256':hashlib.sha256(Path(bases).read_bytes()).hexdigest(),'raw_mods_sha256':hashlib.sha256(Path(mods).read_bytes()).hexdigest(),'warning':'raw released records include special bases; community weights class-scoped estimates, not official'},'classes':{}}
        for kind,cls in group.items():
            entry=build_class(kind,cls,b,m,allmods,(Path(pages)/(kind.replace('_','-')+'.html')).read_text(),mark)
            pack['classes'][kind]=entry
            a=entry['weights']['audit'];cat=entry['catalog'];g=entry['guaranteed']
            print(kind,len(cat['bases']),len(cat['pools']),len(entry['weights']['weights']),a['known'],a['matched'],a['source_rows'],len(g['rules']),len(g['unsupported']))
            if a['unmatched_source']:print(' unmatched',a['unmatched_source'][:2])
            if g['unsupported']:print(' unsupported',[x['name'] for x in g['unsupported']])
        payload=json.dumps(pack,ensure_ascii=False,separators=(',',':')).encode()
        (dest/('weapon_pack_'+str(i)+'.json.gz.b64')).write_text(base64.b64encode(gzip.compress(payload,mtime=0)).decode()+'\n')
if __name__=='__main__':main(*sys.argv[1:])
