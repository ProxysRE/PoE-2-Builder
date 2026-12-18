"""Same nominal raw throughput as DEV0.28 bow benchmark."""
import json,itertools
from dev32_dagger_gear_sets import ROOT,meanrun
def main():
 d=json.loads((ROOT/'dagger_gear_sets_DEV0.32.json').read_text());rows=[]
 for r in d['routes']:
    if r['id'] not in ('113-common-gen','89-extract-extract','101-extract-gen'):continue
    for cin,snapshot,opt in itertools.product((0,1,2),(True,False),(False,True)):
        res=meanrun(r,range(950,966),snapshot=snapshot,gear={'raw':152.061625,'aps':2},cin=cin,optimistic=opt)
        rows.append(dict(route=r['id'],cin=cin,snapshot=snapshot,optimistic=opt,result=res))
 (ROOT/'dagger_gear_matched_DEV0.32.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
if __name__=='__main__':main()
