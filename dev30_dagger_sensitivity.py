"""Independent holdouts for the selected automation route. Explicit uncertainty."""
import itertools,json
from dataclasses import replace,asdict
from dev30_dagger_automation import scenario,meanrun,ROOT
def run():
    base=scenario(automation='both',strategy='vortex',support_profile='rage',group_threshold=8)
    rows=[]
    for opener,threshold,arm,rate,cap in itertools.product(('auto','knives','stealth_knives'),(3,8,16),(False,True),(.4,1.),(22,42)):
        c=replace(base,opener=opener,group_threshold=threshold,arm_applies=arm,manifest_rate=rate,impale_cap=cap)
        rows.append(dict(config=asdict(c),result=meanrun(c,range(200,204))))
    # optimise only within conservative profiles; 42 stacks not a proven affordable affix
    eligible=[x for x in rows if x['config']['manifest_rate']==.4 and not x['config']['arm_applies'] and x['config']['impale_cap']==22]
    b=replace(base,**{k: max(eligible,key=lambda x:x['result']['dps15'])['config'][k] for k in ('opener','group_threshold')})
    hold=[]
    for duration,contact,arm,rate,combo,thresh in itertools.product((30,120),(.65,.8),(False,True),(.4,1.),(False,True),(200000,1000000)):
        c=replace(b,duration=duration,contact=contact,orbit_contact=.50 if contact==.65 else .65,
                  arm_applies=arm,manifest_rate=rate,spectral_combo=combo,threshold=thresh,ward_floor=100,rep_cost=47)
        hold.append(dict(config=asdict(c),result=meanrun(c,range(300,308))))
    (ROOT/'dagger_sensitivity_DEV0.30.json').write_text(json.dumps(dict(screen=rows,hold=hold),separators=(',',':'))+'\n')
    print('screen',len(rows),'hold',len(hold),'runs',len(rows)*4+len(hold)*8,'selected',b.opener,b.group_threshold)
    for x in sorted(eligible,key=lambda x:x['result']['dps15'],reverse=True):
        c=x['config'];r=x['result'];print('open',c['opener'],c['group_threshold'],r['dps5'],r['dps15'],r['dps'])
    for x in hold:
        c=x['config'];r=x['result']
        if c['contact']==.8 and c['threshold']==200000:print('hold',c['duration'],c['arm_applies'],c['manifest_rate'],c['spectral_combo'],round(r['dps']),round(r['dps5']),round(r['dps15']),round(r['ward_end']))
if __name__=='__main__':run()
