"""PoE2 1.0.1: reproducible Dark Blade/Eviscerate screening, not a PoB replacement.

Uses the existing connected graph and sword stat parser. New typed damage, Rage,
charge-generation DP and cycle model. No implicit Wither hit damage, no double
counting both weapons in APS, no free kill extensions in single target.
"""
from pathlib import Path
from collections import Counter
from itertools import product
from functools import lru_cache
import argparse, base64, json, math, re, zlib, xml.etree.ElementTree as ET
from tree_plan import class_tree, shortest, route, validate, plain, NS
from dev24_sword_tree import parse_node, norm
ROOT=Path(__file__).parent
BUDGET=122
CLASSES={'Deadeye':'Ranger','Titan':'Warrior','Master at Arms':'Duelist','Acolyte of Chayula':'Monk','Pathfinder':'Ranger','Shaman':'Druid'}
# Ordinary damage stats only. Conditional damage not treated as guaranteed.
def feature(n,titan=False):
 f=parse_node(n)
 # Direct strike not area: strip parser credit for generic AoE damage.
 for raw in n['stats']:
  s=norm(raw)
  if 'physical' in s:
   phys_inc=parse_node({**n,'stats':[raw]})['inc']
   f['inc']-=phys_inc;f['physical']+=phys_inc
  if re.fullmatch(r'\d+% increased (?:attack area damage|area damage)',s): f['inc']-=int(s.split('%')[0])
  m=re.fullmatch(r'\+(\d+) to maximum rage',s)
  if m: f['ragecap']+=int(m[1])
  m=re.fullmatch(r'(\d+)% increased (chaos|cold|elemental) damage(?: with attacks| with hits)?',s)
  if m:f[m[2]]+=int(m[1])
  m=re.fullmatch(r'(\d+)% increased (?:elemental damage with attack skills|damage with elemental attacks)',s)
  if m:f['elemental']+=int(m[1])
  if s=="every rage also grants 1% increased evasion rating":f['rageeva']+=1
  m=re.fullmatch(r'gain deflection rating equal to (\d+)% of evasion rating',s)
  if m:f['deflect']+=int(m[1])
  if 'withered you inflict also increases chaos hit damage taken' in s:f['wither_hit']=1
  if s.startswith('+15 maximum rage if'):f['gloryrage']+=15
  if '2% increased rage effect per buried blade' in s:f['bladeeffect']+=2
  if s=='recover 2% of maximum mana on kill':f['mana_kill']+=0 # already parsed
 if titan and not n.get('notable') and not n.get('keystone') and not n.get('attribute') and not n.get('jewel'):
  for k in f:
   f[k]*=1.5 # approximate game rounding, conservative floor for integer cap
 return f

def add(fs, ids):
 f=Counter()
 for k in ids:f.update(fs[k])
 return f

def objective(f,style):
 # heuristic, not damage or EHP; equal point budget.
 rage=30+f['ragecap']+.5*f['gloryrage']
 off=math.log(1+(f['inc']+f['chaos']+.25*f['physical']+.65*f['frenzy_inc'])/220)+.55*math.log(1+f['speed']/70)+.9*math.log(1+rage*.01)+.80*math.log(1+rage*1.5/310)
 charges=.14*f['cap']+.002*f['extra_charge']
 defence=(.65*math.log(1+min(f['deflect'],70)/35)+math.log(1+(f['evasion']+f['armour']+f['es'])/180)+math.log(1+f['life_pct']/45+f['life']/500)+.006*f['res_chaos']+.002*f['flex_attr']+.002*f['eff']+.002*f['regen']+.001*f['accuracy']+.02*f['jewels'])
 return off+charges+style*defence

