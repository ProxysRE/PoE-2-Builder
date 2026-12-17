"""Finite poison and Toxic Growth screen. Actual affix caps; not measured DPS.
Only one gas poison; normal poison stack cap; Assassin necrotic conversion after expiry.
No assumed stacking of clouds, poison proliferation, wither, shock, or kills."""
from pathlib import Path
import math,json,collections,itertools,re,random,copy
from functools import lru_cache
import gear_model as g,tree_plan as t,build_configs as b,dev06_compare as v,dev08_casters as m,dev09_routes as rt,dev05_mechanics as d
ROOT=Path(__file__).parent
DATA=json.loads((ROOT/'dev09_data.json').read_text())
g.B.update({x['name']:x for x in DATA['bases']})
known={x['id'] for x in g.MODS};g.MODS.extend(x for x in DATA['mods'] if x['id'] not in known)
ROUTES={(x['profile'],x['class']):x for x in json.load(open(ROOT/'dev09_routes.json'))}
CANDS={'Pathfinder':('Ranger','venom_bow',{'29074','41619','61991','24868'}),'Assassin':('Shadow','venom_assassin',{'22050','12799'}),'Amazon':('Huntress','venom_bow',v.CANDIDATES['Amazon'][1])}
def asc(name,must,score=lambda p:0):
    ps=[p for p in v.ASC[name]['plans'] if p['points']==8 and must<=set(p['notable_ids'])]
    return max(ps,key=score)
def support_groups(n):
    return {'gas':b.group('Gas Arrow',['GasArrowPlayer'],['Deadly Poison II','Swift Affliction II','Efficiency II','Chaos Attunement','Chaos Mastery'][:n]),
            'toxic':b.group('Toxic Growth',['ToxicGrowthPlayer'],['Efficiency II','Brutality II','Chaos Attunement','Rapid Attacks II','Chaos Mastery'][:n]),
            'burst':b.group('Poisonburst Arrow',['PoisonBurstArrowPlayer'],['Deadly Poison II','Swift Affliction II','Efficiency II','Escalating Poison','Chaos Attunement'][:n])}
IDS={'gas':'GasArrowPlayer','toxic':'ToxicGrowthPlayer','burst':'PoisonBurstArrowPlayer'}
@lru_cache(None)
def cfg(name,st):
    s=next(x for x in g.STAGES if x['name']==st);n=3+g.STAGES.index(s);cl,pr,must=CANDS[name]
    r=ROUTES[(pr,cl)]['stages'][str(s['level']+23)]
    a=asc(name,must,lambda x:rt.extra([v for i in x['ids'] for v in t.NS[i]['stats']])['mag'])
    start,nodes,G=t.class_tree(cl);assert t.validate(G,start,r['node_ids'])
    texts=[x for i in r['node_ids'] for x in nodes[i]['stats']]+[x for i in a['ids'] for x in t.NS[i]['stats']]
    z=g.stats(texts);extra=rt.extra(texts);f=collections.Counter()
    for i in r['node_ids']:f.update(rt.score(nodes[i],rt.PROFILES[pr]))
    for i in a['ids']:f.update(rt.score(t.NS[i],rt.PROFILES[pr]))
    # Use same existing rare budget; fix specific eligibility using ordinary pool.
    it={k:copy.deepcopy(x) for k,x in v.LOADS[st]['items'].items() if k!='Weapon'}
    for sl,x in list(it.items()):
        # Pure Dexterity gear prevents wasting limited generic nodes on hybrid armor Strength.
        if sl in ('Body Armour','Helmet','Gloves','Boots'):
            pool=[base for base in g.B.values() if base['type']==sl and 'dex_armour' in base['tags'] and 'runeforged' not in base['tags'] and base['req'].get('level',0)<=min(s['level'],s['ilvl'])]
            if pool:
                base=max(pool,key=lambda a:a['armour'].get('Evasion',0))
                y=g.item(base['name'],s)
                y['mods']=[mod for mod in x['mods'] if g.eligible(mod,m.ordinary_base(base))]
                it[sl]=x=y
                m.ordinary_add(x,'LocalEvasionRatingPercent',s)
        x['mods']=[a for a in x['mods'] if g.eligible(a,m.ordinary_base(g.B[x['base']]))]
        # Allocate two off-resistance suffixes to dex/str so early hybrids are wearable.
        if sl in ('Body Armour','Gloves','Boots') and st!='endgame':
            attr='Dexterity'
            if not m.ordinary_add(x,attr,s):
                old=next((a for a in x['mods'] if a['type']=='Suffix' and not any('Resistance' in q or 'Movement Speed' in q for q in a['rolls'])),None)
                if old:
                    x['mods'].remove(old)
                    if not m.ordinary_add(x,attr,s):x['mods'].append(old)
        else:m.ordinary_add(x,'Dexterity',s)
    gs=g.nonweapon_stat(it);generic=[i for i in r['node_ids'] if nodes[i]['attribute']]
    groups=support_groups(n)
    req=d.support_req(list(groups.values()))
    # Exact per-component increases, not global weighted features.
    inc={}
    for k in ('physical','chaos'):
        for ar in (False,True):
            inc[k,ar]=sum(int(match[1]) for line in texts if (match:=re.fullmatch(r'(\d+)% increased (.*?)damage(?: with (?:hits|attacks|bows|bow))?',t.plain(line))) and set(match[2].split())<=({k,'attack','projectile'}|({'area'} if ar else set())))
    return s,cl,r,a,texts,z,extra,f,it,gs,generic,groups,req,inc
