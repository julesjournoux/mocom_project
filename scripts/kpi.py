"""Post-traitement des KPI. usage : python kpi.py <dossier_resultats> -> kpi_summary.json + tableau.
Familles : efficacité (temps perdu, attente, arrêts, files), sécurité (SSM : TTC, DRAC, PET), environnement (CO2, NOx, carburant).
Par mode (voiture, bus, vélo), en LOCAL (zone B1+C1, mesurée par TraCI) et en GLOBAL (réseau, tripinfo).
Indicateur par personne : on pondère par l'occupation (voiture 1,3 ; bus 25 ; vélo 1 : hypothèses)."""
import sys, os, json, glob, csv, re, statistics as st, xml.etree.ElementTree as ET
OCC = {"car": 1.3, "bus": 25.0, "bike": 1.0}
CENTERS = {"B1": (200.0, 200.0), "C1": (400.0, 200.0)}
R_LOCAL = 50.0                                   # rayon autour du carrefour pour les conflits locaux (m)
def mode_of(v): return "bus" if v.startswith("bus") else "bike" if v.startswith("bike") else "car"
def mean(x): return sum(x) / len(x) if x else float("nan")

def global_kpi(d):
    acc = {m: {"n": 0, "dur": [], "tl": [], "wt": [], "stops": [], "co2": [], "nox": [], "fuel": [], "len": []} for m in OCC}
    unfinished = {m: 0 for m in OCC}
    for _, el in ET.iterparse(f"{d}/tripinfo.xml", events=("end",)):
        if el.tag != "tripinfo": continue
        m = mode_of(el.get("id"))
        if float(el.get("arrival", -1)) < 0 or el.get("arrival") == "-1.00":
            unfinished[m] += 1; el.clear(); continue
        a = acc[m]; a["n"] += 1
        a["dur"].append(float(el.get("duration"))); a["tl"].append(float(el.get("timeLoss"))); a["wt"].append(float(el.get("waitingTime")))
        a["stops"].append(float(el.get("waitingCount"))); a["len"].append(float(el.get("routeLength")))
        e = el.find("emissions")
        if e is not None:
            a["co2"].append(float(e.get("CO2_abs")) / 1000); a["nox"].append(float(e.get("NOx_abs")) / 1000); a["fuel"].append(float(e.get("fuel_abs")) / 1000)
        el.clear()
    out = {}
    for m, a in acc.items():
        out[m] = dict(arrived=a["n"], unfinished=unfinished[m], dur_s=mean(a["dur"]), timeloss_s=mean(a["tl"]), wait_s=mean(a["wt"]),
                      stops=mean(a["stops"]), co2_g=mean(a["co2"]), nox_g=mean(a["nox"]), fuel_g=mean(a["fuel"]),
                      timeloss_total_h=sum(a["tl"]) / 3600, co2_total_kg=sum(a["co2"]) / 1000)
    out["person_timeloss_h"] = sum(out[m]["timeloss_total_h"] * OCC[m] for m in OCC)
    out["co2_total_kg"] = sum(out[m]["co2_total_kg"] for m in OCC)
    return out

