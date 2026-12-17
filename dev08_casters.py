"""DEV0.8: rare caster gear, crit/energy bounds, infusion/resource cycles.
Conditional PoB data screening; not engine DPS or a measured rotation."""
import json,re,math,itertools,collections,copy,random
from pathlib import Path
from functools import lru_cache
import gear_model as g, tree_plan as t, crossclass as cc, build_configs as b, dev06_compare as v, dev05_mechanics as d
import mode_math as mm, dev08_routes
ROOT=Path(__file__).parent
DATA=json.loads((ROOT/'caster_gear_data.json').read_text())
g.B.update({x['name']:x for x in DATA['bases']})
known={x['id'] for x in g.MODS};g.MODS.extend(x for x in DATA['mods'] if x['id'] not in known)
ROUTES={(x['profile'],x['class']):x for x in json.loads((ROOT/'caster_routes.json').read_text())}
ASCSETS={
 'Stormweaver':('Sorceress',{'2857','8867','42522','49189'}),
 'Invoker':('Monk',{'7621','63713','8143','63236'}),
 'Oracle':('Druid',{'34313','55135','37782','4197'}),
 'Lich':('Witch',{'33570','28431','23352','59'}),
}
TYPE=('physical','fire','cold','lightning','chaos')
SK={'arc':'ArcPlayer','spark':'SparkPlayer','comet':'CometPlayer','orb':'OrbOfStormsPlayer','frost':'FrostBombPlayer','conduit':'LightningConduitPlayer','bone':'BonestormPlayer','fireball':'FireballPlayer','living':'LivingBombPlayer'}
TAGS={k:next(x['types'] for x in b.IX['skills'] if x['id']==s) for k,s in SK.items()}
ELE={'fire','cold','lightning'}
def asc(name):
    cl,ids=ASCSETS[name];return next(x for x in v.ASC[name]['plans'] if x['points']==8 and set(x['notable_ids'])==ids)
def line_stats(lines):
    z=g.stats(lines);z['more_spell']=0
    for raw in lines:
        s=t.plain(raw).strip();n=g.num(s)
        if re.fullmatch(r'\d+% more spell damage',s):z['more_spell']+=n
        for k,r in [('crit','(?:increased|reduced) critical hit chance(?: for spells)?'),('crit_bonus','increased critical (?:spell damage|damage) bonus'),('cast','increased cast speed'),('level_all','to level of all spell skills')]:
            if re.fullmatch(r'[+]?\d+%? '+r,s):z[k]+=n*(-1 if 'reduced' in s else 1)
        for k in TYPE:
            if re.fullmatch(r'\+\d+ to level of all '+k+r' spell skills',s):z['level_'+k]+=n
            if re.fullmatch(r'gain \d+% of damage as extra '+k+r' damage',s):z['gain_'+k]+=n
        if re.fullmatch(r'meta skills gain \d+% increased energy',s):z['energy_inc']+=n
    return z
def select_base(slot,s):
    bs=[x for x in g.B.values() if x['type']==slot and 'int_armour' in x['tags'] and 'runeforged' not in x['tags'] and x['req'].get('level',0)<=min(s['level'],s['ilvl'])]
    return max(bs,key=lambda x:(x['armour'].get('EnergyShield',0),-x['req'].get('level',0)))['name']
def ordinary_base(base):
    return {**base,'tags':[k for k in base['tags'] if k not in ('genesis_tree_caster','genesis_tree_minion')]}
def ordinary_add(it,group,stage,cap=None):
    if any(m['group']==group for m in it['mods']):return False
    m=g.pick(ordinary_base(g.B[it['base']]),group,min(stage['ilvl'],cap if cap is not None else stage['roll_cap']))
    if not m or len(it['mods'])>=stage['mod_cap'] or sum(q['type']==m['type'] for q in it['mods'])>=3:return False
    it['mods'].append({**m,'rolls':[g.roll(s) for s in m['stats']]});return True
