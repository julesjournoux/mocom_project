# KPI simples, dans le style du TP1 : on lit tripinfo.xml (1 ligne par vehicule) et on fait des moyennes par mode.
# Utilisation (depuis la racine) :  sumo -c scenario/group01_fixed.sumocfg   puis   python scripts/analyze_tripinfo.py
import xml.etree.ElementTree as ET
import pandas as pd

root = ET.parse("scenario/tripinfo_fixed.xml").getroot()

rows = []
for trip in root.findall("tripinfo"):
    em = trip.find("emissions")                         # present grace au dispositif d'emissions
    vid = trip.get("id")
    rows.append({
        "mode": "bus" if vid.startswith("bus") else "velo" if vid.startswith("bike") else "voiture",
        "arrive": trip.get("arrival") != "-1.00",       # False = pas arrive au bout de 3600 s
        "duration": float(trip.get("duration")),
        "waitingTime": float(trip.get("waitingTime")),
        "timeLoss": float(trip.get("timeLoss")),
        "CO2_g": float(em.get("CO2_abs")) / 1000 if em is not None else 0.0,   # mg -> g
    })

df = pd.DataFrame(rows)
res = df.groupby("mode").agg(
    vehicules=("duration", "count"),
    arrives=("arrive", "sum"),
    duree_moy_s=("duration", "mean"),
    attente_moy_s=("waitingTime", "mean"),
    temps_perdu_moy_s=("timeLoss", "mean"),
    CO2_total_kg=("CO2_g", lambda s: s.sum() / 1000),
).round(1)
print(res)
print(f"\nTous modes : {len(df)} vehicules, temps perdu moyen {df['timeLoss'].mean():.1f} s, CO2 {df['CO2_g'].sum()/1000:.0f} kg")
