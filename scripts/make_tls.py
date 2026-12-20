"""Plans fixes de B1 et C1.
 - 'webster' : plan à 4 phases (NS tout droit+droite, NS gauche, EO tout droit+droite, EO gauche),
               durée de cycle par la formule de Webster, verts répartis au prorata des ratios critiques.
 - 'teacher' : plan 174 s du prof, adapté aux nouveaux liens (voie vélo).
Écrit tls_variants.add.xml et tls_group01_fixed.add.xml (programmes supplémentaires, activés ensuite par TraCI ou par la config)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "scenario")
import json, re, sys, sumolib
net = sumolib.net.readNet(SC + "/ff_multimodal.net.xml", withPrograms=True)
orig = sumolib.net.readNet(SC + "/ff_original.net.xml", withPrograms=True)
mv = json.load(open(SC + "/movements.json"))
S_THR, S_LEFT = 1800.0, 1700.0       # débits de saturation (veh/h/voie) : hypothèse, vérifiée en simulation
PCE_BUS = 2.0
BUS_NS_C1 = {"C0C1>C1C2": 60, "C2C1>C1C0": 60}      # 1 bus/min par sens sur l'axe C
LOST = 4.0                            # pertes par phase : 3 s jaune + 1 s rouge intégral (hypothèse)
G_MIN = 8
YELLOW, ALLRED = 3, 1

def links(tl_id, network):
    node = network.getNode(tl_id); tl = network.getTLS(tl_id)
    out = {}
    for inl, outl, idx in tl.getConnections():
        con = [c for c in inl.getEdge().getConnections(outl.getEdge()) if c.getFromLane() == inl and c.getToLane() == outl][0]
        fe = inl.getEdge(); x0, y0 = fe.getFromNode().getCoord(); x1, y1 = fe.getToNode().getCoord()
        out[idx] = dict(frm=fe.getID(), to=outl.getEdge().getID(), fl=inl.getIndex(), tl=outl.getIndex(),
                        dir=con.getDirection(), ns=abs(x1 - x0) < 1e-6)
    return out

def webster(tl_id):
    L = links(tl_id, net); q = mv[tl_id]
    # volumes par approche et mouvement (pcu/h)
    ap = {}
    for k, v in q.items():
        f, t = k.split(">")
        con = [c for c in net.getEdge(f).getConnections(net.getEdge(t))][0]
        d = con.getDirection(); a = ap.setdefault(f, {"thr": 0.0, "left": 0.0})
        qq = v["peak"] + (PCE_BUS - 1) * BUS_NS_C1.get(k, 0) if tl_id == "C1" else v["peak"]
        if tl_id == "C1" and k in BUS_NS_C1: qq = v["peak"] + PCE_BUS * BUS_NS_C1[k] - 0   # +bus en pcu
        a["left" if d == "l" else "thr"] += qq
    isns = {f: abs(net.getEdge(f).getToNode().getCoord()[0] - net.getEdge(f).getFromNode().getCoord()[0]) < 1e-6 for f in ap}
    y = {"NS_thr": 0, "NS_left": 0, "EW_thr": 0, "EW_left": 0}
    for f, a in ap.items():
        g = "NS" if isns[f] else "EW"
        y[g + "_thr"] = max(y[g + "_thr"], a["thr"] / (2 * S_THR))
        y[g + "_left"] = max(y[g + "_left"], a["left"] / S_LEFT)
    return y, ap

def plan(y, C=None):
    Y = sum(y.values()); Ltot = LOST * 4
    C0 = (1.5 * Ltot + 5) / (1 - Y)
    return Y, Ltot, C0

def greens(y, C):
    Y = sum(y.values()); avail = C - 4 * (YELLOW + ALLRED)
    g = {k: max(G_MIN, round(avail * v / Y)) for k, v in y.items()}
    diff = avail - sum(g.values())                   # on absorbe l'écart d'arrondi sur le plus grand vert
    kmax = max(g, key=g.get); g[kmax] += diff
    return g

def base_state(L):
    """tourne-à-droite permissifs en permanence (comme le plan du prof) : ils cèdent aux flux prioritaires"""
    return ["g" if l["dir"] == "r" else "r" for i, l in sorted(L.items())]

def state_for(L, phase, perm_left=False):
    s = base_state(L)
    for i, l in L.items():
        grp = ("NS" if l["ns"] else "EW") + ("_left" if l["dir"] == "l" else "_thr")
        if grp == phase:
            s[i] = "g" if l["dir"] == "r" else "G"
        elif perm_left and l["dir"] == "l" and grp == phase.replace("_thr", "_left") and phase.endswith("_thr"):
            s[i] = "g"          # tourne-à-gauche permissif pendant le vert "tout droit" de son axe
    return "".join(s)

def program(tl_id, pid, g, C, offset, perm_left=False):
    L = links(tl_id, net); ph = []
    for name in ["NS_thr", "NS_left", "EW_thr", "EW_left"]:
        st = state_for(L, name, perm_left)
        ph.append((g[name], st))
        ph.append((YELLOW, "".join("y" if c == "G" else c for c in st)))
        ph.append((ALLRED, "".join(base_state(L))))
    xml = f'  <tlLogic id="{tl_id}" type="static" programID="{pid}" offset="{offset}">\n'
    for d, s in ph: xml += f'    <phase duration="{d}" state="{s}"/>\n'
    return xml + "  </tlLogic>\n", sum(d for d, _ in ph)

def teacher_program(tl_id, pid):
    """Plan du prof : on garde ses phases, chaque nouveau lien reprend l'état du lien d'origine équivalent."""
    Ln, Lo = links(tl_id, net), links(tl_id, orig)
    BIKE = re.compile(r"[BD]\d[BD]\d")
    key = {(l["frm"], l["to"], l["fl"], l["tl"]): i for i, l in Lo.items()}
    mapping = {}
    for i, l in Ln.items():
        fl, tl_ = l["fl"] - (1 if BIKE.fullmatch(l["frm"]) else 0), l["tl"] - (1 if BIKE.fullmatch(l["to"]) else 0)
        if BIKE.fullmatch(l["frm"]) and l["fl"] == 0:          # lien vélo : même état que le tout droit voiture de la même approche
            fl = 0; cand = [j for j, o in Lo.items() if o["frm"] == l["frm"] and o["dir"] == "s"]
            mapping[i] = cand[0]
        else:
            mapping[i] = key[(l["frm"], l["to"], fl, tl_)]
    prog = orig.getTLS(tl_id).getPrograms()["0"]
    xml = f'  <tlLogic id="{tl_id}" type="static" programID="{pid}" offset="0">\n'; cyc = 0
    for p in prog.getPhases():
        st = "".join(p.state[mapping[i]] for i in range(len(Ln)))
        xml += f'    <phase duration="{int(p.duration)}" state="{st}"/>\n'; cyc += p.duration
    return xml + "  </tlLogic>\n", cyc


CMIN, CMAX = 40, 150

def design(tl_id, common=None):
    """plan standard à 4 phases : NS tout droit, NS gauche, EO tout droit, EO gauche (Webster)"""
    y, _ = webster(tl_id); Y, _, C0 = plan(y)
    C = common or (CMAX if Y >= 0.85 else int(round(min(max(C0, CMIN), CMAX))))
    return y, Y, C0, C, greens(y, C)

def approach_y(tl_id):
    """ratio critique par approche : y = max(tout droit+droite sur 2 voies, gauche sur 1 voie)"""
    _, ap = webster(tl_id)
    return {f: max(a["thr"] / (2 * S_THR), a["left"] / S_LEFT) for f, a in ap.items()}

def order_approaches(tl_id, ys):
    """ordre cyclique des approches (sens horaire à partir du Nord) pour limiter les conflits d'enchaînement"""
    import math
    def ang(f):
        e = net.getEdge(f); x0, y0 = e.getFromNode().getCoord(); x1, y1 = e.getToNode().getCoord()
        return (math.degrees(math.atan2(x0 - x1, y0 - y1)) + 360) % 360      # direction d'où vient l'approche
    return sorted(ys, key=ang)

