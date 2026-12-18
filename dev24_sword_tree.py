"""Connected real passive-tree routes for dual 1H swords, 1.0 snapshot.
Greedy multi-start heuristic; not a global optimum, no PoB import validation.
Shared charge cap, per-set point constraints and connectivity enforced.
"""
from collections import Counter
from pathlib import Path
import math,re,json
from tree_plan import class_tree,shortest,route,validate,plain
ROOT=Path(__file__).parent
CLASSES=("Ranger","Huntress","Duelist","Mercenary","Warrior","Shadow","Monk","Druid","Witch","Sorceress")
ANCHORS={"Fervour":"21537","Savagery":"63255","Short Temper":"10201","The Fabled Stag":"7847","Sundering":"2511"}
# Exclude multi-effect downsides which cannot be safely valued at this stage.
BAD=("blind you inflict","converted to life costs","damage is taken from mana before life",
     "less maximum life","cannot deal","cannot gain","cannot recover","lose life",
     "reduced damage taken from hits if","reduced maximum life")
DMG={"damage","physical damage","attack damage","melee damage","melee physical damage",
     "physical attack damage","damage with hits","damage with attacks","attack area damage","area damage"}
QUALS=(" while dual wielding"," with one handed melee weapons"," with one handed weapons"," with swords")
def norm(s):return " ".join(plain(s).split())
def parse_node(n):
    f=Counter()
    if n.get("attribute"):f["flex_attr"]+=5
    if n.get("jewel"):f["jewels"]+=1
    for raw in n["stats"]:
        s=norm(raw)
        if s=="+1 to maximum frenzy charges":f["cap"]+=1;continue
        if s=="20% chance when you gain a frenzy charge to gain an additional frenzy charge":f["extra_charge"]+=20;continue
        if s=="skills have 10% chance to not remove charges but still count as consuming them":f["preserve"]+=10;continue
        if s=="gain 5 rage on melee hit if you've spent a frenzy charge recently":f["rage_on_hit"]+=5;continue
        if s=="gain 1 rage on melee hit":f["rage_generic"]+=1;continue
        if s=="enemies you mark take 10% increased damage":f["mark_taken"]+=10;continue
        if s=="enemies you fully armour break cannot regenerate life":f["no_regen"]+=1;continue
        if s=="critical hits break 25% increased armour":f["break_crit"]+=25;continue
        if s=="every 10 rage also grants 12% increased physical damage":f["rage_phys"]+=12;continue
        if s=="recover 2% of maximum mana on kill":f["mana_kill"]+=2;continue
        if s=="recover 3% of maximum life on killing a bleeding enemy":f["life_bleed_kill"]+=3;continue
        if "sword skills used from ready stance" in s:f["ready_echo"]+=20;continue
        m=re.fullmatch(r'([+-]?\d+(?:\.\d+)?)% (increased|reduced) (.+)',s)
        if m:
            v=float(m[1])*(1 if m[2]=="increased" else -1);t=m[3]
            # Qualifiers that are true for both weapons / both damage skills.
            for q in QUALS:
                if t.endswith(q):t=t[:-len(q)];break
            # Explicit, separately tracked conditional stats. Do not equate to 100% uptime.
            if t=="damage if you've consumed a frenzy charge in the past 8 seconds":f["frenzy_inc"]+=v;continue
            if t=="skill speed if you've consumed a frenzy charge in the past 8 seconds":f["frenzy_speed"]+=v;continue
            if t=="critical damage bonus against enemies with fully broken armour":f["broken_crit"]+=v;continue
            if t=="critical damage bonus against unique enemies":f["boss_crit"]+=v;continue
            if t=="critical damage bonus against bleeding enemies":f["bleed_crit"]+=v;continue
            if t=="attack damage against bleeding enemies":f["bleed_inc"]+=v;continue
            if t=="damage if you've killed a bleeding enemy recently":f["clear_bleed_inc"]+=v;continue
            if t=="attack speed if you've killed recently":f["clear_speed"]+=v;continue
            if t=="mana cost efficiency of marks":f["mark_eff"]+=v;continue
            if t=="mana cost efficiency of channelling skills":f["channel_eff"]+=v;continue
            if t in DMG:f["inc"]+=v;continue
            if t in ("attack speed","melee attack speed","skill speed"):f["speed"]+=v;continue
            if t in ("critical hit chance","critical hit chance for attacks","critical chance"):f["crit"]+=v;continue
            if t in ("critical damage bonus","critical damage bonus for attack damage"):f["crit_bonus"]+=v;continue
            if t in ("cost efficiency","mana cost efficiency","mana cost efficiency of attacks","cost efficiency of attacks"):f["eff"]+=v;continue
            if t=="mana cost of skills":f["mana_cost_inc"]+=v;continue
            fields={"mana regeneration rate":"regen","maximum mana":"mana_pct","movement speed":"move",
                    "area of effect":"aoe","area of effect for attacks":"aoe","accuracy rating":"accuracy",
                    "armour":"armour","evasion rating":"evasion","evasion":"evasion","maximum life":"life_pct",
                    "maximum energy shield":"es","energy shield":"es","armour break duration":"break_duration",
                    "frenzy charge duration":"charge_duration","endurance, frenzy and power charge duration":"charge_duration",
                    "amount of mana leeched":"mana_leech_inc","amount of life leeched":"life_leech_inc",
                    "armour and evasion rating":"armour_evasion"}
            if t in fields:f[fields[t]]+=v;continue
            if t=="armour, evasion and energy shield":
                for a in ("armour","evasion","es"):f[a]+=v
                continue
        m=re.fullmatch(r'\+(\d+) to (strength|dexterity|intelligence)(?: and (strength|dexterity|intelligence))?',s)
        if m:
            f[m[2]]+=int(m[1])
            if m[3]:f[m[3]]+=int(m[1])
            continue
        m=re.fullmatch(r'\+(\d+) to (maximum mana|maximum life|accuracy rating|maximum energy shield)',s)
        if m:f[{"maximum mana":"mana","maximum life":"life","accuracy rating":"flat_accuracy","maximum energy shield":"flat_es"}[m[2]]]+=int(m[1]);continue
        m=re.fullmatch(r'\+(\d+)% to (fire|cold|lightning|chaos) resistance',s)
        if m:f["res_"+m[2]]+=int(m[1]);continue
        if s.startswith("sand disks have ") and "area of effect" in s:
            m=re.match(r'sand disks have (\d+)% (increased|reduced) area of effect',s)
            if m:f["disk_aoe"]+=int(m[1])*(1 if m[2]=="increased" else -1)
        if s.startswith("leech ") and "physical attack damage as mana" in s:
            m=re.match(r'leech (\d+(?:\.\d+)?)%',s)
            if m:f["mana_leech"]+=float(m[1])
    return f