@lru_cache(None)
def armour(stage_name):
    s=next(x for x in g.STAGES if x['name']==stage_name);tier=g.STAGES.index(s)
    it={sl:g.item(select_base(sl,s),s) for sl in ('Body Armour','Helmet','Gloves','Boots')}
    for sl,n in [('Ring 1','Ruby Ring'),('Ring 2','Sapphire Ring'),('Belt','Fine Belt'),('Amulet','Pearlescent Amulet')]:it[sl]=g.item(n,s)
    for sl,x in it.items():
        ordinary_add(x,'IncreasedLife',s)
        if sl=='Boots':ordinary_add(x,'MovementVelocity',s,s['ilvl'])
        elif sl in ('Body Armour','Helmet','Gloves'):ordinary_add(x,'LocalEnergyShieldPercent',s)
        else:ordinary_add(x,'IncreasedMana',s)
    # First ensure resistances on all pieces. Do not rely on a particular starting class.
    for _ in range(24):
        z=g.nonweapon_stat(it);k=max(('fire','cold','lightning'),key=lambda k: (120,135,145)[tier]-z[k+'_res'])
        if z[k+'_res']>=(120,135,145)[tier]:break
        success=False
        for sl in ('Body Armour','Helmet','Gloves','Boots','Ring 1','Ring 2','Belt','Amulet'):
            if ordinary_add(it[sl],k.title()+'Resistance',s):success=True;break
        if not success:break
    for sl,groups in [('Amulet',('GlobalIncreaseSpellSkillGemLevel','BaseSpirit','Intelligence','ManaRegeneration')),('Ring 1',('ManaRegeneration','Intelligence','ChaosResistance')),('Ring 2',('ManaRegeneration','Intelligence','ChaosResistance')),('Belt',('ManaRegeneration','ChaosResistance','Intelligence')),('Body Armour',('LocalIncreasedEnergyShieldAndBase','BaseSpirit','ChaosResistance')),('Helmet',('LocalIncreasedEnergyShieldAndBase','ChaosResistance','Intelligence')),('Gloves',('LocalIncreasedEnergyShieldAndBase','ChaosResistance','Intelligence')),('Boots',('LocalEnergyShieldPercent','ChaosResistance','Intelligence'))]:
        for group in groups:ordinary_add(it[sl],group,s)
    return it
def bestmod(base,grp,stage,typ):
    a=[m for m in g.MODS if m['group']==grp and m['type']==typ and m['level']<=stage['roll_cap'] and g.eligible(m,ordinary_base(base))]
    return max(a,key=lambda m:(m['level'],m['id'])) if a else None
def makeitem(n,s,mods):
    x=g.item(n,s);x['mods']=[dict(m,rolls=[g.roll(z) for z in m['stats']]) for m in mods];return x
def wstat(items):
    result=collections.Counter()
    for x in items:result.update(line_stats(g.lines(x)))
    return result
def weapon_options(stage,type_,kind,cap):
    # No special base, granted spell or dual elemental level prefix assumed.
    base={'staff':'Chiming Staff','wand':'Critical Wand','focus':select_base('Focus',stage)}[type_]
    bs=g.B[base]
    more={'staff':'StaffMoreSpellDamage','wand':'WandMoreSpellDamage','focus':'FocusMoreSpellDamage'}[type_]
    lvl='GlobalIncreaseSpellSkillGemLevelWeapon'
    pre=[more,lvl,'IncreasedMana']
    if type_!='focus':
        pre += [more+'ManaHybrid','GlobalIncrease'+kind.title()+'SpellSkillGemLevelWeapon']
        if kind!='physical':pre+=['DamageGainedAs'+kind.title()]
    suf=['IncreasedCastSpeed','SpellCriticalStrikeChance','SpellCriticalStrikeMultiplier','ManaRegeneration','Intelligence']
    if type_=='focus':suf+=['AllResistances','ChaosResistance'];pre+=['LocalEnergyShield','LocalEnergyShieldPercent']
    ps=[m for p in pre if (m:=bestmod(bs,p,stage,'Prefix'))];ss=[m for p in suf if (m:=bestmod(bs,p,stage,'Suffix'))]
    options=[]
    for a in range(max(1,cap-3),min(3,cap)+1):
        for p in itertools.combinations(ps,a):
            if sum('SpellSkillGemLevel' in x['group'] for x in p)>1:continue
            for su in itertools.combinations(ss,cap-a):
                yield makeitem(base,stage,(*p,*su))
@lru_cache(None)
def weapons(stage_name,kind):
    s=next(x for x in g.STAGES if x['name']==stage_name);cap=s['mod_cap'];out=[]
    for it in weapon_options(s,'staff',kind,cap):out.append(('staff',[it]))
    # Equal total explicit affix count, not equal trade price; two bases vs one.
    for split in range(2,cap-1):
        for wand in weapon_options(s,'wand',kind,split):
            for foc in weapon_options(s,'focus',kind,cap-split):out.append(('wand+focus',[wand,foc]))
    return out
