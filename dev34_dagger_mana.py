"""Finite mana recovery curve with fixed 30s rotations and 600 starting mana.
Recovery is total effective mana/s, not a measured character sheet value."""
import json,itertools
from dev34_dagger_payoff import ROOT,mean
def main():
 rows=[]
 for policy,lvl,rec in itertools.product(('direct','vortex'),(20,22,24),(40,60,80,100,120,140,160)):
    p=dict(policy=policy,level=lvl,recovery=rec,link=1.,generator='wb',jagged=True,threshold=16 if policy=='direct' else 3,delay=3)
    rows.append(dict(p=p,result=mean(range(2500,2512),**p)))
 (ROOT/'dagger_mana_DEV0.34.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
 print('runs',len(rows)*12)
 for x in rows:
    p=x['p'];r=x['result']
    if p['level']==24:print(p['policy'],p['recovery'],*[round(r[k]) for k in ('dps','mana_blocked','mana_end','mana_used')])
if __name__=='__main__':main()
