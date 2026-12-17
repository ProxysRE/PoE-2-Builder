"""Finite energy / living-bomb resource check for shortlisted characters.
Not live timing. Crit-state sampling only (base damage mean), 90 s timed trials."""
import math,random,statistics,json,heapq
from pathlib import Path
import dev08_casters as m
ROOT=Path(__file__).parent
def sample(rng,dist):
    r=rng.random()
    for prob,h,crit in dist:
        r-=prob
        if r<=0:return h,crit
    return dist[-1][1:]
def effective_regen(q,reserved):
    return q['regen']+(.02*q['mana']*(1.2 if q['name']=='Stormweaver' else 1) if reserved and q['spirit']>=reserved+20 else 0)
def sim_coc(q,arch,threshold=100000,power=20,hits_per_cast=1,seconds=90,seed=1):
    rng=random.Random(seed);a=m.hit(q,'spark',arch=arch);meta=m.hit(q,'comet',variant='trigger',arch=arch)
    reserve=math.ceil(100/(1.5 if q['name']=='Invoker' else 1))+100*arch
    regen=effective_regen(q,reserve)
    inc=m.b.statrow('MetaCastOnCritPlayer',l=q['gem'])['stats']['energy_generated_+%']+q['energy_inc']+45
    mult=(1+inc/100)*(1.35 if q['name']=='Invoker' else 1)
    events=[];now=0;last=0;next_cast=0;mana=q['mana'];damage=energy=0;triggers=casts=missed=0
    while now<seconds:
        t_hit=events[0][0] if events else math.inf
        now=min(t_hit,next_cast)
        if now>=seconds:break
        mana=min(q['mana'],mana+regen*(now-last));last=now
        if t_hit<=next_cast:
            _,h,crit=heapq.heappop(events);damage+=h
            if crit:energy+=power*min(1,h/threshold)*mult
            if energy>=240:
                energy=0
                if mana>=meta['cost']:
                    mana-=meta['cost'];out,_=sample(rng,meta['distribution']);damage+=out;triggers+=1
                else:missed+=1
        else:
            if mana+1e-8<a['cost']:
                next_cast=now+(a['cost']-mana)/max(regen,1e-9)+1e-6;continue
            mana-=a['cost'];next_cast=now+1/a['rate'];casts+=1
            h,crit=sample(rng,a['distribution'])
            # Spark's same-cast repeat hits on the same target at least 1s apart.
            for j in range(hits_per_cast):heapq.heappush(events,(next_cast+.2+j,h,crit))
    return {'dps':damage/seconds,'triggers_s':triggers/seconds,'casts':casts,'failed_trigger_mana':missed,'mana_left':mana}
def sim_bomb(q,arch,threshold=100000,seconds=90,seed=1,wait_impact=.55):
    rng=random.Random(seed);regen=effective_regen(q,100*arch)
    plain=m.hit(q,'comet',arch=arch);inf=m.hit(q,'comet',2,arch=arch);bomb=m.hit(q,'living',arch=arch)
    mana=q['mana'];now=damage=0;infusions=seeds=casts=0
    expiry=-1;progress=0;available=False
    def use(x,extra=0):
        nonlocal now,mana
        if mana<x['cost']:
            dt=(x['cost']-mana)/max(regen,1e-9)+1e-6;now+=dt;mana=min(q['mana'],mana+regen*dt)
        if now>=seconds or mana+1e-6<x['cost']:return False
        mana-=x['cost'];dt=1/x['rate']+extra;now+=dt;mana=min(q['mana'],mana+regen*dt)
        return now<=seconds
    while now<seconds:
        if now>=expiry and not available:
            if not use(bomb):break
            seeds+=1;expiry=now+15;progress=0
        spell=inf if available else plain
        if not use(spell,wait_impact):break
        casts+=1;h,_=sample(rng,spell['distribution']);damage+=h
        if available:
            available=False;infusions+=1
        elif now<=expiry:
            progress+=h
            if progress>=2*threshold:
                available=True;expiry=-1;out,_=sample(rng,bomb['distribution']);damage+=out
    return {'dps':damage/seconds,'infusions_s':infusions/seconds,'seeds':seeds,'casts':casts,'mana_left':mana}
def average(f,**kw):
    r=[f(seed=12345+j,**kw) for j in range(64)]
    return {k:statistics.mean(x[k] for x in r) for k in r[0]}
def main():
    rows=json.load(open(ROOT/'comparison_DEV0.8.json'))['rows'];summ=[]
    for arche in ('spark_coc','comet_bomb'):
        for name in ('Stormweaver','Oracle','Invoker'):
            cand=[x for x in rows if x['stage']=='endgame' and x['class']==name and x['archetype']==arche]
            if not cand:continue
            x=max(cand,key=lambda x:m.proxy(x['baseline']))
            for th in [25000,100000,400000]:
                for ov in (1,2) if arche=='spark_coc' else (0,.55):
                    if arche=='spark_coc':r=average(sim_coc,q=x['character'],arch=x['archmage'],threshold=th,hits_per_cast=ov)
                    else:r=average(sim_bomb,q=x['character'],arch=x['archmage'],threshold=th,wait_impact=ov)
                    summ.append({'class':name,'archetype':arche,'archmage':x['archmage'],'threshold':th,'hits_per_cast_or_delay_s':ov,'result':r})
    (ROOT/'finite_caster_checks_DEV0.8.json').write_text(json.dumps(summ,indent=2))
    print('finite checks',len(summ))
if __name__=='__main__':main()