@lru_cache(None)
def bow_options(st):
    s=next(x for x in g.STAGES if x['name']==st)
    # Endgame physically strong bows, plus chaos implicit where present; no runeforged.
    bases=[x for x in DATA['bases'] if x['type']=='Bow' and 'runeforged' not in x['tags'] and 'Runeforged' not in x['name'] and x['req'].get('level',0)<=min(s['level'],s['ilvl'])]
    bases=sorted(bases,key=lambda x:(x['weapon']['PhysicalMin']+x['weapon']['PhysicalMax'])*x['weapon']['AttackRateBase']+.5*(x['weapon'].get('ChaosMin',0)+x['weapon'].get('ChaosMax',0)),reverse=True)[:5]
    pre=('LocalPhysicalDamage','LocalPhysicalDamagePercent','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalAccuracyRating')
    suf=('GlobalIncreaseProjectileSkillGemLevelWeapon','LocalIncreasedAttackSpeed','DamagingAilmentEffect','LocalCriticalStrikeChance','LocalCriticalStrikeMultiplier','ManaLeechLocalPermyriad','ManaGainedFromEnemyDeath')
    choices=[]
    for base in bases:
        p=[g.pick(m.ordinary_base(base),x,s['roll_cap']) for x in pre];u=[g.pick(m.ordinary_base(base),x,s['roll_cap']) for x in suf]
        for k in range(max(1,s['mod_cap']-3),min(3,s['mod_cap'])+1):
            for a,c in itertools.product(itertools.combinations([x for x in p if x],k),itertools.combinations([x for x in u if x],s['mod_cap']-k)):
                w=m.makeitem(base['name'],s,a+c)
                choices.append(w)
    return choices
