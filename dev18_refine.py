"""Refinement: genuine quiver affixes, crit-oriented tree alternatives, mark level.
Follow initial screen using independent screening seeds; holdout unchanged."""
import itertools,collections,json,re
import dev18_bows as b
d,w,g,c=b.d,b.w,b.g,b.c
ROOT=b.ROOT
def main():
    report=d.read('comparison_DEV0.18.json');counts=report['counts'];out=[]
    for r in report['solo']:
        if r['stage']!='endgame_economy_links' or r['policy']=='arrow':continue
        q0=r['config'];st=r['stage'];name=r['name'];pol=r['policy'];a=next(x for x in d.cat.ASC if x['name']==name);cl=a['class'];plan=q0['asc'];orig=set(q0['passive_ids']);n=len(orig);gear={k:v for k,v in q0['gear'].items() if k!='Quiver'};cand=[]
        def weight(i):
            _,nodes,_=w.graph(cl);texts=[d.t.plain(l) for l in nodes[i]['stats']]
            crit=sum(int(m[1]) for l in texts if (m:=re.fullmatch(r'(\d+)% increased critical hit chance(?: with (?:bows|attacks|projectiles))?',l)))
            return w.node_weight(cl,'bow_lightning',i)+crit*.15+w.node_weight(cl,'mark',i)*.15
        routes=[orig]
        for cap in (12,24):
            core=w.trim(cl,orig,n-cap,weight);bb=w.extend(cl,core,n,'bow_lightning',weight=weight)
            if bb and bb not in routes:routes.append(bb)
        for route,weapon,style,mark_l in itertools.product(routes,d.weapons('bow',st),('speed','pen'),(7,16)):
            counts['refine_attempts']=counts.get('refine_attempts',0)+1
            q=b.derive(st,q0['profile'],a,plan,weapon,gear,style,pol,w.route_dict(cl,route),premium=True,mark_l=mark_l)
            if not q:continue
            counts['refine_legal']=counts.get('refine_legal',0)+1
            cand.append((b.proxy(q)*(1+.5*q['crit']),q))
        scored=[]
        for _,q in sorted(cand,key=lambda z:z[0],reverse=True)[:8]:
            z=b.avg(q,c.SCENARIOS['boss_mobile'],seeds=3);p=b.avg(q,c.SCENARIOS['pack_dense'],seeds=3)
            counts['refine_screen_runs']=counts.get('refine_screen_runs',0)+6
            scored.append((z['dps']/180000+p['kills']/130,q))
        if not scored:continue
        q=max(scored,key=lambda z:z[0])[1];res={}
        for sc in b.SC:
            res[sc]={p:b.avg(q,c.SCENARIOS[sc],p,8,31019) for p in ('default','plain','no_mark','no_spend')};counts['refine_holdout_runs']=counts.get('refine_holdout_runs',0)+32
        out.append(dict(stage=st,name=name,policy=pol,config=q,results=res))
        print(name,pol,round(res['boss_mobile']['default']['dps']),round(res['pack_dense']['default']['kills'],1),flush=True)
    report['refined']=out;report['counts']=counts;(ROOT/'comparison_DEV0.18.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
    print(counts,flush=True)
if __name__=='__main__':main()
