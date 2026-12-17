"""DEV0.5: same budget, all playable starting classes, no native-weapon restrictions.
Heuristic route search only, not a simulator or 190-point overall score.
Ascendancy graph enumerates standard connected allocations; dynamic choice branches
are deliberately deferred; no silently granted unlocks/free choices.
"""
import json, math, collections, re, itertools, time
from pathlib import Path
import tree_plan as t
ROOT=Path(__file__).parent
C=[c['name'] for c in t.META['classes'] if c['asc']]
PROFILES={
    'fire_trap':t.PROFILES['trap_fire'],
    'frost_trap':t.PROFILES['trap_frost'],
    'gas_bow':t.PROFILES['gas_bow'],
    'crossbow_lightning':{'weapon':'crossbow','boss':{'lightning':1,'elemental':1,'attack':1,'area':1,'projectile':1},'clear':{'lightning':.7,'physical':.3,'elemental':.7,'attack':1,'projectile':1,'area':.5},'anchors':[14602,64119,33887,12337],'cdr':.1,'freeze':0,'base_crit':.085},
    'storm_lance':{'weapon':'spear','boss':{'lightning':1,'elemental':1,'attack':1,'projectile':.5,'area':.5},'clear':{'lightning':1,'elemental':1,'attack':1,'projectile':1,'area':.45},'anchors':[12337,15083,47387],'cdr':0,'freeze':0,'base_crit':.08},
    'lightning_sword':{'weapon':'sword','boss':{'lightning':.75,'elemental':.75,'physical':.25,'attack':1,'melee':1,'area':.7,'strike':1},'clear':{'lightning':.85,'elemental':.85,'physical':.15,'attack':1,'melee':.5,'area':1,'projectile':.6,'strike':1},'anchors':[12337,15083],'cdr':.35,'freeze':0,'base_crit':.08},
    'physical_dagger':{'weapon':'dagger','boss':{'physical':1,'attack':1,'area':1,'melee':.5,'projectile':.2},'clear':{'physical':1,'attack':1,'projectile':.6,'area':1,'melee':.5},'anchors':[],'cdr':.1,'freeze':0,'base_crit':.10},
    'lightning_spell':{'weapon':'staff','boss':{'lightning':1,'elemental':1,'spell':1,'projectile':.75,'area':1},'clear':{'lightning':1,'elemental':1,'spell':1,'projectile':1,'area':1},'anchors':[12337,15083,47387],'cdr':.05,'freeze':0,'base_crit':.09},
}
# Exact, conservative recognition. No additive "physical" bonus on converted lightning.
TAGS={'physical','cold','fire','lightning','chaos','elemental','projectile','area','attack','spell','melee','hazard','fragment','trap','strike'}
WEAPONS={'axe','bow','crossbow','sword','spear','dagger','staff','wand','mace','quarterstaff','flail','claw','talisman'}
def norm(s):return t.plain(s).replace('\n',' ').strip()
def factor(expr,p,lane):
    words=expr.split()
    f=1.
    for raw in words:
        w='staff' if raw=='staves' else (raw.rstrip('s') if raw not in TAGS|WEAPONS else raw)
        if w in TAGS:f=min(f,p[lane].get(w,0.))
        if w in WEAPONS and w!=p['weapon']:return 0.
    return f
