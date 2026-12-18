"""Fixed policy sensitivity, no selection changes between hypotheses."""
import itertools,json
from dev34_dagger_payoff import ROOT,mean
def main():
 rows=[]
 for policy,link,lev,overlap,recovery,matched in itertools.product(('direct','vortex'),(0.,.5,1.),(20,24),(.2,.35,.5),(40,160),(False,True)):
    p=dict(policy=policy,link=link,level=lev,generator='wb',jagged=True,threshold=16 if policy=='direct' else 3,
        delay=3,gen_overlap=overlap,recovery=recovery,matched=matched)
    rows.append(dict(p=p,result=mean(range(2400,2412),**p)))
 (ROOT/'dagger_link_DEV0.34.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
 print('runs',len(rows)*12)
 for x in rows:
    p=x['p'];r=x['result']
    if p['gen_overlap']==.35 and p['recovery']==160:print(p, *[round(r[k]) for k in ('dps5','dps15','dps','mana_blocked')])
if __name__=='__main__':main()
