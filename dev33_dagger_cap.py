"""One real rare dagger Amanamu suffix (no removal of speed suffix).
No free cap on double-unique set. Test increased blade budget and deeper batch."""
import itertools,json
from dev33_dagger_ramp import ROOT,mean,merit
def main():
 rows=[]
 for mode,cap,policy,threshold,target in itertools.product(('rare','one','two'),(0,25),('bite','frontload'),(3,5),(8,14,24)):
    p=dict(mode=mode,cap_bonus=cap,policy=policy,threshold=threshold,target=target,delay=3)
    rows.append(dict(p=p,result=mean(range(1400,1406),**p)))
 selected=[]
 for mode,cap in itertools.product(('rare','one','two'),(0,25)):
    selected.append(max((x for x in rows if x['p']['mode']==mode and x['p']['cap_bonus']==cap),key=lambda x:merit(x['result']))['p'])
 hold=[]
 for p,opt,snapshot in itertools.product(selected,(False,True),(True,False)):
    hold.append(dict(p=p,optimistic=opt,snapshot=snapshot,result=mean(range(1500,1516),**p,optimistic=opt,snapshot=snapshot)))
 (ROOT/'dagger_cap_DEV0.33.json').write_text(json.dumps(dict(screen=rows,hold=hold),separators=(',',':'))+'\n')
 print('runs',len(rows)*6+len(hold)*16)
 for x in hold:
    if x['snapshot'] and not x['optimistic']:print(x['p'],{k:round(x['result'][k],2) for k in ('dps5','dps15','dps','overflow','first_blade')})
if __name__=='__main__':main()
