"""Constrained connected-route search on GGG 1.0.0 export.
Routes are candidates, NOT Path of Building validated builds. Scores are heuristic
utility to prioritize passives, never the user's overall build ranking or actual DPS.
"""
import json,re,math,collections,heapq
from pathlib import Path
ROOT=Path(__file__).resolve().parent
IX=json.loads((ROOT/'index.json').read_text())
META=json.loads((ROOT/'tree_meta.json').read_text())
NS={n['id']:n for n in IX['nodes']}
def plain(s):return re.sub(r'\[([^\]]+)\]',lambda m:m.group(1).split('|')[-1],s).lower()
def class_tree(name):
    c=next(x for x in META['classes'] if x['name']==name)
    ci=META['classes'].index(c)
    start=next(k for k,n in NS.items() if n['start'] and ci in n['start'])
    nodes={}
    for k,n in NS.items():
        fl=META['flags'].get(k,{})
        if n['asc'] or n['start'] and k!=start or fl.get('isMastery') or fl.get('unlockConstraint') or fl.get('isBlighted') or fl.get('isMultipleChoiceOption') or fl.get('isMultipleChoiceVariant') or n['keystone'] or not n.get('name'):
            continue
        replacement=str((c['overrides'] or {}).get(k,k))
        ov=META['overrides'].get(replacement,{}) if replacement!=k else {}
        nodes[k]={**n,'name':ov.get('name',n['name']),'stats':ov.get('stats',n['stats']),'notable':ov.get('isNotable',n['notable']),'allocation_id':replacement,'attribute':bool(fl.get('isGenericAttribute')),'jewel':bool(fl.get('isJewelSocket'))}
    g={k:set() for k in nodes}
    for k,n in nodes.items():
        for v in n['in']+n['out']:
            if v in nodes:g[k].add(v);g[v].add(k)
    return start,nodes,g
def shortest(g,selected):
    d=dict.fromkeys(selected,0);prev={};q=collections.deque(sorted(selected,key=int))
    while q:
        k=q.popleft()
        for v in sorted(g[k],key=int):
            if v not in d:d[v]=d[k]+1;prev[v]=k;q.append(v)
    return d,prev
def route(prev,selected,v):
    out=[]
    while v not in selected:
        out.append(v);v=prev[v]
    return out[::-1]
def validate(g,start,ids):
    s=set(ids)|{start}
    if not s<=set(g):return False
    seen={start};q=collections.deque([start])
    while q:
        for v in g[q.popleft()]&s-seen:seen.add(v);q.append(v)
    return seen==s
