from dev25_sources import *
def run():
    pp=[p for p in json.loads((ROOT/"sword_trees_DEV0.24.json").read_text()) if p["class_"] in ("Ranger","Huntress") and p["layout"]=="normal"]
    rows=[]
    for p,hp,family,ss in product(pp,(2200,6600,15000),("cyclone","prep"),((),("mark",),("green",),("jewel",),("mark","blood","jewel"),("mark","blood","pin","dash"),("green","mark","blood","jewel","pin"))):
        c=make(p,"map",ss,pack_hp=hp,family=family)
        rows.append(dict(asc=c.asc,hp=hp,family=family,sources=ss,result=avg(c)))
    (ROOT/"sources_map_DEV0.25.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("MAP",len(rows),"RUNS",4*len(rows))
if __name__=="__main__":run()
