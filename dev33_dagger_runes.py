"""One socket per hand; extraction rune limited to one.
No costless bonus vs two physical runes. Gem levels separate next stage."""
import itertools,json
from dev33_dagger_ramp import ROOT,mean
def main():
 rows=[]
 for aug,policy,delay,tier,snapshot,opt in itertools.product(('none','iron','extract'),('legacy','frontload'),(0,6),('entry','mid','high'),(True,False),(False,True)):
    if policy=='legacy' and delay!=0 or policy=='frontload' and delay!=6:continue
    kw=dict(augment=aug,policy=policy,delay=delay,tier=tier,snapshot=snapshot,optimistic=opt)
    rows.append(dict(p=kw,result=mean(range(1600,1612),**kw)))
 (ROOT/'dagger_runes_DEV0.33.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
 print('runs',len(rows)*12)
 for x in rows:
    if x['p']['tier']=='mid' and x['p']['snapshot'] and not x['p']['optimistic']:print(x['p'],{k:round(x['result'][k]) for k in ('dps5','dps15','dps')})
if __name__=='__main__':main()