@lru_cache(None)
def cfg(name,st,profile):
    s=next(x for x in g.STAGES if x['name']==st);cl,_=ASCSETS[name]
    r=ROUTES[(profile,cl)]['stages'][str(s['level']+23)]
    start,ns,graph=t.class_tree(cl);assert t.validate(graph,start,r['node_ids'])
    a=asc(name);rt,ag,_,_=cc.asc_graph(v.ASC[name]['id']);assert t.validate(ag,rt,a['ids'])
    texts=[txt for i in r['node_ids'] for txt in ns[i]['stats']]+[txt for i in a['ids'] for txt in t.NS[i]['stats']]
    tree=line_stats(texts);fs=collections.Counter()
    for i in r['node_ids']:fs.update(cc.score_features(ns[i],cc.PROFILES[profile]))
    for i in a['ids']:fs.update(cc.score_features(t.NS[i],cc.PROFILES[profile]))
    items=armour(st);gs=g.nonweapon_stat(items);extra=line_stats([s for it in items.values() for s in g.lines(it)])
    z=gs.copy();z.update({k:extra[k] for k in ['crit','crit_bonus','cast','level_all','more_spell','energy_inc']})
    damage={}
    for k,ar,pr in itertools.product(TYPE,(False,True),(False,True)):
        allowed={k,'spell'}|({'elemental'} if k in ELE else set())|({'area'} if ar else set())|({'projectile'} if pr else set())
        val=0
        for raw in texts:
            m=re.fullmatch(r'(\d+)% increased (.*?)damage(?: with (?:hits|spells|staff|staves))?',t.plain(raw))
            if m and set(m[2].split())<=allowed:val+=int(m[1])
            elif k=='physical' and re.fullmatch(r'\d+% increased spell physical damage',t.plain(raw)):val+=g.num(t.plain(raw))
        damage[str((k,ar,pr))]=val
    pen=dict.fromkeys(TYPE,0)
    for raw in texts:
        m=re.fullmatch(r'damage penetrates (\d+)% (fire|cold|lightning|elemental) resistances?',t.plain(raw))
        if m:
            for k in ELE:
                if m[2] in (k,'elemental'):pen[k]+=int(m[1])
    return s,cl,r,a,texts,tree,fs,items,z,damage,pen,[i for i in r['node_ids'] if ns[i]['attribute']]
