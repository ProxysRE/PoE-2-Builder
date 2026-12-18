"""One continuous loadout for mapping and boss, no free reservation swaps."""
import itertools,json,statistics
from dev31_dagger_mapping import MapConfig,MapRun,mean,ROOT
def run():
 rows=[]
 for p,hp,gap,cons in itertools.product(('auto','autoherald','all'),(12000,36000),(1.2,3.5),(False,True)):
  m=MapConfig(profile=p,life=hp,gap=gap,coverage=.65,whispers=True,conservative=cons)
  rr=[MapRun(m,s).run() for s in range(600,608)]
  rows.append(dict(config=vars(m),result=mean(rr)))
 warm=[]
 for p,gap,cons in itertools.product(('auto','autoherald','all'),(1,5),(False,True)):
  m=MapConfig(profile=p,life=20000,gap=2,whispers=True,conservative=cons)
  rr=[]
  for s in range(700,708):
   a=MapRun(m,s);mres=a.run();r=a.boss(gap,s+1000)
   rr.append(dict(r,map_kpm=mres['kpm'],map_ward=mres['ward'],map_remnants=mres['remnants']))
  warm.append(dict(profile=p,gap=gap,conservative=cons,result=mean(rr)))
 (ROOT/'hybrid_mapping_DEV0.31.json').write_text(json.dumps(dict(screen=rows,warm=warm),separators=(',',':'))+'\n')
 print('profiles',len(rows),'warm',len(warm),'runs',len(rows)*8+len(warm)*8*2)
 for p in ('auto','autoherald','all'):
  a=[x['result'] for x in rows if x['config']['profile']==p];print('MAP',p,round(statistics.mean(x['kpm'] for x in a),1),round(statistics.mean(x['ward'] for x in a)),round(statistics.mean(x['remnants'] for x in a),1))
 for x in warm:
  r=x['result'];print('WARM',x['profile'],x['gap'],x['conservative'],round(r['map_kpm']),round(r['map_ward']),round(r['dps5']),round(r['dps15']),round(r['dps']))
if __name__=='__main__':run()
