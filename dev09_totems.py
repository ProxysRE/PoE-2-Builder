"""Finite siege ballista occupancy and separate spell totem charge-supply bounds.
No free player shots, no guaranteed overlaps, no unlimited totems."""
import json,re,math,itertools,collections,copy,random
from functools import lru_cache
from pathlib import Path
import dev09_poison as p,dev09_routes as rt,dev08_casters as m,gear_model as g,tree_plan as t,build_configs as b,dev06_compare as v,dev05_mechanics as d,combat_model as c
ROOT=Path(__file__).parent
CANDS={'Tactician':('Mercenary',{'37523','16249'}),'Warbringer':('Warrior',{'39411','40915'})}
def group(n):
    return b.group('Siege Ballista',['SiegeBallistaPlayer','SiegeBallistaProjectilePlayer'],['Elemental Armament II','Fire Attunement','Rapid Attacks II','Escalating Totems','Efficiency II'][:n])
@lru_cache(None)
def cfg(name,stage):
    st=next(x for x in g.STAGES if x['name']==stage);cl,must=CANDS[name];r=p.ROUTES['ballista',cl]['stages'][str(st['level']+23)]
    a=p.asc(name,must,lambda x:rt.extra([v for i in x['ids'] for v in t.NS[i]['stats']])['totem_dmg'])
    root,ns,graph=t.class_tree(cl);assert t.validate(graph,root,r['node_ids'])
    texts=[x for i in r['node_ids'] for x in ns[i]['stats']]+[x for i in a['ids'] for x in t.NS[i]['stats']]
    z=g.stats(texts);ex=rt.extra(texts)
    f=collections.Counter()
    for i in r['node_ids']:f.update(rt.score(ns[i],rt.PROFILES['ballista']))
    for i in a['ids']:f.update(rt.score(t.NS[i],rt.PROFILES['ballista']))
    gear={k:copy.deepcopy(x) for k,x in v.LOADS[stage]['items'].items() if k!='Weapon'}
    for it in gear.values():it['mods']=[a for a in it['mods'] if g.eligible(a,m.ordinary_base(g.B[it['base']]))]
    gs=g.nonweapon_stat(gear);gr=group(3+g.STAGES.index(st))
    return st,cl,r,a,texts,z,ex,f,gear,gs,gr,d.support_req([gr]),[i for i in r['node_ids'] if ns[i]['attribute']]
def derive(name,stage,w):
    st,cl,r,a,texts,z,ex,f,it,gs,gr,req0,generic=cfg(name,stage)
    wx=g.stats(g.lines(w));req=dict(req0)
    for k,j in zip(v.ATTR,('str','dex','int')):
        req[k]=max(req.get(k,0),*(x['requirements'].get(j,0) for x in [*it.values(),w]))
    for k in ('strength','dexterity'):req[k]=max(req[k],(70,80,86)[g.STAGES.index(st)])
    base=next(x['base'] for x in t.META['classes'] if x['name']==cl)
    attrs={k:base[i]+z[k]+gs[k]+wx[k] for i,k in enumerate(v.ATTR)}
    n=len(generic);alloc={}
    for k in v.ATTR:
        need=min(n,max(0,math.ceil((req[k]-attrs[k])/5)));attrs[k]+=need*5;alloc[k]=need;n-=need
    if any(attrs[k]<req[k] for k in req):return None
    attrs['dexterity']+=5*n;alloc['dexterity']+=n
    res={k:gs[k+'_res']+z[k+'_res']-(45 if k!='chaos' else 0) for k in ('fire','cold','lightning','chaos')}
    if min(res[k] for k in ('fire','cold','lightning'))<75:return None
    ww=g.weapon_stats(w,gs,'crossbow');bw=g.B[w['base']]['weapon']
    base=ww['physical_mean'];native={k:(bw.get(k.title()+'Min',0)+bw.get(k.title()+'Max',0))/2+wx['added_'+k]+gs['added_'+k] for k in ('fire','cold','lightning','chaos')}
    mana=(30+4*st['level']+attrs['intelligence']*2+gs['flat_mana']+z['flat_mana'])*(1+(gs['inc_mana']+z['inc_mana'])/100)
    regen=mana*.04*(1+(gs['inc_mana_regeneration_rate']+z['inc_mana_regeneration_rate'])/100)
    lev=int(st['gem']+ww['levels']+gs['projectile_levels'])
    # Totem coefficients from projectile child at effective skill level.
    h=b.statrow('SiegeBallistaProjectilePlayer',2,lev);stats=h['stats'];co=h['fields']['baseMultiplier']
    names={x['name'] for x in gr['supports']};pen=0
    for line in texts:
        if mat:=re.fullmatch(r'damage penetrates (\d+)% (fire|elemental) resistances?',t.plain(line)):pen+=int(mat[1])
    fire=base+native['fire'];total=fire+sum(native[k] for k in ('cold','lightning','chaos'))
    if 'Fire Attunement' in names:fire+=.25*total
    if 'Elemental Armament II' in names:ele_mult=1.25
    else:ele_mult=1
    # Tactician's added weapon damage to allies not credited to totems until eligibility verified.
    inc=v.inc_damage(texts,'fire',True,True)+ex['totem_dmg']+ww['global_ele_inc']+gs['inc_elemental_damage_with_attacks']
    fire_damage=fire*co*(1+inc/100)*ele_mult*c.res_mult(50,pen)
    damage=fire_damage # no credit for elemental off-type rolls, hit of artillery itself, or immobilised bonus
    hit_chance=min(1,1.25*(attrs['dexterity']*6+st['level']*6+wx['flat_accuracy_rating']+gs['flat_accuracy_rating'])/(attrs['dexterity']*6+st['level']*6+wx['flat_accuracy_rating']+gs['flat_accuracy_rating']+540))
    crit=ww['local_crit']/100*(1+f['crit']/100);damage*=hit_chance*(1+crit*(1+f['crit_bonus']/100))
    rate=ww['aps']*.25*(1+(f['speed']+ex['totem_speed']+(20 if 'Rapid Attacks II' in names else 0))/100)*(1.3 if name=='Tactician' else 1)
    cap=int(1+ex['totem_limit']+ex['ballista_limit']);duration=12*(1+(ex['totem_duration']+(30 if 'Escalating Totems' in names else 0))/100)
    cost=v.skillcost('SiegeBallistaPlayer',lev)*c.cost_mult(gr)/(1+z['inc_mana_cost_efficiency']/100)
    place=1/(1+ex['totem_place']/100)
    return {'name':name,'stage':stage,'asc':a,'passive_ids':r['node_ids'],'allocation_ids':r['allocation_ids'],'attrs':attrs,'requirements':req,'attribute_choices':alloc,'res':res,'gear':it,'weapon':w,'group':gr,'level':lev,'base_damage':damage,'rate':rate,'cap':cap,'duration':duration,'cost':cost,'place_s':place,'mana':mana,'regen':regen,'escalate':('Escalating Totems' in names),'spirit':100+gs['flat_spirit'],'life':(16+12*st['level']+2*attrs['strength']+gs['flat_life']+z['flat_life'])*(1+(gs['inc_life']+z['inc_life'])/100)}
