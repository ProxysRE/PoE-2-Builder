"""Finite corpse harvesting immediately before boss, no free carry."""
import itertools,json,statistics
from dev31_dagger_mapping import MapConfig,MapRun,mean,ROOT
def run():
 rows=[]
 for harvest,gap,cons in itertools.product((0,.6,1.5,3.),(1,5,15),(False,True)):
  m=MapConfig(profile='auto',life=20000,gap=2,coverage=.65,whispers=True,conservative=cons,harvest_seconds=harvest)
  rr=[]
  for s in range(500,508):
   a=MapRun(m,s);clear=a.run();r=a.boss(gap,s+2000)
   # elapsed prep counts in efficiency; report 5-second damage divided by 5+extra prep
   rr.append(dict(r,prep=clear['harvest_time'],kpm=clear['kpm'],adjusted5=r['dps5']*5/(5+clear['harvest_time'])))
  rows.append(dict(harvest=harvest,gap=gap,conservative=cons,result=mean(rr)))
 (ROOT/'harvest_DEV0.31.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
 print('profiles',len(rows),'runs',len(rows)*8*2)
 for x in rows:
  r=x['result'];print(x['harvest'],x['gap'],x['conservative'],round(r['prep'],2),round(r['carried'],1),round(r['dps5']),round(r['adjusted5']),round(r['dps15']),round(r['dps']))
if __name__=='__main__':run()