def score_features(n,p):
    # Reuse known anchor special cases from earlier audit; all else parse exact simple stats.
    f=collections.Counter()
    if n.get('attribute'):f['attribute']+=5
    for raw in n['stats']:
        s=norm(raw)
        if n['name']=='Clever Construction' and p['weapon']=='trap':
            if 'trap limit' in s:f['trap_limit']+=1
            if 'level of all trap skills' in s:f['trap_level']+=1
            continue
        if n['name']=='Engineering Enigma' and p['weapon']=='trap':
            if 'use' in s:f['trap_uses']+=1
            continue
        if n['name']=='Specialty Sapper' and p['freeze']>=1 and 'freeze' in s:f['freeze_consume']+=1;continue
        if n['name']=='Avalanche' and p['weapon']=='trap' and p['freeze']>=1 and 'projectile' in s:f['frag_extra']+=1;continue
        if any(z in s for z in (' if ',' while ',' when ',' per ',' against ',' recently',' for each ',' for every ',' on kill',' on hitting',' on hit',' taken ',' instead ',' as though ',' is based on ',' for 4 seconds',' have used',' with at least',' not been')):continue
        m=re.fullmatch(r'([+-]?\d+(?:\.\d+)?)% (increased|reduced) (.+)',s)
        if m:
            v=float(m[1])*(1 if m[2]=='increased' else -1);z=m[3]
            k={'movement speed':'move','mana regeneration rate':'mana_regen','mana cost efficiency':'mana_eff','maximum energy shield':'es','energy shield':'es','evasion rating':'eva','evasion':'eva','maximum life':'life','armour':'armour','accuracy rating':'accuracy','cooldown recovery rate':'cdr'}.get(z)
            if k:
                if k!='accuracy' or p['boss'].get('attack'):f[k]+=v
                continue
            if z=='armour, evasion and energy shield':
                for k in ('armour','es','eva'):f[k]+=v
                continue
            if z=='cooldown recovery rate for throwing traps' and p['weapon']=='trap':f['throw_cdr']+=v;continue
            if z=='crossbow reload speed' and p['weapon']=='crossbow':f['reload']+=v;continue
            if z=='freeze buildup':f['freeze']+=v*p['freeze'];continue
            if z in ('magnitude of shock you inflict','chance to shock') and (p['boss'].get('lightning') or p['clear'].get('lightning')):
                f['shock_mag' if 'magnitude' in z else 'shock_chance']+=v;continue
            if z=='skill speed' or re.fullmatch(r'(attack|cast|attack and cast) speed(?: with (?:[a-z]+ skills|[a-z]+s?))?',z):
                if z.startswith('attack speed') and not p['boss'].get('attack'):continue
                if z.startswith('cast speed') and not p['boss'].get('spell'):continue
                expr=z.split(' with ')[-1] if ' with ' in z else ''
                f['speed']+=v*min(factor(expr,p,'boss'),factor(expr,p,'clear'));continue
            if z=='area of effect' or z=='area of effect for attacks' and p['boss'].get('attack'):f['aoe']+=v;continue
            if re.fullmatch(r'(?:[a-z]+ )*(?:critical (?:hit )?chance|critical damage bonus)(?: (?:with|for) (?:[a-z]+ )*[a-z]+)?',z):
                # Known qualifiers only; reject other specialised conditions.
                if any(w not in TAGS|WEAPONS|{'critical','hit','chance','damage','bonus','with','for','hits','attacks','spells','skills','weapons','swords','spears','bows','crossbows','traps','daggers'} for w in z.split()):continue
                f['crit_bonus' if 'bonus' in z else 'crit']+=v*min(factor(z,p,'boss'),factor(z,p,'clear'));continue
            if re.fullmatch(r'(?:(?:physical|cold|fire|lightning|chaos|elemental|projectile|area|attack|spell|melee|hazard|trap|fragment|strike) )*damage(?: with (?:hits|attacks|spells|spears|spear|bows|bow|traps|trap|crossbows|crossbow|swords|sword|daggers|dagger|staves|staff))?',z):
                for lane in ('boss','clear'):f[lane+'_inc']+=v*factor(z,p,lane)
                continue
        m=re.fullmatch(r'damage penetrates (\d+)% (elemental|fire|cold|lightning) resistance[s]?',s)
        if m:
            for lane in ('boss','clear'):f[lane+'_pen']+=int(m[1])*p[lane].get(m[2],0.)
        m=re.fullmatch(r'\+(\d+) to (accuracy rating|maximum life|maximum energy shield|evasion rating|maximum mana|armour|strength|dexterity|intelligence)(?: and (strength|dexterity|intelligence))?',s)
        if m:
            key={'accuracy rating':'flat_accuracy','maximum life':'flat_life','maximum energy shield':'flat_es','evasion rating':'flat_eva','maximum mana':'flat_mana','armour':'flat_armour'}.get(m[2],'attribute')
            if key!='flat_accuracy' or p['boss'].get('attack'):f[key]+=int(m[1])*(2 if m[3] else 1)
    return f
