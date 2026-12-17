"""Persistent skeleton army screen: exact ordinary sceptre affixes, spirit integer cap,
minion data and PoB minion-level table; no claim about real AI/command/uptime."""
import json,re,math,itertools,collections,copy
from functools import lru_cache
from pathlib import Path
import dev09_poison as p,dev09_routes as rt,dev08_casters as m,gear_model as g,tree_plan as t,build_configs as b,mode_math as mm,dev06_compare as v,dev05_mechanics as d
ROOT=Path(__file__).parent
DATA=p.DATA
CANDS={'Infernalist':('Witch',{'46644','17754'}),'Lich':('Witch',{'26085','2877','33570'}),'Tactician':('Mercenary',{'15044','16249'})}
D={'sniper':('RaisedSkeletonSniper','SummonSkeletalSnipersPlayer','MinionMeleeBow'),
   'brute':('RaisedSkeletonBrute','SummonSkeletalBrutesPlayer','MinionMeleeStep'),
   'reaver':('RaisedSkeletonReaver','SummonSkeletalReaversPlayer','MinionMeleeStep'),
   'arsonist':('RaisedSkeletonArsonist','SummonSkeletalArsonistsPlayer','FireBombSkeletonMinion'),
   'storm':('RaisedSkeletonStormMage','SummonSkeletalStormMagesPlayer','ArcSkeletonMageMinion'),
   'frost':('RaisedSkeletonFrostMage','SummonSkeletalFrostMagesPlayer','FrostBoltSkeletonMageMinion')}
M={x['id']:x for x in DATA['minions']}
def group(kind,n):
    if kind in ('storm','frost'):s=['Minion Mastery','Feeding Frenzy II','Rapid Casting II','Chaos Attunement','Elemental Penetration']
    elif kind=='arsonist':s=['Minion Mastery','Feeding Frenzy II','Rapid Attacks II','Chaos Attunement','Elemental Armament II']
    else:s=['Minion Mastery','Feeding Frenzy II','Rapid Attacks II','Brutality II','Chaos Attunement']
    return b.group(kind,[D[kind][1]],s[:n])
@lru_cache(None)
def cfg(name,stage):
    st=next(x for x in g.STAGES if x['name']==stage);cl,must=CANDS[name];r=p.ROUTES['minion_army',cl]['stages'][str(st['level']+23)]
    a=p.asc(name,must,lambda x:rt.extra([v for i in x['ids'] for v in t.NS[i]['stats']])['spirit_inc']+rt.extra([v for i in x['ids'] for v in t.NS[i]['stats']])['minion_damage'])
    root,ns,graph=t.class_tree(cl);assert t.validate(graph,root,r['node_ids'])
    texts=[x for i in r['node_ids'] for x in ns[i]['stats']]+[x for i in a['ids'] for x in t.NS[i]['stats']]
    gear=copy.deepcopy(m.armour(stage))
    # Replace irrelevant spell-level or surplus suffix with legal minion level.
    for slot in ('Amulet','Helmet'):
        it=gear[slot]
        if not m.ordinary_add(it,'GlobalIncreaseMinionSpellSkillGemLevel',st):
            for old in list(it['mods']):
                if old['type']!='Suffix' or 'Spirit' in ' '.join(old['rolls']):continue
                it['mods'].remove(old)
                if m.ordinary_add(it,'GlobalIncreaseMinionSpellSkillGemLevel',st):
                    res=g.nonweapon_stat(gear)
                    if min(res[k+'_res'] for k in ('fire','cold','lightning'))>=120:break
                    it['mods'].pop()
                it['mods'].append(old)
    # Body armour spirit only if a legal existing prefix can be swapped.
    it=gear['Body Armour'];old=next((x for x in it['mods'] if x['group']=='LocalIncreasedEnergyShieldAndBase'),None)
    if old and not any(x['group']=='BaseSpirit' for x in it['mods']):
        it['mods'].remove(old)
        if not m.ordinary_add(it,'BaseSpirit',st):it['mods'].append(old)
    return st,cl,r,a,texts,g.stats(texts),rt.extra(texts),gear,g.nonweapon_stat(gear),[i for i in r['node_ids'] if ns[i]['attribute']]
