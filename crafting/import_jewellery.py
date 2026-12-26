"""Reproducible offline RePoE extraction and matching of community numeric tier table.
Inputs are downloaded game-data JSON, and tier rows (side, level, text, weight).
No spawn eligibility value is used as actual spawn weight.
"""
import json,re,hashlib,sys
from pathlib import Path
from collections import defaultdict

def normalized(text):
    return re.sub(r'[^a-z0-9.]','',re.sub(r'\[[^]|]+\|([^]]+)\]',r'\1',text).lower())

def extract(bases,mods,tag,item_class):
    def eligible(m,tags):
        return next((x['weight'] for x in m['spawn_weights'] if x['tag'] in tags),0)>0
    selected={k:v for k,v in bases.items() if v['item_class']==item_class and v['domain']=='item' and v['release_state']=='released'}
    raw={k:v for k,v in mods.items() if v['domain'] in ('item','desecrated','conquerors') and v['generation_type'] in ('prefix','suffix') and eligible(v,{tag,'default'})}
    # Refuse to pretend a shared class pool if a base has different eligibility.
    for b in selected.values():
        actual={k for k,v in mods.items() if v['domain'] in ('item','desecrated','conquerors') and v['generation_type'] in ('prefix','suffix') and eligible(v,set(b['tags']))}
        if set(raw)!=actual:raise ValueError("base-specific pool: "+b['name'])
    def fmt(k,v):
        return dict(id=k,domain=v['domain'],side=v['generation_type'],groups=v['groups'],level=v['required_level'],eligibility=[w for w in v['spawn_weights'] if w['tag'] in (tag,'default','runeforged')],essence_only=v.get('is_essence_only'),stats=v['stats'],tags=v['implicit_tags'],type=v['type'],text=v['text'])
    out=[]
    for k,b in selected.items():
        stats=[s for i in b['implicits'] for s in mods[i]['stats']]
        def slots(side):
            return 3+sum(s['max'] for s in stats if s['id']=='local_maximum_'+side+'es_allowed_+')
        out.append(dict(id=k,name=b['name'],release=b['release_state'],tags=b['tags'],implicits=b['implicits'],domain=b['domain'],drop_level=b['drop_level'],implicit_stats=stats,prefix_limit=slots('prefix'),suffix_limit=slots('suffix')))
    return out,raw,fmt

def build(bases_path,mods_path,rows_path,dest):
    b=json.loads(Path(bases_path).read_text());m=json.loads(Path(mods_path).read_text());rows=json.loads(Path(rows_path).read_text())
    bases,raw,fmt=extract(b,m,'amulet','Amulet')
    ordinary={k:v for k,v in raw.items() if v['domain']=='item' and not v.get('is_essence_only')}
    index=defaultdict(list)
    for k,v in ordinary.items():index[(v['generation_type'],v['required_level'],normalized(v['text']))].append(k)
    weights={}
    for row in rows:
        key=(row['side'],row['level'],normalized(row['text']))
        matches=index[key];status='matched'
        if not matches and row['family']==7 and 'spelldamage' in key[2]:
            matches=[k for k,v in ordinary.items() if v['type']=='SpellDamage' and v['required_level']==row['level']]
            status='range_mismatch_match_by_type_level'
        if len(matches)!=1 or matches[0] in weights:raise ValueError((row,matches))
        k=matches[0];w=row['weight']
        # Source uses 1 for unknown Cast Speed weights, rather than a real weight.
        unknown=w=='1' and 'CastSpeed' in k
        weights[k]={'weight':None if unknown else int(w.lstrip('≈')),'status':'unknown_source_placeholder' if unknown else status+('_approx' if w.startswith('≈') else ''),'source_tier':row['tier']}
    if set(weights)!=set(ordinary):raise ValueError('incomplete table')
    # Preserve exact raw game ranges even if community page disagrees.
    meta={'source':'https://repoe-fork.github.io/poe2/','game_version':'1.0.1.2.2','retrieved':'2026-12-26','mods_sha256':hashlib.sha256(Path(mods_path).read_bytes()).hexdigest(),'scope':'released amulet bases, eligible item/desecrated/conquerors prefixes and suffixes'}
    dest=Path(dest)
    def write(name,obj):(dest/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
    write('amulets.json',{'meta':meta,'bases':bases,'mods':[fmt(k,v) for k,v in raw.items()]})
    write('weights_amulets.json',{'meta':{'source':'https://poe2crafting.com/modifiers/amulets','warning':'community estimates, not official; source placeholder 1 treated as unknown for cast speed; spell damage ranges differ, game raw retained'},'weights':weights})
    common=json.loads((dest/'guaranteed_rings.json').read_text())
    rules={k:v for k,v in common['rules'].items() if v['kind']=='upgrade' or k in ('Essence of the Breach','Essence of the Abyss','Sovereign Alloy')}
    specials={k:v for k,v in common['special_mods'].items() if any(k in r['mods'] for r in rules.values())}
    rules['Greater Essence of the Body']={'kind':'upgrade','mods':['IncreasedLife7'],'source':'https://poe2db.tw/us/Greater_Essence_of_the_Body'}
    def crafted(name,keys):
        ids=[]
        for k in keys:
            v=fmt(k,m[k]);v['domain']='crafted';v['essence_only']=True
            specials[k]=v;ids.append(k)
        rules[name]={'kind':'replace','mods':ids,'source':'https://poe2db.tw/us/'+name.replace(' ','_')}
    crafted('Perfect Essence of Enhancement',['EssenceGlobalDefences1'])
    crafted('Perfect Essence of the Infinite',['EssencePercentStrength1','EssencePercentDexterity1','EssencePercentIntelligence1'])
    crafted('Runic Alloy',['AlloyMaximumRunicWardPercent1'])
    rules['Essence of Hysteria']={'kind':'replace','mods':['DamageTakenGainedAsLife4_'],'source':'https://poe2db.tw/us/Essence_of_Hysteria'}
    assert all(k in raw or k in specials for rule in rules.values() for k in rule['mods'])
    write('guaranteed_amulets.json',{'meta':{'source':'https://poe2crafting.com/modifiers/amulets','note':'class-specific rules; identical natural outcomes share tier IDs; synthetic ring aliases only for Abyss/Breach/Sovereign'},'rules':rules,'special_mods':specials})
if __name__=='__main__':build(*sys.argv[1:])
