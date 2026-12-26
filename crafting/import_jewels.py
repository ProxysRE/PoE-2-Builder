"""Generate jewel catalog from released raw data and cross-check 1.0 class tables."""
import json,gzip,base64,hashlib,sys
from pathlib import Path
from collections import defaultdict
from .import_armour_tables import rows,stat_key
from .import_weapons import fmt

from .jewel_classes import JEWEL_CLASSES

def jewel_key(text):
    text=text.replace('Small Passive Skills in Radius also grant ','').replace('Notable Passive Skills in Radius also grant ','')
    text='\n'.join(x for x in text.splitlines() if not x.startswith('local jewel effect base radius '))
    return stat_key(text)

def build(bases,mods,pages):
    pack={}
    for kind,name in JEWEL_CLASSES.items():
        bid,b=next((k,v) for k,v in bases.items() if v['name']==name and v['item_class']=='Jewel' and v['release_state']=='released')
        tags=b['tags']
        natural={k:v for k,v in mods.items() if v['domain']=='misc' and v['generation_type'] in ('prefix','suffix') and not v.get('is_essence_only') and next((w['weight'] for w in v['spawn_weights'] if w['tag'] in tags),0)>0}
        idx=defaultdict(list)
        for k,v in natural.items():
            if v.get('text'):idx[v['generation_type'],v['required_level'],jewel_key(v['text'])].append(k)
        path=Path(pages)/(kind.replace('_','-')+'.html')
        page=path.read_text()
        assert 'Game data for patch 1.0.0' in page
        seen=set();unmatched=[];radius={}
        for side in ('prefix','suffix'):
            for _,r in rows(page,'normal-'+side):
                tier,n,level,desc=r[:4]
                matches=idx[side,int(level),jewel_key(desc)]
                if len(matches)>1:matches=[k for k in matches if natural[k]['name']==n]
                if len(matches)==1:
                    seen.add(matches[0])
                    if desc.startswith('Small Passive Skills in Radius also grant '):radius[matches[0]]='small'
                    if desc.startswith('Notable Passive Skills in Radius also grant '):radius[matches[0]]='notable' 
                else:unmatched.append(r)
        weights={k:{'weight':None,'status':'unknown_source_placeholder' if k in seen else 'raw_only','source_tier':1} for k in natural}
        if any(v['required_level']!=1 for v in natural.values()):raise ValueError('unexpected tiered jewel')
        # Liquid guarantees: only source-matched effects; conditional slot-count
        # and mod-magnitude changes deliberately excluded until modeled.
        specials={};rules={};unsupported=[]
        for _,r in rows(page,'liquid'):
            currency,side,desc=r[:3];side=side.lower()
            if currency.endswith(('Ferocity','Contempt')) and not (kind.startswith('time_lost') and currency.endswith('Ferocity')):
                unsupported.append(r);continue
            keys=idx[side,1,jewel_key(desc)]
            if not keys:
                keys=[k for k,v in mods.items() if v['domain']=='misc' and v['generation_type']==side and v.get('text') and jewel_key(v['text'])==jewel_key(desc) and k.startswith('CraftedJewel')]
            if len(keys)!=1:unsupported.append(r);continue
            key=keys[0]
            if desc.startswith('Small Passive Skills in Radius also grant '):radius[key]='small'
            if desc.startswith('Notable Passive Skills in Radius also grant '):radius[key]='notable'
            if key not in natural:
                a=fmt(key,mods[key]);a.update(domain='crafted',essence_only=True);specials[key]=a
            rules[currency]={'kind':'replace','mods':[key],'pools_by_mod':{key:['0']},'source':'https://poe2crafting.com/modifiers/'+kind.replace('_','-')}
        entry={'id':bid,'name':name,'tags':tags,'implicits':b['implicits'],'drop_level':b['drop_level'],'implicit_stats':[s for k in b['implicits'] for s in mods[k]['stats']], 'prefix_limit':2,'suffix_limit':2,'pool':'0','properties':{}}
        pack[kind]={'radius_modes':radius,'catalog':{'bases':[entry],'pools':{'0':list(natural)},'mods':[fmt(k,v) for k,v in natural.items()]},'weights':{'weights':weights,'audit':{'matched':len(seen),'raw':len(natural),'unmatched_source':unmatched,'raw_only':sorted(set(natural)-seen)}},'guaranteed':{'rules':rules,'special_mods':specials,'unsupported':unsupported},'source':{'url':'https://poe2crafting.com/modifiers/'+kind.replace('_','-'),'sha256':hashlib.sha256(page.encode()).hexdigest()}}
        print(kind,len(natural),len(seen),len(unmatched),'raw only',list(set(natural)-seen)[:4], 'liquids',len(rules),'unsupported',len(unsupported))
    return pack
if __name__=='__main__':
    b,m,p,d=sys.argv[1:]
    pack=build(json.loads(Path(b).read_text()),json.loads(Path(m).read_text()),p)
    Path(d).write_text(base64.b64encode(gzip.compress(json.dumps(pack,ensure_ascii=False,separators=(',',':')).encode(),mtime=0)).decode()+'\n')