def L(x,d):return math.log(max(.1,1+x/d))
def util(f,role):
    # This is explicitly a path-search heuristic, not the final 190-point score.
    crit= max(.01,min(1.,.15*(1+f["crit"]/100)))
    bonus=f["crit_bonus"]+.75*f["broken_crit"]+.65*f["bleed_crit"]+(f["boss_crit"] if role=="boss" else 0)
    crit_term=math.log((1+crit*(1+bonus/100))/1.15)
    inc=f["inc"]+.85*f["frenzy_inc"]+.65*f["bleed_inc"]+(f["clear_bleed_inc"]*.5 if role=="map" else 0)
    speed=f["speed"]+.85*f["frenzy_speed"]+(f["clear_speed"]*.5 if role=="map" else 0)
    offense=L(inc,200)+.85*L(speed,125)+crit_term
    # Conditional generation/preservation benefit prioritises charge engine.
    charges=.25*f["cap"]+.24*L(f["extra_charge"],100)+.38*L(f["preserve"],100)
    rage=.13*min(1,f["rage_on_hit"]/5)+.055*min(1,f["rage_generic"])+.002*f["rage_phys"]
    resource=.48*L(f["regen"],100)+.46*L(f["eff"]+(f["channel_eff"] if role=="map" else 0),100)-.45*L(f["mana_cost_inc"],100)+.25*L(f["mana"]+f["mana_pct"]*6,600)
    survival=.14*L(f["armour"]+f["armour_evasion"],100)+.20*L(f["evasion"]+f["armour_evasion"],100)+.24*L(f["life"]+f["life_pct"]*12,1400)+.10*L(f["es"]+f["flat_es"]/8,100)
    attrib=.12*L(f["flex_attr"]+f["strength"]+f["dexterity"]+f["intelligence"],100)
    accuracy=.16*L(f["accuracy"]+f["flat_accuracy"]/3,100)
    res=.002*sum(f["res_"+x] for x in ("fire","cold","lightning","chaos"))
    if role=="aux":
        # No fake DPS from a utility set, cap/charge generation is useful.
        return 2*(.25*f["cap"]+.24*L(f["extra_charge"],100))+.35*resource+.8*L(f["speed"],125)+.2*accuracy+survival+attrib+.04*L(f["charge_duration"],100)
    area=.20*L(f["aoe"],100)+.16*L(f["disk_aoe"],100)+.30*L(f["move"],40) if role=="map" else .05*L(f["aoe"],100)
    return offense+charges+rage+resource+survival+attrib+accuracy+res+area+.045*L(f["break_duration"],100)
