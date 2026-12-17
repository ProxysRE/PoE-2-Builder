"""Broad deterministic connected passive routing and ascendancy shortlist.
Uses heuristic feature utility only. Every ascent plan remains listed, and unparsed
conditional mechanics are retained as evidence rather than scored as zero-power builds.
"""
import json,math,re,collections,itertools,functools,os,multiprocessing
from pathlib import Path
import tree_plan as t,crossclass as cc,dev12_catalog as cat
ROOT=Path(__file__).parent
TYPE={'mace_1h':'mace','mace_2h':'mace','sword_1h':'sword','sword_2h':'sword','dagger':'dagger','quarterstaff':'quarterstaff','talisman':'talisman','spear':'spear','bow':'bow','crossbow':'crossbow','trap':'trap','shield':'shield','unarmed':'unarmed','caster':'staff','minion':'sceptre','totem':'staff'}
ONE={'mace_1h','sword_1h','dagger','spear'};TWO={'mace_2h','sword_2h','quarterstaff','talisman','bow','crossbow'}
PROFILES={}
def add(f,m,damage,attack=True,area=True,projectile=False,mechanic=(),cdr=0):
    key=f+'_'+m;tags={'attack':float(attack),'spell':float(not attack),'area':float(area),'projectile':float(projectile),'melee':float(attack and f in ONE|TWO|{'unarmed','shield'} and f not in ('bow','crossbow') and not projectile)}
    if f=='trap':tags.update(trap=1,hazard=1,fragment=.25)
    for k,v in damage.items():tags[k]=v
    tags['elemental']=sum(tags.get(k,0) for k in ('fire','cold','lightning'))
    if f=='minion':tags.update(spell=0,attack=0,area=0,projectile=0,melee=0)
    PROFILES[key]={'family':f,'weapon':TYPE[f],'boss':tags,'clear':tags.copy(),'anchors':[],'cdr':cdr,'freeze':1 if 'freeze' in mechanic else 0,'base_crit':.08,'mechanics':tuple(mechanic),'role':m}
for f in ('mace_1h','mace_2h'):
    add(f,'slam_stun',{'physical':1},mechanic=('stun','armour_break','rage','charge'))
    add(f,'ignite',{'fire':.8,'physical':.2},mechanic=('ignite','rage'))
for f in ('sword_1h','sword_2h'):
    add(f,'bleed',{'physical':1},mechanic=('bleed','parry','coating'))
    add(f,'elemental',{'physical':.15,'lightning':.35,'cold':.25,'fire':.25},mechanic=('coating','crit','charge'))
add('dagger','impale',{'physical':1},mechanic=('impale','stealth','crit'))
add('dagger','poison',{'physical':.6,'chaos':.4},mechanic=('poison','impale','stealth'),projectile=True)
add('dagger','elemental',{'physical':.2,'lightning':.8},mechanic=('crit','shock','impale'),projectile=True)
add('quarterstaff','lightning',{'lightning':.85,'physical':.15},mechanic=('charge','shock','crit'))
add('quarterstaff','cold',{'cold':.85,'physical':.15},mechanic=('freeze','charge','crit'))
add('talisman','bear',{'physical':.6,'fire':.4},mechanic=('rage','stun','ignite','shapeshift','glory'))
add('talisman','wolf',{'cold':.6,'physical':.4},mechanic=('bleed','freeze','shapeshift','charge'))
add('talisman','wyvern',{'fire':.65,'lightning':.35},mechanic=('rage','charge','ignite','shock','shapeshift'))
add('shield','physical',{'physical':1},mechanic=('block','stun','armour_break'))
add('unarmed','physical',{'physical':1},mechanic=('stun','charge','crit'))
add('spear','bleed',{'physical':1},mechanic=('bleed','parry','charge'))
add('spear','lightning',{'lightning':.8,'physical':.2},projectile=True,mechanic=('shock','charge'))
add('spear','cold',{'cold':.8,'physical':.2},projectile=True,mechanic=('freeze','charge'))
for f in ('bow','crossbow'):
    for el in ('lightning','cold','fire'):
        add(f,el,{el:.85,'physical':.15},projectile=True,mechanic=({'lightning':'shock','cold':'freeze','fire':'ignite'}[el],'charge','chain','additional_projectile'),cdr=.1 if f=='crossbow' else 0)
    add(f,'physical',{'physical':1},projectile=True,mechanic=('bleed','stun','armour_break'))
    add(f,'poison',{'physical':.7,'chaos':.3},projectile=True,mechanic=('poison','charge'))