def tree(cls,style,anchor_order):
 st,n,g=class_tree(CLASSES[cls])
 if '59451' in anchor_order and '46554' in g:
  n['59451']={**NS['59451'],'attribute':False,'jewel':False}
  g['59451']={'46554'};g['46554'].add('59451')
 fs={k:feature(n[k],cls=='Titan') for k in g}
 # No unidentified unlock conditions or downside nodes.
 bad=[k for k in g if k!=st and any(t in norm(' '.join(n[k]['stats'])) for t in ('cannot deal','cannot gain','cannot recover','lose life','less maximum life','reduced maximum life'))]
 for k in bad:
  for v in g[k]:g[v].discard(k)
  del g[k]
 S={st}; f=Counter()
 for a in anchor_order:
  d,p=shortest(g,S)
  if a in d and len(S)-1+d[a]<=BUDGET:
   q=route(p,S,a);S.update(q);f.update(add(fs,q))
 while len(S)-1<BUDGET:
  d,p=shortest(g,S); best=None; old=objective(f,style)
  for k in d:
   if not 1<=d[k]<=min(6,BUDGET+1-len(S)) or not fs[k]:continue
   q=route(p,S,k); nf=f+add(fs,q)
   gain=(objective(nf,style)-old)/len(q)
   key=(gain,-len(q),-int(k))
   if best is None or key>best[0]:best=(key,q,nf)
  if best is None: raise RuntimeError('No route extension')
  _,q,f=best;S.update(q)
 assert len(S)-1==BUDGET and validate(g,st,S-{st})
 return dict(cls=cls,style=style,ids=sorted(S-{st},key=int),features=dict(add(fs,S-{st})),notables=[n[k]['name'] for k in sorted(S,key=int) if n[k].get('notable')])

def load_export(path):
 r=ET.fromstring(zlib.decompress(base64.urlsafe_b64decode(Path(path).read_text().strip())))
 stats={x.get('stat'):float(x.get('value')) for x in r.findall('.//PlayerStat')}
 s=r.find('Tree/Spec'); st,n,g=class_tree('Ranger')
 ids=(set(s.get('nodes').split(','))-set(s.find('WeaponSet2').get('nodes').split(',')))&set(g)-{st}
 f=add({k:feature(n[k]) for k in g},ids)
 return dict(features=dict(f),ids=sorted(ids),stats=stats,level=int(r.find('Build').get('level')))

def binom(n,p):
 return [(j,math.comb(n,j)*p**j*(1-p)**(n-j)) for j in range(n+1)]

@lru_cache(maxsize=None)
def generator(cap,target,p,base,mode):
 """Exact distribution of terminal charge count and expected number of Engage uses.
 At least one charge per successful generator action; generator damage not credited."""
 terminal=Counter()
 def walk(ch,prob,uses):
  if ch>=target:
   terminal[(ch,uses)]+=prob;return
  for x,pr in binom(base if mode=='per_charge' else 1,p):
   if pr>0:walk(min(cap,ch+base+x),prob*pr,uses+1)
 walk(0,1.,0)
 return tuple((ch,uses,pr) for (ch,uses),pr in terminal.items())

def strikes(ch,dbl):
 for d,p in ((1,1-dbl),(2,dbl)):
  if p:yield 4*ch*d,p

def sequence(n):return n+.05*n*(n-1)/2

def damage_pair(tier,rage):
 # Mean T2/T1 flat rolls per sword; 0% quality. Betrayal conversion assumed
 # legal and obtained. No credit for the bonded chaos increase or extra runes.
 if tier.startswith('P'):
  # Mean phys flat, % physical and hybrid physical/accuracy. No weapon quality.
  ph={'P2':(35.25,1.62,.70),'P1':(43.75,1.745,.77)}[tier]
  return 2*(51+ph[0])*(1+ph[1]+ph[2]),3*rage
 flat={'T3':196.,'T2':263.5,'T1':327.75}[tier]
 return 102.,2*(flat+1.5*rage)