# Assumed split of damage by type and skill role. These are selection priors only.
PROFILES={
 'spear': {'weapon':'spear','boss':{'physical':1.,'hazard':1.,'melee':1.,'area':1.,'attack':1.},'clear':{'cold':1.,'elemental':1.,'projectile':1.,'area':1.,'attack':1.},'anchors':[42032,13895,61112,10265], 'cdr':1,'freeze':.45,'base_crit':.08},
 'gas_bow':{'weapon':'bow','boss':{'fire':1.,'elemental':1.,'area':1.,'attack':1.,'projectile':.25},'clear':{'fire':1.,'elemental':1.,'area':1.,'attack':1.,'projectile':.25},'anchors':[50884,31433,38969], 'cdr':.15,'freeze':0,'base_crit':.07},
 'trap_frost':{'weapon':'trap','boss':{'cold':.85,'physical':.15,'elemental':.85,'area':1.,'hazard':1.,'trap':1.,'attack':1.,'fragment':.30,'projectile':.25},'clear':{'cold':.8,'physical':.2,'elemental':.8,'area':1.,'hazard':1.,'trap':1.,'attack':1.,'fragment':.20,'projectile':.15},'anchors':[63659,53287,29726,55114,42032,31356], 'cdr':1,'freeze':1,'base_crit':.10},
 'amazon_crossbow':{'class':'Huntress','weapon':'crossbow','boss':{'physical':.55,'fire':.45,'elemental':.45,'attack':1,'projectile':1},'clear':{'physical':.30,'lightning':.70,'elemental':.70,'attack':1,'projectile':1,'area':.3},'anchors':[14602,64119,33887], 'cdr':.1,'freeze':0,'base_crit':.085},
 'trap_fire':{'weapon':'trap','boss':{'fire':1.,'elemental':1.,'area':1.,'hazard':1.,'trap':1.,'attack':1.},'clear':{'fire':1.,'elemental':1.,'area':1.,'hazard':1.,'trap':1.,'attack':1.},'anchors':[63659,53287,29726,42032,50884,31433], 'cdr':1,'freeze':0,'base_crit':.10}
}
OTHER=('minion','spell','curse','warcry','totem','grenade','crossbow','quarterstaff','mace','sword','flail','axe','claw','dagger','wand','staff','talisman','unarmed','companion','shapeshift','plant','shield','stealth','ambushing','mark','banner','bleed','poison','ignite','impale','stun','pinned','pin ','daze','glory','offering','remnant','infusion','energy for','energy generated','thorns','herald','detonator','sustained','strike','slam','parry','recoup','life leech')
def applicable(line,p,lane):
    # Reject poorly understood qualifiers; allow only known generic weapon and skill words.
    if any(re.search(r'\b'+re.escape(x)+r'\b',line) for x in OTHER if x != p['weapon']):return 0
    role=p[lane]
    for w in ('spear','bow','trap','crossbow'):
        if re.search(r'\b'+w+r's?\b',line) and w!=p['weapon']:return 0
    factor=1.
    for a in ('physical','cold','fire','lightning','chaos','elemental','projectile','area','attack','melee','hazard','fragment'):
        if re.search(r'\b'+a+r's?\b',line):factor=min(factor,role.get(a,0.))
    if re.search(r'\b(trap|traps)\b',line):factor=min(factor,role.get('trap',0.))
    return factor
