"""DEV0.15: connected shared / weapon-specific paths. Two complete active sets,
same ascendancy and nonweapon gear, compatible common attribute choices.
Mark persistence is explicit scenario assumption; not a client-tested DPS model."""
import collections,copy,itertools,json,math,re,statistics
from functools import lru_cache
import dev14_forms as forms,dev13_melee as d,dev12_routes as routes,dev11_crossbow as x,dev11_optimize as opt,dev06_compare as v,tree_plan as t,gear_model as g
common=d.common
ATTR=d.ATTR
ROOT=d.ROOT
BUDGETS=(0,8,16,24)
MARK_REQ={7:41,10:65,13:92,16:116,19:147,20:157}
@lru_cache(None)
def graph(cl):return t.class_tree(cl)
def ids(route):return set(route['node_ids'])
def route_dict(cl,ss):
    _,nodes,_=graph(cl);ss=sorted(ss,key=int)
    return dict(node_ids=ss,allocation_ids=[nodes[i]['allocation_id'] for i in ss])
def model_many(cl,sets,cap=24,points=None):
    if len(sets) not in (2,3):return None
    root,_,G=graph(cl);ss=[set(x) for x in sets];shared=set.intersection(*ss);n=len(ss[0]) if points is None else points
    if root in set.union(*ss) or any(len(a)!=n or len(a-shared)>cap for a in ss) or not all(t.validate(G,root,list(a)) for a in [shared,*ss]):return None
    return dict(shared=sorted(shared,key=int),sets=[sorted(a-shared,key=int) for a in ss],points=n,cap=cap)
def model(cl,a,b,cap=24,points=None):
    root,_,G=graph(cl);a,b=set(a),set(b);shared=a&b
    n=len(a) if points is None else points
    if len(a)!=n or len(b)!=n or root in a|b or len(a-shared)>cap or not all(t.validate(G,root,list(s)) for s in (a,b,shared)):return None
    return dict(class_name=cl,points=n,shared=sorted(shared,key=int),set1=sorted(a-shared,key=int),set2=sorted(b-shared,key=int),specialized=len(a-shared),cap=cap)
@lru_cache(None)
def node_weight(cl,p,i):
    _,nodes,_=graph(cl);n=nodes[i]
    if p=='mark':
        s=mark_stats(n['stats']);return s['effect']*2.0+s['speed']*.65+s['eff']*.12+s['cdr']*.55+s['duration']*.02+(.65 if n['attribute'] else 0)
    # Ordinary shortlist utility; not final DPS. Scoring a node on fixed prior controls extreme returns.
    z=routes.features(p,n['name'],tuple(n['stats']),n['attribute'])
    prior=collections.Counter({'boss_inc':200,'clear_inc':200,'speed':35,'crit':60,'life':30,'attribute':100})
    return routes.util(prior+z,routes.PROFILES[p])-routes.util(prior,routes.PROFILES[p])
def trim(cl,initial,count,weight):
    root,_,G=graph(cl);s=set(initial)|{root}
    while len(s)-1>count:
        leaves=[i for i in s-{root} if len(G[i]&s)==1]
        if not leaves:leaves=[i for i in s-{root} if t.validate(G,root,list(s-{root,i}))]
        if not leaves:raise ValueError('cannot trim')
        s.remove(min(leaves,key=lambda i:(weight(i),int(i))))
    return s-{root}
def extend(cl,core,target,p,forbidden=(),weight=None):
    root,_,G=graph(cl);s=set(core)|{root};ban=set(forbidden)-s
    # Shortest path respecting forbidden nodes; preserves common connectivity.
    while len(s)-1<target:
        prev={};dist=dict.fromkeys(s,0);gain=dict.fromkeys(s,0.);queue=collections.deque(sorted(s,key=int));best=None;left=target-len(s)+1
        while queue:
            u=queue.popleft()
            if dist[u]>=min(10,left):continue
            for j in sorted(G[u],key=int):
                if j in dist or j in ban:continue
                dist[j]=dist[u]+1;prev[j]=u;gain[j]=gain[u]+(node_weight(cl,p,j) if weight is None else weight(j));queue.append(j)
                key=(gain[j]/dist[j],-dist[j],-int(j))
                if best is None or key>best[0]:best=(key,j)
        if best is None:return None
        s.update(t.route(prev,s,best[1]))
    return s-{root}