for el in ('fire','cold','lightning','physical','chaos'):
    add('trap',el,{el:1},mechanic=('trap','detonate',{'fire':'ignite','cold':'freeze','lightning':'shock','physical':'impale','chaos':'stealth'}[el]),cdr=1)
    add('caster',el,{el:1},attack=False,projectile=True,mechanic=({'fire':'ignite','cold':'freeze','lightning':'shock','physical':'corpse','chaos':'curse'}[el],'mana','trigger'))
add('caster','chaos_dot',{'chaos':1},attack=False,projectile=False,mechanic=('damage_over_time','curse','mana'))
add('minion','army',{},attack=False,area=False,mechanic=('minion','spirit','corpse'))
add('totem','spell',{'fire':.5,'lightning':.5},attack=False,mechanic=('totem','mana'))
add('totem','attack',{'physical':.6,'fire':.4},attack=True,mechanic=('totem','charge'))
SPEC_RE={
 'bleed_mag':r'(\d+)% increased (?:magnitude of bleeding you inflict|bleeding magnitude)',
 'bleed_duration':r'(\d+)% increased bleeding duration','bleed_faster':r'bleeding you inflict deals damage (\d+)% faster',
 'poison_mag':r'(\d+)% increased magnitude of poisons? you inflict','poison_duration':r'(\d+)% increased poison duration','poison_faster':r'poisons? you inflict deals? damage (\d+)% faster',
 'poison_stacks':r'targets can be affected by \+(\d+) of your poisons at the same time',
 'ignite_mag':r'(\d+)% increased (?:ignite magnitude|magnitude of ignite you inflict)','ignite_duration':r'(\d+)% increased ignite duration',
 'impale_mag':r'(\d+)% increased impale magnitude','impale_stacks':r'you can apply \+(\d+) maximum impales on targets',
 'stun_buildup':r'(\d+)% increased (?:heavy )?stun buildup','armour_break':r'(\d+)% increased armour break',
 'minion_damage':r'minions deal (\d+)% increased damage','minion_speed':r'minions have (\d+)% increased attack and cast speed',
 'minion_res':r'(\d+)% increased reservation efficiency of minion skills','spirit_inc':r'(\d+)% increased spirit','spirit_flat':r'\+(\d+) to spirit',
 'totem_damage':r'(\d+)% increased totem damage','totem_speed':r'attacks used by totems have (\d+)% increased attack speed',
 'totem_limit':r'\+(\d+) to maximum number of summoned totems','rage_max':r'\+(\d+) to maximum rage',
 'charge_max':r'\+(\d+) to maximum (?:power|frenzy|endurance) charges',
 'block_chance':r'\+(\d+)% (?:to )?block chance','dot_inc':r'(\d+)% increased damage over time'
}
SPEC={k:re.compile(p) for k,p in SPEC_RE.items()}
FAMILY_WORDS={'mace_1h':('mace','maces','one handed weapons','one handed melee weapons'),'mace_2h':('mace','maces','two handed weapons','two handed melee weapons'),'sword_1h':('sword','swords','one handed weapons','one handed melee weapons'),'sword_2h':('sword','swords','two handed weapons','two handed melee weapons'),'dagger':('dagger','daggers','one handed weapons','one handed melee weapons'),'quarterstaff':('quarterstaff','quarterstaves','two handed weapons','two handed melee weapons'),'talisman':('talisman','talismans','two handed weapons','shapeshifted'),'spear':('spear','spears','one handed weapons'),'bow':('bow','bows','two handed weapons'),'crossbow':('crossbow','crossbows','two handed weapons'),'shield':('shield','shields'),'unarmed':('unarmed',),'trap':('trap','traps'),'caster':('staff','staves','wands','wand'),'minion':('sceptre','sceptres'),'totem':('totem','totems')}
# Filter known precise qualifiers. Never score conditional unless requirement is guaranteed by profile (shapeshift).
@functools.lru_cache(maxsize=400000)
def features(pname,name,lines,attr=False):
    p=PROFILES[pname];z=cc.score_features({'name':name,'stats':lines,'attribute':attr},p)
    if p['family']=='minion':
        for k in ('boss_inc','clear_inc','speed','crit','crit_bonus','boss_pen','clear_pen','aoe','accuracy','shock_mag','shock_chance'):z[k]=0
    fam=p['family'];words=FAMILY_WORDS[fam]
    for raw in lines:
        for s in t.plain(raw).splitlines():
            if any(k in s for k in (' if ',' when ',' recently',' per ',' on hit',' on kill',' for each ',' for every ',' against ',' instead ',' as though ',' while ')) and not (s.endswith(' while shapeshifted') and fam=='talisman'):continue
            base=s.removesuffix(' while shapeshifted') if fam=='talisman' else s
            for key,pat in SPEC.items():
                m=pat.fullmatch(base)
                if m:z[key]+=int(m[1])
            m=re.fullmatch(r'(\d+)% increased (damage|attack speed|accuracy rating|critical damage bonus|critical hit chance|stun buildup) with (.+)',base)
            if m and m[3] in words:
                # The earlier parser recognizes ordinary weapon forms. Only add
                # qualifiers it does not recognize, to avoid double counting.
                w=m[3];what=m[2];val=int(m[1])
                old_damage=w in ('mace','maces','sword','swords','dagger','daggers','spear','spears','bow','bows','crossbow','crossbows','traps','trap','quarterstaff','quarterstaves','staff','staves') and w in ('swords','sword','daggers','dagger','spears','spear','bows','bow','crossbows','crossbow','traps','trap','staff','staves')
                if what=='damage' and not old_damage:z['boss_inc']+=val;z['clear_inc']+=val
                elif what=='attack speed' and w not in ('mace','maces','sword','swords','dagger','daggers','spear','spears','bow','bows','crossbow','crossbows','trap','traps','quarterstaff','quarterstaves','staff','staves'):z['speed']+=val
                elif what=='accuracy rating':z['accuracy']+=val
                elif what=='stun buildup':z['stun_buildup']+=val
                elif what in ('critical damage bonus','critical hit chance') and w not in ('swords','sword','daggers','dagger','spears','spear','bows','bow','crossbows','crossbow','traps','trap','staff','staves','quarterstaff','mace'):z['crit_bonus' if what=='critical damage bonus' else 'crit']+=val
            if fam=='talisman' and s.endswith(' while shapeshifted'):
                m=re.fullmatch(r'(\d+)% increased (damage|skill speed)',base)
                if m:
                    if m[2]=='damage':z['boss_inc']+=int(m[1]);z['clear_inc']+=int(m[1])
                    else:z['speed']+=int(m[1])
    return z
