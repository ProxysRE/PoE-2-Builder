"""Greedy archetype-specific routes. Physical/chaos poison, minions, ballistae. No dynamic nodes."""
import json,re,math,collections
from pathlib import Path
import tree_plan as t,crossclass as cc
ROOT=Path(__file__).parent
def p(kind,tags,weapon,anchors):
    return {'kind':kind,'weapon':weapon,'boss':tags,'clear':tags,'anchors':anchors,'cdr':0,'freeze':0,'base_crit':.065}
PROFILES={
 'venom_bow':p('poison',{'physical':1,'chaos':1,'attack':1,'area':1,'projectile':1},'bow',[15986,63759]),
 'venom_assassin':p('poison',{'physical':1,'chaos':1,'attack':1,'area':1,'projectile':1},'bow',[61741]),
 'minion_army':p('minion',{},'sceptre',[33240]),
 'ballista':p('totem',{'physical':.6,'fire':1,'elemental':1,'attack':1,'area':1,'projectile':1},'crossbow',[58817]),
}
cc.PROFILES.update(PROFILES)
BASE_FEATURE=cc.score_features;BASE_UTIL=cc.util
def extra(lines):
    z=collections.Counter()
    for raw in lines:
        for s in t.plain(raw).splitlines():
            if any(k in s for k in (' while ',' against ',' if ',' recently',' when ',' on targets',' for each ',' per ',' on kill')):continue
            for key,pat in {
              'mag':r'(\d+)% (increased|reduced) magnitude of (?:poison|damaging ailments) you inflict',
              'duration':r'(\d+)% (increased|reduced) poison duration',
              'skill_duration':r'(\d+)% (increased|reduced) skill effect duration',
              'minion_damage':r'minions deal (\d+)% (increased|reduced) damage',
              'minion_phys':r'minions deal (\d+)% (increased|reduced) physical damage',
              'minion_speed':r'minions have (\d+)% (increased|reduced) attack and cast speed',
              'minion_attack':r'minions have (\d+)% (increased|reduced) attack speed',
              'minion_cast':r'minions have (\d+)% (increased|reduced) cast speed',
              'minion_life':r'minions have (\d+)% (increased|reduced) maximum life',
              'minion_eff':r'(\d+)% (increased|reduced) reservation efficiency of minion skills',
              'spirit_eff':r'(\d+)% (increased|reduced) spirit reservation efficiency of skills',
              'spirit_inc':r'(\d+)% (increased|reduced) spirit',
              'totem_dmg':r'(\d+)% (increased|reduced) totem damage',
              'totem_speed':r'attacks used by totems have (\d+)% (increased|reduced) attack speed',
              'totem_place':r'(\d+)% (increased|reduced) totem placement speed',
              'totem_duration':r'(\d+)% (increased|reduced) totem duration',
              }.items():
                m=re.fullmatch(pat,s)
                if m:z[key]+=int(m[1])*(1 if m[2]=='increased' else -1)
            for key,pat in {'stacks':r'targets can be affected by \+(\d+) of your poisons at the same time','spirit':r'\+(\d+) to spirit','ballista_limit':r'\+(\d+) to ballista totem limit','totem_limit':r'\+(\d+) to maximum number of summoned totems','minion_levels':r'\+(\d+) to level of all minion skills'}.items():
                m=re.fullmatch(pat,s)
                if m:z[key]+=int(m[1])
    return z
def score(n,p):
    z=BASE_FEATURE(n,p)
    if 'kind' in p:z.update(extra(n['stats']))
    return z
def util(f,p):
    def lg(n,d):return math.log(max(.1,1+n/d))
    value=BASE_UTIL(f,p)
    k=p.get('kind')
    if k=='poison':
        value+=100*lg(f['mag'],100)+40*lg(f['duration'],100)+80*lg(f['stacks'],1)
        if p is PROFILES['venom_assassin']:value-=80*lg(f['stacks'],1)+80*lg(f['duration'],100)
    elif k=='minion':
        value+=115*lg(f['minion_damage']+.65*f['minion_phys'],100)+90*lg(f['minion_speed']+.5*(f['minion_cast']+f['minion_attack']),100)+95*lg(f['minion_eff']+f['spirit_eff'],100)+60*lg(f['spirit'],200)+50*lg(f['spirit_inc'],100)+25*lg(f['minion_life'],100)+13*f['minion_levels']
    elif k=='totem':
        value+=120*lg(f['totem_dmg'],100)+75*lg(f['totem_speed'],100)+100*lg(f['ballista_limit']+f['totem_limit'],1)+15*lg(f['totem_place'],100)
    return value
def main():
    cc.score_features=score;cc.util=util
    queries=[('venom_bow','Ranger'),('venom_bow','Huntress'),('venom_assassin','Shadow'),('minion_army','Witch'),('minion_army','Mercenary'),('ballista','Mercenary'),('ballista','Warrior')]
    rows=[]
    for pr,cl in queries:
        r=cc.compute(pr,cl);rows.append(r);print(pr,cl,r.get('infeasible','ok'),flush=True)
    (ROOT/'dev09_routes.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