def design_split(tl_id, C=None):
    ys = approach_y(tl_id); Y = sum(ys.values()); C0 = (1.5 * LOST * 4 + 5) / (1 - Y) if Y < 1 else float("inf")
    cyc = C or int(round(min(max(C0, CMIN), CMAX)))
    avail = cyc - len(ys) * (YELLOW + ALLRED)
    g = {k: max(G_MIN, round(avail * v / Y)) for k, v in ys.items()}
    kmax = max(g, key=g.get); g[kmax] += avail - sum(g.values())
    return ys, Y, C0, cyc, g

def program_split(tl_id, pid, g, offset, rot=0):
    L = links(tl_id, net); order = order_approaches(tl_id, g); order = order[rot:] + order[:rot]; ph = []
    for f in order:
        st = base_state(L)
        for i, l in L.items():
            if l["frm"] == f: st[i] = "g" if l["dir"] == "r" else "G"
        st = "".join(st)
        ph += [(g[f], st), (YELLOW, "".join("y" if c == "G" else c for c in st)), (ALLRED, "".join(base_state(L)))]
    xml = f'  <tlLogic id="{tl_id}" type="static" programID="{pid}" offset="{offset}">\n'
    for d, s_ in ph: xml += f'    <phase duration="{d}" state="{s_}"/>\n'
    return xml + "  </tlLogic>\n", sum(d for d, _ in ph)