def score(f,roles):return sum(util(f,r) for r in roles)/len(roles)
def summed(fs,ids):
    f=Counter()
    for k in ids:f.update(fs[k])
    return f

def greedy(g,nodes,fs,start,selected,budget,roles,anchors=(),max_path=7,variant=0):
    selected=set(selected)|{start};base=set(selected);f=summed(fs,selected-{start});alloc=[]
    for a in anchors:
        if a in selected:continue
        d,p=shortest(g,selected)
        if a not in d or d[a]>budget-len(alloc):return None
        path=route(p,selected,a)
        if any(nodes[k].get("unsafe") for k in path):return None
        alloc+=path;selected.update(path);f.update(summed(fs,path))
    while len(alloc)<budget:
        d,p=shortest(g,selected);cur=score(f,roles);best=None
        for v,dist in d.items():
            if not 1<=dist<=min(max_path,budget-len(alloc)):continue
            if not fs[v]:continue
            path=route(p,selected,v)
            if any(nodes[k].get("unsafe") for k in path):continue
            nf=f.copy();nf.update(summed(fs,path));gain=score(nf,roles)-cur
            # Slight policy variation encourages alternate path lengths.
            rank=(gain/(len(path)**(1.0 if variant==0 else .83)),-len(path),-int(v))
            if best is None or rank>best[0]:best=(rank,path,nf)
        if best is None:return None
        _,path,f=best;selected.update(path);alloc+=path
    assert len(alloc)==budget and len(set(alloc))==budget
    assert validate(g,start,selected-{start})
    return alloc,f