@lru_cache(None)
def sceptres(stage):
    st=next(x for x in g.STAGES if x['name']==stage);base=g.B['Rattling Sceptre'];bs=m.ordinary_base(base)
    pre=('LocalIncreasedSpiritPercent','LocalIncreasedSpiritAndMana','GlobalIncreaseMinionSpellSkillGemLevelWeapon','AlliesInPresenceAllDamage','AlliesInPresenceAddedPhysicalDamage')
    su=('AlliesInPresenceIncreasedAttackSpeed','AlliesInPresenceIncreasedCastSpeed','AlliesInPresenceCriticalStrikeChance','AlliesInPresenceCriticalStrikeMultiplier','PresenceRadius','MinionLife')
    pp=[x for x in [g.pick(bs,k,st['roll_cap']) for k in pre] if x];ss=[x for x in [g.pick(bs,k,st['roll_cap']) for k in su] if x]
    return [m.makeitem(base['name'],st,a+c) for n in range(max(1,st['mod_cap']-3),min(3,st['mod_cap'])+1) for a,c in itertools.product(itertools.combinations(pp,n),itertools.combinations(ss,st['mod_cap']-n))]
def derive(name,stage,weapon,kind):
    st,cl,r,a,texts,z,ex,gear,gs,generic=cfg(name,stage)
    group1=group(kind,3+g.STAGES.index(st));req=d.support_req([group1]);wx=g.stats(g.lines(weapon));ls=[x for it in gear.values() for x in g.lines(it)]+g.lines(weapon)
    for k,j in zip(v.ATTR,('str','dex','int')):
        req[k]=max(req.get(k,0),*(x['requirements'].get(j,0) for x in [*gear.values(),weapon]))
    req['intelligence']=max(req['intelligence'],(126,147,157)[g.STAGES.index(st)])
    base=next(x['base'] for x in t.META['classes'] if x['name']==cl)
    attrs={k:base[i]+z[k]+gs[k]+wx[k] for i,k in enumerate(v.ATTR)};n=len(generic);alloc={}
    for k in v.ATTR:
        need=min(n,max(0,math.ceil((req[k]-attrs[k])/5)));attrs[k]+=need*5;alloc[k]=need;n-=need
    if any(attrs[k]<req[k] for k in v.ATTR):return None
    attrs['strength']+=5*n;alloc['strength']+=n
    res={k:gs[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    if min(res[k] for k in ('fire','cold','lightning'))<75:return None
    level=st['gem']+ex['minion_levels']+int(sum(g.num(t.plain(x)) for x in ls if re.fullmatch(r'\+\d+ to level of all minion skills',t.plain(x))))
    names={x['name'] for x in group1['supports']};level+=int('Minion Mastery' in names)+int(any(x in names for x in ('Physical Mastery','Cold Mastery','Lightning Mastery')))
    # Global +level gem cap; base spirit plus local increased spirit on sceptre only.
    spirit_inc=sum(g.num(t.plain(x)) for x in g.lines(weapon) if re.fullmatch(r'\d+% increased spirit',t.plain(x)))
    life=(16+12*st['level']+2*attrs['strength']+gs['flat_life']+z['flat_life'])*(1+(gs['inc_life']+z['inc_life'])/100)
    mana=(30+4*st['level']+attrs['intelligence']*2+gs['flat_mana']+wx['flat_mana']+z['flat_mana'])*(1+(gs['inc_mana']+z['inc_mana'])/100)
    spirit=(100+100*(1+spirit_inc/100)+gs['flat_spirit']+ex['spirit']+(math.floor(life/25) if name=='Infernalist' else 0))*(1+ex['spirit_inc']/100)
    aura=collections.Counter()
    for x in g.lines(weapon):
        z1=t.plain(x)
        for key,pat in {'damage':r'allies in your presence deal (\d+)% increased damage','speed':r'allies in your presence have (\d+)% increased attack speed','cast':r'allies in your presence have (\d+)% increased cast speed','crit':r'allies in your presence have (\d+)% increased critical hit chance','bonus':r'allies in your presence have (\d+)% increased critical damage bonus'}.items():
            if match:=re.fullmatch(pat,z1):aura[key]+=int(match[1])
        if match:=re.fullmatch(r'allies in your presence deal (\d+) to (\d+) added attack physical damage',z1):aura['flatphys']+=(int(match[1])+int(match[2]))/2
    eff=1+(ex['minion_eff']+ex['spirit_eff'])/100
    raw=b.statrow(D[kind][1],l=level)['fields']['spiritReservationFlat']
    reserve=math.ceil(raw*math.prod(1+x['manaMultiplier']/100 for x in group1['supports'])/eff)
    count=max(0,math.floor((spirit-30)/reserve)) # 30 spirit reserved as explicit utility assumption
    return {'name':name,'stage':stage,'kind':kind,'asc':a,'passive_ids':r['node_ids'],'allocation_ids':r['allocation_ids'],'attrs':attrs,'requirements':req,'attribute_choices':alloc,'gear':gear,'weapon':weapon,'res':res,'life':life*(.67 if name=='Infernalist' else 1),'mana':mana,'spirit':spirit,'reserve':reserve,'count':count,'level':level,'monster_level':DATA['minion_level'][level-1],'tree_extra':dict(ex),'aura':dict(aura),'group':group1,'regen':(life*.06 if name=='Lich' else mana*.04*(1+(gs['inc_mana_regeneration_rate']+z['inc_mana_regeneration_rate'])/100))}
def output(q,presence=1,uptime=.75,rage=0,clear_targets=1,arson_overlap=1):
    kind=q['kind'];level=q['monster_level'];mr=M[D[kind][0]];a=collections.Counter(q['aura']);z=collections.Counter(q['tree_extra']);ns={x['name'] for x in q['group']['supports']}
    base=math.floor(DATA['ally_damage'][level-1])*mr['damage'];base=(math.floor(base*(1-mr['damageSpread']))+math.floor(base*(1+mr['damageSpread'])))/2
    speed=1/mr['attackTime'];crit=mr['critChance']/100
    if kind in ('storm','frost'):
        s=mm.evaluate(b.R[D[kind][2]],1,1,actor_level=level);_,by=mm.spell_hit(s['stats']);k='lightning' if kind=='storm' else 'cold';base=sum(by[k])/2
        phys=0;ele=base;speed=1/b.SK[D[kind][2]]['castTime'];crit=s['fields']['critChance']/100
    else:
        phys=base+a['flatphys']*presence;ele=0
        if kind=='arsonist':phys,ele=phys*.3,phys*.7
    total=phys+ele;chaos=(.2*total if 'Chaos Attunement' in ns else 0)
    if 'Brutality II' in ns:phys+=.3*total;ele*=.5
    if q['name']=='Lich' and q['regen']>=q['mana']*.05:chaos+=total*.3*(1+.04*math.floor(q['mana']/100))*presence
    inc=1+(z['minion_damage']+a['damage']*presence)/100
    dmg=(phys*(inc+z['minion_phys']/100)*.75+ele*inc*(.8 if 'Elemental Penetration' in ns else .5)*(1.25 if 'Elemental Armament II' in ns else 1)+chaos*inc*.7)
    if 'Feeding Frenzy II' in ns:dmg*=1.35
    if kind=='sniper':pass
    if kind=='reaver':dmg*=1+rage*.01
    speed*=1+((z['minion_speed']+z['minion_attack']+a['speed']*presence+(20 if 'Rapid Attacks II' in ns else 0)+(3*rage if kind=='reaver' else 0)) if kind not in ('storm','frost') else (z['minion_cast']+z['minion_speed']+a['cast']*presence+(20 if 'Rapid Casting II' in ns else 0)))/100
    crit=min(1,crit*(1+a['crit']*presence/100))
    dmg*=1+crit*(1+a['bonus']*presence/100)
    # Attacks use a conservative fixed 90% accuracy scenario; casting not.
    if kind not in ('storm','frost'):dmg*=.9
    # Default single hit per action; no artificial AoE multiplication for sniper/reaver/brute.
    if kind=='arsonist':dmg*=arson_overlap
    targets=min(clear_targets,3) if kind in ('arsonist','storm') else 1
    per=dmg*speed*targets
    return {'dps':per*q['count']*uptime,'per_minion_active_dps':per,'per_hit':dmg,'actions_s':speed,'active_fraction':uptime}
def main():
    out=[];counts=collections.Counter()
    for st in ('entry','maps','endgame'):
      for name in CANDS:
       for kind in D:
        best=None
        for w in sceptres(st):
            q=derive(name,st,w,kind)
            if not q:continue
            counts[st,name]+=1
            base=output(q);clear=output(q,clear_targets=3)
            pr=math.sqrt(base['dps']*clear['dps'])
            if best is None or pr>best[0]:best=(pr,q,base,clear)
        if not best:continue
        pr,q,base,clear=best
        sens=[{'presence':p1,'uptime':u,'rage':r,'hits':o,**output(q,presence=p1,uptime=u,rage=r,arson_overlap=o)} for p1,u,r,o in itertools.product((.5,1),(.5,.75,1),(0,15,30) if kind=='reaver' else (0,),(1,2) if kind=='arsonist' else (1,))]
        out.append({'stage':st,'name':name,'kind':kind,'character':q,'baseline':base,'clear_three':clear,'sensitivity':sens})
        print(st,name,kind,q['count'],q['level'],round(base['dps']),round(clear['dps']),flush=True)
    (ROOT/'comparison_minion_DEV0.9.json').write_text(json.dumps({'rows':out,'screened':sum(counts.values()),'scenarios':sum(len(x['sensitivity']) for x in out)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
