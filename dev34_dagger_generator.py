"""Whirling Blades with quality, Jagged Edge replaces 30 Spirit Remnants.
Separate burst route screen and holdout, never apply Jagged to projectile/area skills."""
import json,itertools
from dev34_dagger_payoff import ROOT,mean,merit
def main():
 rows=[]
 for policy,generator,jagged,link,th in itertools.product(('vortex','shoot','hybrid','direct','directshoot'),('ek','wb'),(False,True),(0.,1.),(3,8,16)):
    p=dict(policy=policy,generator=generator,jagged=jagged,link=link,threshold=th,delay=3)
    rows.append(dict(p=p,result=mean(range(2100,2104),**p)))
 selected=[]
 for policy,link in itertools.product(('vortex','shoot','hybrid','direct','directshoot'),(0.,1.)):
    a=[x for x in rows if x['p']['policy']==policy and x['p']['link']==link]
    selected.append(max(a,key=lambda x:merit(x['result']))['p'])
 hold=[]
 for p,level,rec,matched in itertools.product(selected,(20,24),(40,160),(False,True)):
    hold.append(dict(p=p,level=level,recovery=rec,matched=matched,result=mean(range(2200,2212),**p,level=level,recovery=rec,matched=matched)))
 # matched comparison of Jagged cost and generator on selected policy
 compare=[]
 for p in selected:
    for wb,jagged in itertools.product(('ek','wb'),(False,True)):
        q=dict(p,generator=wb,jagged=jagged)
        compare.append(dict(p=q,result=mean(range(2300,2312),**q,level=24)))
 (ROOT/'dagger_generator_DEV0.34.json').write_text(json.dumps(dict(screen=rows,hold=hold,compare=compare),separators=(',',':'))+'\n')
 print('runs',len(rows)*4+len(hold)*12+len(compare)*12)
 for x in hold:
    if x['recovery']==160 and not x['matched']:print(x['p'],x['level'],*[round(x['result'][k]) for k in ('dps5','dps15','dps','mana_blocked')])
if __name__=='__main__':main()