def cycle(*,cls,f,tier,berserk,cap_policy,glory,gear_rage,curse,frozen,gen_mode,delay,nonweapon,baseline=False,regen=5.5,high=False,charge_glove=1,extra_level=0):
 # Base skills per quality; 4 strikes per charge, both weapons contribute once.
 f=Counter(f)
 if cls=='Acolyte of Chayula' and not baseline:f['chaos']+=11 # legal 8-point profile: Sap, Gift, Herald, Void Illusion
 cap=int(3+f['cap']+charge_glove)
 ragecap=30+int(f['ragecap'])+gear_rage+(int(f['gloryrage']) if glory else 0)
 # Baseline actual tree and gear. No assumed Advanced Thaumaturgy +5 cap.
 # Rageforged: spends 10 with 70% chance, grants 35% more while sufficient.
 effect=1+.69*berserk
 if cls=='Shaman' and not baseline:
  ragecap+=7;regen=max(regen,ragecap*.06); # Furious Wellspring conditional profile
 # equal ordinary global gear scaling; keep separately typed mods
 inc=1+(nonweapon+f['inc']+.8*f['frenzy_inc'])/100
 if baseline:
  phys=24.;cold=970+121.5
  flat=(phys*inc*(1-.30)+cold*(inc+(f['cold']+f['elemental'])/100+.60+.25)*(1-.45*(1-frozen))*1.25*(1+.13+.30*frozen))
  # Current extra 13% chaos from one Agnar and 15% extra elemental from the other
  # conservatively approximate 6% and 7.5% pair gains; not full rune model.
  flat+=cold*inc*(.065*(1-.25)+.075*(1-.35))
  aps=1.25*1.49*1.4*5.8
 else:
  aps=1.45*1.24*(1+(f['speed']+.8*f['frenzy_speed']+4)/100)*1.4*5.8
  # 4% residual speed after removing Treefingers, matched to actual export's 49% and 50% tree.
 # Baseline actual crit expected multiplier; new rares assumed noncrit 5% x2.
 crit=1.1532 if baseline else 1.05
 p=min(1.,(.5 if cls=='Deadeye' else 0)+f['extra_charge']/100+.30)
 dbl=(.75 if high else .625) if cls=='Deadeye' else .25
 target=cap if cap_policy=='full' else min(cap,3)
 gen=generator(cap,target,p,3,gen_mode)
 # Steady cycle: Eternal Rage replenishes spent Rage at 5.5/s; conservative
 # no on-hit rage credit during switch; offhand local Rage on Hit capped by
 # one proc / 0.5s, model as input 0-6/s only during main action.
 ntime=sum(pr*sum(q*n*(1/aps+delay) for n,q in strikes(ch,dbl)) for ch,u,pr in gen)
 gtime=sum(pr*u for ch,u,pr in gen)*1.05
 # Shaman has +5 rage cost on skills, subtract for Engage and Eviscerate.
 spent=7+(5*(1+gtime/1.05) if cls=='Shaman' and not baseline else 0)
 rate=regen+(0 if baseline else 4*ntime/(ntime+gtime))
 deficit=max(0,spent-rate*(ntime+gtime))
 # If net negative, assume markedly reduced sustainable rage; no fake steady cap.
 r0=ragecap if deficit<1e-8 else max(0,ragecap-spent*2)
 rbar=max(0,min(ragecap,r0-spent/2))
 if not baseline:
  physical,chaos=damage_pair(tier,rbar)
  # Chaos Attunement +20% extra Chaos, no old 50% penalty in 1.0.
  chaos+=(.20+(.04 if cls=='Acolyte of Chayula' else 0))*(physical+chaos)
  flat=physical*(inc+f['physical']/100+f['rage_phys']/100*rbar/10)*(1-.30)+chaos*(inc+f['chaos']/100)*(1-.25+curse)*(1+(.25 if curse else 0)*bool(f['wither_hit']))
 # matched level 25 base; optional rare gloves level advantage from same cap not automatic
 gem_ratio={0:1,1:4.15/3.85,2:4.47/3.85}[extra_level]
 more=1+.01*rbar*effect
 dmg=flat*crit*more*(1.35 if r0>=10 else 1.0)*gem_ratio
 burst=sum(pr*sum(q*sequence(n)*dmg for n,q in strikes(ch,dbl)) for ch,u,pr in gen)
 # Despair setup amortized: .7 s every 9 s plus applied delay not charged repeatedly.
 cursetime=(ntime+gtime)*(.7/9*bool(curse)+.6/20*bool(glory)) if not baseline else 0
 return dict(burst=burst,rate=burst/(ntime+gtime+cursetime),time=ntime+gtime+cursetime,active=ntime,gen=gtime,cap=cap,ragecap=ragecap,rage=rbar,life_loss_pct=rbar*.1 if berserk else 0,spirit=100+30*berserk+30*bool(f['wither_hit']),mean_strikes=sum(pr*sum(q*n for n,q in strikes(ch,dbl)) for ch,u,pr in gen),deficit=deficit)

