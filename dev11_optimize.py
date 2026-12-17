"""Finite-encounter crossbow refinement. Holdout seeds never used for selection."""
import itertools,copy,math,json,statistics,collections
from pathlib import Path
import dev11_crossbow as x,dev06_compare as v,dev10_compare as old,dev10_rank as rank,gear_model as g,dev08_casters as caster,tree_plan as t,crossclass as cc
ROOT=Path(__file__).parent
ORIG=copy.deepcopy(v.ROUTES)
FREE={r['class']:r for r in old.read('crossclass_routes_free.json') if r['profile']=='crossbow_lightning'}
SC=old.SCENARIOS
def names(q):return [x.group_names(z) for z in q['support_groups']]
def derive(base,weapon=None,groups=None,route=None,gear=None,quality=20,rotation=None,attribute_override=None,extra_req=None,check_defense=True):
    q0=base['q'];cl=v.CANDIDATES[q0['name']][0];stage=q0['stage'];gear=base['gear'] if gear is None else gear
    route=ORIG[cl] if route is None else route
    if v.ROUTES[cl] is not route or any(v.LOADS[stage]['items'].get(k)!=it for k,it in gear.items()):
        v.ROUTES[cl]=route;v.LOADS[stage]['items'].update(copy.deepcopy(gear));v.cfg.cache_clear()
    groups=groups or q0['support_groups']
    q=v.derive(q0['name'],stage,weapon or q0['weapon'],int_extra=list(q0['attribute_choices'].values()).count('intelligence'),support_groups=groups,attribute_override=attribute_override,extra_req=extra_req)
    if not q:return None
    f=v.cfg(q['name'],stage)[6]
    q['shock_chance']=f['shock_chance'];q['shock_mag']=f['shock_mag']
    ws=g.stats(g.lines(q['weapon']));q['weapon_elemental']={k:ws['added_'+k] for k in ('fire','cold','lightning')}
    # Level 19 / 19 / 17 before item bonuses in both stages.
    off=q['gem_level']-(20 if stage=='endgame' else 19)
    q['skill_levels']=[19+off,19+off,17+off]
    q['quality']=[quality]*3;q['rotation']=rotation or q0.get('rotation',{'shots':5,'method':'det'})
    if any(q['res'][k]<75 for k in ('fire','cold','lightning')):return None
    if check_defense and rank.defense(q)<rank.defense(q0)*.85:return None
    return dict(name=base['name'],kind='crossbow',stage=base['stage'],gear=gear,q=q,arch=False)
def proxy(row):
    q=row['q'];rot=q['rotation'];n=rot['shots']
    h={k:x.hit(q,k,exposed=False) for k in x.SKILLS};s=[x.speed(q,i) for i in range(3)];c=[x.cost(q,i) for i in range(3)]
    reload=[x.reload(q,i,f) for i,f in enumerate((1,.8,.7))]
    time=n/s[0]+max(0,n/x.quality_clip(q,0)-1)*reload[0]+1/(.7*s[2])+.15
    boss=(n*(h['blast']['expected']*min(x.projectiles(q),30/n)*2/3*1.3*.8+h['impact']['expected']*.8)+h['det']['expected']*.8)/time
    galrate=1/(1/(4*s[1])+reload[1]/x.quality_clip(q,1))
    clear=(h['gal']['expected']+1.5*h['beam']['expected'])*galrate
    # Resource screen only, don't assume every hit leeches.
    regen=q['regen']+q['mana']/60
    b_phys=h['impact']['normal']['physical']*n/time+h['det']['normal']['physical']/time
    c_phys=h['gal']['normal']['physical']*galrate
    bl=min(1,(regen+min(40000,b_phys)*q['mana_leech_pct']/100*.25)/max(1,(n*c[0]+c[2])/time))
    gl=min(1,(regen+min(40000,c_phys)*q['mana_leech_pct']/100*.25+q['mana_kill']*1.5)/max(1,c[1]*galrate))
    return boss*bl,clear*gl
def simulate(r,scs=('boss_mobile','pack_dense'),seeds=2,start=10431):
    return {s:x.avg(r,SC[s],seeds,start) for s in scs}
def merits(z,ref):
    b=statistics.mean(z[s]['dps']/max(1,ref[s]['dps']) for s in z if s.startswith('boss'))
    cl=statistics.mean(z[s]['kills']/max(1,ref[s]['kills']) for s in z if s.startswith('pack'))
    w=statistics.mean(z[s]['mana_wait_s'] for s in z)
    return 60*b+60*cl-10*w/60
