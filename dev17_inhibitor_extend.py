"""Add lower-attribute ordinary mark routes from DEV0.15 to DEV0.17 inhibition search.
DEV0.16 routes requiring Charge Regulation are not a sufficient candidate pool.
Retain holdout only for reporting; compare all selected incumbents on screen seeds.
"""
import json
import dev17_spenders as s
d,c=s.d,s.c
ROOT=s.ROOT
def main():
    report=d.read('comparison_DEV0.17.json');old=d.read('comparison_DEV0.15.json')
    counts=report['counts'];base=report['inhibitor'];out=[]
    for ctrl in report['controls']:
        name,st=ctrl['name'],ctrl['stage'];control=ctrl['results'];cand=[]
        incumbents=[r['config'] for r in base if (r['name'],r['stage'])==(name,st)]
        for r in old['marks']:
            if (r['name'],r['stage'])!=(name,st):continue
            for z in s.inhibitor_variants(r['config']):
                counts['inhibitor_legal']=counts.get('inhibitor_legal',0)+1;incumbents.append(z)
        for z in incumbents:
            boss=s.avg(z,c.SCENARIOS['boss_mobile'],seeds=2);clear=s.avg(z,c.SCENARIOS['pack_dense'],seeds=2)
            counts['screen_runs']+=4
            cand.append((60*boss['dps']/control['boss_mobile']['dps']+60*clear['kills']/control['pack_dense']['kills'],z))
        for idx in range(3):
            rs=[r for r in cand if r[1]['inhibitor_idx']==idx]
            if not rs:continue
            _,z=max(rs,key=lambda r:r[0]);res={}
            for sc in s.SC:
                res[sc]={p:s.avg(z,c.SCENARIOS[sc],p,8,31019) for p in ('default','disabled','no_mark')};counts['holdout_runs']+=24
            out.append(dict(stage=st,name=name,config=z,results=res))
        print(st,name,len(cand),flush=True)
    report['inhibitor']=out;report['inhibitor_extension']='DEV0.15 mark routes screened in addition to DEV0.16 regulation routes; old holdout runs counted as actual executed'
    (ROOT/'comparison_DEV0.17.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
    print(counts,flush=True)
if __name__=='__main__':main()