def features(n,p):
    f=collections.Counter()
    if n['attribute']:f['attribute']+=5
    # A jewel socket is not worth arbitrary damage without an actual jewel.
    for raw in n['stats']:
        s=plain(raw);s=s.replace('\n',' ')
        # Exact simple stats; no stacked or ambiguous conditional damage bonuses.
        if s.startswith('10% increased damage for each hazard triggered') and p['boss'].get('hazard'):
            f['boss_inc']+=30;f['clear_inc']+=20;continue
        if n['name']=='Clever Construction' and p['weapon']=='trap':
            if 'trap limit' in s:f['trap_limit']+=1
            if 'level of all trap skills' in s:f['trap_level']+=1
            continue
        if n['name']=='Engineering Enigma' and p['weapon']=='trap':f['trap_uses']+=1;continue
        if n['name']=='Specialty Sapper' and p['freeze']>=1 and 'freeze' in s:f['freeze_consume']+=1;continue
        if n['name']=='Avalanche' and p['weapon']=='trap' and p['freeze']>=1 and 'projectile' in s:f['frag_extra']+=1;continue
        if any(x in s for x in (' if ',' while ',' when ',' per ',' against ',' recently',' for each ',' for every ',' on kill',' on hitting',' on hit',' taken ',' instead ',' as though ',' is based on ',' for 4 seconds',' have used',' with at least',' not been',' if you','when you')):continue
        m=re.fullmatch(r'([+-]?\d+(?:\.\d+)?)% (increased|reduced) (.+)',s)
        if m:
            v=float(m[1])*(1 if m[2]=='increased' else -1); t=m[3]
            if t=='cooldown recovery rate':f['cdr']+=v;continue
            if t=='cooldown recovery rate for throwing traps' and p['weapon']=='trap':f['throw_cdr']+=v;continue
            if t=='armour, evasion and energy shield':f['es']+=v;f['eva']+=v;continue
            if t in ('movement speed',):f['move']+=v;continue
            if t in ('skill speed','attack speed') or t.startswith('attack speed with '):
                if not any(w in t for w in ('cast','spell','melee','projectile','quarterstaff','sword','mace','axe','claw','dagger')) and (not ' with ' in t or p['weapon'] in t):f['speed']+=v
                continue
            if t=='crossbow reload speed' and p['weapon']=='crossbow':f['reload']+=v;continue
            if t=='mana regeneration rate':f['mana_regen']+=v;continue
            if t=='mana cost efficiency':f['mana_eff']+=v;continue
            if t in ('maximum energy shield','energy shield'):f['es']+=v;continue
            if t in ('evasion rating','evasion'):f['eva']+=v;continue
            if t in ('maximum life',):f['life']+=v;continue
            if re.match(r'^area of effect( for attacks)?$',t):f['aoe']+=v;continue
            if t=='freeze buildup':f['freeze']+=v*p['freeze'];continue
            if t=='accuracy rating':f['accuracy']+=v;continue
            if 'critical hit chance' in t or 'critical chance' in t:
                f['crit']+=v*min(applicable(t,p,'boss'),applicable(t,p,'clear'));continue
            if 'critical damage bonus' in t:
                f['crit_bonus']+=v*min(applicable(t,p,'boss'),applicable(t,p,'clear'));continue
            if 'damage' in t and not any(x in t for x in ('duration','over time','bonus','taken','magnitude','threshold','ailment','stun','speed','reflected','recovery','recoup','bleeding')):
                # only recognized expressions, not inferred hidden mechanics
                if re.fullmatch(r'(?:(?:physical|cold|fire|lightning|chaos|elemental|projectile|area|attack|melee|hazard|trap|fragment) )*damage(?: with (?:hits|attacks|spears|spear|bows|bow|traps|trap|crossbows|crossbow))?',t):
                    for lane in ('boss','clear'):f[lane+'_inc']+=v*applicable(t,p,lane)
                continue
        if s.startswith('damage penetrates '):
            m=re.fullmatch(r'damage penetrates (\d+)% (elemental|fire|cold|lightning) resistance[s]?',s)
            if m:
                for lane in ('boss','clear'):f[lane+'_pen']+=int(m[1])*p[lane].get(m[2],0)
        if re.fullmatch(r'\+\d+ to accuracy rating',s):f['flat_accuracy']+=int(s.split()[0])
        if re.fullmatch(r'\+\d+ to maximum life',s):f['flat_life']+=int(s.split()[0])
        if re.fullmatch(r'\+\d+ to maximum energy shield',s):f['flat_es']+=int(s.split()[0])
        if re.fullmatch(r'\+\d+ to evasion rating',s):f['flat_eva']+=int(s.split()[0])
        if re.fullmatch(r'\+\d+ to maximum mana',s):f['flat_mana']+=int(s.split()[0])
        if re.fullmatch(r'\+\d+ to (strength|dexterity|intelligence)( and (strength|dexterity|intelligence))?',s):f['attribute']+=int(s.split()[0])*(2 if ' and 'in s else 1)
    return f