def derive(name,st,w,quiver_premium=False):
    s,cl,r,a,texts,z,ex,f,it,gs,generic,groups,req0,inc=cfg(name,st)
    qu=g.item('Broadhead Quiver',s)
    if quiver_premium:
        for x in ('DamageWithBowSkills','PhysicalDamage','GlobalIncreaseProjectileSkillGemLevel'):m.ordinary_add(qu,x,s)
    qz=g.stats(g.lines(qu));wx=g.stats(g.lines(w));arm=gs+qz
    req=dict(req0)
    for k,j in zip(v.ATTR,('str','dex','int')):
        req[k]=max(req.get(k,0),*(x['requirements'].get(j,0) for x in [*it.values(),w,qu]))
    req['dexterity']=max(req['dexterity'],(126,147,157)[g.STAGES.index(s)])
    base=next(x['base'] for x in t.META['classes'] if x['name']==cl)
    attrs={k:base[i]+z[k]+arm[k]+wx[k] for i,k in enumerate(v.ATTR)}
    n=len(generic);alloc={}
    for k in v.ATTR:
        need=min(n,max(0,math.ceil((req[k]-attrs[k])/5)));attrs[k]+=need*5;alloc[k]=need;n-=need
    if any(attrs[k]<req[k] for k in v.ATTR):return None
    attrs['dexterity']+=5*n;alloc['dexterity']+=n
    res={k:arm[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    if min(res[k] for k in ('fire','cold','lightning'))<75:return None
    bw=g.B[w['base']]['weapon'];ww=g.weapon_stats(w,arm,'crossbow')
    # Amazon weapon physical accuracy bonus is intentionally omitted: model only common features.
    if name=='Amazon':ww['physical_mean']+=.25*wx['flat_accuracy_rating']
    chaos=(bw.get('ChaosMin',0)+bw.get('ChaosMax',0))/2+wx['added_chaos']+arm['added_chaos']
    mana=(30+4*s['level']+attrs['intelligence']*2+arm['flat_mana']+z['flat_mana'])*(1+(arm['inc_mana']+z['inc_mana'])/100)
    regen=mana*.04*(1+(arm['inc_mana_regeneration_rate']+z['inc_mana_regeneration_rate'])/100)
    mag=ex['mag']+sum(g.num(t.plain(x)) for x in g.lines(w) if 'increased magnitude of damaging ailments' in t.plain(x))
    return {'name':name,'stage':st,'gem':int(s['gem']+ww['levels']+arm['projectile_levels']),'groups':groups,'asc':a,'passive_ids':r['node_ids'],'allocation_ids':r['allocation_ids'],'attribute_choices':alloc,'attrs':attrs,'requirements':req,'res':res,'gear':it,'bow':w,'quiver':qu,'premium_quiver':quiver_premium,'weapon_stats':ww,'accuracy':attrs['dexterity']*6+s['level']*6+arm['flat_accuracy_rating']+z['flat_accuracy_rating']+wx['flat_accuracy_rating'],'crit_inc':f['crit']+arm['inc_critical_hit_chance'],'crit_bonus_inc':f['crit_bonus']+arm['inc_critical_damage_bonus'],'base_crit_bonus':ww['base_crit_bonus']+arm['base_crit_bonus'],'speed_inc':f['speed']+arm['inc_attack_speed'],'inc':{str(k):a for k,a in inc.items()},'bow_damage_inc':sum(g.num(t.plain(x)) for x in g.lines(qu) if 'increased damage with bow skills' in t.plain(x)),'chaos':chaos,'mag':mag,'duration':ex['duration'],'skill_duration':ex['skill_duration'],'stacks':int(ex['stacks'])+1,'mana':mana,'regen':regen,'mana_eff':z['inc_mana_cost_efficiency'],'life':(16+12*s['level']+2*attrs['strength']+arm['flat_life']+z['flat_life'])*(1+(arm['inc_life']+z['inc_life'])/100),'evasion':(7+arm['gear_evasion_rating']+arm['flat_evasion_rating']+z['flat_evasion_rating'])*(1+(arm['inc_evasion_rating']+z['inc_evasion_rating'])/100),'es':(arm['gear_energy_shield']+arm['flat_energy_shield']+z['flat_energy_shield'])*(1+(arm['inc_energy_shield']+z['inc_energy_shield'])/100)}
@lru_cache(None)
def mode(skill,md,lev):return b.statrow(IDS[skill],md,lev)
def getskill(q,k):
    ns={a['name'] for a in q['groups'][k]['supports']};l=q['gem']+int('Chaos Mastery' in ns);md=mode(k,1,l)
    hit,crit,bonus=v.hit_crit(q,1800)
    coef=md['fields']['baseMultiplier']
    def parts(idx):
        r=mode(k,idx,l);f=r['fields']['baseMultiplier'];ar=bool(r['stats'].get('is_area_damage'))
        p=q['weapon_stats']['physical_mean'];c=q['chaos']
        total=p+c
        if 'Brutality II' in ns:p+=.3*total
        if 'Chaos Attunement' in ns:c+=.2*total
        inc=lambda x:1+(q['inc'][str((x,ar))]+q['bow_damage_inc'])/100
        return p*f*inc('physical'),c*f*inc('chaos')
    p0,c0=parts(1);p,c=parts(2)
    # Poison base from pre-mitigation hit-equivalent, not hit-only modifier; non-crit gas baseline.
    mag=.2*(1+q['mag']/100)*(2 if 'Deadly Poison II' in ns else 1)*(1.3 if 'Swift Affliction II' in ns else 1)
    faster=1.3 if q['name']=='Assassin' else 1
    dur=(1+q['duration']/100)*(.9 if 'Swift Affliction II' in ns else 1)*(.8 if 'Escalating Poison' in ns else 1)/faster
    if q['name']=='Pathfinder':dur*=.5
    # Gas applies while standing in cloud; gas duration scales with skill duration instead.
    cloud=4*(1+q['skill_duration']/100)*(.9 if 'Swift Affliction II' in ns else 1)
    physical_mult=.75;chaos_mult=.7
    if q['name']=='Assassin' and not q.get('ordinary_targets'):p0*=1.15;c0*=1.15;p*=1.15;c*=1.15
    direct=hit*(1+crit*bonus)*(p0*physical_mult+c0*chaos_mult)*(.7 if 'Deadly Poison II' in ns else 1)
    explosion=hit*(1+crit*bonus)*(p*physical_mult+c*chaos_mult)*(.7 if 'Deadly Poison II' in ns else 1)
    base_poison=mag*(p+c)*chaos_mult*faster
    speed=q['weapon_stats']['aps']*(1+(q['speed_inc']+(20 if 'Rapid Attacks II' in ns else 0))/100)
    cost=md['fields']['cost']['Mana']*math.prod(1+x['manaMultiplier']/100 for x in q['groups'][k]['supports'])/(1+q['mana_eff']/100)*(.6 if 'Efficiency II' in ns else 1)
    field=mode(k,2,l)['stats']
    return {'level':l,'speed':speed,'cost':cost,'direct':direct,'poison':base_poison,'crit':crit,'crit_bonus':bonus,'hit':hit,'explosion':explosion,'duration':4*dur*(1+q['skill_duration']/100 if k=='burst' else 1),'cloud':cloud,'extra_stack':int('Escalating Poison' in ns),'pustule_threshold':field.get('toxic_pustule_poison_damage_taken_for_max_damage_and_area_bonus',0),'pustule_rate':field.get('toxic_pustule_duration_expires_1%_faster_per_x_poison_millidamage_taken',0)/1000}
def build_skills(q):return {k:getskill(q,k) for k in IDS}
def sim(q,rotation='growth',seconds=30,overlap=2,plant_coverage=.5,boss_coverage=.8,seed=1,dt=.05,skill_data=None):
    rng=random.Random(seed);d1=skill_data or build_skills(q);gas=d1['gas'];toxic=d1['toxic'];burst=d1['burst']
    time=0.;next_cast=0.;gas_t=-1.;mana=q['mana'];damage=0.;hit_damage=0.;poison_damage=0.;regular=[];necro=[];plants=[];casts=collections.Counter();nexpl=0;full=0;gas_time=0.;cap0=q['stacks']*(2 if q['name']=='Pathfinder' else 1);last=0.
    # Each plant may receive gas, then grows based on actual damage taken. No free 4x on spawn.
    def add_poison(p,base,mult=1,hit=True):
        if q['name']=='Assassin' and regular:return
        if not hit:return
        regular.append((time+p['duration'],p['poison']*mult,p['extra_stack']))
    for i in range(math.ceil(seconds/dt)):
        time=i*dt
        if time>=seconds:break
        mana=min(q['mana'],mana+q['regen']*dt)
        fresh=[]
        for exp,p,e in regular:
            if exp<=time:
                if q['name']=='Assassin' and rng.random()<.5:necro.append((time+16,p))
            else:fresh.append((exp,p,e))
        regular=fresh;necro=[x for x in necro if x[0]>time]
        # One cloud; placement refreshes when needed. Normal stacks selected strongest.
        active_gas=time<gas_t
        if active_gas:gas_time+=dt
        cap=(1 if q['name']=='Assassin' else cap0+max([e for _,p,e in regular]+[0])*(2 if q['name']=='Pathfinder' else 1))
        poison=sum(sorted((p for _,p,e in regular),reverse=True)[:cap])+sum(p for exp,p in necro)+(gas['poison']*boss_coverage if active_gas else 0)
        poison_damage+=poison*dt
        alive=[]
        for stored,elapsed in plants:
            stored+=gas['poison']*plant_coverage*dt if active_gas else 0
            elapsed+=dt*(1+.01*stored/max(.001,toxic['pustule_rate']))
            if elapsed>=15*(1+q['skill_duration']/100):
                mult=1+3*min(1,stored/max(1,toxic['pustule_threshold']))
                full+=mult>=3.999; nexpl+=1
                # One of explicitly selected overlapping pustules (not 4 guaranteed). Expected hit damage.
                if rng.random()<min(1,overlap/4)*boss_coverage:
                    hit_damage+=toxic['explosion']*mult
                    crit=(1+toxic['crit_bonus']) if rng.random()<toxic['crit'] else 1
                    add_poison(toxic,toxic['poison'],mult*crit,hit=rng.random()<toxic['hit'])
            else:alive.append((stored,elapsed))
        plants=alive
        if time+1e-8>=next_cast:
            # Gas is a non-hit poison baseline, no crit/accuracy applied to poison; one cloud.
            k='gas' if gas_t<=time+(1/gas['speed']+.05) and rotation!='burstonly' else ('burst' if rotation in ('burst','burstonly') else 'toxic' if len(plants)<=8 else 'burst')
            a=d1[k]
            if mana+1e-8>=a['cost']:
                mana-=a['cost'];next_cast=time+1/a['speed'];casts[k]+=1
                # Impact approximated at cast start; action interval still consumes time. No projectile travel.
                if k=='gas':gas_t=time+gas['cloud'];hit_damage+=gas['direct']*boss_coverage
                elif k=='toxic':
                    plants.extend([(0.,0.)]*4);plants=plants[-12:]
                else:
                    hit_damage+=burst['direct']*boss_coverage
                    if rng.random()<burst['hit']*boss_coverage:
                        crit=1+burst['crit_bonus'] if rng.random()<burst['crit'] else 1
                        add_poison(burst,burst['poison'],crit)
    return {'dps':(hit_damage+poison_damage)/seconds,'hits_dps':hit_damage/seconds,'poison_dps':poison_damage/seconds,'casts':dict(casts),'explosions':nexpl,'fully_charged':full,'gas_uptime':gas_time/seconds,'mana_left':mana}
def avg(q,rotation,**kw):
    d1=build_skills(q);x=[sim(q,rotation,seed=i+43,skill_data=d1,**kw) for i in range(12)]
    return {k:sum(r[k] for r in x)/len(x) for k in ('dps','hits_dps','poison_dps','explosions','fully_charged','gas_uptime','mana_left')}
def main():
    out=[];counts=collections.Counter()
    for st in ('entry','maps','endgame'):
      for name in CANDS:
       opts=[]
       for w in bow_options(st):
        q=derive(name,st,w)
        if not q:continue
        counts[st,name]+=1
        data=build_skills(q);gas=data['gas'];toxic=data['toxic'];bu=data['burst']
        # Rank multiple lanes before expensive simulations.
        proxy=gas['poison']+max(2*toxic['explosion']*4*toxic['speed'],bu['poison']*min(4,bu['speed']*bu['duration']))
        resource=q['regen']/max(1,toxic['cost']*toxic['speed'])
        opts.append((proxy*min(1,resource+.1),proxy,q))
       best={}
       shortlist={json.dumps(q['bow'],sort_keys=True):q for idx in (0,1) for row in sorted(opts,key=lambda x:x[idx],reverse=True)[:8] for q in [row[-1]]}
       for q in shortlist.values():
        for rot in ('burst','growth','burstonly'):
            x=avg(q,rot,seconds=20,overlap=2,plant_coverage=.5,boss_coverage=.8)
            if rot not in best or x['dps']>best[rot][0]['dps']:best[rot]=(x,q)
       for rot,(x,q) in best.items():
        premium=derive(name,st,q['bow'],True)
        sens=[{'overlap':ov,'plant_coverage':pc,'boss_coverage':bc,'seconds':sec,**avg(q,rot,overlap=ov,plant_coverage=pc,boss_coverage=bc,seconds=sec)} for ov,pc,bc,sec in itertools.product((1,2,4) if rot=='growth' else (1,),(.25,.5,1) if rot=='growth' else (.5,),(.5,.8,1),(8,60))]
        # Clear proxy: 3 enemies in one cloud, same one effective poison on each.
        # Approximate three poisoned targets; count the direct hit only once.
        # Not a measured clear speed or the same metric as long-duration multi-target DPS.
        clr=avg({**q,'ordinary_targets':True},'burst',seconds=3,boss_coverage=1)
        clear=3*clr['poison_dps']+clr['hits_dps']
        row={'name':name,'stage':st,'rotation':rot,'character':q,'baseline':x,'clear_three_3s':clear,'sensitivity':sens,'premium_quiver':avg(premium,rot,seconds=20) if premium else None,'screened':counts[st,name],'shortlisted':len(shortlist)}
        out.append(row);print(name,st,rot,round(x['dps']),round(clear),counts[st,name],flush=True)
    (ROOT/'comparison_poison_DEV0.9.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
