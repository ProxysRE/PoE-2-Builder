import argparse,json
from .engine import Catalog,ITEM_CLASSES
from .planner import example
from .adaptive import example as adaptive_example
from .economics import market_example
from .purchase import example as purchase_example
from .request import run_request
from .stats import brimstone_example
p=argparse.ArgumentParser(description="PoE2 crafting engine: DEV0.15 league-aware crafting")
p.add_argument("command",choices=["demo","catalog","adaptive","market","purchase","compare","ring-case","vest-case","amulet-cases","vest-finishing","finish","vest-multi","vest-abyss","siphoner-example","availability"])
p.add_argument("--item-class",choices=ITEM_CLASSES,default="rings")
p.add_argument("--trials",type=int,default=10000)
p.add_argument("--request",help="JSON input for compare")
p.add_argument("--league",default="Conquerors of Wraeclast")
p.add_argument("--currency",action="append",help="Currency name to check; repeat for multiple names")
a=p.parse_args()
if a.command=="availability":
 from .availability import status,catalogue
 print(json.dumps([status(n,a.league) for n in a.currency] if a.currency else catalogue(a.league),indent=2))
elif a.command=="demo": print(json.dumps(example(a.trials),indent=2))
elif a.command=="finish":
 if not a.request: p.error("finish requires --request")
 from .finish_request import run_finish_request
 print(json.dumps(run_finish_request(a.request),indent=2))
elif a.command=="siphoner-example":
 from .siphoner import example as siphoner_example
 print(json.dumps(siphoner_example(),indent=2))
elif a.command=="vest-abyss":
 from .abyss_planning import vest_abyss_case
 print(json.dumps(vest_abyss_case(),indent=2))
elif a.command=="vest-multi":
 from .multi_marks import vest_multi_case
 print(json.dumps(vest_multi_case(),indent=2))
elif a.command=="vest-finishing":
 from .finishing import vest_finishing
 print(json.dumps(vest_finishing(),indent=2))
elif a.command=="vest-case":
 from .case_studies import vest_case
 print(json.dumps(vest_case(),indent=2))
elif a.command=="amulet-cases":
 from .case_studies import amulet_checks
 print(json.dumps(amulet_checks(),indent=2))
elif a.command=="ring-case": print(json.dumps(brimstone_example(),indent=2))
elif a.command=="market": print(json.dumps(market_example(),indent=2))
elif a.command=="purchase": print(json.dumps(purchase_example(),indent=2))
elif a.command=="compare":
 if not a.request: p.error("compare requires --request")
 print(json.dumps(run_request(a.request),indent=2))
elif a.command=="adaptive": print(json.dumps(adaptive_example(),indent=2))
else:
 c=Catalog(a.item_class)
 print(json.dumps({"bases":len(c.bases),"base_pools":len(c.pools) or 1,"mods":len(c.mods),"natural":len(c.natural),"guaranteed_currencies":len(c.guaranteed),
 "pool_coverage":{p:{"known":sum(v is not None for v in c.pool_weights.get(p,{}).values()),"total":sum(k in ids for k in c.natural)} for p,ids in c.pools.items()} if c.pool_weights else None,
 "known_weights":sum(v["weight"] is not None for v in c.weights.values()),
 "unknown_weights":[k for k,v in c.weights.items() if v["weight"] is None]},indent=2))