def local_kpi(d):
    j = json.load(open(f"{d}/local.json")); L = j["local"]; out = {}
    for m, v in L.items():
        n = max(v.get("vehicles", 0), 1)
        out[m] = dict(vehicles=v.get("vehicles", 0), time_in_zone_s=v.get("veh_s", 0) / n, timeloss_s=v.get("timeloss_s", 0) / n,
                      wait_s=v.get("wait_s", 0) / n, stops=v.get("stops", 0) / n, co2_g=v.get("co2_mg", 0) / 1000 / n,
                      nox_g=v.get("nox_mg", 0) / 1000 / n, fuel_g=v.get("fuel_mg", 0) / 1000 / n,
                      timeloss_total_h=v.get("timeloss_s", 0) / 3600)
    out["person_timeloss_h"] = sum(out[m]["timeloss_total_h"] * OCC[m] for m in OCC)
    out["co2_total_kg"] = sum(L[m].get("co2_mg", 0) for m in L) / 1e6
    rows = list(csv.DictReader(open(f"{d}/queues.csv")))
    for m in ("B1", "C1"):
        q = [float(r[f"queue_{m}"]) for r in rows]; qb = [float(r[f"queue_bike_{m}"]) for r in rows]
        out[f"queue_{m}"] = dict(mean=mean(q), max=max(q), bike_mean=mean(qb), bike_max=max(qb))
    # régularité des bus (ligne 1 au passage de C1) : coefficient de variation des intervalles
    reg = {}
    for rid, ts in j["bus_cross"].get("C1", {}).items():
        ts = sorted(ts); hw = [b - a for a, b in zip(ts, ts[1:]) if b - a > 1]
        if len(hw) > 3: reg[rid] = dict(mean_headway=mean(hw), cv=st.pstdev(hw) / mean(hw))
    out["bus_regularity_C1"] = reg
    return out

def safety_kpi(d):
    p = f"{d}/ssm.xml"
    if not os.path.exists(p): return None
    res = {}; seen = set()
    for _, el in ET.iterparse(p, events=("end",)):
        if el.tag != "conflict": continue
        ego, foe = el.get("ego"), el.get("foe")
        key = (min(ego, foe), max(ego, foe), el.get("begin"))
        if key in seen: el.clear(); continue            # chaque conflit est écrit deux fois (ego/foe)
        seen.add(key)
        t = el.find("minTTC"); dr = el.find("maxDRAC"); pet = el.find("PET")
        pos = t.get("position") if t is not None else None
        if not pos or pos == "NA": el.clear(); continue
        x, y = map(float, pos.split(","))
        where = [n for n, (cx, cy) in CENTERS.items() if (x - cx) ** 2 + (y - cy) ** 2 <= R_LOCAL ** 2]
        pair = "-".join(sorted([mode_of(ego), mode_of(foe)]))
        typ = t.get("type"); kind = "suivi" if typ in ("2", "3") else "croisement/insertion" if typ in ("6", "7", "10", "11") else "autre"
        ttc = float(t.get("value")); drac = float(dr.get("value")) if dr is not None and dr.get("value") != "NA" else 0.0
        petv = float(pet.get("value")) if pet is not None and pet.get("value") != "NA" else None
        for scope in (["global"] + where):
            r = res.setdefault(scope, {}).setdefault(pair, dict(n=0, ttc_lt_1_5=0, min_ttc=9.9, max_drac=0.0, pet_lt_2=0, crossing=0))
            r["n"] += 1; r["ttc_lt_1_5"] += ttc < 1.5; r["min_ttc"] = min(r["min_ttc"], ttc); r["max_drac"] = max(r["max_drac"], drac)
            r["pet_lt_2"] += (petv is not None and petv < 2.0); r["crossing"] += kind != "suivi"
        el.clear()
    return res

if __name__ == "__main__":
    root = sys.argv[1]; summary = {}
    for d in sorted(glob.glob(f"{root}/*_s*")):
        if not os.path.exists(f"{d}/local.json"): continue
        name = os.path.basename(d)
        summary[name] = dict(global_=global_kpi(d), local=local_kpi(d), safety=safety_kpi(d))
    json.dump(summary, open(f"{root}/kpi_summary.json", "w"), indent=1, default=str)
    print("%-16s %10s %10s %8s | %10s %9s" % ("run", "loc pers-h", "loc CO2kg", "qC1 mean", "glob pers-h", "glob CO2"))
    for n, s in summary.items():
        print("%-16s %10.1f %10.1f %8.1f | %10.1f %9.1f" % (n, s["local"]["person_timeloss_h"], s["local"]["co2_total_kg"],
              s["local"]["queue_C1"]["mean"], s["global_"]["person_timeloss_h"], s["global_"]["co2_total_kg"]))