def select(rs,base,k=12):
    if not rs:return base
    bp,cp=proxy(base)
    rows=[(r,*proxy(r)) for r in rs]
    # Prefer broad improvement and preserve distinct boss/clear extremes.
    inds=[]
    for key in (lambda z:z[1]/bp+z[2]/cp,lambda z:z[1]/bp,lambda z:z[2]/cp):
        for r,*_ in sorted(rows,key=key,reverse=True)[:k]:
            if all(r is not old for old in inds):inds.append(r)
    ref=simulate(base)
    best=base;score=merits(ref,ref)
    for r in inds:
        z=simulate(r);s=merits(z,ref)+20*(rank.defense(r['q'])/rank.defense(base['q'])-1)
        if s>score:best,score=r,s
    return best
P=v.PREFIX+('LocalAddedLightningDamage',)
S=v.SUFFIX
def weapon_search(base,cap,rollcap):
    stage=next(s for s in g.STAGES if s['name']==base['q']['stage'])
    st={**stage,'mod_cap':cap,'roll_cap':rollcap};out=[]
    for bn in v.BASES:
        if g.B[bn]['req']['level']>st['level']:continue
        for np in range(max(1,cap-3),min(3,cap-1)+1):
            for pre,suf in itertools.product(itertools.combinations(P,np),itertools.combinations(S,cap-np)):
                it=g.item(bn,st);it['ilvl']=max(it['ilvl'],it['requirements']['level'])
                if not all(g.add(it,a,st) for a in pre+suf):continue
                if not all(g.eligible(a,caster.ordinary_base(g.B[bn])) for a in it['mods']):continue
                r=derive(base,weapon=it)
                if r:out.append(r)
    # Strictly equal count/cap, no incumbent with expensive weapon.
    if not out:return base,0
    return select(out,max(out,key=lambda r:sum(proxy(r))),k=5),len(out)
def support_search(base,route,passes=1):
    count=0
    for _ in range(passes):
        for i in range(3):
            curr=names(base['q']);out=[]
            for j in range(len(curr[i])):
                for s in x.GEM_CANDIDATES[i]:
                    if s in curr[i]:continue
                    new=list(curr[i]);new[j]=s
                    try:gr=x.group(i,tuple(new))
                    except (AssertionError,KeyError):continue
                    groups=base['q']['support_groups'].copy();groups[i]=gr
                    r=derive(base,groups=groups,route=route)
                    if r:out.append(r)
            count+=len(out)
            base=select(out,base,3)
    return base,count
def route_search(base):
    cl=v.CANDIDATES[base['q']['name']][0];route=ORIG[cl];free=FREE[cl]
    other=derive(base,route=free)
    if other and select([other],base,1) is other:base,route=other,free
    # One-point leaf substitutions: exact point budget and connectedness.
    st=next(s for s in g.STAGES if s['name']==base['q']['stage']);k=str(st['level']+23)
    root,nodes,graph=t.class_tree(cl);orig=route['stages'][k];ids=set(orig['node_ids']);allids=ids|{root}
    print('tree shape',cl,len(ids),len(orig['allocation_ids']),flush=True)
    leaves=[i for i in ids if len(set(graph[i])&allids)==1 and not nodes[i]['attribute']]
    boundary={j for i in allids for j in graph[i] if j not in allids and j in nodes and not nodes[j]['attribute']}
    def u(i):return cc.util(cc.score_features(nodes[i],cc.PROFILES['crossbow_lightning']),cc.PROFILES['crossbow_lightning'])
    # util is a scalar; use same heuristic only for candidate generation.
    leaves=sorted(leaves,key=u)[:8];boundary=sorted(boundary,key=u,reverse=True)[:18]
    options=[]
    for a,b in itertools.product(leaves,boundary):
        ni=ids-{a}|{b}
        if not t.validate(graph,root,list(ni)):continue
        nr=copy.deepcopy(route);r=nr['stages'][k];r['node_ids']=sorted(ni,key=int)
        # Preserve order/mandatory allocation metadata for unchanged attribute nodes.
        r['allocation_ids']=[i for i in orig['allocation_ids'] if i!=a]+([b] if a in orig['allocation_ids'] else [])
        rr=derive(base,route=nr)
        if rr:options.append((rr,nr))
    if options:
        win=select([r for r,_ in options],base,3)
        if win is not base:base,route=next((r,nr) for r,nr in options if r is win)
    return base,route,len(options)
