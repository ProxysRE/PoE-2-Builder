"""Sensitivity only: multiple Eternal Fervour nodes are not established obtainable.
Each additional node gets a scenario-specific opportunity cost, not a real seed.
"""
from dev26_support_sim import *
from dataclasses import replace
def run():
    pp=[p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"] in ("Ranger","Huntress") and p["layout"]=="normal"]
    rows=[]
    for p,role,ss,chance,cost in product(pp,("boss","map"),(("jewel",),("mark","blood","jewel")),(.1,.2,.3,.4),(0,15)):
        c=config(p,role,ss,eternal_mark="mark" in ss,mark_cdr="mark" in ss,lunar="mark" in ss,jewel_chance=chance,attrition=role=="boss")
        tree=dict(c.tree);tree["inc"]=max(0,tree.get("inc",0)-cost*int(round(chance*10)))
        c=replace(c,tree=tree)
        rows.append(dict(asc=c.asc,role=role,sources=ss,chance=chance,inc_loss=cost*int(round(chance*10)),seeds=4,result=avg(c)))
    (ROOT/"fervour_DEV0.26.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("ROWS",len(rows),"RUNS",4*len(rows))
    for role in ("boss","map"):
        for r in rows:
            if r["asc"]=="Amazon" and r["role"]==role and r["sources"]==("jewel",) and r["inc_loss"]>0:
                print(role,r["chance"],r["inc_loss"],r["result"]["dps" if role=="boss" else "kpm"])
if __name__=="__main__":run()
