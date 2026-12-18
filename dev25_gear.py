from dev25_sources import *
from dataclasses import replace
def run():
    pp=[p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"] in ("Ranger","Huntress") and p["layout"] in ("normal","mark_split")]
    rows=[]
    for p,role,ss in product(pp,("boss","map"),(("mark",),("mark","blood"),("jewel",),("mark","blood","jewel"),("mark","blood","pin"),("green",),("green","mark","blood","jewel","pin"))):
        if p["layout"]=="mark_split" and "green" in ss:continue
        c=make(p,role,ss)
        for tag,kw in (("baseline",{}),("idol",dict(gear_extra=.15)),("core",dict(gear_extra=.5)),("idol_cap",dict(gear_extra=.15,cap=c.cap+1)),("core_cap",dict(gear_extra=.5,cap=c.cap+1)),("core_aux",dict(gear_extra=.5,core_set="green"))):
            if tag=="core_aux" and "green" not in ss:continue
            z=avg(replace(c,**kw))
            rows.append(dict(asc=c.asc,role=role,layout=p["layout"],sources=ss,tag=tag,result=z))
    (ROOT/"sources_gear_DEV0.25.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("GEAR",len(rows),"RUNS",4*len(rows))
if __name__=="__main__":run()