def plan(class_,layout="normal",total=113,variant=0):
    start,nodes,g=class_tree(class_)
    for n in nodes.values():n["unsafe"]=any(w in norm(" ".join(n["stats"])) for w in BAD)
    # Remove unsafe nodes from candidate paths rather than only skipping endpoints.
    for k in [k for k in g if nodes[k]["unsafe"] and k!=start]:
        for v in g[k]:g[v].discard(k)
        del g[k]
    fs={k:parse_node(nodes[k]) for k in g}
    if layout=="master":
        roles=(("boss",),("map",),("aux",));specific=30
    elif layout=="witchhunter":
        roles=(("boss",),("map",));specific=100 # at most 113 effective points; keep 13 shared.
    elif layout=="mark_split":
        roles=(("boss",),("map",));specific=24
    else:
        roles=(("boss","map"),("aux",));specific=24
    common_n=total-specific
    # Crucial permanent charge cap/shared generation. Shared budget may be
    # small for Witchhunter: allocate Fervour separately in every set instead.
    cores=([ANCHORS["Fervour"],ANCHORS["Savagery"],ANCHORS["Short Temper"]] if variant==0 else
           [ANCHORS["Fervour"],ANCHORS["Short Temper"],ANCHORS["Savagery"]])
    if layout=="witchhunter":cores=[]
    shared=greedy(g,nodes,fs,start,[],common_n,("boss","map"),cores,max_path=7,variant=variant)
    if shared is None:return None
    ids,common_features=shared;sets=[]
    for i,rs in enumerate(roles):
        forced=[ANCHORS["Fervour"],ANCHORS["Savagery"],ANCHORS["Short Temper"]] if layout=="witchhunter" else []
        sub=greedy(g,nodes,fs,start,ids,specific,rs,forced,max_path=7,variant=variant)
        if sub is None:return None
        keys,features=sub
        assert not set(keys)&set(ids)
        assert validate(g,start,ids+keys)
        sets.append(dict(roles=rs,ids=keys,allocation_ids=[nodes[k]["allocation_id"] for k in keys],features=dict(features),
                         score=score(features,rs),notables=[dict(id=k,name=nodes[k]["name"],stats=nodes[k]["stats"]) for k in keys if nodes[k]["notable"]]))
    # Auxiliary set stats not individually counted in the damage score.
    value=sum(util(next(Counter(s["features"]) for s in sets if r in s["roles"]),r) for r in ("boss","map"))
    # Shared cap must be stable on damage and utility sets; no third set for other classes.
    assert len({s["features"].get("cap",0) for s in sets})==1
    overlap=set.intersection(*(set(s["ids"]) for s in sets))
    if overlap:
        ids=ids+[k for k in sets[0]["ids"] if k in overlap]
        for s in sets:
            s["ids"]=[k for k in s["ids"] if k not in overlap]
            s["allocation_ids"]=[nodes[k]["allocation_id"] for k in s["ids"]]
            s["notables"]=[n for n in s["notables"] if n["id"] not in overlap]
            assert len(ids)+len(s["ids"])==total and validate(g,start,ids+s["ids"])
        common_features=summed(fs,ids)
    return dict(class_=class_,layout=layout,total=total,specific=specific,variant=variant,start=start,
        common=ids,common_allocation_ids=[nodes[k]["allocation_id"] for k in ids],common_features=dict(common_features),
        notables=[dict(id=k,name=nodes[k]["name"],stats=nodes[k]["stats"]) for k in ids if nodes[k]["notable"]],sets=sets,objective=value)

def run():
    plans=[]
    jobs=[(c,"normal") for c in CLASSES]+[("Duelist","master"),("Mercenary","witchhunter"),
        ("Ranger","mark_split"),("Huntress","mark_split")]
    for c,layout in jobs:
        # Two different anchor order/path-length priors only for main candidates.
        alternatives=[plan(c,layout,variant=v) for v in ((0,1) if c in ("Ranger","Huntress","Duelist","Mercenary") else (0,))]
        alternatives=[x for x in alternatives if x]
        if not alternatives:
            print("NO PLAN",c,layout,flush=True);continue
        r=max(alternatives,key=lambda x:x["objective"]);plans.append(r)
        print(c,layout,"objective",round(r["objective"],3),"common",len(r["common"]),"sets",[len(s["ids"]) for s in r["sets"]],
            "core",[(s["roles"], {k:s["features"].get(k,0) for k in ("inc","speed","crit","crit_bonus","frenzy_inc","cap","extra_charge","rage_on_hit","eff","regen","flex_attr")}) for s in r["sets"]],flush=True)
    (ROOT/"sword_trees_DEV0.24.json").write_text(json.dumps(plans,indent=2,ensure_ascii=False)+"\n")
    print("PLANS",len(plans))
if __name__=="__main__":run()