def util(f,p):
    def lg(n,d):return math.log(max(.1,1+n/d))
    chance=max(0,min(1,p['base_crit']*(1+f['crit']/100)))
    crit=math.log(1+chance*max(0,1+f['crit_bonus']/100))-math.log(1+p['base_crit'])
    boss=lg(f['boss_inc'],150)+.55*lg(min(50,f['boss_pen']),65)+crit+.65*lg(f['speed'],100)+.45*p['cdr']*lg(f['cdr'],100)
    clear=lg(f['clear_inc'],150)+.5*lg(min(50,f['clear_pen']),65)+crit+.75*lg(f['speed'],100)+.38*lg(f['aoe'],100)+.25*lg(f['reload'],100)+.45*lg(f['throw_cdr'],100)
    comfort=.5*lg(f['mana_regen'],100)+.6*lg(f['mana_eff'],100)+.25*lg(f['flat_mana'],200)+.65*lg(f['move'],30)+.6*lg(f['attribute'],100)+.38*lg(f['accuracy']+f['flat_accuracy']/3,70)
    defense=.45*lg(f['es']+f['flat_es']/4,100)+.4*lg(f['eva']+f['flat_eva']/8,100)+.25*lg(f['armour']+f['flat_armour']/10,100)+.5*lg(f['life']+f['flat_life']/4,70)
    synergy=.16*f['trap_limit']+.08*f['trap_level']+.09*f['trap_uses']+.10*f['freeze_consume']+.08*f['frag_extra']+.15*lg(f['freeze'],100)+.14*lg(f['shock_mag'],100)+.09*lg(f['shock_chance'],100)
    return 60*boss+60*clear+25*comfort+20*defense+60*synergy
def compute(name,c,budgets=(98,108,113),anchor_mode='seeded'):
    p=PROFILES[name]
    start,nodes,g=t.class_tree(c)
    fs={k:score_features(n,p) for k,n in nodes.items()}
    select={start};f=collections.Counter();alloc=[];paths={}
    pending=set(map(str,p['anchors'])) if anchor_mode=='seeded' else set()
    while pending:
        d,prev=t.shortest(g,select)
        if not pending<=d.keys():return {'profile':name,'class':c,'infeasible':'anchor unreachable','missing':sorted(pending-d.keys())}
        a=min(pending,key=lambda k:(d[k],int(k)));pending.remove(a)
        path=t.route(prev,select,a)
        f=t.add_features(f,fs,path);alloc+=path;select.update(path);paths[a]=path
    if len(alloc)>budgets[0]:return {'profile':name,'class':c,'infeasible':'minimum greedy anchors > entry budget'}
    stages={}
    for budget in budgets:
        while len(alloc)<budget:
            d,prev=t.shortest(g,select);cur=util(f,p)
            best=None
            for v,dist in d.items():
                if not 1<=dist<=min(10,budget-len(alloc)) or not fs[v]:continue
                path=t.route(prev,select,v);nf=t.add_features(f,fs,path)
                key=((util(nf,p)-cur)/len(path),-len(path),-int(v))
                if best is None or key>best[0]:best=(key,path,nf)
            if not best:raise RuntimeError('No route')
            _,path,f=best;select.update(path);alloc+=path
        assert t.validate(g,start,alloc) and len(alloc)==len(set(alloc))==budget
        stages[str(budget)]={'node_ids':list(alloc),'allocation_ids':[nodes[v]['allocation_id'] for v in alloc],'features':dict(sorted(f.items())),'utility_proxy':round(util(f,p),4),'unscored':sum(not fs[v] for v in alloc),'notables':[(v,nodes[v]['name']) for v in alloc if nodes[v]['notable']]}
    return {'profile':name,'class':c,'start':start,'anchor_mode':anchor_mode,'anchor_cost':sum(map(len,paths.values())),'anchor_paths':paths,'stages':stages}