def util(f,p):
    z=collections.Counter(f);v=cc.util(z,p)
    def lg(n,d):return math.log(max(.1,1+n/d))
    for mechanic in p['mechanics']:
        if mechanic=='bleed':v+=85*lg(z['bleed_mag'],100)+30*lg(z['bleed_duration'],100)+55*lg(z['bleed_faster'],100)
        elif mechanic=='poison':v+=90*lg(z['poison_mag'],100)+35*lg(z['poison_duration'],100)+70*lg(z['poison_stacks'],1)+45*lg(z['poison_faster'],100)
        elif mechanic=='ignite':v+=85*lg(z['ignite_mag'],100)+30*lg(z['ignite_duration'],100)
        elif mechanic=='impale':v+=75*lg(z['impale_mag'],100)+70*lg(z['impale_stacks'],1)
        elif mechanic=='stun':v+=25*lg(z['stun_buildup'],100)
        elif mechanic=='armour_break':v+=25*lg(z['armour_break'],100)
        elif mechanic=='minion':v+=115*lg(z['minion_damage'],100)+90*lg(z['minion_speed'],100)+70*lg(z['minion_res'],100)+55*lg(z['spirit_inc'],100)+50*lg(z['spirit_flat'],100)
        elif mechanic=='totem':v+=95*lg(z['totem_damage'],100)+65*lg(z['totem_speed'],100)+85*lg(z['totem_limit'],1)
        elif mechanic=='rage':v+=22*lg(z['rage_max'],30)
        elif mechanic=='charge':v+=18*z['charge_max']
        elif mechanic=='block':v+=25*lg(z['block_chance'],50)
        elif mechanic=='damage_over_time':v+=95*lg(z['dot_inc'],100)
    return v
@functools.lru_cache(None)
def graph_for(cl):
    start,nodes,G=t.class_tree(cl)
    return start,nodes,{k:tuple(sorted(v,key=int)) for k,v in G.items()}
