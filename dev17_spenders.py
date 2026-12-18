"""Finite charge spending and retention: one common combat clock, no free charges.
Eviscerate uses actual two-handed sword, different set; target/contact and swap
timing are sensitivity assumptions. Charge Inhibitor is an ordinary support.
"""
import collections,copy,itertools,json,math,statistics
import dev16_utility as u
w,d,x,g,c=u.w,u.d,u.x,u.g,u.common
ROOT=u.ROOT
SC=('boss_mobile','boss_hard','pack_dense','pack_rare')

def groups(st):
    return {'evis':d.b.group('evis',['EvisceratePlayer'],['Brutality II','Heavy Swing','Rapid Attacks II','Efficiency II','Physical Mastery'][:d.ST[st][4]])}

def sword_params(q,quality=20):
    sup=u.supstats(q['groups']['evis']);ss=q['weapon']['stats']
    l=min(40,int(q['gem']+ss['melee_levels']+sup['supported_physical_skill_gem_level_+']))
    r=d.b.statrow('EvisceratePlayer',1,l,quality);f,s=r['fields'],r['stats']
    p=q['parts'].copy();p['physical']+=sum(p.values())*sup['non_skill_base_all_damage_%_to_gain_as_physical']/100
    raw={}
    for k,val in p.items():
        # One strike against one target; no speculative splash/overlap.
        inc=q['inc'][f'{k}|False|True|False']+(q['ele_inc'] if k in ('fire','cold','lightning') else 0)
        mult=1+sup['support_melee_physical_damage_+%_final']/100 if k=='physical' else 1+sup['support_steel_infusion_elemental_damage_+%_final']/100 if k in ('fire','cold','lightning') else 1
        raw[k]=val*f['baseMultiplier']*(1+inc/100)*mult
    rate=ss['aps']*(1+(q['speed_inc']+sup['attack_speed_+%'])/100)*(1+f['attackSpeedMultiplier']/100)*(1+sup['support_melee_physical_damage_attack_speed_+%_final']/100)
    cost=f['cost']['Mana']*math.prod(1+a['manaMultiplier']/100 for a in q['groups']['evis']['supports'])*(1+sup['support_inspiration_cost_+%_final']/100)/(1+q['mana_eff']/100)
    return dict(level=l,quality=quality,raw=raw,hit=q['hit'],crit=q['crit'],bonus=q['crit_bonus'],cost=cost,first=1/rate,repeat=1/rate/(1+s['eviscerate_attack_speed_+%_final_while_flickering']/100),strikes=int(s['eviscerate_number_of_flickers_per_frenzy_charges_consumed']),growth=s['skill_kill_zone_damage_+%_final_per_flicker']/100,kill_normal=int(s['eviscerate_additional_flickers_from_normal_kills']),kill_rare=int(s['eviscerate_additional_flickers_from_rare_and_unique_kills']))

def make_sword(base,st,cl,m,weapon,l):
    gp=groups(st);mg=w.mark_group(st);gear=base['gear'];asc=base['q']['ascendancy']
    req=d.dm.support_req(base['q']['support_groups']+[mg]+list(gp.values()))
    rb=dict(req);rb['dexterity']=max(rb.get('dexterity',0),w.MARK_REQ[l])
    a=m['shared']+m['set1'];bb=m['shared']+m['set2'];ac=next(z for z in d.cat.ASC if z['name']==base['q']['name'])
    def sword(ch=None):
        return d.derive('sword_2h',st,'sword_2h_bleed',ac,asc,weapon,('shared',gear,g.nonweapon_stat(gear)),'evis',custom_groups=gp,custom_route=w.route_dict(cl,bb),custom_attrs=ch,extra_req=rb)
    qa=w.crossderive(base,cl,a,gear,req);qb=sword()
    if not qa or not qb:return None
    attrs=w.attribute_pair(cl,m,qa['q'],qb,'crossbow','sword',preferred=('dexterity','strength'))
    if not attrs:return None
    qa=w.crossderive(base,cl,a,gear,req,attrs[0]);qb=sword(attrs[1])
    if not qa or not qb:return None
    mp=w.mark_params(cl,m,asc,st,mg,qb,qa['q'],l)
    mp['shared_weapon']=False
    return dict(**qa,mark=mp,tree=m,secondary=qb,attribute_assignments=attrs,evis=sword_params(qb),skill_bindings={'I':['Stormblast Bolts','Galvanic Rounds','Explosive Shot'],'II':["Sniper's Mark",'Eviscerate']},persistent_reservation={'I':0,'II':0})

