import argparse,json
from .engine import Catalog
from .planner import example
p=argparse.ArgumentParser(description="PoE2 crafting engine: first ring-model release")
p.add_argument("command",choices=["demo","catalog"])
p.add_argument("--trials",type=int,default=10000)
a=p.parse_args()
if a.command=="demo": print(json.dumps(example(a.trials),indent=2))
else:
 c=Catalog()
 print(json.dumps({"bases":len(c.bases),"mods":len(c.mods),"natural":len(c.natural),
 "known_weights":sum(v["weight"] is not None for v in c.weights.values()),
 "unknown_weights":[k for k,v in c.weights.items() if v["weight"] is None]},indent=2))
