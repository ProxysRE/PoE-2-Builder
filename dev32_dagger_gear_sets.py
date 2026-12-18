"""DEV0.32 equal-budget passive set routes and physical rare dagger scenarios.
Weapon damage input is mean per hand, as in previous model; no prices asserted.
"""
from collections import Counter
from dataclasses import replace,asdict
import itertools,json,math,statistics
from dev30_dagger_automation import Trial,scenario,ROOT
from dev29_dagger_tree import parse,score,plan
from tree_plan import class_tree,shortest,route,validate,plain

def graph():
    start,nodes,g=class_tree('Shadow')
    bad={k for k,n in nodes.items() if any(x in plain(' '.join(n['stats'])) for x in ('cannot deal','cannot inflict','cannot gain','cannot recover','lose life','less maximum life','reduced maximum life'))}
    for k in bad-{start}:
        for v in g[k]:g[v].discard(k)
        del g[k]
    return start,nodes,g,{k:parse(n) for k,n in nodes.items()}

def weights(f,mode):
    if mode=='common':return score(f,'vortex')
    def L(k,n):return math.log(max(.1,1+f[k]/n))
    if mode=='gen':return 1.5*L('speed',80)+.5*L('inc',140)+1.2*L('impale',100)+.45*L('impale_cap',20)+.5*L('poison',100)+.55*L('duration',100)+.4*L('cap',2)+.25*L('def',120)
    return 1.8*L('extract',90)+1.3*L('inc',140)+1.5*L('poison',100)+1.25*L('duration',100)+.65*L('cap',2)+.5*L('speed',80)+.25*L('def',120)

def build(g,fs,start,common,budget,mode,exclude=()):
    ex=set(exclude);g={k:v-ex for k,v in g.items() if k not in ex}
    order=list(common);sel={start,*order};f=Counter()
    for k in order:f.update(fs[k])
    while len(order)<budget:
        d,p=shortest(g,sel);best=None;cur=weights(f,mode)
        for k,di in d.items():
            if k in sel or not 1<=di<=min(6,budget-len(order)) or not fs[k]:continue
            path=route(p,sel,k);nf=f.copy()
            for v in path:nf.update(fs[v])
            key=((weights(nf,mode)-cur)/di,-di,-int(k))
            if best is None or key>best[0]:best=(key,path,nf)
        if best is None:raise ValueError('no path')
        _,path,f=best;order+=path;sel.update(path)
    assert validate(g,start,order)
    return order,f

def routes():
    start,nodes,g,fs=graph();out=[]
    for n,cm,first in itertools.product((89,101,113),('common','gen','extract'),('gen','extract')):
        if n==113 and first=='extract':continue
        common,_=build(g,fs,start,[],n,cm)
        a,af=build(g,fs,start,common,113,first)
        other='extract' if first=='gen' else 'gen'
        b,bf=build(g,fs,start,common,113,other,a[n:])
        if first=='extract':a,b,af,bf=b,a,bf,af
        assert set(a)&set(b)==set(common)
        out.append(dict(id=f'{n}-{cm}-{first}',shared=common,gen=a[n:],extract=b[n:],gen_stats=dict(af),extract_stats=dict(bf),
                        gen_notables=[nodes[k]['name'] for k in a[n:] if nodes[k]['notable']],
                        extract_notables=[nodes[k]['name'] for k in b[n:] if nodes[k]['notable']]))
    return out

def config(f,**kw):
    f=Counter(f)
    c=scenario(automation='both',support_profile='rage',group_threshold=3,opener='knives',ward_floor=100,rep_cost=47,
               arm_applies=False,spectral_combo=False,manifest_rate=.4)
    c=replace(c,inc=.25+f['inc']/100,speed=.35+f['speed']/100,poison_inc=f['poison']/100,
       impale_inc=f['impale']/100,poison_duration=4*(1+f['duration']/100),poison_fast=f['fast']/100,
       poison_cap=1+int(f['cap']),impale_cap=20+int(f['impale_cap']),extra_extract=f['extract']/100)
    return replace(c,**kw)