def derive(name,st,profile,form,items,gear_override=None):
    s,cl,r,a,texts,z,f,gear,gs,inc,pen,generic=cfg(name,st,profile);w=wstat(items)
    if gear_override is not None:
        gear=gear_override;gs=g.nonweapon_stat(gear)
        extra=line_stats([s for it in gear.values() for s in g.lines(it)])
        gs.update({k:extra[k] for k in ['crit','crit_bonus','cast','level_all','more_spell','energy_inc']})
    attrs={k:base+z[k]+gs[k]+w[k] for k,base in zip(v.ATTR,next(x['base'] for x in t.META['classes'] if x['name']==cl))}
    req={k:max((q['requirements'].get(short,0) for q in list(gear.values())+items),default=0) for k,short in zip(v.ATTR,('str','dex','int'))}
    req['intelligence']=max(req['intelligence'],(126,147,157)[g.STAGES.index(s)])
    # Support gems checked separately in group setup. Most are Int-only; reserve 10 Str, Dex.
    req['strength']=max(req['strength'],15);req['dexterity']=max(req['dexterity'],10)
    n=len(generic);alloc={}
    for k in v.ATTR:
        need=min(n,max(0,math.ceil((req[k]-attrs[k])/5)));attrs[k]+=need*5;alloc[k]=need;n-=need
    if any(attrs[k]<req[k] for k in req):return
    attrs['intelligence']+=5*n;alloc['intelligence']+=n
    mana=(30+4*s['level']+2*attrs['intelligence']+z['flat_mana']+gs['flat_mana']+w['flat_mana'])*(1+(5+z['inc_mana']+gs['inc_mana']+w['inc_mana'])/100)
    life=(16+12*s['level']+2*attrs['strength']+20+z['flat_life']+gs['flat_life'])*(1+(5+z['inc_life']+gs['inc_life'])/100)
    regen=.04*mana*(1+(25+z['inc_mana_regeneration_rate']+gs['inc_mana_regeneration_rate']+w['inc_mana_regeneration_rate'])/100)
    if name=='Stormweaver':regen*=1.2
    if name=='Lich':regen=.06*life*(1+(z['inc_mana_regeneration_rate']+gs['inc_mana_regeneration_rate']+w['inc_mana_regeneration_rate'])/100)
    focus_es=0
    for it in items:
        if g.B[it['base']]['type']=='Focus':
            q=g.stats(g.lines(it));focus_es=(g.B[it['base']]['armour'].get('EnergyShield',0)+q['flat_energy_shield'])*(1+q['inc_energy_shield']/100)
    es=(gs['gear_energy_shield']+gs['flat_energy_shield']+z['flat_energy_shield']+focus_es)*(1+(30+z['inc_energy_shield']+gs['inc_energy_shield'])/100)
    spirit=100+gs['flat_spirit']+w['flat_spirit']
    body=g.nonweapon_stat({'Body Armour':gear['Body Armour']})
    if name=='Invoker':spirit=100+int(body['gear_energy_shield']/8)+int(body['gear_evasion_rating']/20)
    res={k:gs[k+'_res']+w[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    return {'name':name,'stage':st,'profile':profile,'weapon_form':form,'weapons':items,'passive_ids':r['node_ids'],'ascendancy':a,'attribute_choices':dict(zip(generic,[k for k in v.ATTR for _ in range(alloc[k])])),'attrs':attrs,'requirements':req,'life':life,'es':es,'mana':mana,'regen':regen,'res':res,'spirit':spirit,'gem':s['gem'],'wstats':dict(w),'gearstats':dict(gs),'tree_stats':dict(z),'tree_features':dict(f),'damage_inc':inc,'pen':pen,
        'crit_inc':f['crit']+gs['crit']+w['crit'],'crit_bonus_inc':f['crit_bonus']+gs['crit_bonus']+w['crit_bonus'],'cast_inc':f['speed']+gs['cast']+w['cast']+(15 if name=='Stormweaver' else 0),'energy_inc':z['energy_inc'],'mana_eff':z['inc_mana_cost_efficiency']}
@lru_cache(None)
def group(st,skill,variant):
    n=3+('entry','maps','endgame').index(st)
    if skill=='bone':
        supports=['Rapid Casting II','Efficiency II','Pure Brutality','Heft','Physical Mastery'][:n]
    elif variant=='trigger':
        supports=['Boundless Energy II','Elemental Penetration','Efficiency II','Concentrated Area'][:n-1]
        return b.group('Cast on Critical: Comet',['MetaCastOnCritPlayer',SK['comet']],supports,1,n)
    elif skill in ('spark','arc','orb'):
        supports=['Rapid Casting II','Efficiency II','Elemental Penetration','Lightning Mastery','Considered Casting'][:n]
    elif skill=='comet' and variant=='clear':
        supports=['Efficiency II','Elemental Penetration','Rapid Casting II','Magnified Area II','Elemental Focus'][:n]
    elif skill=='living':
        supports=['Efficiency II','Elemental Penetration','Rapid Casting II','Magnified Area II','Fire Mastery'][:n]
    elif skill=='frost':
        supports=['Efficiency II','Cooldown Recovery II','Magnified Area II','Cold Mastery','Elemental Penetration'][:n]
    else:
        supports=['Efficiency II','Elemental Penetration','Considered Casting','Elemental Focus','Concentrated Area'][:n]
    # Some supports only fit area/elemental skills; preserve structural validation.
    return b.group(skill,[SK[skill]],supports)
@lru_cache(None)
def mode(skill,md,level):return b.statrow(SK[skill],md,level)
def support_names(q):return {x['name'] for x in q['supports']}
def distribution(p,bonus,oracle=False):
    p=max(0,min(1,p))
    if not oracle or p<=0:return [(1-p,1,False),(p,1+bonus,True)]
    # PoB 0.26 CalcOffence: 50% less bonus stacks additively per reroll.
    # First success on roll zero or one keeps full/half bonus; later rolls keep no bonus.
    return [(p,1+bonus,True),(p*(1-p),1+bonus*.5,True),((1-p)**2,1,True)]
def hit(q,skill,md=1,variant='',arch=False,res=50,exposure=0,shock=0,infused_arc=False,weapon_more_mode='sum'):
    grp=group({3:'entry',4:'maps',5:'endgame'}[q['slot_plan'][skill]] if skill in q.get('slot_plan',{}) else q['stage'],skill,variant);names=support_names(grp);w=collections.Counter(q['wstats']);gs=collections.Counter(q['gearstats'])
    native={'spark':'lightning','arc':'lightning','conduit':'lightning','orb':'lightning','comet':'cold','frost':'cold','fireball':'fire','living':'fire','bone':'physical'}[skill]
    lev=int(q.get('gem_plan',{}).get(skill,q['gem'])+w['level_all']+gs['level_all']+w['level_'+native]+(1 if native.title()+' Mastery' in names else 0))
    ev=mode(skill,md,lev);stats=ev['stats'];fields=ev['fields'];_,parts=mm.spell_hit(stats)
    xs={k:sum(parts.get(k,(0,0)))/2 for k in TYPE};total=sum(xs.values())
    if skill=='bone' and 'Heft' in names:xs['physical']+=parts['physical'][1]*.3/2;total=sum(xs.values())
    gain={k:w['gain_'+k] for k in TYPE}
    if q['name']=='Invoker':gain['lightning']+=15
    if arch and skill!='bone':gain['lightning']+=(4*math.floor(q['mana']/100) if q.get('archmage_floor') else q['mana']*.04)
    for k in TYPE:xs[k]+=total*gain[k]/100
    if 'Pure Brutality' in names:
        for k in TYPE[1:]:xs[k]=0
    area=bool(stats.get('is_area_damage',0));proj=bool(stats.get('base_is_projectile',0))
    # Many raw modes lack explicit flags, so only use explicit area/projectile properties.
    if skill=='bone':proj=(md==1);area=(md==2)
    if skill=='spark':proj=True
    if skill=='arc':proj=True # 1.0 Arc has Projectile and base_is_projectile.
    if skill=='orb':proj=False # its chains do not use projectile damage.
    if skill in ('comet','frost','conduit','fireball','living') and md!=1 or skill in ('comet','frost','conduit','living'):area=True
    spell_more=1+w['more_spell']/100
    crit=min(1,max(0,fields.get('critChance',0)/100*(1+q['crit_inc']/100)))
    bonus=max(0,1+q['crit_bonus_inc']/100)
    dist=distribution(crit,bonus,q['name']=='Oracle')
    out=[]
    for prob,cm,iscrit in dist:
        h=0
        for k,x in xs.items():
            inc=q['damage_inc'][str((k,area,proj))]+gs['inc_'+k+'_damage']
            m=spell_more
            if 'Considered Casting' in names:m*=1.35
            if 'Elemental Focus' in names and k in ELE:m*=1.25
            if 'Concentrated Area' in names and area:m*=1.3
            if 'Pure Brutality' in names and k=='physical':m*=1.3
            if skill=='arc' and infused_arc:m*=2
            if skill=='conduit':m*=1+2*shock
            if variant=='trigger':m*=.8
            if k in ELE:
                # Penetration cannot take a positive resistance below 0. Exposure may.
                res_eff=res-exposure*100
                if iscrit and q['name']=='Invoker' and res_eff>=0:res_eff=0
                rm=1-(res_eff-min(max(res_eff,0),q['pen'][k]+(30 if 'Elemental Penetration' in names else 0)))/100
            elif k=='physical':rm=.75
            else:rm=.7
            h+=x*(1+inc/100)*m*rm*cm*(1+shock)
        out.append((prob,h,iscrit))
    mean=sum(p*h for p,h,c1 in out)
    ct=b.SK[SK[skill]]['castTime']
    if skill=='spark' and md==2:ct+=.5
    rate=(1+(q['cast_inc']+(20 if 'Rapid Casting II' in names else 0))/100)*(.85 if 'Considered Casting' in names else 1)/ct
    cost=fields['cost'].get('Mana',0)
    if arch and skill!='bone':
        per=b.statrow('ArchmagePlayer',l=q['gem'])['stats']['archmage_max_mana_permyriad_to_add_to_non_channelled_spell_mana_cost']/10000
        cost+=q['mana']*per
    # Meta-only Boundless is not a socketed-spell support multiplier.
    mult=math.prod(1+x['manaMultiplier']/100 for x in grp['supports'] if SK[skill] in x['applies_structurally_to'])
    eff=(.6 if 'Efficiency II' in names else 1)/(1+q['mana_eff']/100)
    cost*=mult*eff
    return {'mean':mean,'distribution':out,'crit_roll':crit,'crit_effective':sum(p for p,h,c1 in out if c1),'level':lev,'rate':rate,'cost':cost,'mana_per_s_channel':fields['cost'].get('ManaPerMinute',0)/60*rate*ct*mult*eff,'group':grp,'spell_more':spell_more}
def energy_rate(h,power,threshold,inc,more=1,hits_per_s=1):
    return sum(p*power*min(1,x/threshold) for p,x,crit in h['distribution'] if crit)*(1+inc/100)*more*hits_per_s
def coc(q,h,arch=False,threshold=100000,power=20,hits_per_cast=1,clear_targets=1,res=50,exposure=0,shock=0):
    t1=hit(q,'comet',variant='trigger',arch=arch,res=res,exposure=exposure,shock=shock)
    inc=b.statrow('MetaCastOnCritPlayer',l=q['gem'])['stats']['energy_generated_+%']+q['energy_inc']+45
    more=1.35 if q['name']=='Invoker' else 1
    energy=energy_rate(h,power,threshold,inc,more,h['rate']*hits_per_cast*clear_targets)
    capacity=240 # Comet base cast time 2.4s; no old +1s total cast time.
    # Continuous flow upper bound. No energy from direct triggered skills.
    trigger=energy/capacity
    mana=h['rate']*h['cost']+trigger*t1['cost']
    dps=h['mean']*h['rate']*hits_per_cast*clear_targets+t1['mean']*trigger*clear_targets
    return {'damage':dps,'trigger_rate_upper':trigger,'energy_per_s':energy,'capacity':capacity,'spirit_cost':math.ceil(100/(1.5 if q['name']=='Invoker' else 1)),'mana_s':mana,'sustained':dps*min(1,q['regen']/max(mana,1e-9)),'trigger_hit':t1['mean'],'trigger_cost':t1['cost'],'more_energy':more,'inc_energy':inc}
def mana_bound(raw,mana,q,arch=False):
    return raw*min(1,q['regen']/max(mana,1e-9))
def cycle(q,archetype,arch=False,shock=0,exposure=0,threshold=100000,overlap=1,res=50):
    # Explicit shock/exposure uptime scenarios; no free ailment or infusion.
    if arch and q['spirit']<100:return None
    reserved=100*arch+(math.ceil(100/(1.5 if q['name']=='Invoker' else 1)) if archetype=='spark_coc' else 0)
    if q['spirit']<reserved:return None
    q=dict(q)
    if reserved and q['spirit']>=reserved+20:
        q['regen']+=.02*q['mana']*(1.2 if q['name']=='Stormweaver' else 1)
        q['clarity']=True
    else:q['clarity']=False
    h=lambda sk,md=1,variant='',**kw:hit(q,sk,md,variant,arch,res,exposure,shock,**kw)
    if archetype=='spark_coc':
        cost=math.ceil(100/(1.5 if q['name']=='Invoker' else 1))
        if q['spirit']<cost+100*arch:return None
        a=h('spark');boss=coc(q,a,arch,threshold,20,overlap,1,res,exposure,shock);clear=coc(q,a,arch,threshold/5,1,1,3,res,exposure,shock)
        return {'boss':boss['damage'],'clear_three':clear['damage'],'boss_sustained':boss['sustained'],'clear_sustained':clear['sustained'],'boss_mana_s':boss['mana_s'],'clear_mana_s':clear['mana_s'],'trigger_boss_upper':boss['trigger_rate_upper'],'trigger_clear_upper':clear['trigger_rate_upper'],'energy_boss':boss['energy_per_s'],'spark_hit':a['mean'],'spark_rate':a['rate'],'crit':a['crit_effective'],'skill_level':a['level'],'trigger':boss}
    if archetype=='arc_orb':
        a=h('arc');inf=h('arc',infused_arc=True);orb=h('orb');ninf=2 if q['name']=='Stormweaver' else 1
        # Six manually cast Arc hits/chain casts per cycle; one orb expiration creates one remnant.
        # Stormweaver reappears after 3s; credit second only as a scenario steady state.
        time=6/a['rate']+1/orb['rate']+.2
        mana=(6*a['cost']+orb['cost'])/time
        total=(6-ninf)*a['mean']+ninf*inf['mean']+6*orb['mean']
        boss=total/time;clear=3*total/time
        return {'boss':boss,'clear_three':clear,'boss_sustained':mana_bound(boss,mana,q),'clear_sustained':mana_bound(clear,mana,q),'boss_mana_s':mana,'clear_mana_s':mana,'arc_hit':a['mean'],'infused_arc_hit':inf['mean'],'cycle_s':time,'infusions_per_cycle':ninf,'skill_level':a['level'],'crit':a['crit_effective']}
    if archetype=='conduit':
        a=h('arc');orb=h('orb');l=h('conduit');ninf=2 if q['name']=='Stormweaver' else 1;inf=h('arc',infused_arc=True)
        # 5 arcs, 1 conduit, and one Orb. Additional bolts conditional on actual shock.
        nbolts=min(3,overlap) if shock>0 else 1
        time=5/a['rate']+1/l['rate']+1/orb['rate']+.2
        mana=(5*a['cost']+l['cost']+orb['cost'])/time
        rest=(5-ninf)*a['mean']+ninf*inf['mean']+6*orb['mean']
        boss=(rest+nbolts*l['mean'])/time;clear=(3*rest+(3+(2 if shock>0 else 0))*l['mean'])/time
        return {'boss':boss,'clear_three':clear,'boss_sustained':mana_bound(boss,mana,q),'clear_sustained':mana_bound(clear,mana,q),'boss_mana_s':mana,'clear_mana_s':mana,'conduit_hit':l['mean'],'conduit_bolts':nbolts,'crit':a['crit_effective'],'skill_level':l['level']}
    if archetype=='bone':
        a=h('bone');e=h('bone',2)
        # 20 projectiles max; two per .125s stage is an explicit hypothesis, not a measured channel.
        ch=10/a['rate'];time=ch+.75
        # Boss overlap is count of total projectiles, not damage from all 20 assumed.
        boss=(min(20,overlap)*a['mean'])/time
        # clear: 3 distinct enemies each struck by one projectile and one nearby explosion conditional
        clear=3*(a['mean']+e['mean'])/time
        mana=a['mana_per_s_channel']*ch/time
        return {'boss':boss,'clear_three':clear,'boss_sustained':mana_bound(boss,mana,q),'clear_sustained':mana_bound(clear,mana,q),'boss_mana_s':mana,'clear_mana_s':mana,'channel_s':ch,'shots':20,'hits_boss':overlap,'crit':a['crit_effective'],'skill_level':a['level']}
    if archetype in ('comet','comet_bomb'):
        a=h('comet');boss=a['mean']*a['rate'];mana=a['cost']*a['rate'];time=1/a['rate'];infusions=0
        if archetype=='comet_bomb':
            bomb=h('living');inf=h('comet',2)
            # One bomb must receive >= 2 ailment thresholds in damage to explode.
            # Conservative assume uninfused mean as trigger damage; use n >= 1 ordinary casts
            # then one infused Comet. No extra from bomb's own explosion or recursive infusion.
            n=max(1,math.ceil(2*threshold/max(a['mean'],1)))
            if n/a['rate']<=15:
                time=(n+1)/a['rate']+1/bomb['rate']+.2
                boss=(n*a['mean']+bomb['mean']+inf['mean'])/time
                mana=((n+1)*a['cost']+bomb['cost'])/time;infusions=1
        # Same weapon and tree, separate fast Arc for mapping, plus broad Comet as
        # optional socket swap. Baseline clear = Arc hits 3 distinct targets.
        arc=h('arc');clear=3*arc['mean']*arc['rate'];cm=arc['cost']*arc['rate']
        wide=h('comet',variant='clear')
        return {'boss':boss,'clear_three':clear,'boss_sustained':mana_bound(boss,mana,q),'clear_sustained':mana_bound(clear,cm,q),'boss_mana_s':mana,'clear_mana_s':cm,'crit':a['crit_effective'],'skill_level':a['level'],'arc_hit':arc['mean'],'arc_rate':arc['rate'],'wide_comet_three_raw':3*wide['mean']*wide['rate'],'wide_comet_one_raw':wide['mean']*wide['rate'],'wide_comet_three_sustained':mana_bound(3*wide['mean']*wide['rate'],wide['cost']*wide['rate'],q),'effective_regen':q['regen'],'clarity':q['clarity'],'cycle_s':time,'infusions':infusions}
    if archetype=='fireball':
        a=h('fireball',2);boss=a['mean']*a['rate']*overlap;mana=a['cost']*a['rate'];clear=3*a['mean']*a['rate']
        return {'boss':boss,'clear_three':clear,'boss_sustained':mana_bound(boss,mana,q),'clear_sustained':mana_bound(clear,mana,q),'boss_mana_s':mana,'clear_mana_s':mana,'crit':a['crit_effective'],'skill_level':a['level']}
def proxy(x):return math.sqrt(x['boss_sustained']*x['clear_sustained'])
def main():
    results=[]
    for st in ('entry','maps','endgame'):
      for profile,names,archs,kind in [('elemental_caster',('Stormweaver','Invoker','Oracle'),('spark_coc','arc_orb','conduit','comet','comet_bomb','fireball'),'lightning'),('bone_caster',('Oracle','Lich','Invoker'),('bone',),'physical')]:
        for name in names:
          best={};counts=collections.Counter()
          # Screen all legal affix combinations using cheap stat proxy, retain top 24 per form by
          # level+more/crit/mana/speed tradeoff, separately for typed and universal spell levels.
          shortlist=collections.defaultdict(list)
          allweaps=weapons(st,kind) if kind=='physical' else weapons(st,kind)+weapons(st,'cold')+weapons(st,'fire')
          # Deduplicate exact equipment combinations across elemental pools.
          allweaps=list({json.dumps(x,sort_keys=True):x for x in allweaps}.values())
          for form,items in allweaps:
            q=derive(name,st,profile,form,items)
            if q is None or min(q['res'][k] for k in ELE)<75:continue
            w=collections.Counter(q['wstats'])
            # Score four distinct resource/stat lanes, avoiding a single damage-only cutoff.
            base=(1+w['more_spell']/100)*1.13**(w['level_all']+w['level_'+kind])/1.0
            speed=1+q['cast_inc']/100
            crit=1+.12*(1+q['crit_inc']/100)*(1+q['crit_bonus_inc']/100)
            for lane,pr in [('balanced',base*speed*crit),('resource',base*crit*q['regen']**.5),('trigger',base*speed*crit*(1+q['crit_inc']/100)),('all_levels',(1+w['more_spell']/100)*1.13**w['level_all']*speed*crit),('cold',(1+w['more_spell']/100)*1.13**(w['level_all']+w['level_cold'])*speed*crit),('fire',(1+w['more_spell']/100)*1.13**(w['level_all']+w['level_fire'])*speed*crit)]:
                shortlist[(form,lane)].append((pr,q))
            counts[form]+=1
          seen={}
          for rated in shortlist.values():
            for _,q in sorted(rated,key=lambda a:a[0],reverse=True)[:12]:
                key=json.dumps(q['weapons'],sort_keys=True);seen[key]=q
          for q in seen.values():
            for arch1 in archs:
                for am in (False,True) if arch1!='bone' else (False,):
                    ov=8 if arch1=='bone' else 1
                    x=cycle(q,arch1,am,overlap=ov)
                    if x is None:continue
                    key=(arch1,q['weapon_form'],am)
                    zz=best.get(key)
                    if zz is None or proxy(x)>proxy(zz[1]):best[key]=(q,x)
          for key,(q,x) in best.items():
              arch1,form,am=key;sens=[]
              for shock,exposure,threshold,overlap,res in itertools.product((0,.2,.4) if profile!='bone_caster' else (0,), (0,.3) if profile!='bone_caster' else (0,), (25000,100000,400000) if arch1 in ('spark_coc','comet_bomb') else (100000,), (4,8,16,20) if arch1=='bone' else (1,2) if arch1=='spark_coc' else (1,3) if arch1 in ('conduit','fireball') else (1,), (25,50,75)):
                  xx=cycle(q,arch1,am,shock,exposure,threshold,overlap,res)
                  sens.append({'shock_total':shock,'exposure':exposure,'threshold':threshold,'hits':overlap,'res':res,**{k:xx[k] for k in ('boss','clear_three','boss_sustained','clear_sustained','boss_mana_s','clear_mana_s')},**({'trigger_boss_upper':xx['trigger_boss_upper']} if arch1=='spark_coc' else {})})
              results.append({'stage':st,'class':name,'archetype':arch1,'weapon_form':form,'archmage':am,'character':q,'baseline':x,'sensitivity':sens,'affix_options_screened':counts[form],'shortlist_count':len(seen)})
          print(st,name,profile,'weapons',dict(counts),'shortlist',len(seen),[(k,round(proxy(x))) for k,(q,x) in sorted(best.items())],flush=True)
    (ROOT/'comparison_DEV0.8.json').write_text(json.dumps({'rows':results,'gear_by_stage':{s['name']:armour(s['name']) for s in g.STAGES},'method':'No live benchmark. Equal explicit weapon affix count, no rune/jewel/unique/premium focus. No shock/exposure baseline, fixed ailment thresholds in CoC, energy flow upper bound, mana regen ceiling; setup geometry conditional. Shortlist, not global exhaustive optimization.'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
