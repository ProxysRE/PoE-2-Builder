from dev26_support_sim import *
def run():
    pp=[p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"] in ("Ranger","Huntress") and p["layout"]=="normal"]
    rows=[]
    for p,hp,ss,enhance,herald in product(pp,(2200,6600,15000),(("jewel",),("mark","blood","jewel"),("green","mark"),("blood",)),(False,True),(False,True)):
        c=config(p,"map",ss,family="prep",pack_hp=hp,eternal_mark=enhance and "mark" in ss,mark_cdr=enhance and "mark" in ss,
                 blood_cdr=enhance and "blood" in ss,lunar=enhance and "mark" in ss,rage_link=enhance,deadly_herald=herald)
        rows.append(dict(asc=c.asc,role="map",hp=hp,sources=ss,enhanced=enhance,deadly=herald,seeds=4,result=avg(c)))
    (ROOT/"map_links_DEV0.26.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("ROWS",len(rows),"RUNS",4*len(rows))
    for asc,hp in product(("Amazon","Deadeye"),(2200,6600,15000)):
        r=max((a for a in rows if a["asc"]==asc and a["hp"]==hp),key=lambda x:x["result"]["kpm"])
        print(asc,hp,r["sources"],r["enhanced"],r["deadly"],r["result"]["kpm"])
if __name__=="__main__":run()
