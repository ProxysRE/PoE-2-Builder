"""Independent seeds, mixed weapon bases and selected 89/101 common routes."""
import json,itertools
from dev32_dagger_gear_sets import ROOT,weapon,pair,meanrun
def main():
 d=json.loads((ROOT/'dagger_gear_sets_DEV0.32.json').read_text())
 ids=('113-common-gen','101-extract-gen','89-extract-extract','101-common-gen')
 routes=[r for r in d['routes'] if r['id'] in ids];rows=[]
 for r,tier,mix,snapshot,opt in itertools.product(routes,('entry','mid','high'),('none','one','two'),(True,False),(False,True)):
    if tier!='mid' and r['id'] not in ('113-common-gen','89-extract-extract'):continue
    a=weapon('Cinquedea' if mix!='none' else 'Parrying Dagger',tier)
    b=weapon('Cinquedea' if mix=='two' else 'Parrying Dagger',tier)
    for cin in {'none':(0,), 'one':(0,1), 'two':(0,1,2)}[mix]:
        p=pair(a,b)
        rows.append(dict(route=r['id'],tier=tier,mix=mix,cin=cin,optimistic=opt,snapshot=snapshot,pair=p,
            result=meanrun(r,range(800,812),snapshot=snapshot,gear=p,cin=cin,optimistic=opt)))
 (ROOT/'dagger_gear_holdout_DEV0.32.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
 print('runs',len(rows)*12)
 for x in rows:
    if x['route']=='89-extract-extract' and x['snapshot'] and x['cin']=={'none':0,'one':1,'two':1}[x['mix']]:
        r=x['result'];print(x['tier'],x['mix'],x['cin'],x['optimistic'],round(r['dps']),round(r['dps5']),round(r['dps15']))
if __name__=='__main__':main()
