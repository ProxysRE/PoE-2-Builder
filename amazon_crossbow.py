"""Crossbow alternative: conditional prefix and Riven Armour scenarios.
The affix ranges in TOP are from PoE2DB's crossbow-specific table (not trap/bow).
LOWER is illustrative weaker inputs, not an asserted exact tier or market price.
"""
from pathlib import Path
import json,itertools,math,re
from tree_plan import IX
from build_configs import group
ROOT=Path(__file__).resolve().parent
TOP={'phys_pct':174.5,'flat_phys':(37+55+63+94)/4,'hybrid_pct':77,'hybrid_acc':187.5,'accuracy':600.5}
LOWER={'phys_pct':120,'flat_phys':40,'hybrid_pct':50,'hybrid_acc':125,'accuracy':350}
FAMILIES=('phys_pct','flat_phys','hybrid','accuracy')
def weapon_hit(base,selection,values):
    p=values['phys_pct'] if 'phys_pct' in selection else 0
    f=values['flat_phys'] if 'flat_phys' in selection else 0
    h=values['hybrid_pct'] if 'hybrid' in selection else 0
    a=(values['hybrid_acc'] if 'hybrid' in selection else 0)+(values['accuracy'] if 'accuracy' in selection else 0)
    return (base+f)*(1+(p+h)/100)+.25*a
def riven_cycle(aps,reload,window,setup,heavy_hit_multiplier=1.,rapid_multiplier=1.):
    # Starting with full magazine, repeat cycles at window expiration. Count actual
    # whole hits and pay reload time only if exhausting a magazine. Ignore all
    # setup damage and unbroken armour effects in the reference.
    rps=aps*5.5
    def shots(t):
        full=math.floor(t/(100/rps+reload))
        rest=t-full*(100/rps+reload)
        return full*100+min(100,math.floor(rest*rps+1e-8))
    n=shots(window)
    n0=shots(window+setup)
    riven=.05*5.8*heavy_hit_multiplier
    d=(.94*rapid_multiplier+riven)*n/(window+setup)
    b=.94*rapid_multiplier*n0/(window+setup)
    return {'shots':n,'baseline_shots':n0,'added_W_per_hit':round(riven,4),'W_per_s':round(d,4),'baseline_W_per_s':round(b,4),'ratio':round(d/b,4) if b else None}
def main():
    conf={'class':'Huntress','ascendancy':'Amazon','ascendancy_ids':['46071','9294','528','41008','35033','55796','43095','35187'],'start':'41736'}
    nodes={n['id']:n for n in IX['nodes'] if n['asc']=='Huntress1'}
    picked=set(conf['ascendancy_ids'])|{conf['start']};seen={conf['start']}
    while True:
        t=seen|{v for k in seen for v in nodes[k]['in']+nodes[k]['out'] if v in picked}
        if t==seen:break
        seen=t
    assert seen==picked and len(picked)==9
    conf['support_groups']=[
      group('Armour Piercing Rounds',['ArmourPiercingBoltsPlayer'],['Brutality II','Rapid Attacks II']),
      group('High Velocity Rounds',['HighVelocityRoundsPlayer'],['Pure Brutality','Heft','Longshot II']),
      group('Rapid Shot',['RapidShotPlayer'],['Elemental Armament II','Fire Attunement','Rapid Attacks II']),
      group('Galvanic Rounds clear',['GalvanicRoundsPlayer'],['Elemental Armament II','Lightning Attunement','Rapid Attacks II'])]
    out={'note':'Before global damage, resistance, crit, hit chance, mana and enemy-specific setup costs; conditional benchmark only. No Full Salvo, Open Weakness, heat spending, or second hit scaling assumed. Lower rolls are illustrative; higher ones are actual top tier crossbow ranges. Each cycle idealizes fresh magazine.','config':conf,'item_roll_inputs':{'lower':LOWER,'top':TOP},'prefix_search':[],'riven_scenarios':[]}
    for b in IX['bases']:
        if b['name'] not in ('Intricate Crossbow','Elegant Crossbow','Stout Crossbow') or b['hidden']:continue
        w={k:float(v) for k,v in re.findall(r'(\w+) = ([\d.]+)',b['weapon'])}
        base=(w['PhysicalMin']+w['PhysicalMax'])/2
        for stage,values in [('lower',LOWER),('top',TOP)]:
            for count in (2,3):
                c=[{'prefixes':p,'mean_physical_including_penetrate':round(weapon_hit(base,p,values),2)} for p in itertools.combinations(FAMILIES,count)]
                out['prefix_search'].append({'base':b['name'],'stage':stage,'prefix_count':count,'options':sorted(c,key=lambda x:-x['mean_physical_including_penetrate'])})
        for time in (4,6,10):
            for setup in (1,2,3):
                for support in (1,1.3):
                    out['riven_scenarios'].append({'base':b['name'],'riven_hit_mult':support,'riven_duration_s':time,'setup_s':setup,**riven_cycle(w['AttackRateBase'],w['ReloadTimeBase']/2,time,setup,support)})
    (ROOT/'amazon_crossbow.json').write_text(json.dumps(out,indent=2))
    print('Amazon: prefix combinations',sum(len(q['options']) for q in out['prefix_search']),'Riven scenarios',len(out['riven_scenarios']))
    print([x for x in out['prefix_search'] if x['base']=='Intricate Crossbow' and x['prefix_count']==3])
    print([x for x in out['riven_scenarios'] if x['base']=='Intricate Crossbow' and x['riven_duration_s']==10 and x['riven_hit_mult']==1.3])
if __name__=='__main__':main()
