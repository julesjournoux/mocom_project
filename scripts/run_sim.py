"""Lance le scénario multimodal avec un programme de feux donné et mesure les KPI.
usage : python run_sim.py <webster|teacher> <dossier_sortie> [seed]
 - KPI GLOBAUX : sorties SUMO (tripinfo avec émissions) -> kpi.py
 - KPI LOCAUX (B1, C1) : mesurés par TraCI à chaque seconde sur la zone = arêtes qui touchent B1 ou C1
 - Sécurité : SSM (TTC, DRAC, PET) écrits par SUMO, filtrés autour de B1 et C1 par kpi.py"""
import sys, os, json, csv, collections
import traci, sumolib
HERE = os.path.dirname(os.path.abspath(__file__)); SC = os.path.join(os.path.dirname(HERE), "scenario")
prog = sys.argv[1]; out = sys.argv[2]; seed = sys.argv[3] if len(sys.argv) > 3 else "1"
os.makedirs(out, exist_ok=True)
net = sumolib.net.readNet(os.path.join(SC, "ff_multimodal.net.xml"))
MY = ("B1", "C1")
zone = set(); incoming = {m: [] for m in MY}
for m in MY:
    nd = net.getNode(m)
    for e in nd.getIncoming(): zone.add(e.getID()); incoming[m] += [l.getID() for l in e.getLanes()]
    for e in nd.getOutgoing(): zone.add(e.getID())
    zone.add(f":{m}")                                    # préfixe des arêtes internes
def in_zone(road):
    return road in zone or road.startswith(":B1_") or road.startswith(":C1_")
def mode_of(vid):
    return "bus" if vid.startswith("bus") else "bike" if vid.startswith("bike") else "car"

adds = f"{SC}/busstops.add.xml,{SC}/tls_webster.add.xml,{SC}/tls_teacher.add.xml"
cmd = ["sumo", "-c", os.path.join(SC, "group01_fixed.sumocfg"), "--additional-files", adds, "--seed", seed,
       "--tripinfo-output", f"{out}/tripinfo.xml", "--tripinfo-output.write-unfinished", "true",
       "--summary-output", f"{out}/summary.xml", "--device.emissions.probability", "1",
       "--no-warnings", "true", "--no-step-log", "true"]
if os.environ.get("SSM", "1") == "1":       # SSM = lent : SSM=0 pour comparer rapidement des plans
    cmd += ["--device.ssm.probability", "1", "--device.ssm.measures", "TTC DRAC PET",
            "--device.ssm.thresholds", "3.0 3.0 2.0", "--device.ssm.range", "40", "--device.ssm.extratime", "5",
            "--device.ssm.file", f"{out}/ssm.xml", "--device.ssm.write-positions", "true"]
traci.start(cmd)
# SUMO active par défaut le DERNIER programme chargé : on force donc explicitement le programme voulu
for m in MY: traci.trafficlight.setProgram(m, prog)   # "webster" or "teacher"

acc = {md: collections.Counter() for md in ("car", "bus", "bike")}
seen = {md: set() for md in acc}
state = {}                                   # vid -> (dernière vitesse, était dans la zone)
queue_rows = []
bus_cross = {m: collections.defaultdict(list) for m in MY}   # horaires de passage des bus au carrefour
bus_last_edge = {}
t = 0
while traci.simulation.getMinExpectedNumber() > 0 and t < 3600:
    traci.simulationStep(); t += 1
    for v in traci.vehicle.getIDList():
        road = traci.vehicle.getRoadID(v)
        md = mode_of(v)
        if md == "bus":                      # passage du bus dans le carrefour (arête interne) : première seconde
            for m in MY:
                if road.startswith(f":{m}_") and bus_last_edge.get(v) != road[:len(m)+1]:
                    bus_cross[m][traci.vehicle.getRouteID(v)].append(t)
            bus_last_edge[v] = road[:3] if road.startswith(":") else road
        if not in_zone(road):
            state.pop(v, None); continue
        sp = traci.vehicle.getSpeed(v)
        a = acc[md]; seen[md].add(v)
        a["veh_s"] += 1
        a["wait_s"] += 1 if sp < 0.1 else 0
        vmax = max(traci.vehicle.getAllowedSpeed(v), 0.1)
        a["timeloss_s"] += max(0.0, 1 - sp / vmax)
        prev = state.get(v)
        if prev is not None and prev >= 0.5 and sp < 0.1: a["stops"] += 1
        state[v] = sp
        a["co2_mg"] += traci.vehicle.getCO2Emission(v)
        a["nox_mg"] += traci.vehicle.getNOxEmission(v)
        a["fuel_mg"] += traci.vehicle.getFuelConsumption(v)
    if t % 10 == 0:
        row = {"t": t}
        for m in MY:
            row[f"queue_{m}"] = sum(traci.lane.getLastStepHaltingNumber(l) for l in incoming[m])
            row[f"queue_bike_{m}"] = sum(traci.lane.getLastStepHaltingNumber(l) for l in incoming[m] if l.endswith("_0") and l[0] in "BD" and l[2] in "BD")
        queue_rows.append(row)
traci.close()
res = {md: {**dict(acc[md]), "vehicles": len(seen[md])} for md in acc}
json.dump({"program": prog, "seed": seed, "local": res, "bus_cross": {m: {k: v for k, v in d.items()} for m, d in bus_cross.items()}},
          open(f"{out}/local.json", "w"), indent=1)
with open(f"{out}/queues.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(queue_rows[0])); w.writeheader(); w.writerows(queue_rows)
print("done", prog, seed)