def mark_stats(lines):
    z=collections.Counter()
    for raw in lines:
        for l in t.plain(raw).splitlines():
            for k,pat in [('effect',r'(\d+)% increased effect of your mark skills'),('duration',r'mark skills have (\d+)% increased skill effect duration'),('speed',r'mark skills have (\d+)% increased use speed'),('eff',r'(\d+)% increased mana cost efficiency of marks'),('cdr',r'(\d+)% increased cooldown recovery rate'),('speed',r'(\d+)% increased skill speed')]:
                if (m:=re.fullmatch(pat,l)):z[k]+=int(m[1])
    return z
def lines(cl,ss,asc):
    _,nodes,_=graph(cl)
    return [l for i in ss for l in nodes[i]['stats']]+[l for i in asc['ids'] for l in t.NS[str(i)]['stats']]
def generic(cl,s):return {i for i in s if graph(cl)[1][i]['attribute']}
def base_counts(cl,q,kind):
    c=collections.Counter(q['attribute_choices'].values()) if kind=='crossbow' else collections.Counter(q['attr_alloc'])
    return {k:q['attrs'][k]-5*c[k] for k in ATTR}
def attribute_pair(cl,m,q1,q2,k1,k2,preferred=('dexterity','dexterity')):
    a=set(m['shared']+m['set1']);b=set(m['shared']+m['set2'])
    ga,gb=generic(cl,a),generic(cl,b);common_ids=sorted(ga&gb,key=int);local=[sorted(ga-gb,key=int),sorted(gb-ga,key=int)]
    bases=[base_counts(cl,q1,k1),base_counts(cl,q2,k2)];req=[q1['requirements'],q2['requirements']]
    need=[{k:max(0,math.ceil((r.get(k,0)-base[k])/5)) for k in ATTR} for r,base in zip(req,bases)]
    # Enumerate common attribute choices exactly by counts (nodes are interchangeable).
    n=len(common_ids);best=None
    for i in range(n+1):
        for j in range(n-i+1):
            c=dict(zip(ATTR,(i,j,n-i-j)));alloc=[];score=0
            for p,ns,loc in zip(preferred,need,local):
                a={k:max(0,ns[k]-c[k]) for k in ATTR};left=len(loc)-sum(a.values())
                if left<0:break
                a[p]+=left;score+=c[p]+a[p];alloc.append(a)
            if len(alloc)==2:
                key=(score,-c['strength'],-c['intelligence'])
                if best is None or key>best[0]:best=(key,c,alloc)
    if not best:return None
    _,c,alloc=best
    def assign(ss,counts):return dict(zip(ss,[k for k in ATTR for _ in range(counts[k])]))
    shared=assign(common_ids,c)
    return [shared|assign(loc,a) for loc,a in zip(local,alloc)]
def crossderive(base,cl,ss,gear,req,choices=None):
    stage=base['q']['stage'];key=str(next(s['level'] for s in g.STAGES if s['name']==stage)+23)
    return opt.derive(base,route={'stages':{key:route_dict(cl,ss)}},gear=gear,attribute_override=choices,extra_req=req,check_defense=False,quality=base['q']['quality'][0])
def mark_group(st):
    return d.b.group('mark',['SnipersMarkPlayer'],['Efficiency II','Eternal Mark','Cooldown Recovery II','Prolonged Duration II'][:d.ST[st][4]])
