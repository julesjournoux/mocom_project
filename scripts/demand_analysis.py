"""Volumes par mouvement (veh/h) à B1 et C1 : voitures du prof, routage au plus court chemin.
Sortie : movements.json  { "B1": {"A1B1>B1C1": {"peak": q, "mean": q}, ...}, ... }"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "scenario")
import re, json, collections, sumolib
net = sumolib.net.readNet(SC + "/ff_multimodal.net.xml")
cache = {}
def route(a, b):
    if (a, b) not in cache:
        p, _ = net.getShortestPath(net.getEdge(a), net.getEdge(b), vClass="passenger")
        cache[(a, b)] = [e.getID() for e in p] if p else []
    return cache[(a, b)]
PK = (1440, 2160)                       # 24-36 min : même pic que les vélos
pat = re.compile(r'<flow id="\w+" type="car" begin="(\d+)" end="(\d+)" probability="([\d.]+)".*?from="(\w+)" to="(\w+)"')
tot = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0.0]))
for line in open(ROOT + "/sumo/ff_heterogeneous.rou.xml"):
    m = pat.search(line)
    if not m: continue
    b, e, p, f, t = int(m[1]), int(m[2]), float(m[3]), m[4], m[5]
    cnt = p * (e - b)
    r = route(f, t)
    for x, y in zip(r, r[1:]):
        nd = net.getEdge(x).getToNode().getID()
        if nd in ("B1", "C1"):
            tot[nd][f"{x}>{y}"][0] += cnt
            if b >= PK[0] and e <= PK[1]: tot[nd][f"{x}>{y}"][1] += cnt
out = {nd: {k: {"mean": v[0] / 3600 * 3600, "peak": v[1] / (PK[1] - PK[0]) * 3600} for k, v in d.items()} for nd, d in tot.items()}
json.dump(out, open(SC + "/movements.json", "w"), indent=1)
for nd in out:
    print(nd, "total entrant pointe (veh/h):", round(sum(v["peak"] for v in out[nd].values())))
    for k, v in sorted(out[nd].items()): print("  ", k, round(v["peak"]), round(v["mean"]))
