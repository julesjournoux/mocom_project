"""Refait les resultats du livrable 1 : 2 plans (Webster 'std_c120' et plan du prof 'teacher') x 3 graines.
Ecrit results/d1/kpi_final.json, queue_series_300s.json et safety_s1.json (les fichiers lus par le notebook).
usage (depuis la racine) :  python scripts/reproduce_d1.py          (environ 15 a 25 minutes)
Prerequis : python scripts/build_net.py, make_demand.py, demand_analysis.py, make_tls.py deja lances,
            et SUMO_HOME defini (environnement conda mocom)."""
import os, sys, csv, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import kpi
PLANS, SEEDS = ["std_c120", "teacher"], [1, 2, 3]
RUNS = os.path.join(ROOT, "runs", "d1"); OUT = os.path.join(ROOT, "results", "d1")
os.makedirs(RUNS, exist_ok=True); os.makedirs(OUT, exist_ok=True)

jobs = [(p, s) for p in PLANS for s in SEEDS]
running = []
def launch(p, s):
    env = dict(os.environ, SSM="1" if s == 1 else "0")          # la securite (SSM, lent) seulement pour la graine 1
    return subprocess.Popen([sys.executable, os.path.join(HERE, "run_sim.py"), p, f"{RUNS}/{p}_s{s}", str(s)], env=env)
while jobs or running:
    while jobs and len(running) < 2: running.append(launch(*jobs.pop(0)))
    running = [r for r in running if r.poll() is None]
    if running: running[0].wait() if len(running) >= 2 or not jobs else None

final, safety, queue = {}, {}, {}
for p in PLANS:
    acc, cnt = [0.0] * 12, [0] * 12
    for s in SEEDS:
        d = f"{RUNS}/{p}_s{s}"
        final[f"{p}_s{s}"] = {"global_": kpi.global_kpi(d), "local": kpi.local_kpi(d)}
        if s == 1: safety[f"{p}_s1"] = kpi.safety_kpi(d)
        for r in csv.DictReader(open(f"{d}/queues.csv")):
            b = (int(r["t"]) - 1) // 300; acc[b] += int(r["queue_B1"]) + int(r["queue_C1"]); cnt[b] += 1
    queue[p] = [a / c for a, c in zip(acc, cnt)]
json.dump(final, open(f"{OUT}/kpi_final.json", "w"), indent=1, default=str)
json.dump(safety, open(f"{OUT}/safety_s1.json", "w"), indent=1)
json.dump(queue, open(f"{OUT}/queue_series_300s.json", "w"), indent=1)
print("ecrit dans", OUT)
