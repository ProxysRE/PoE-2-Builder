import argparse,json
from .engine import Catalog
from .planner import example
from .adaptive import example as adaptive_example
from .economics import market_example
from .purchase import example as purchase_example
from .request import run_request
p=argparse.ArgumentParser(description="PoE2 crafting engine: DEV0.4 ring-model release")
p.add_argument("command",choices=["demo","catalog","adaptive","market","purchase","compare"])
p.add_argument("--trials",type=int,default=10000)
p.add_argument("--request",help="JSON input for compare")
a=p.parse_args()
if a.command=="demo": print(json.dumps(example(a.trials),indent=2))
elif a.command=="market": print(json.dumps(market_example(),indent=2))
elif a.command=="purchase": print(json.dumps(purchase_example(),indent=2))
elif a.command=="compare":
 if not a.request: p.error("compare requires --request")
 print(json.dumps(run_request(a.request),indent=2))
elif a.command=="adaptive": print(json.dumps(adaptive_example(),indent=2))
else:
 c=Catalog()
 print(json.dumps({"bases":len(c.bases),"mods":len(c.mods),"natural":len(c.natural),"guaranteed_currencies":len(c.guaranteed),
 "known_weights":sum(v["weight"] is not None for v in c.weights.values()),
 "unknown_weights":[k for k,v in c.weights.items() if v["weight"] is None]},indent=2))