# ---------- plan "hybride" : structure à 4 sous-phases par axe (tout droit commun, approche 1, approche 2, gauches communs)
def design_hybrid(tl_id, C):
    """verts par axe : on minimise le temps total g_T + g_a1 + g_a2 + g_L sous les contraintes
       g_T + g_ai >= y_tout_droit_i  et  g_ai + g_L >= y_gauche_i  (en unités de ratio y), puis mise à l'échelle sur le cycle"""
    from scipy.optimize import linprog
    _, ap = webster(tl_id); out = {}; Ytot = 0
    for axis in ("NS", "EW"):
        appr = [f for f in ap if (abs(net.getEdge(f).getToNode().getCoord()[0] - net.getEdge(f).getFromNode().getCoord()[0]) < 1e-6) == (axis == "NS")]
        appr = order_approaches(tl_id, {f: 0 for f in appr}); a1, a2 = appr
        yt = [ap[f]["thr"] / (2 * S_THR) for f in (a1, a2)]; yl = [ap[f]["left"] / S_LEFT for f in (a1, a2)]
        # variables : gT, g1, g2, gL
        A = [[-1, -1, 0, 0], [-1, 0, -1, 0], [0, -1, 0, -1], [0, 0, -1, -1]]; b = [-yt[0], -yt[1], -yl[0], -yl[1]]
        r = linprog([1, 1, 1, 1], A_ub=A, b_ub=b, bounds=[(0, None)] * 4)
        out[axis] = (a1, a2, list(r.x)); Ytot += r.fun
    return out, Ytot

def program_hybrid(tl_id, pid, C, offset=0, allred=0):
    L = links(tl_id, net); axes, Y = design_hybrid(tl_id, C)
    allx = [v for axis, (a1, a2, x) in axes.items() for v in x]
    nact = sum(1 for v in allx if v > 1e-6); avail = C - nact * (YELLOW + allred)      # seules les sous-phases utiles sont jouées
    durs = [max(G_MIN, round(avail * v / Y)) if v > 1e-6 else 0 for v in allx]
    diff = avail - sum(durs); durs[durs.index(max(durs))] += diff
    ph = []
    k = 0
    for axis, (a1, a2, x) in axes.items():
        grp = lambda l: ("NS" if l["ns"] else "EW") == axis
        for name in ("T", a1, a2, "L"):
            g = durs[k]; k += 1
            if g <= 0: continue
            st = base_state(L)
            for i, l in L.items():
                if not grp(l): continue
                if name == "T" and l["dir"] != "l": st[i] = "g" if l["dir"] == "r" else "G"
                elif name == "L" and l["dir"] == "l": st[i] = "G"
                elif name == a1 or name == a2:
                    if l["frm"] == name: st[i] = "g" if l["dir"] == "r" else "G"
            st = "".join(st)
            ph += [(g, st), (YELLOW, "".join("y" if c == "G" else c for c in st))]
            if allred: ph.append((allred, "".join(base_state(L))))
    xml = f'  <tlLogic id="{tl_id}" type="static" programID="{pid}" offset="{offset}">\n'
    for d, s_ in ph: xml += f'    <phase duration="{d}" state="{s_}"/>\n'
    return xml + "  </tlLogic>\n", sum(d for d, _ in ph)

# nom : (famille, cycle commun ou None = Webster propre à chaque carrefour, décalage de C1)
VARIANTS = {"sp_ind": ("sp", None, 0), "sp_c90": ("sp", 90, 0), "sp_c120": ("sp", 120, 0), "sp_c150": ("sp", 150, 0),
            "sp_c120_o13": ("sp", 120, 13), "std_ind": ("std", None, 0), "std_c120": ("std", 120, 0),
            "std_ind_pl": ("stdpl", None, 0), "std_c120_pl": ("stdpl", 120, 0), "std_c90_pl": ("stdpl", 90, 0)}
if __name__ == "__main__":
    xml = "<additional>\n"
    for t in ("B1", "C1"):
        ys, Y, C0, c, g = design_split(t)
        print(t, "split", {k: round(v, 3) for k, v in ys.items()}, "Y=%.3f  C0=%s" % (Y, "%.0f s" % C0 if C0 < 1e6 else "infini (Y>=1)"))
    for name, (fam, C, off) in VARIANTS.items():
        for t in ("B1", "C1"):
            if fam == "sp":
                ys, Y, C0, c, g = design_split(t, C)
                x, cyc = program_split(t, name, g, off if t == "C1" else 0)
            else:
                y, Y, C0, c, g = design(t, C)
                x, cyc = program(t, name, g, c, off if t == "C1" else 0, perm_left=(fam == "stdpl"))
            xml += x; print(name, t, "cycle", cyc, "verts", g)
    for C in (120, 150, 174):
        for t in ("B1", "C1"):
            x, cyc = program_hybrid(t, f"hy_c{C}", C); xml += x; print("hy", C, t, "cycle", cyc)
    for t in ("B1", "C1"):
        x, cyc = teacher_program(t, "teacher"); xml += x
    open(SC + "/tls_variants.add.xml", "w").write(xml + "</additional>\n")
    # plan retenu : 4 phases, cycle commun 120 s, programme "group01_fixed" (seul fichier a charger pour le scenario du groupe)
    fx = "<additional>\n"
    for t in ("B1", "C1"):
        y, Y, C0, c, g = design(t, 120)
        fx += program(t, "group01_fixed", g, c, 0)[0]
    open(SC + "/tls_group01_fixed.add.xml", "w").write(fx + "</additional>\n")
