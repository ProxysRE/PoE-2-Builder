"""Generate equipment catalogs with base-specific eligibility, raw ranges and separate weights."""
import json, hashlib, sys, gzip, base64
from pathlib import Path
from .import_jewellery import normalized

CLASSES={'belts':'Belt','body_armours':'Body Armour','helmets':'Helmet','gloves':'Gloves','boots':'Boots'}
def build(bases_path,mods_path,belt_rows,dest):
    b=json.loads(Path(bases_path).read_text());m=json.loads(Path(mods_path).read_text())
    rows=json.loads(Path(belt_rows).read_text());dest=Path(dest)
    source='https://repoe-fork.github.io/poe2/'
    common=json.loads((dest/'guaranteed_rings.json').read_text())
    def write(name,obj):(dest/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
    def fmt(k,v):
        # Full spawn tag weights are eligibility only, not probabilities.
        return dict(id=k,domain=v['domain'],side=v['generation_type'],groups=v['groups'],level=v['required_level'],essence_only=v.get('is_essence_only'),stats=v['stats'],tags=v['implicit_tags'],type=v['type'],text=v.get('text',''))
    allmods={k:v for k,v in m.items() if v['domain'] in ('item','desecrated','conquerors') and v['generation_type'] in ('prefix','suffix')}
    for kind,cls in CLASSES.items():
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
            bases.append(dict(id=k,name=v['name'],tags=v['tags'],implicits=v['implicits'],drop_level=v['drop_level'],implicit_stats=stats,prefix_limit=slots('prefix'),suffix_limit=slots('suffix'),pool=tag_lookup[tags],properties=v['properties']))
        ordinary={k:v for k,v in raw.items() if v['domain']=='item' and not v.get('is_essence_only')}
        weights={k:{'weight':None,'status':'unknown'} for k in ordinary}
        rules={};specials={}
        if kind=='belts':
            idx={(v['generation_type'],v['required_level'],normalized(v['text'])):k for k,v in ordinary.items()}
            seen=set()
            for row in rows:
                k=idx[(row['side'],row['level'],normalized(row['text']))]
                assert k not in seen;seen.add(k)
                weights[k]={'weight':row['weight'],'status':'community_estimate','source_tier':row['tier']}
            assert seen==set(ordinary)
            def rule(name,ids,kind='upgrade'):
                rules[name]={'kind':kind,'mods':ids,'source':'https://poe2crafting.com/modifiers/belts'}
            for name,r in common['rules'].items():
                if any(name.endswith(' '+x) for x in ('Insulation','Thawing','Grounding','Ruin')) and r['kind']=='upgrade':rule(name,r['mods'])
            for names,ids in [(('Lesser Essence of the Body','Essence of the Body','Greater Essence of the Body'),('IncreasedLife3','IncreasedLife7','IncreasedLife8')),(('Lesser Essence of the Mind','Essence of the Mind','Greater Essence of the Mind'),('IncreasedMana3','IncreasedMana6','IncreasedMana7'))]:
                for n,i in zip(names,ids):rule(n,[i])
            for pre,tier in [('Lesser ',2),('',4),('Greater ',6)]:
                ids=[f'{attr}{tier}' for attr in ('Strength','Dexterity','Intelligence')]
                for x in ids:
                    if x not in raw:
                        a=fmt(x,m[x]);a.update(domain='crafted',essence_only=True);specials[x]=a
                rule(pre+'Essence of the Infinite',ids)
            rule('Essence of Hysteria',['StunThreshold10'],'replace')
            for n,x in [('Perfect Essence of Insulation','EssenceFireRecoupLife1'),('Essence of Insanity','EssenceCorruptForTwoEnchantments1'),('Runic Alloy','AlloyRunicWardRechargeRate1'),('Protective Alloy','AlloyRecoverRunicWardOnCharmUse1')]:
                a=fmt(x,m[x]);a.update(domain='crafted',essence_only=True);specials[x]=a;rule(n,[x],'replace')
            for n in ('Sovereign Alloy','Essence of the Abyss'):
                rules[n]=common['rules'][n]
                for x in rules[n]['mods']:specials[x]=common['special_mods'][x]
            assert all(x in raw or x in specials for r in rules.values() for x in r['mods'])
        meta={'source':source,'game_version':'1.0.1.2.2','retrieved':'2026-12-26','mods_sha256':hashlib.sha256(Path(mods_path).read_bytes()).hexdigest(),'scope':'released item-domain records; availability as a craftable base may require separate verification'}
        catalog={'meta':meta,'bases':bases,'pools':pools,'mods':[fmt(k,v) for k,v in raw.items()]}
        if kind=='belts':write(kind+'.json',catalog)
        else:
            payload=(json.dumps(catalog,ensure_ascii=False,separators=(',',':'))+'\n').encode()
            (dest/(kind+'.json.gz.b64')).write_text(base64.b64encode(gzip.compress(payload,mtime=0)).decode()+'\n')
        write('weights_'+kind+'.json',{'meta':{'source':'https://poe2crafting.com/modifiers/belts' if kind=='belts' else None,'warning':'community estimates, not official' if kind=='belts' else 'no verified numeric weights; explicit scenario required'},'weights':weights})
        write('guaranteed_'+kind+'.json',{'meta':{'note':'belt-specific source table' if kind=='belts' else 'special guarantees not yet verified for this class'},'rules':rules,'special_mods':specials})
        print(kind,len(bases),len(pools),len(raw),len(ordinary),len(rules))
if __name__=='__main__':build(*sys.argv[1:])
