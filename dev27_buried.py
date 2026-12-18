"""Buried Blade throughput/opportunity bounds, not actual DPS.
Ready attacks at an explicit interval; one or several blades per cast is
a sensitivity, not a claim about Earthrend's Ready Stance projectile count.
"""
from itertools import product
from pathlib import Path
import csv,math
ROOT=Path(__file__).parent
def calc(period,created,cast,coverage,main_rate,seething,multi,cdr,seconds=120.):
    blades=[];floating=[];shots=0;consumed=0;new=0;cost=0.;direct=0.;base=0.;buff=0.;t=0.
    nxt_cast=0.;nxt_liq=2/(1+cdr) if seething else math.inf
    busy=0.;dt=.025
    while t<seconds-1e-8:
        blades=[x for x in blades if x>t+1e-8];floating=[x for x in floating if x>t+1e-8]
        if t>=nxt_cast-1e-8:
            # One ready skill triggers accumulated projectiles once. No
            # credit for readiness without spending its assumed time.
            shots+=len(floating);floating=[]
            blades=(blades+[t+8]*created)[-10:];new+=created
            busy=t+cast;nxt_cast+=period;cost+=34*1.3*.6
            # One fissure contact + chance of eruption overlap. No multi-hit
            # from every blade assumed unless explicitly varied via coverage.
            direct+=.94+.78*created*coverage
        if t>=nxt_liq-1e-8:
            nxt_liq+=2/(1+cdr)
            if blades and len(floating)<11:
                blades.pop(0);consumed+=1
                floating+=( [t+18]*min(11-len(floating),2 if multi else 1))
        stacks=min(5,len(blades)*coverage)
        if t>=busy:
            base+=main_rate*dt;buff+=main_rate*dt*.04*stacks
        t+=dt
    proj=shots*3.27*(.75 if multi else 1.)*1.3*coverage
    return dict(relative=(base+buff+direct+proj)/(seconds*main_rate),main_coeff=base/seconds,galvanising= buff/seconds,
                earthrend=direct/seconds,seething_coeff=proj/seconds,shots=shots,consumed=consumed,created_total=new,mana=cost/seconds,spirit=30*seething)
def main():
    rows=[]
    for period,created,cast,coverage,main_rate,seething in product((2.,4.,6.),(1,3,5),(.4,.8),(0.5,1.),(10.,20.,40.),(False,True)):
        for multi,cdr in ((False,0.),) if not seething else ((False,.3),(False,.7),(True,.7)):
            kw=dict(period=period,created=created,cast=cast,coverage=coverage,main_rate=main_rate,seething=seething,multi=multi,cdr=cdr)
            rows.append(dict(**kw,**calc(**kw)))
    with (ROOT/"buried_DEV0.27.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("ROWS",len(rows))
    for rate in (10.,20.,40.):
        for sea in (False,True):
            subset=[r for r in rows if r["main_rate"]==rate and r["seething"]==sea and r["created"]==1 and r["coverage"]==.5]
            print(rate,sea,max(subset,key=lambda r:r["relative"]))
if __name__=="__main__":main()