def battle(q,seconds=60,coverage=.8,overlap=1,quality=0,live_fraction=1,player_rate=1.2,dt=.05):
    # Occupancy, finite mana and placement. Death model truncates duration by stated fraction.
    cap=q['cap']+quality;mana=q['mana'];totems=[];now=0;free=0;damage=0.;active=0.;shots=0;placed=0;player_shots=0;next_player=0;events=[]
    for i in range(math.ceil(seconds/dt)):
        now=i*dt
        if now>=seconds:break
        mana=min(q['mana'],mana+q['regen']*dt)
        totems=[x for x in totems if now-x['born']<q['duration']*live_fraction]
        if now>=free and len(totems)<cap and mana>=q['cost']:
            free=now+q['place_s'];mana-=q['cost'];totems.append({'born':free,'progress':0});placed+=1
        fired=False
        if q['name']=='Tactician' and player_rate>0 and now>=free and now>=next_player:
            # Sustained self projectile action rate is external input, direct damage not added; consume plausible mana separately.
            shotcost=20
            if mana>=shotcost:
                mana-=shotcost;next_player=now+1/player_rate;player_shots+=1;fired=True
        for totem in totems:
            if now<totem['born']:continue
            active+=dt
            more=1+min(.2,.05*(now-totem['born'])) if q['escalate'] else 1
            totem['progress']=min(1.0,totem['progress']+q['rate']*more*dt)
            if totem['progress']>=1-1e-8 and (q['name']!='Tactician' or fired):
                totem['progress']=0;shots+=1;events.append(now+.8)
        future=[]
        for ev in events:
            if ev<=now:damage+=q['base_damage']*overlap*coverage
            else:future.append(ev)
        events=future
    return {'dps':damage/seconds,'average_active':active/seconds,'shots':shots,'placed':placed,'player_shots':player_shots,'mana_left':mana}
def spell_bounds():
    # 3 charges per placement, 8 sec, +20% duration per endurance consumed. Treat power mix as linear.
    # Ancestral Bond: no charge cost but reserves 75 spirit/totem. No power-charge damage bonus credited if no charge spent.
    rows=[]
    for limit,spirit,quality,power,charge_rate in itertools.product((2,3),(148,225,300,375),(0,4),(0,1,2,3),(.25,.5,1,2)):
        endurance=3-power;duration=(8+quality)*(1+.2*endurance);damage=1+.2*power
        active=min(limit,charge_rate*duration/3);bond_cap=min(2*limit,math.floor(spirit/75))
        rows.append({'limit':limit,'spirit':spirit,'quality_duration_s':quality,'power_spent':power,'endurance_spent':endurance,'charge_generation_s':charge_rate,'duration':duration,'avg_totem_upper':active,'charge_rate_full':3*limit/duration,'mult_direct_spell_before_support_opportunity':.75*active*damage,'bond_cap':bond_cap,'bond_mult_before_support_opportunity':.75*bond_cap})
    return rows
def main():
    out=[];counts=0
    for st in ('entry','maps','endgame'):
      s=next(x for x in g.STAGES if x['name']==st)
      for name in CANDS:
        best=None
        for w in v.weapons(s):
            q=derive(name,st,w)
            if q is None:continue
            counts+=1
            r=battle(q,overlap=2)
            if best is None or r['dps']>best[0]['dps']:best=r,q
        if not best:continue
        r,q=best
        clear=battle(q,seconds=8,overlap=3,coverage=1)
        sens=[{'overlap':ov,'coverage':co,'quality_extra':qual,'survival_fraction':sf,'player_attack_rate':pr,**battle(q,overlap=ov,coverage=co,quality=qual,live_fraction=sf,player_rate=pr)} for ov,co,qual,sf,pr in itertools.product((1,2,3),(.5,.8,1),(0,1),(.5,1),(0,.75,1.5) if name=='Tactician' else (0,))]
        out.append({'stage':st,'name':name,'character':q,'baseline':r,'clear_three_8s':clear['dps'],'sensitivity':sens})
        print(st,name,q['cap'],round(r['dps']),round(clear['dps']),flush=True)
    (ROOT/'comparison_totem_DEV0.9.json').write_text(json.dumps({'rows':out,'screened':counts,'spell_bounds':spell_bounds(),'scenarios':sum(len(x['sensitivity']) for x in out)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
