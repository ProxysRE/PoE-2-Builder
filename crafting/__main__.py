import argparse,json
from .engine import Catalog
from .planner import example
from .adaptive import example as adaptive_example
from .economics import market_example
p=argparse.ArgumentParser(description="PoE2 crafting engine: DEV0.3 ring-model release")
p.add_argument("command",choices=["demo","catalog","adaptive","market"])
p.add_argument("--trials",type=int,default=10000)
a=p.parse_args()
if a.command=="demo": print(json.dumps(example(a.trials),indent=2))
elif a.command=="market": print(json.dumps(market_example(),indent=2))
elif a.command=="adaptive": print(json.dumps(adaptive_example(),indent=2))
else:
 c=Catalog()
 print(json.dumps({"bases":len(c.bases),"mods":len(c.mods),"natural":len(c.natural),"guaranteed_currencies":len(c.guaranteed),
 "known_weights":sum(v["weight"] is not None for v in c.weights.values()),
 "unknown_weights":[k for k,v in c.weights.items() if v["weight"] is None]},indent=2))
