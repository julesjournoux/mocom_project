"""Génère les services de bus, l'arrêt de bus et les flux de vélos (livrable 1)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "scenario")
def path(a, b):
    """liste d'arêtes entre deux noeuds alignés, ex. path('C0','C5') -> C0C1 C1C2 ... C4C5"""
    ax, i, j = a[0], int(a[1]), int(b[1])
    if a[0] == b[0]:        # axe vertical (colonne)
        step = 1 if j > i else -1
        return [f"{ax}{k}{ax}{k+step}" for k in range(i, j, step)]
    # axe horizontal (rangée) : a = 'A4', b = 'F4'
    cols = "ABCDEF"; r = a[1]; ia, ib = cols.index(a[0]), cols.index(b[0]); step = 1 if ib > ia else -1
    return [f"{cols[k]}{r}{cols[k+step]}{r}" for k in range(ia, ib, step)]

out = ['<?xml version="1.0" encoding="UTF-8"?>', '<routes>']
flows = []   # (begin, xml) : SUMO exige des flux triés par départ
out.append('  <vType id="bus" vClass="bus" length="12" width="2.55" maxSpeed="13.9" accel="1.2" decel="4.0" '
           'sigma="0.3" minGap="2.5" emissionClass="HBEFA4/UBus_Std_gt15-18t_Euro-VIs_D-E" personCapacity="80"/>')
out.append('  <vType id="bike" vClass="bicycle" length="1.6" width="0.65" maxSpeed="5.5" accel="1.2" decel="3.0" '
           'sigma="0.5" minGap="0.5" emissionClass="Zero"/>')
# bus : (id, noeud A, noeud B, période (s), premier départ (s))
for sid, a, b, per, t0 in [("1", "C0", "C5", 60, 0), ("2", "E0", "E5", 180, 180), ("3", "A4", "F4", 300, 60)]:
    for tag, (x, y) in {"fwd": (a, b), "bwd": (b, a)}.items():
        edges = " ".join(path(x, y))
        out.append(f'  <route id="r_bus{sid}_{tag}" edges="{edges}"/>')
        stop = ""
        if sid == "3":      # un arrêt entre B4 et C4 (un quai par sens), arrêt 20 s
            stop = f'<stop busStop="bs_{"B4C4" if tag == "fwd" else "C4B4"}" duration="20"/>'
        flows.append((t0, f'  <flow id="bus{sid}_{tag}" type="bus" route="r_bus{sid}_{tag}" begin="{t0}" end="3600" '
                   f'period="{per}" departLane="best" departSpeed="max">{stop}</flow>'))
# vélos : Poisson, 5 périodes de 12 min, 2 sens, axes B et D
rates = [0.04, 0.07, 0.10, 0.07, 0.04]
for ax in "BD":
    for tag, (x, y) in {"N": (f"{ax}0", f"{ax}5"), "S": (f"{ax}5", f"{ax}0")}.items():
        out.append(f'  <route id="r_bike_{ax}{tag}" edges="{" ".join(path(x, y))}"/>')
        for k, r in enumerate(rates):
            flows.append((k*720, f'  <flow id="bike_{ax}{tag}_{k}" type="bike" route="r_bike_{ax}{tag}" begin="{k*720}" '
                       f'end="{(k+1)*720}" period="exp({r})" departLane="0" departSpeed="max"/>'))
out += [x for _, x in sorted(flows, key=lambda f: f[0])]
out.append('</routes>')
open(SC + "/multimodal.rou.xml", "w").write("\n".join(out) + "\n")

add = ['<additional>',
       '  <busStop id="bs_B4C4" lane="B4C4_0" startPos="80" endPos="95" friendlyPos="true" name="Arret Est B4-C4"/>',
       '  <busStop id="bs_C4B4" lane="C4B4_0" startPos="80" endPos="95" friendlyPos="true" name="Arret Ouest C4-B4"/>',
       '</additional>']
open(SC + "/busstops.add.xml", "w").write("\n".join(add) + "\n")
print("ok")