def gear_search(base,route):
    count=0
    st=next(s for s in g.STAGES if s['name']==base['q']['stage'])
    candidates=('PhysicalDamage','LightningDamage','IncreasedAccuracy','IncreasedMana','ManaRegeneration','ManaLeechPermyriad','ManaGainedFromEnemyDeath','CriticalStrikeChance','CriticalStrikeMultiplier','IncreasedAttackSpeed','GlobalIncreaseProjectileSkillGemLevel')
    for slot in ('Ring 1','Ring 2','Amulet','Gloves'):
        if slot not in base['gear']:continue
        item=base['gear'][slot]
        out=[]
        for i in range(len(item['mods'])):
            for mod in candidates:
                gear=copy.deepcopy(base['gear']);it=gear[slot];del it['mods'][i]
                if not g.add(it,mod,st):continue
                if not all(g.eligible(a,caster.ordinary_base(g.B[it['base']])) for a in it['mods']):continue
                r=derive(base,gear=gear,route=route)
                if r:out.append(r)
        count+=len(out);base=select(out,base,3)
    return base,count
def rotation_search(base):
    rows=[]
    for shots,method in itertools.product((2,3,4,5,7,9),('det','gal')):
        r=copy.deepcopy(base);r['q']['rotation']={'shots':shots,'method':method}
        z=simulate(r,('boss_mobile','boss_hard'),3)
        rows.append((r,z))
    ref=simulate(base,('boss_mobile','boss_hard'),3)
    # Gal candidates stress tested at reduced probability; only select if 0.25 scenario wins too.
    def score(it):
        r,z=it
        a=statistics.mean(z[k]['dps']/ref[k]['dps'] for k in z)
        if r['q']['rotation']['method']=='gal':
            b=x.avg(r,{**SC['boss_mobile'],'chain_probability':.25},3)
            a=min(a,(b['dps']/ref['boss_mobile']['dps']+z['boss_hard']['dps']/ref['boss_hard']['dps'])/2)
        return a
    return max(rows,key=score)[0],[dict(rotation=r['q']['rotation'],score=score((r,z)),results=z) for r,z in rows]
def holdout(r):return simulate(r,tuple(SC),12,20831)
def main():
    report=[]
    for original in old.candidates():
        if original['kind']!='crossbow' or 'standard' not in original['name'] or original['stage'] not in ('maps','endgame_economy_links'):continue
        cl=v.CANDIDATES[original['q']['name']][0]
        base=derive(original,quality=20);assert base
        st=base['q']['stage']
        print('START',base['name'],st,base['gear'].keys(),flush=True)
        for label,cap,rc in (('budget',4,60),('ceiling',5,70) if st=='maps' else ('ceiling',6,82)):
            q0,nw=weapon_search(base,cap,rc); print(label,'weapons',nw,q0['q']['weapon']['base'],flush=True)
            q1,ns=support_search(q0,ORIG[cl]);print('supports',ns,names(q1['q']),flush=True)
            q2,route,nt=route_search(q1);print('tree',nt,flush=True)
            q3,ng=gear_search(q2,route);print('gear',ng,flush=True)
            q4,rot=rotation_search(q3);print('rotation',q4['q']['rotation'],flush=True)
            sensitivity={}
            for n,over in [('no_ailments',{'ailments':False}),('chain_0',{'chain_probability':0}),('chain_1',{'chain_probability':1}),('leech_0',{'leech_retained':0}),('threshold_x4',{'threshold':400000})]:
                sensitivity[n]=x.avg(q4,{**SC['boss_mobile'],**over},12,20831)
            r0=copy.deepcopy(q4);r0['q']['quality']=[0]*3
            sensitivity['quality_0']=x.avg(r0,SC['boss_mobile'],12,20831)
            r1=copy.deepcopy(q4);r1['q']['rain_extra']=False
            sensitivity['rain_extra_off']=x.avg(r1,SC['boss_mobile'],12,20831)
            results=holdout(q4)
            rec=dict(name=q4['name'],stage=base['stage'],tier=label,counts=dict(weapon=nw,support=ns,tree=nt,gear=ng),baseline=base,baseline_results=holdout(base),optimized=q4,results=results,rotation_screen=rot,sensitivity=sensitivity)
            report.append(rec);(ROOT/'crossbow_refinement_DEV0.11.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
            print('DONE',label,'boss',round(rec['baseline_results']['boss_mobile']['dps']),round(results['boss_mobile']['dps']),'clear',rec['baseline_results']['pack_dense']['kills'],results['pack_dense']['kills'],flush=True)
if __name__=='__main__':main()