def asc_graph(a):
    rows={k:n for k,n in t.NS.items() if n['asc']==a}
    roots=[k for k,n in rows.items() if n['ascstart']]
    if len(roots)!=1:return None,{},[],{}
    root=roots[0]
    excluded={k:t.META['flags'].get(k,{}) for k in rows if any(t.META['flags'].get(k,{}).get(q) for q in ('isMultipleChoiceOption','isMultipleChoiceVariant','unlockConstraint','isFree','isMastery'))}
    nodes={k:n for k,n in rows.items() if k not in excluded}
    g={k:set() for k in nodes}
    for k,n in nodes.items():
        for v in n['in']+n['out']:
            if v in nodes:g[k].add(v);g[v].add(k)
    return root,g,sorted(excluded,key=int),nodes
def asc_allocations(root,g,max_points=8):
    if not root:return []
    layer={frozenset()};all_sets=[]
    for points in range(1,max_points+1):
        next_layer=set()
        for s in layer:
            frontier=set().union(*(g[x] for x in s|{root}))-s-{root}
            for k in frontier:next_layer.add(s|{k})
        layer=next_layer;all_sets.extend(layer)
        if not layer:break
    return all_sets
def asc_catalog():
    out=[]
    for a in t.IX['asc']:
        root,g,excluded,nodes=asc_graph(a['id']);sets=asc_allocations(root,g)
        # One minimum-cost allocation for every exact combination of notable nodes.
        combos={}
        for s in sets:
            notables=tuple(sorted((k for k in s if nodes[k]['notable']),key=int))
            ids=tuple(sorted(s,key=int));key=(len(s),tuple(map(int,ids)))
            if notables not in combos or key<combos[notables][0]:combos[notables]=(key,ids)
        plans=[{'points':len(ids),'notable_ids':list(ns),'ids':list(ids),'names':[nodes[k]['name'] for k in ns]} for ns,(_,ids) in sorted(combos.items(),key=lambda x:(len(x[1][1]),x[0])) if ns]
        out.append({**a,'root':root,'ordinary_connected_sets':len(sets),'excluded_dynamic_nodes':excluded,'notables':[{**n,'id':k} for k,n in nodes.items() if n['notable']],'plans':plans,
                    'status':'standard routes only; dynamic choices excluded' if root else 'no ordinary graph in snapshot; manual unlock/alternate needed'})
    return out
def main():
    out=[]
    for name in PROFILES:
        for c in C:out.append(compute(name,c))
        print(name, [(x['class'], x.get('anchor_cost'),x.get('stages',{}).get('113',{}).get('utility_proxy')) for x in out if x['profile']==name],flush=True)
    (ROOT/'crossclass_routes.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
    alt=[]
    for name in ('crossbow_lightning','storm_lance','lightning_sword','lightning_spell'):
        for c in C:alt.append(compute(name,c,anchor_mode='free'))
        print('free',name,[(x['class'],x['stages']['113']['utility_proxy']) for x in alt if x['profile']==name],flush=True)
    (ROOT/'crossclass_routes_free.json').write_text(json.dumps(alt,ensure_ascii=False,indent=2))
    asc=asc_catalog();(ROOT/'ascendancy_routes.json').write_text(json.dumps(asc,ensure_ascii=False,indent=2))
    print('asc',len(asc),'standard connected sets',sum(a['ordinary_connected_sets'] for a in asc),'notable combinations',sum(len(a['plans']) for a in asc),flush=True)
if __name__=='__main__':main()
