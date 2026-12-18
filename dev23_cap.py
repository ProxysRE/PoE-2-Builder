"""Charge capacity sensitivity, same combat model; gear opportunity cost not priced."""
from dev23_ascendancies import *
def run():
    rows=[]
    for asc,cap,source in product(("Deadeye","Amazon","neutral"),(3,4,5),("green_swap","mark")):
        c=AscConfig(asc=asc,role="boss",source=source,cap=cap,armour=9000,rare_hit=250,pack_hp=2200,family="prep",**LOAD)
        z=avg(c,8);rows.append(dict(config=asdict(c),result=z))
        print(asc,cap,source,z["normalized_dps"],z["swaps"],z["wasted"])
    (ROOT/"cap_DEV0.23.json").write_text(json.dumps(rows,indent=2)+"\n")
if __name__=="__main__":run()
