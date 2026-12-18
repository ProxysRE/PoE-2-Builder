"""Allocate Resonance in the actual 1.0 tree, including travel and point cost."""
from dev24_sword_tree import *
from tree_plan import NS
RES="25520";CRANIAL="63451"
def resonance_plan(cl,cranial=False,total=113):
    start,nodes,g=class_tree(cl)
    n=NS[RES];nodes[RES]={**n,"allocation_id":RES,"attribute":False,"jewel":False}
    g[RES]=set(v for v in n["in"]+n["out"] if v in nodes)
    for v in g[RES]:g[v].add(RES)
    for n in nodes.values():n["unsafe"]=any(w in norm(" ".join(n["stats"])) for w in BAD)
    for k in list(g):
        if nodes[k]["unsafe"] and k!=start:
            for v in g[k]:g[v].discard(k)
            del g[k]
    fs={k:parse_node(nodes[k]) for k in g}
    # This is permanent, not a cheap weapon-set toggle; no separate native source tree.
    anchors=[RES,ANCHORS["Fervour"],ANCHORS["Savagery"],ANCHORS["Short Temper"]]+([CRANIAL] if cranial else [])
    common=greedy(g,nodes,fs,start,[],89,("boss","map"),anchors)
    if common is None:return None
    ids,features=common
    assert RES in ids
    sets=[]
    for role in ("boss","map"):
        sub=greedy(g,nodes,fs,start,ids,total-len(ids),(role,))
        if sub is None:return None
        keys,f=sub
        assert validate(g,start,ids+keys)
        sets.append(dict(roles=[role],ids=keys,allocation_ids=[nodes[k]["allocation_id"] for k in keys],features=dict(f)))
    return dict(class_=cl,layout="resonance_cranial" if cranial else "resonance",start=start,common=ids,
                common_allocation_ids=[nodes[k]["allocation_id"] for k in ids],sets=sets,total=total,specific=24)
def run():
    pp=[resonance_plan(cl,cranial) for cl in ("Huntress","Ranger","Warrior","Monk","Mercenary","Duelist") for cranial in (False,True)]
    pp=[p for p in pp if p]
    (ROOT/"resonance_trees_DEV0.26.json").write_text(json.dumps(pp,indent=2)+"\n")
    for p in pp:print(p["class_"],p["layout"],[(s["roles"],s["features"].get("inc"),s["features"].get("speed")) for s in p["sets"]])
if __name__=="__main__":run()
