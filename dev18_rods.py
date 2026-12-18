"""Payoff search with 3-rod actions: replace an actual support slot, not free overlap."""
import json,itertools
import dev18_bows as b
d,w,g,c=b.d,b.w,b.g,b.c
ROOT=b.ROOT
def main():
    report=d.read('comparison_DEV0.18.json');counts=report['counts'];out=[]
    for row in report.get('refined',[]):
        q0=row['config'];pol=row['policy']
        if pol not in ('rod','barrage'):continue
        st=row['stage'];name=row['name'];a=next(v for v in d.cat.ASC if v['name']==name);cl=a['class'];plan=q0['asc'];gear={k:v for k,v in q0['gear'].items() if k!='Quiver'};weapon=next(v for v in d.weapons('bow',st) if v[0]['base_id']==q0['weapon']['id'] and v[1]['mod_ids']==q0['weapon']['mod_ids']);cand=[]
        gr=q0['groups'];names=[v['name'] for v in gr['rod']['supports']]
        for idx,target in itertools.product(range(len(names)),(3,6,9)):
            sup=names.copy();sup[idx]='Multishot II'
            try:gp=dict(gr,rod=d.b.group('rod',[b.IDS['rod']],sup))
            except (AssertionError,KeyError):continue
            counts['rod_attempts']=counts.get('rod_attempts',0)+1
            q=b.derive(st,q0['profile'],a,plan,weapon,gear,'speed',pol,w.route_dict(cl,q0['passive_ids']),premium=True,mark_l=q0['mark']['level'],groups_override=gp)
            if not q:continue
            counts['rod_legal']=counts.get('rod_legal',0)+1
            z=b.avg(q,c.SCENARIOS['boss_mobile']|{'rod_target':target},seeds=4);counts['rod_screen_runs']=counts.get('rod_screen_runs',0)+4
            cand.append((z['dps'],q,target,names[idx]))
        if not cand:continue
        _,q,target,replaced=max(cand,key=lambda z:z[0]);res={}
        for sc in b.SC:
            res[sc]={p:b.avg(q,c.SCENARIOS[sc]|{'rod_target':target},p,8,31019) for p in ('default','plain','no_mark','no_spend')};counts['rod_holdout_runs']=counts.get('rod_holdout_runs',0)+32
        sens={}
        for label,extra in [('low',{'rod_chain':.35,'rod_contact':.35,'rod_landing_overlap':.2}),('high',{'rod_chain':.9,'rod_contact':.9,'rod_landing_overlap':.8})]:
            sens[label]=b.avg(q,c.SCENARIOS['boss_mobile']|{'rod_target':target}|extra,seeds=8,seed0=31019);counts['rod_holdout_runs']+=8
        out.append(dict(stage=st,name=name,policy=pol,config=q,rod_target=target,replaced=replaced,results=res,sensitivity=sens))
        print(name,pol,target,replaced,round(res['boss_mobile']['default']['dps']),flush=True)
    report['multi_rods']=out;report['counts']=counts;(ROOT/'comparison_DEV0.18.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n');print(counts,flush=True)
if __name__=='__main__':main()
