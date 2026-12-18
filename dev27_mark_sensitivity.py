"""Cross-check Charged Mark without hypothetical Fervour jewel."""
from dev27_alternatives import *
class RefreshSim(AltSim):
    def cyclone(self):
        if (self.c.charged_mark and self.t>=self.ground_end and self.t>=self.mark_cd
            and self.mark_target is None and self.target() is not None):
            if self.mark():return True
        return super().cyclone()
def run():
    pp=[p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"] in ("Ranger","Huntress") and p["layout"]=="normal"]
    rows=[]
    for p,ss,contact in product(pp,(("mark","blood"),("mark","blood","jewel"),("green","mark")),(.65,1.)):
        for mode,coverage in (("lunar",0.),("charged",.5),("charged",1.),("cyclone_lunar",0.),("cyclone_charged",.5),("cyclone_charged",1.)):
            c=build(p,"boss",ss,contact=contact,eternal_mark=True,mark_cdr=True,blood_cdr="blood" in ss,
                    rage_link=True,attrition=True,family="cyclone" if mode.startswith("cyclone") else "prep",
                    lunar=mode.endswith("lunar"),charged_mark=mode.endswith("charged"),ground_contact=coverage)
            a=[RefreshSim(c,s).run() for s in range(6)]
            rows.append(dict(asc=c.asc,sources="+".join(ss),contact=contact,mode=mode,coverage=coverage,
                **{k:round(statistics.mean(z[k] for z in a),4) for k in a[0]}))
    with (ROOT/"mark_sensitivity_DEV0.27.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("ROWS",len(rows),"RUNS",6*len(rows))
    for r in rows:
        if r["asc"]=="Amazon" and not r["mode"].startswith("cyclone"):print(r["sources"],r["contact"],r["mode"],r["coverage"],r["dps"],r["mana"],r["swaps"])
if __name__=="__main__":run()