def run(export):
 ref=load_export(export)
 plans=[]
 for cls in CLASSES:
  for style in (.35,2.0,4.0):
   for order in [('21537','63255','37276','8881'),('37276','8881','21537','63255','9323'),('59451','21537','63255','37276','8881')]:
    plans.append(tree(cls,style,order))
    print(cls,style,'rage',plans[-1]['features'].get('ragecap',0),'cap',plans[-1]['features'].get('cap',0),flush=True)
 plans.append(dict(cls='Deadeye',style=99,ids=ref['ids'],features=ref['features'],notables=[],control='current_tree'))
 result=[]; bases={}
 # Matched scenarios: frozen uptime, effective curse after enemy effect,
 # flat animation overhead and charge proc semantics. No Wither hit credit.
 scenarios=list(product((0.,.75,1.),(.0,.25,.49),('event','per_charge'),(.0,.05),(120,220), (False,True)))
 for i,(frozen,curse,mode,delay,gearinc,high) in enumerate(scenarios):
  for b in (False,True):
   bases[i,b]=max((cycle(cls='Deadeye',f=ref['features'],tier='T2',berserk=b,cap_policy=policy,glory=False,gear_rage=0,curse=0,frozen=frozen,gen_mode=mode,delay=delay,nonweapon=gearinc,baseline=True,high=high) for policy in ('full','three')),key=lambda x:x['rate'])
 for pi,p in enumerate(plans):
  for tier,b,pol,glory,gr,lv in product(('T3','T2','T1','P2','P1'),(False,True),('three','full'),(False,True),(4,10),(0,2)):
   vals=[];bursts=[]; vs=[]; times=[]; risks=[]; rages=[]
   for i,(frozen,curse,mode,delay,gearinc,high) in enumerate(scenarios):
    v=cycle(cls=p['cls'],f=p['features'],tier=tier,berserk=b,cap_policy=pol,glory=glory,gear_rage=gr,curse=curse,frozen=frozen,gen_mode=mode,delay=delay,nonweapon=gearinc,high=high,extra_level=lv)
    base=bases[i,b]
    vals.append(v['rate']/base['rate']);bursts.append(v['burst']/base['burst']);times.append(v['time']);risks.append(v['life_loss_pct']);rages.append(v['rage'])
    if frozen==.75 and curse==.25:vs.append(vals[-1])
   import statistics as s
   result.append(dict(plan=pi,cls=p['cls'],tier=tier,berserk=b,policy=pol,glory=glory,gear_rage=gr,extra_level=lv,min=min(vals),mid=s.median(vals),max=max(vals),matched=s.median(vs),burst=s.median(bursts),time=s.median(times),loss=s.median(risks),rage=s.median(rages),spirit=v['spirit'],spirit_with_defence=v['spirit']+55,win=sum(x>1 for x in vals)/len(vals)))
 out={'version':'DEV0.68','reference':{'level':ref['level'],'stats':{k:ref['stats'].get(k) for k in ('AverageDamage','TotalDPS','Speed','Spirit','SpiritUnreserved','LifeRegenRecovery','Life','FrenzyChargesMax','RageRegenRecovery')},'features':ref['features']},'scenarios':len(scenarios),'simulated':len(scenarios)*len(result),'plans':plans,'rows':result}
 (ROOT/'rage_swords_DEV0.68.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
 print('TOTAL',len(plans),len(result),out['simulated'])
 for cl in CLASSES:
  # non-perfect, ordinary rage gear, no extra gem levels or hypothetical glory uptime
  v=max((x for x in result if x['cls']==cl and x['tier']=='T2' and x['gear_rage']==4 and not x['glory'] and x['extra_level']==0 and x['berserk']),key=lambda x:x['matched'])
  print('T2',v)
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('export');a=p.parse_args();run(a.export)