def mark_params(cl,m,asc,st,group,qmark,qa,l):
    r=d.b.statrow('SnipersMarkPlayer',1,l);s=r['stats'];f=r['fields']
    sup=collections.Counter()
    for z in group['supports']:sup.update(z['stats'])
    a=mark_stats(lines(cl,m['shared']+m['set1'],asc));b=mark_stats(lines(cl,m['shared']+m['set2'],asc))
    return dict(level=l,base_bonus=s['enemy_additional_critical_strike_multiplier_against_self']/100,effect_a=a['effect'],effect_b=b['effect'],duration=s['base_skill_effect_duration']/1000*(1+b['duration']/100)*(1+sup['support_more_duration_skill_effect_duration_+%_final']/100),cooldown=f['cooldown']/(1+(b['cdr']+sup['support_cooldown_reduction_cooldown_recovery_+%'])/100),cast=.5/(1+b['speed']/100),cost=f['cost']['Mana']*math.prod(1+z['manaMultiplier']/100 for z in group['supports'])*(1+sup['support_inspiration_cost_+%_final']/100)/(1+(qmark['mana_eff']+b['eff'])/100),uses=1+int(sup['marks_avoid_consumption_when_first_activated']),group=group,shared_weapon=True,pool=min(qmark['mana'],qa['mana']),regen=min(qmark['regen'],qa['regen']))
class MarkEncounter(x.Encounter):
    def prepare(self):
        super().prepare();self.mark=self.r['mark'];self.mark_uses=0;self.mark_until=-1.;self.mark_next=0.;self.mark_i=-1;self.activations=0;self.frenzy_generated=0;self.mark_extra=0.;self.swaps=0
        self.mana=min(self.mana,self.mark['pool']);self.regen=self.mark['regen']
    def choose(self):
        # Do not cast over a pending projectile: no snapshot assumptions for attack damage.
        if self.policy!='no_mark' and (not self.pack or self.sc.get('rare')) and self.time>=self.mark_next and (self.mark_uses==0 or self.time>=self.mark_until or self.hp[self.mark_i]<=0) and not self.inflight and self.mana>=self.mark['cost']:
            self.start('mark',self.mark['cast']+self.sc.get('swap_delay',0),self.mark['cost']);return
        super().choose()
    def finish(self,a):
        if a=='mark':
            if not self.live():return
            self.mark_i=self.live()[0];self.mark_uses=self.mark['uses'];self.mark_until=self.time+self.mark['duration'];self.mark_next=self.time+self.mark['cooldown'];self.swaps+=2
            if self.sc.get('mark_persistence')=='loss':self.mark_uses=0
            return
        super().finish(a)
    def critical_event(self,i,h,vals):
        if i!=self.mark_i or self.mark_uses<=0 or self.time>=self.mark_until:return vals
        self.mark_uses-=1;self.activations+=1
        self.frenzy_generated+=3 if not self.pack else 2 if self.sc.get('rare') else 1
        # The target stat is modeled as additive crit damage bonus relative to normal hit.
        mode=self.sc.get('mark_persistence','snapshot')
        effect=self.mark['effect_b'] if mode=='snapshot' else self.mark['effect_a']
        bonus=self.mark['base_bonus']*(1+effect/100) if mode!='none' else 0
        self.mark_extra+=sum(h['normal'].values())*bonus
        return {k:val+h['normal'][k]*bonus for k,val in vals.items()}
    def ongoing(self):
        super().ongoing()
        if self.time>=self.mark_until:self.mark_uses=0
        # Common kernel caps mana by q['mana']; same-weapon shared conservative pool.
        self.mana=min(self.mana,self.mark['pool'])
    def new_pack(self):
        super().new_pack();self.mark_uses=0;self.mark_i=-1
    def run(self):
        res=super().run()
        return dict(**res,mark_activations=self.activations,mark_casts=self.actions['mark'],frenzy_generated=self.frenzy_generated,mark_extra_raw=self.mark_extra,swaps=self.swaps)
def mark_avg(row,sc,policy='default',seeds=4,seed0=5371):
    xs=[MarkEncounter(row,sc,seed0+i,policy).run() for i in range(seeds)]
    return {k:statistics.mean(z[k] for z in xs) for k in xs[0]}