class SetTrial(Trial):
    def __init__(self,a,b,seed,snapshot):
        self.sets={1:a,2:b};self.snapshot=snapshot
        super().__init__(a,seed)
    def change_set(self,k):
        old=self.current_set
        super().change_set(k)
        if old!=self.current_set:
            self.c=c=self.sets[self.current_set];self.globals=1+c.inc
            self.poison_duration=(c.poison_duration+(.6 if c.instilled else 0))/(1+c.poison_fast)
            self.poison_cap=c.poison_cap;self.impale_mult=1+c.impale_inc+.3
            if len(self.imp)>c.impale_cap:
                self.imp.sort(reverse=True);self.stat['impale_overflow']+=len(self.imp)-c.impale_cap;del self.imp[c.impale_cap:]
    def action(self,k):
        self.change_set(k)
        return super().action(k)
    def make_blade(self,group,poisoned,kind):
        b=super().make_blade(group,poisoned,kind)
        return b+[self.c,self.poison_duration]
    def blade_hit(self,b):
        raw,chaos,_,poisoned,creator,duration=b
        self.hit(raw,chaos,'vortex_hit')
        if poisoned:
            if self.snapshot:
                c,old=self.c,self.poison_duration
                self.c,self.poison_duration=creator,duration
                self.blade_poison(raw,chaos,'vortex')
                self.c,self.poison_duration=c,old
            else:self.blade_poison(raw,chaos,'vortex')
        self.stat['blade_hits']+=1;self.withering()

# Physical affixes from pinned RePoE mod table, 3 prefixes + 1 suffix.
# tier 2/3 are not economy/price tiers. 20% quality is applied to physical damage.
GEAR={'entry':(122, (12.5+22)/2, 0,15),'mid':(144.5,(20+35)/2,49.5,21),'high':(162,(26+44.5)/2,69.5,24)}
BASE={'Cinquedea':(30,1.75),'Parrying Dagger':(31.5,1.8),'Mail Breaker':(26,1.8)}
def weapon(base,tier,quality=.2):
    raw,aps=BASE[base];pct,flat,hybrid,spd=GEAR[tier]
    return dict(base=base,tier=tier,raw=(raw+flat)*(1+(pct+hybrid)/100)*(1+quality),aps=aps*(1+spd/100))
def pair(a,b):
    return dict(raw=(a['raw']+b['raw'])/2,aps=2/(1/a['aps']+1/b['aps']))
def simulate(r,seed,snapshot=True,gear=None,cin=0,optimistic=False):
    opts=dict(arm_applies=optimistic,spectral_combo=optimistic,manifest_rate=1. if optimistic else .4)
    # generator does not receive additional blade-group credit
    if gear:
        opts.update(gear)
    a=config(r['gen_stats'],**opts);b=config(r['extract_stats'],cin_extra=cin,**opts)
    return SetTrial(a,b,seed,snapshot).run()
def meanrun(r,seeds,**kw):
    runs=[simulate(r,s,**kw) for s in seeds]
    return {k:round(statistics.mean(a.get(k,0) for a in runs),3) for k in set().union(*runs)}
def main():
    rr=routes();screen=[]
    for r,snapshot in itertools.product(rr,(True,False)):
        screen.append(dict(route=r['id'],snapshot=snapshot,result=meanrun(r,range(601,605),snapshot=snapshot)))
    # independent holdout of each branch layout, choose robust against snapshot uncertainty
    ranked=sorted(rr,key=lambda r:min(x['result']['dps'] for x in screen if x['route']==r['id']),reverse=True)
    ref=next(r for r in rr if r['id']=='113-common-gen')
    selected=[ref]+[r for r in ranked if r!=ref][:4]
    hold=[]
    for r,snapshot,opt in itertools.product(selected,(True,False),(False,True)):
        hold.append(dict(route=r['id'],snapshot=snapshot,optimistic=opt,result=meanrun(r,range(650,662),snapshot=snapshot,optimistic=opt)))
    gear=[]
    for r,tier,base,cin,snapshot,opt in itertools.product(selected[:2],GEAR,('Cinquedea','Parrying Dagger'),(0,1,2),(True,False),(False,True)):
        if base!='Cinquedea' and cin:continue
        w=weapon(base,tier);p=pair(w,w)
        gear.append(dict(route=r['id'],weapon=w,cin=cin,snapshot=snapshot,optimistic=opt,result=meanrun(r,range(700,708),snapshot=snapshot,gear=p,cin=cin,optimistic=opt)))
    (ROOT/'dagger_gear_sets_DEV0.32.json').write_text(json.dumps(dict(routes=rr,screen=screen,hold=hold,gear=gear),separators=(',',':'))+'\n')
    print('runs',len(screen)*4+len(hold)*12+len(gear)*8)
    for r in selected:
        a=[x for x in hold if x['route']==r['id']]
        print('ROUTE',r['id'],r['gen_stats'],r['extract_stats'],[(x['snapshot'],x['optimistic'],round(x['result']['dps']),round(x['result']['dps5'])) for x in a])
    for g in gear:
        if g['route']==selected[1]['id'] and g['snapshot']:
            print('GEAR',g['weapon']['tier'],g['weapon']['base'],g['cin'],g['optimistic'],round(g['weapon']['raw']*g['weapon']['aps']),round(g['result']['dps']),round(g['result']['dps5']))
if __name__=='__main__':main()
