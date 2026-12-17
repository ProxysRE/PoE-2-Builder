"""Wind spear rotation screen. Shared same-cast hit limit; no multiplied hit count per projectile.
Spirit Walker Primal Bounty modeled as sensitivity, not a free permanent buff."""
import math,json,itertools,collections,re
from pathlib import Path
import dev09_poison as p,dev07_alternatives as a,dev09_routes as rt,gear_model as g,build_configs as b,tree_plan as t,crossclass as cc,dev06_compare as v,dev05_mechanics as d,combat_model as c
ROOT=Path(__file__).parent
PROFILE={'weapon':'spear','boss':{'physical':1,'attack':1,'area':1,'projectile':.7,'melee':.3},'clear':{'physical':1,'attack':1,'area':1,'projectile':.8,'melee':.2},'anchors':[],'cdr':0,'freeze':0,'base_crit':.08}
def groups(st):
    n=3+g.STAGES.index(st)
    return [b.group('Whirling Slash',['WhirlingSlashPlayer'],['Efficiency II','Brutality II','Rapid Attacks II','Chaos Attunement','Magnified Area II'][:n]),b.group('Twister',['TwisterPlayer'],['Efficiency II','Brutality II','Rapid Attacks II','Chaos Attunement','Magnified Area II'][:n])]
def prepare():
    cc.PROFILES['wind_spear']=PROFILE
    routes={cl:cc.compute('wind_spear',cl,anchor_mode='free') for cl in ('Huntress','Monk')}
    a.FREE=routes
    a.SPEAR_ASC['Spirit Walker']=('Huntress',p.asc('Spirit Walker',{'46070','4367'}))
    old=a.context
    def ctxt(name,st,weapon,profile='',bonus='Rapid Attacks II'):
        s,cl,asc,route,texts,z,f,gr,req0,gear,gs,dm,pen,generic=old(name,st,weapon,profile,bonus)
        start,ns,graph=t.class_tree(cl);f=collections.Counter()
        for i in route['node_ids']:f.update(cc.score_features(ns[i],PROFILE))
        for i in asc['ids']:f.update(cc.score_features(t.NS[i],PROFILE))
        gr=groups(s);req={**req0,**{k:max(req0.get(k,0),x) for k,x in d.support_req(gr).items()}}
        return s,cl,asc,route,texts,z,f,gr,req,gear,gs,dm,pen,generic
    a.context=ctxt
    return routes
def hit(q,skill,stage,empowered=0,elemental_ground=False):
    gr=q['support_groups'][0 if skill=='slash' else 1]
    ns={x['name'] for x in gr['supports']}
    # Whirling Slash is not projectile and must not inherit projectile skill levels.
    l=next(s['gem'] for s in g.STAGES if s['name']==q['stage']) if skill=='slash' else q['gem_level']
    r=b.statrow('WhirlingSlashPlayer' if skill=='slash' else 'TwisterPlayer',1,l);st=r['stats'];co=r['fields']['baseMultiplier']
    base=q['weapon_stats']['physical_mean'];native=q['native'];orig=base+sum(native.values())
    phys=base*(1.3 if 'Brutality II' in ns else 1)
    parts={'physical':phys,**native}
    if 'Chaos Attunement' in ns:parts['chaos']+=.2*orig
    if q['name']=='Invoker':parts['lightning']+=.15*orig
    if elemental_ground and skill=='twister':parts['cold']+=.5*orig
    if empowered and skill=='twister' and q['name']=='Spirit Walker':parts['cold']+=.08*empowered*orig
    if 'Brutality II' in ns:
        for k in ('cold','fire','lightning'):parts[k]*=.5
    hit_chance,crit,bonus=v.hit_crit(q,1800)
    dmg=0;phys_dmg=0
    for k,value in parts.items():
        inc=q['damage_inc'][str((k,True,skill=='twister'))]+q['gear_stats'].get('inc_'+k+'_damage',0)
        if k in ('cold','fire','lightning'):inc+=q['weapon_stats']['global_ele_inc']
        raw=value*co*(1+inc/100)*(1+.8*stage if skill=='twister' else 1)
        res=.75 if k=='physical' else .7 if k=='chaos' else .5
        dmg+=raw*res*hit_chance*(1+crit*bonus)
        if k=='physical':phys_dmg=raw*res*hit_chance*(1+crit*bonus)
    rate=q['weapon_stats']['aps']*(.7 if skill=='slash' else .8)*(1+(q['speed_inc']+(20 if 'Rapid Attacks II' in ns else 0))/100)
    cost=c.cost('WhirlingSlashPlayer' if skill=='slash' else 'TwisterPlayer',l)*c.cost_mult(gr)/(1+q['mana_eff']/100)
    return dmg,phys_dmg,rate,cost
def cycle(q,stages=3,hits=2,coverage=.8,ground=False,feathers=0,overhead=.4,seconds=60,leech=False):
    slash,sp,rs,cs=hit(q,'slash',0)
    tw,tp,rate,cost=hit(q,'twister',stages,feathers,ground)
    # Charged feathers require 4s base, 50% faster with Mhacha. No continuous unlimited empowerment.
    cycle_s=stages/rs+1/rate+overhead
    if feathers and q['name']=='Spirit Walker':cycle_s=max(cycle_s,feathers*4/1.5)
    hits=min(3,max(0,hits)) # 3 seconds, shared hit interval 1s, no three simultaneous hits from projectiles
    damage=(stages*slash+hits*tw)*coverage
    mana=(stages*cs+cost)/cycle_s
    # Deliberately do not count mana leech on every hit as instantaneous recovery.
    if leech:regen=q['regen']+(stages*sp+hits*tp)*coverage/cycle_s*q['mana_leech_pct']/100*.25
    else:regen=q['regen']
    raw=damage/cycle_s
    return {'dps':raw*min(1,(regen+q['mana']/seconds)/max(1e-8,mana)),'raw_dps':raw,'cycle_s':cycle_s,'mana_s':mana,'regen':regen,'hits':hits,'feathers':feathers}
def main():
    routes=prepare();rows=[];counts=0
    for s in g.STAGES:
        for name in ('Spirit Walker','Amazon','Invoker'):
            best=None
            for w in a.weapons(s,'spear'):
                q=a.derive(name,s['name'],'spear',w)
                if q is None or min(q['res'][k] for k in ('fire','cold','lightning'))<75:continue
                counts+=1
                x=cycle(q)
                if best is None or x['dps']>best[0]['dps']:best=x,q
            if not best:continue
            base,q=best
            sens=[{'stages':n,'coverage':coverage,'ground':ground,'leech_scenario':leech,**cycle(q,n,h,coverage,ground,f,leech=leech)} for n,h,coverage,ground,f,leech in itertools.product((1,2,3),(1,2,3),(.5,.8,1),(False,True),(0,1,3) if name=='Spirit Walker' else (0,),(False,True))]
            rows.append({'stage':s['name'],'name':name,'character':q,'baseline':base,'sensitivity':sens})
            print(s['name'],name,round(base['dps']),round(max(x['dps'] for x in sens)),flush=True)
    (ROOT/'comparison_wind_DEV0.9.json').write_text(json.dumps({'rows':rows,'screened':counts,'routes':routes,'scenarios':sum(len(x['sensitivity']) for x in rows)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