def make_mark(base,st,cl,m,l):
    gp=mark_group(st);q0=base['q'];gear=base['gear']
    req=d.dm.support_req(q0['support_groups']+[gp]);reqb=dict(req);reqb['dexterity']=max(reqb.get('dexterity',0),MARK_REQ[l])
    a=m['shared']+m['set1'];bb=m['shared']+m['set2']
    qa=crossderive(base,cl,a,gear,req);qb=crossderive(base,cl,bb,gear,reqb)
    if not qa or not qb:return None
    attrs=attribute_pair(cl,m,qa['q'],qb['q'],'crossbow','crossbow')
    if not attrs:return None
    qa=crossderive(base,cl,a,gear,req,attrs[0]);qb=crossderive(base,cl,bb,gear,reqb,attrs[1])
    if not qa or not qb:return None
    mp=mark_params(cl,m,qa['q']['ascendancy'],st,gp,qb['q'],qa['q'],l)
    return dict(**qa,mark=mp,tree=m,secondary=qb['q'],attribute_assignments=attrs,skill_bindings={'I':['Stormblast Bolts','Galvanic Rounds','Explosive Shot'],'II':["Sniper's Mark"]},persistent_reservation={'I':0,'II':0})
def bear_weapon(w):
    key=(w['id'],tuple(w['mod_ids']))
    for st in d.ST:
        for r,q in d.weapons('talisman',st):
            if (r['base_id'],tuple(q['mod_ids']))==key:return r,q
    raise ValueError('weapon not in frontier')
def bear_derive(st,cl,ss,weapon,gear,asc,req,choices=None):
    gp=forms.groups('bear',st);a=next(z for z in d.cat.ASC if z['name']=='Witchhunter')
    return d.derive('talisman',st,'talisman_bear',a,asc,weapon,('shared',gear,g.nonweapon_stat(gear)),'bear',custom_groups=gp,custom_route=route_dict(cl,ss),custom_attrs=choices,extra_req=req)
def make_pair(base,st,cl,m,weapon,gear):
    # Set I bear, set II crossbow. Both must execute on identical nonweapon items and asc plan.
    gp=forms.groups('bear',st);asc=base['q']['ascendancy'];req=d.dm.support_req(list(gp.values())+base['q']['support_groups'])
    a=m['shared']+m['set1'];bb=m['shared']+m['set2']
    qa=bear_derive(st,cl,a,weapon,gear,asc,req);qb=crossderive(base,cl,bb,gear,req)
    if not qa or not qb or min(qa['res'][k] for k in ('fire','cold','lightning'))<75:return None
    attrs=attribute_pair(cl,m,qa,qb['q'],'bear','crossbow')
    if not attrs:return None
    qa=bear_derive(st,cl,a,weapon,gear,asc,req,attrs[0]);qb=crossderive(base,cl,bb,gear,req,attrs[1])
    if not qa or not qb:return None
    return dict(tree=m,bear=qa,crossbow=qb,attribute_assignments=attrs,gear=gear,skill_bindings={'I':['Maul','Walking Calamity'],'II':['Stormblast Bolts','Galvanic Rounds','Explosive Shot']},persistent_reservation={'I':0,'II':0})