def utility(f,p):
    # Log-like diminishing reward. This is a route search objective, not final build
    # efficiency: unverified conditions, equipment, accuracy, crit cap, etc. are not solved.
    def l(v,den):return math.log(max(.1,1+v/den))
    crit_p=min(1.,max(0.,p['base_crit']*(1+f['crit']/100)))
    crit=l(100*crit_p*(1+f['crit_bonus']/100),100)-l(100*p['base_crit'],100)
    boss=l(f['boss_inc'],150)+.55*l(min(50,f['boss_pen']),65)+crit+.8*p['cdr']*l(f['cdr'],150)
    clear=l(f['clear_inc'],150)+.50*l(min(50,f['clear_pen']),65)+crit+.75*l(f['speed'],100)+.38*l(f['aoe'],100)+.25*l(f['reload'],100)+.38*l(f['throw_cdr'],100)
    utility=.50*l(f['mana_regen'],100)+.60*l(f['mana_eff'],100)+.25*l(f['flat_mana'],200)+.65*l(f['move'],30)+.60*l(f['attribute'],100)+.38*l(f['accuracy']+f['flat_accuracy']/3,70)
    defence=.55*l(f['es']+f['flat_es']/4,100)+.48*l(f['eva']+f['flat_eva']/8,100)+.5*l(f['life']+f['flat_life']/4,70)
    # Anchor benefits are conditional; use only for search, never numeric DPS.
    synergy=.16*f['trap_limit']+.08*f['trap_level']+.09*f['trap_uses']+.10*f['freeze_consume']+.08*f['frag_extra']+.15*l(f['freeze'],100)
    return 60*boss+60*clear+25*utility+20*defence+60*synergy
def add_features(base,fs,keys):
    f=base.copy()
    for k in keys:f.update(fs[k])
    return f
def make_plan(profile, budgets=(98,108,113)):
    p=PROFILES[profile];start,nodes,g=class_tree(p.get('class','Shadow'))
    fs={k:features(n,p) for k,n in nodes.items()}
    selected={start};f=collections.Counter();alloc=[];anchor_paths={}
    # Reserve anchor paths first, sequentially shortest paths. If unreachable do not fake.
    for a in p['anchors']:
        a=str(a);d,prev=shortest(g,selected)
        if a not in d:raise ValueError(f'anchor unreachable: {a}')
        path=route(prev,selected,a)
        if len(alloc)+len(path)>budgets[0]:raise ValueError('anchor budget')
        alloc+=path;selected.update(path);f=add_features(f,fs,path)
        anchor_paths[a]=path
    stages={}
    for budget in budgets:
        while len(alloc)<budget:
            d,prev=shortest(g,selected);cur=utility(f,p)
            best=None
            for v,dist in d.items():
                if not 1<=dist<=min(10,budget-len(alloc)):continue
                if not fs[v] and not nodes[v]['notable']:continue
                path=route(prev,selected,v)
                nf=add_features(f,fs,path)
                gain=(utility(nf,p)-cur)/len(path)
                key=(gain,-len(path),-int(v))
                if best is None or key>best[0]:best=(key,path,nf)
            if best is None:raise ValueError('no path')
            _,path,f=best;selected.update(path);alloc+=path
        assert validate(g,start,alloc)
        assert len(set(alloc))==budget
        stages[str(budget)]={'node_ids':list(alloc),'allocation_ids':[nodes[v]['allocation_id'] for v in alloc],
            'features':{k:round(v,3) for k,v in sorted(f.items())},
            'notables':[{'id':v,'allocation_id':nodes[v]['allocation_id'],'name':nodes[v]['name'],'stats':nodes[v]['stats']} for v in alloc if nodes[v]['notable']],
            'attribute_nodes':sum(nodes[v]['attribute'] for v in alloc),'unscored_nodes':sum(not fs[v] for v in alloc)}
    return {'profile':profile,'class':p.get('class','Shadow'),'start':start,'anchor_paths':anchor_paths,'stages':stages,
            'route':[{'id':k,'allocation_id':nodes[k]['allocation_id'],'name':nodes[k]['name'],'stats':nodes[k]['stats']} for k in alloc]}
def main():
    out={p:make_plan(p) for p in PROFILES}
    (ROOT/'tree_plans.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
    for p,o in out.items():
        z=o['stages']['113']
        print(p,'anchor points',sum(len(x) for x in o['anchor_paths'].values()),'notables',len(z['notables']),'generic attr',z['attribute_nodes'],'features',z['features'])
        print('; '.join(x['name'] for x in z['notables']))
if __name__=='__main__':main()