def greedy(pname,cl,budgets=(108,113)):
    p=PROFILES[pname];start,nodes,graph=graph_for(cl)
    fs={k:features(pname,n['name'],tuple(n['stats']),n['attribute']) for k,n in nodes.items()}
    # Fixed prior is only a preselection accelerator. Exact marginal utility
    # chooses among the top 20 locally reachable path candidates at each step.
    init=collections.Counter({'boss_inc':200,'clear_inc':200,'speed':35,'crit':60,'life':30,'attribute':100})
    initial=util(init,p);weights={k:util(init+v,p)-initial for k,v in fs.items()}
    weights[start]=0
    selected={start};ids=[];f=collections.Counter();stages={}
    for budget in budgets:
        while len(ids)<budget:
            limit=min(6,budget-len(ids));d={k:0 for k in selected};prev={};gain={k:0. for k in selected};queue=collections.deque(sorted(selected,key=int));candidates=[]
            while queue:
                u=queue.popleft()
                if d[u]>=limit:continue
                for v in graph[u]:
                    if v in d:continue
                    d[v]=d[u]+1;gain[v]=gain[u]+weights[v];prev[v]=u;queue.append(v)
                    if fs[v]:candidates.append((gain[v]/d[v],-d[v],-int(v),v))
            if not candidates:raise RuntimeError(('no candidates',pname,cl,len(ids)))
            cur=util(f,p);best=None
            for _,_,_,v in sorted(candidates,reverse=True)[:20]:
                path=t.route(prev,selected,v);nf=t.add_features(f,fs,path)
                key=((util(nf,p)-cur)/len(path),-len(path),-int(v))
                if best is None or key>best[0]:best=(key,path,nf)
            _,path,f=best;selected.update(path);ids.extend(path)
        # t.validate expects sets as neighbors.
        gg={k:set(v) for k,v in graph.items()}
        assert len(ids)==len(set(ids))==budget and t.validate(gg,start,ids)
        stages[str(budget)]={'node_ids':ids.copy(),'allocation_ids':[nodes[i]['allocation_id'] for i in ids],'features':dict(f),'route_proxy':round(util(f,p),4),'unscored':sum(not fs[i] for i in ids)}
    return {'profile':pname,'class':cl,'start':start,'stages':stages}
def route_task(pair):return greedy(*pair)
def ascendancy_profile(pname):
    p=PROFILES[pname];out=[]
    for a in cat.ASC:
        fs={k:features(pname,t.NS[k]['name'],tuple(t.NS[k]['stats'])) for k in {i for plan in a['plans'] for i in plan['ids']}}
        candidates=[]
        for plan in a['plans']:
            f=collections.Counter()
            for i in plan['ids']:f.update(fs[i])
            texts=' '.join(' '.join(t.NS[i]['stats']) for i in plan['notable_ids'])
            hit=sorted(set(cat.signals(texts))&set(p['mechanics'])-{'mana','spirit'})
            candidates.append({'ids':plan['ids'],'notable_ids':plan['notable_ids'],'names':plan['names'],'points':plan['points'],'route_proxy':round(util(f,p),4),'mechanic_signals':hit})
        # Distinguish exact unconditional numeric proxy and matching complex mechanics. All other paths remain in original catalog.
        by={}
        for c in sorted(candidates,key=lambda x:(x['route_proxy'],len(x['mechanic_signals']),x['points']),reverse=True)[:3]+sorted(candidates,key=lambda x:(len(x['mechanic_signals']),x['route_proxy'],x['points']),reverse=True)[:3]:
            by[tuple(c['ids'])]=c
        out.append({'profile':pname,'class':a['class'],'ascendancy':a['name'],'asc_id':a['id'],'plans_screened':len(candidates),'dynamic_nodes_deferred':a['excluded_dynamic_nodes'],'shortlist':list(by.values()),'status':'heuristic_and_text_signals_only'})
    return out
def main():
    pairs=list(itertools.product(PROFILES,cc.C));routes=[]
    workers=min(4,os.cpu_count() or 1)
    # Parallel CPU work, no agent delegation.
    with multiprocessing.Pool(workers) as pool:
        for i,r in enumerate(pool.imap(route_task,pairs,chunksize=1),1):
            routes.append(r)
            if i%20==0 or i==len(pairs):print('routes',i,'/',len(pairs),flush=True)
    asc=[]
    for i,pname in enumerate(PROFILES,1):
        asc.extend(ascendancy_profile(pname))
        if i%10==0 or i==len(PROFILES):print('asc profiles',i,'/',len(PROFILES),flush=True)
    payload={'profiles':PROFILES,'counts':{'profiles':len(PROFILES),'routes':len(routes),'stages':sum(len(r['stages']) for r in routes),'ascendancy_profile_rows':len(asc),'notable_plan_evaluations':sum(a['plans_screened'] for a in asc)},'routes':routes,'ascendancy_shortlists':asc,'caveats':'Heuristic local greedy connected route, no keystones/dynamic choices, no arbitrary global comparisons of route proxy; all profiles and classes retained.'}
    (ROOT/'routes_DEV0.12.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n')
    print(json.dumps(payload['counts']),flush=True)
if __name__=='__main__':main()