def main():
    report={'marks':[],'pairs':[],'controls':[]};counts=collections.Counter()
    baselines=[r for r in d.read('crossbow_refinement_DEV0.11.json') if r['tier']=='budget']
    bears=d.read('comparison_DEV0.14.json')['rows']
    for row in baselines:
        base=row['optimized'];q0=base['q'];name=q0['name'];st=row['stage'];cl=v.CANDIDATES[name][0];n=d.ST[st][3];orig=set(q0['passive_ids'])
        control={s:x.avg(base,common.SCENARIOS[s],8,31019) for s in ('boss_mobile','boss_hard','pack_dense','pack_rare')}
        report['controls'].append(dict(name=name,stage=st,results=control));counts['reference_runs']+=32
        markrows=[]
        for cap in BUDGETS:
            for bias in (0,1,3):
                # Remove low-mark-value leaves, with optional attack-profile cost preference.
                core=trim(cl,orig,n-cap,lambda i:node_weight(cl,'mark',i)+bias*node_weight(cl,'crossbow_lightning',i))
                bset=extend(cl,core,n,'mark',orig-core)
                if bset is None:continue
                m=model(cl,orig,bset,24,n);counts['mark_trees']+=1
                if m is None:continue
                for l in (7,10,13,16,d.ST[st][2]):
                    counts['mark_attempts']+=1
                    rr=make_mark(base,st,cl,m,l)
                    if not rr:continue
                    counts['mark_legal']+=1
                    z=mark_avg(rr,common.SCENARIOS['boss_mobile'],seeds=3);counts['screen_runs']+=3
                    markrows.append((z['dps'],rr))
        # Keep best candidate per cap (including 0 point specialized baseline).
        for cap in BUDGETS:
            subset=[(z,r) for z,r in markrows if r['tree']['specialized']==cap]
            if not subset:continue
            _,rr=max(subset,key=lambda p:p[0]);res={}
            for s in ('boss_mobile','boss_hard','pack_rare','pack_dense'):
                sc=common.SCENARIOS[s]
                res[s]={k:mark_avg(rr,sc|extra,pol,8,31019) for k,extra,pol in [('snapshot',{},'default'),('dynamic',{'mark_persistence':'dynamic'},'default'),('loss',{'mark_persistence':'loss'},'default'),('none',{},'no_mark')]}
                counts['mark_final_runs']+=32
            report['marks'].append(dict(name=name,stage=st,config=rr,results=res))
        print('marks',st,name,dict(counts),flush=True)
        if name!='Witchhunter':continue
        bearref=max((r for r in bears if r['character']['name']==name and r['character']['stage']==st and r['character']['policy']=='bear'),key=lambda r:r['results']['pack_dense']['kills'])
        bc=bearref['character'];bearids=set(bc['passive_ids']);w0=bear_weapon(bc['weapon'])
        # Test both cores, different budgets and joint bias. Use exact same gear and ascendancy for both.
        candidates=[]
        for anchor,cap,bias in itertools.product(('cross','bear'),BUDGETS,(.5,2)):
            anchorids=orig if anchor=='cross' else bearids
            core=trim(cl,anchorids,n-cap,lambda i:node_weight(cl,'crossbow_lightning',i)+bias*node_weight(cl,'talisman_bear',i))
            if anchor=='cross':bset=orig;aset=extend(cl,core,n,'talisman_bear',bset-core)
            else:aset=bearids;bset=extend(cl,core,n,'crossbow_lightning',aset-core)
            if aset is None or bset is None:continue
            m=model(cl,aset,bset,24,n);counts['pair_trees']+=1
            if m is None:continue
            # One selected strong bear frontier with alternate physical/speed frontier and shared gear.
            weapons=[w0]+d.weapons('talisman',st)[:3]
            for weapon,gear in itertools.product(weapons,[base['gear'],bc['gear']]):
                counts['pair_attempts']+=1
                rr=make_pair(base,st,cl,m,weapon,gear)
                if not rr:continue
                counts['pair_legal']+=1
                br=forms.avg(rr['bear'],common.SCENARIOS['pack_dense'],seeds=2,seed0=5371)
                cr=x.avg(rr['crossbow'],common.SCENARIOS['boss_mobile'],2,5371);counts['screen_runs']+=4
                s=60*(br['kills']/max(1,control['pack_dense']['kills'])+cr['dps']/max(1,control['boss_mobile']['dps']))
                candidates.append((s,rr))
        for cap in BUDGETS:
            subset=[(z,r) for z,r in candidates if r['tree']['specialized']==cap]
            if not subset:continue
            _,rr=max(subset,key=lambda r:r[0]);res={}
            for s in ('boss_mobile','boss_hard','pack_dense','pack_rare'):
                sc=common.SCENARIOS[s];res[s]={'bear':forms.avg(rr['bear'],sc,seeds=8),'crossbow':x.avg(rr['crossbow'],sc,8,31019)};counts['pair_final_runs']+=16
            report['pairs'].append(dict(name=name,stage=st,config=rr,results=res))
        print('pairs',st,dict(counts),flush=True)
    report['counts']=dict(counts);(ROOT/'comparison_DEV0.15.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
    print(counts,flush=True)
if __name__=='__main__':main()