def inhibitor_variants(row):
    # Re-derive requirements and ordinary support mechanics on BOTH weapon trees.
    q=row['q'];cl=w.v.CANDIDATES[q['name']][0];st=row['stage'];m=row['tree'];l=row['mark']['level'];gear=row['gear']
    gp=w.mark_group(st);orig=q['support_groups']
    for i,gr in enumerate(orig):
        for j in range(len(gr['supports'])):
            names=list(x.group_names(gr));names[j]='Charge Inhibitor'
            try: changed=x.group(i,tuple(names))
            except (AssertionError,KeyError):continue
            if not any(z['effect']=='SupportChargeInhibitionPlayer' and x.EFFECTS[i][1] in z['applies_structurally_to'] for z in changed['supports']):continue
            gs=orig.copy();gs[i]=changed
            base=dict(row,q=dict(q,support_groups=gs))
            z=w.make_mark(base,st,cl,m,l)
            if z:yield dict(z,inhibitor_idx=i,replaced=gr['supports'][j]['name'])

class Encounter(w.MarkEncounter):
    def prepare(self):
        super().prepare()
        self.charges=0;self.expire=0.;self.gain=0;self.spent=0;self.expired=0;self.uptime=0.;self.strikes=0;self.left=0;self.seq=0;self.sword_damage=0.;self.buffs=0;self.entered=0
        self.inhibitor=self.r.get('inhibitor_idx',-1)
        self.evis=self.r.get('evis')
        a=self.r['tree']['shared']+self.r['tree']['set1'];b=self.r['tree']['shared']+self.r['tree']['set2'];cl=self.r['tree']['class_name'];asc=self.q['ascendancy']
        aa=u.charge_stats(w.lines(cl,a,asc));bb=u.charge_stats(w.lines(cl,b,asc))
        self.cap=3+min(aa['cap'],bb['cap']);self.duration=15*(1+min(aa['duration'],bb['duration'])/100)
    def expire_charges(self):
        if self.charges and self.time>=self.expire:self.expired+=self.charges;self.charges=0
    def critical_event(self,i,h,vals):
        before=self.activations
        vals=super().critical_event(i,h,vals)
        if self.activations>before and not self.left and (self.mark_uses==0 or self.sc.get('charge_per_activation')):
            self.expire_charges();n=3 if not self.pack else 2 if self.sc.get('rare') else 1
            added=min(n,self.cap-self.charges);self.charges+=added;self.gain+=added;self.expire=self.time+self.duration
        return vals
    def event(self,i,key,mult=1,cover=1):
        if self.charges and self.inhibitor==x.SKILLS[key][2] and self.policy!='disabled':
            # Dynamic evaluation on hit; alternative snapshot intentionally not credited.
            mult*=1.15;self.buffs+=1
        return super().event(i,key,mult,cover)
    def start(self,a,duration,cost):
        if a=='mark' and self.evis:
            # Manually cast mark on sword set, then return to crossbow.
            duration+=self.sc.get('roundtrip',.35)
        return super().start(a,duration,cost)
    def choose(self):
        self.expire_charges()
        if self.left:
            self.start('strike',self.evis['repeat'],0);return
        if self.evis and self.policy not in ('no_mark','disabled','mark_only') and self.charges>=self.sc.get('min_charges',1) and not self.inflight and not self.landed and (not self.pack or self.sc.get('rare') or self.sc.get('use_on_packs')) and self.mana>=self.evis['cost']:
            # Consume all only on a successfully scheduled action. No charge refund.
            n=self.charges;self.charges=0;self.spent+=n;self.left=n*self.evis['strikes'];self.seq=0;self.entered+=1
            self.start('strike',self.sc.get('roundtrip',.35)+self.evis['first']*(1 if self.sc.get('slow_first',True) else self.evis['repeat']/self.evis['first']),self.evis['cost']);return
        super().choose()
    def finish(self,a):
        if a!='strike':return super().finish(a)
        if not self.left:return
        s=self.evis;self.strikes+=1
        if self.live() and self.rng.random()<self.sc.get('sword_coverage',self.sc['coverage']) and self.rng.random()<s['hit']:
            i=self.live()[0]
            vals={k:v*(.75 if k=='physical' else .7 if k=='chaos' else max(0,1-self.sc.get('resistance',50)/100)) for k,v in s['raw'].items()}
            if self.rng.random()<s['crit']:
                normal=vals.copy();vals={k:v*(1+s['bonus']) for k,v in vals.items()}
                # Mark damage may activate, but Eviscerate cannot produce Frenzy.
                vals=self.critical_event(i,{'normal':normal},vals)
            before=self.total;self.deal(i,sum(vals.values())*(1+self.seq*s['growth']));self.sword_damage+=self.total-before
            if self.hp[i]<=0:self.left+=s['kill_rare'] if not self.pack or self.sc.get('rare') else s['kill_normal']
        self.seq+=1;self.left-=1
        if not self.live():self.left=0
    def ongoing(self):
        self.expire_charges();self.uptime+=c.DT*bool(self.charges)
        super().ongoing()
    def new_pack(self):
        super().new_pack();self.left=0;self.seq=0;self.expire_charges()
    def run(self):
        z=super().run()
        return dict(**z,charges_gained=self.gain,charges_spent=self.spent,charges_expired=self.expired,charges_remaining=self.charges,charge_active_seconds=self.uptime,evis_strikes=self.strikes,evis_uses=self.entered,evis_damage=self.sword_damage,inhibitor_attempts=self.buffs)

