"""Sensitivity to unverified Greentusk yield, weapon hit range, mana recovery.
Compare the same allocated tree with no extra boot cap or 1 additional cap.
"""
from dev24_tree_combat import *
from dataclasses import replace
def run():
    plans=json.loads((ROOT/"sword_trees_DEV0.24.json").read_text())
    rows=[]
    for p,yield_n,regen,hit in product((x for x in plans if x["layout"]=="normal" and x["class_"] in ("Ranger","Huntress","Mercenary")), (1,3),(15.,30.),(100.,250.)):
        c=replace(config(p,"boss",hit,9000.,0,regen),green_yield=yield_n)
        rows.append(dict(class_=p["class_"],config=asdict(c),result=avg(c)))
    (ROOT/"tree_sensitivity_DEV0.24.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("SENSITIVITY",len(rows),"RUNS",len(rows)*6)
    for r in rows:
        c=r["config"];z=r["result"]
        if c["rare_hit"]==250 and c["regen_base"]==30:print(r["class_"],c["green_yield"],z["normalized_dps"],z["swaps"])
if __name__=="__main__":run()