def avg(z,sc,policy='default',seeds=4,seed0=5371):return u.avg(Encounter,z,sc,policy,seeds,seed0)

def main():
    report={'sword':[],'inhibitor':[],'controls':[]};counts=collections.Counter()
    old=d.read('comparison_DEV0.16.json')
    for base0 in d.read('crossbow_refinement_DEV0.11.json'):
        if base0['tier']!='budget':continue
        base=base0['optimized'];q=base['q'];name=q['name'];st=base0['stage'];cl=w.v.CANDIDATES[name][0];n=d.ST[st][3];orig=set(q['passive_ids'])
        control={s:x.avg(base,c.SCENARIOS[s],8,31019) for s in SC};counts['reference_runs']+=32
        report['controls'].append(dict(stage=st,name=name,results=control))
        # Seed inhibitor search from prior legal mark trees, including same gear.
        cand=[]
        for r in old['charges']:
            if (r['stage'],r['name'])!=(st,name):continue
            for z in inhibitor_variants(r['config']):
                counts['inhibitor_legal']+=1
                boss=avg(z,c.SCENARIOS['boss_mobile'],seeds=2);clear=avg(z,c.SCENARIOS['pack_dense'],seeds=2)
                counts['screen_runs']+=4
                cand.append((60*boss['dps']/control['boss_mobile']['dps']+60*clear['kills']/control['pack_dense']['kills'],z))
        for idx in range(3):
            rs=[r for r in cand if r[1]['inhibitor_idx']==idx]
            if not rs:continue
            _,z=max(rs,key=lambda r:r[0]);res={}
            for s in SC:
                res[s]={p:avg(z,c.SCENARIOS[s],p,8,31019) for p in ('default','disabled','no_mark')};counts['holdout_runs']+=24
            report['inhibitor'].append(dict(stage=st,name=name,config=z,results=res))
        # Sword set, two tree preferences, selected frontiers and ordinary gear variants.
        candidates=[];seen=set()
        for cap,bias in itertools.product(w.BUDGETS,(0,1)):
            weight=lambda i:w.node_weight(cl,'sword_2h_bleed',i)+bias*w.node_weight(cl,'mark',i)
            core=w.trim(cl,orig,n-cap,lambda i:weight(i)+w.node_weight(cl,'crossbow_lightning',i))
            bb=w.extend(cl,core,n,'sword_2h_bleed',orig-core,weight=weight)
            if bb is None:continue
            m=w.model(cl,orig,bb,24,n)
            if not m or tuple(m['set2']) in seen:continue
            seen.add(tuple(m['set2']));counts['sword_trees']+=1
            for weapon,l in itertools.product(d.weapons('sword_2h',st),(7,13,16,d.ST[st][2])):
                counts['sword_attempts']+=1
                z=make_sword(base,st,cl,m,weapon,l)
                if z:
                    counts['sword_legal']+=1
                    s=z['evis'];proxy=sum(s['raw'].values())*s['hit']*(1+s['crit']*s['bonus'])/s['repeat']
                    # Preserve different mark levels and route sizes in subsequent finite search.
                    candidates.append((proxy,z))
        for cap in w.BUDGETS:
            rs=[r for r in candidates if r[1]['tree']['specialized']==cap]
            for l in (7,13,16,d.ST[st][2]):
                subset=sorted((r for r in rs if r[1]['mark']['level']==l),key=lambda r:r[0],reverse=True)[:3]
                for _,z in subset:
                    boss=avg(z,c.SCENARIOS['boss_mobile'],seeds=3);counts['screen_runs']+=3
                    z['screen_dps']=boss['dps']
            rs=[z for _,z in rs if 'screen_dps' in z]
            if not rs:continue
            z=max(rs,key=lambda r:r['screen_dps']);res={}
            for s in SC:
                res[s]={p:avg(z,c.SCENARIOS[s],p,8,31019) for p in ('default','mark_only','no_mark')};counts['holdout_runs']+=24
            sens={}
            for rt,slow,act in itertools.product((.15,.75),(True,False),(False,True)):
                sc=c.SCENARIOS['boss_mobile']|dict(roundtrip=rt,slow_first=slow,charge_per_activation=act)
                sens[f'{rt}/{slow}/{act}']=avg(z,sc,seeds=8,seed0=31019);counts['sensitivity_runs']+=8
            report['sword'].append(dict(stage=st,name=name,config=z,results=res,sensitivity=sens))
        print(st,name,dict(counts),flush=True)
    report['counts']=dict(counts);(ROOT/'comparison_DEV0.17.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':main()
