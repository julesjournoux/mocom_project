"""Traffic-light plans of B1 and C1 (fixed-time control).

Writes two files in scenario/:
  tls_webster.add.xml  our plan: 4 phases, cycle of 120 s, green split from Webster's method
  tls_teacher.add.xml  the teacher's reference plan (cycle 174 s) adapted to the new bike-lane links

Webster's method in short, for one intersection:
  1. critical ratio of each phase   y = flow / saturation flow   (busiest movement of the phase)
  2. Y = sum of the 4 ratios; the optimal cycle is C0 = (1.5 L + 5) / (1 - Y), L = lost time per cycle
  3. green time left in the cycle (cycle - lost time) is shared between phases in proportion to y
"""
import os, re, json, sumolib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "scenario")

net = sumolib.net.readNet(SC + "/ff_multimodal.net.xml", withPrograms=True)
orig = sumolib.net.readNet(SC + "/ff_original.net.xml", withPrograms=True)
peak = json.load(open(SC + "/movements.json"))      # peak flows per movement (veh/h), see demand_analysis.py

S_THROUGH, S_LEFT = 1800.0, 1700.0   # saturation flows [veh/h per lane] (assumption)
BUS_PCE = 2.0                        # a bus counts as 2 cars
BUSES_C1 = {"C0C1>C1C2": 60, "C2C1>C1C0": 60}   # bus line 1 passes C1 once a minute in each direction
YELLOW, ALL_RED = 3, 1               # seconds after each phase
CYCLE = 120                          # chosen common cycle [s]
G_MIN = 8                            # minimum green [s]
PHASES = ["NS_through", "NS_left", "EW_through", "EW_left"]   # NS = north-south, EW = east-west


def get_links(tl_id, network):
    """For each signal link of the intersection: its edge, direction (r, s, l) and axis (NS or EW)."""
    links = {}
    for in_lane, out_lane, index in network.getTLS(tl_id).getConnections():
        edge = in_lane.getEdge()
        con = [c for c in edge.getConnections(out_lane.getEdge())
               if c.getFromLane() == in_lane and c.getToLane() == out_lane][0]
        (x0, _), (x1, _) = edge.getFromNode().getCoord(), edge.getToNode().getCoord()
        links[index] = dict(frm=edge.getID(), to=out_lane.getEdge().getID(), from_lane=in_lane.getIndex(),
                            to_lane=out_lane.getIndex(), dir=con.getDirection(), north_south=abs(x1 - x0) < 1e-6)
    return links


def critical_ratios(tl_id):
    """y of each of the 4 phases: busiest approach of the axis (through lanes shared, or the left lane)."""
    through, left = {}, {}                         # flow per approach edge [veh/h]
    for movement, v in peak[tl_id].items():
        edge_from, edge_to = movement.split(">")
        q = v["peak"] + (BUS_PCE * BUSES_C1[movement] if tl_id == "C1" and movement in BUSES_C1 else 0)
        direction = net.getEdge(edge_from).getConnections(net.getEdge(edge_to))[0].getDirection()
        target = left if direction == "l" else through
        target[edge_from] = target.get(edge_from, 0.0) + q
    y = dict.fromkeys(PHASES, 0.0)
    for edge_id in set(through) | set(left):
        e = net.getEdge(edge_id)
        axis = "NS" if abs(e.getToNode().getCoord()[0] - e.getFromNode().getCoord()[0]) < 1e-6 else "EW"
        y[axis + "_through"] = max(y[axis + "_through"], through.get(edge_id, 0.0) / (2 * S_THROUGH))   # 2 through lanes
        y[axis + "_left"] = max(y[axis + "_left"], left.get(edge_id, 0.0) / S_LEFT)                      # 1 left lane
    return y


def green_times(y, cycle):
    """Share the green time of the cycle between the phases in proportion to y."""
    available = cycle - 4 * (YELLOW + ALL_RED)
    g = {p: max(G_MIN, round(available * y[p] / sum(y.values()))) for p in PHASES}
    biggest = max(g, key=g.get)
    g[biggest] += available - sum(g.values())      # rounding difference goes to the longest green
    return g


def right_turns_only(links):
    """Base state: right turns always allowed (give way), everything else red. Same as the teacher's plan."""
    return ["g" if links[i]["dir"] == "r" else "r" for i in sorted(links)]


def webster_program(tl_id, program_id, g):
    links = get_links(tl_id, net)
    xml = f'  <tlLogic id="{tl_id}" type="static" programID="{program_id}" offset="0">\n'
    for phase in PHASES:
        green = right_turns_only(links)
        for i, l in links.items():
            axis_phase = ("NS" if l["north_south"] else "EW") + ("_left" if l["dir"] == "l" else "_through")
            if axis_phase == phase and l["dir"] != "r":
                green[i] = "G"
        green = "".join(green)
        for duration, state in [(g[phase], green), (YELLOW, green.replace("G", "y")), (ALL_RED, "".join(right_turns_only(links)))]:
            xml += f'    <phase duration="{duration}" state="{state}"/>\n'
    return xml + "  </tlLogic>\n"


def teacher_program(tl_id, program_id):
    """The teacher's phases; each new link takes the state of the equivalent original link.
    On the bike axes the lanes are shifted by one (lane 0 is now the bike lane); the bike link copies the car 'straight' link."""
    new, old = get_links(tl_id, net), get_links(tl_id, orig)
    bike_edge = re.compile(r"[BD]\d[BD]\d")
    old_index = {(l["frm"], l["to"], l["from_lane"], l["to_lane"]): i for i, l in old.items()}
    equivalent = {}
    for i, l in new.items():
        if bike_edge.fullmatch(l["frm"]) and l["from_lane"] == 0:      # bike link
            equivalent[i] = [j for j, o in old.items() if o["frm"] == l["frm"] and o["dir"] == "s"][0]
        else:
            from_lane = l["from_lane"] - (1 if bike_edge.fullmatch(l["frm"]) else 0)
            to_lane = l["to_lane"] - (1 if bike_edge.fullmatch(l["to"]) else 0)
            equivalent[i] = old_index[(l["frm"], l["to"], from_lane, to_lane)]
    xml = f'  <tlLogic id="{tl_id}" type="static" programID="{program_id}" offset="0">\n'
    for phase in orig.getTLS(tl_id).getPrograms()["0"].getPhases():
        state = "".join(phase.state[equivalent[i]] for i in range(len(new)))
        xml += f'    <phase duration="{int(phase.duration)}" state="{state}"/>\n'
    return xml + "  </tlLogic>\n"


if __name__ == "__main__":
    webster, teacher = "<additional>\n", "<additional>\n"
    for tl in ("B1", "C1"):
        y = critical_ratios(tl)
        Y = sum(y.values())
        c0 = (1.5 * 4 * (YELLOW + ALL_RED) + 5) / (1 - Y) if Y < 1 else float("inf")
        g = green_times(y, CYCLE)
        print(tl, "y =", {p: round(v, 3) for p, v in y.items()}, "| Y = %.2f" % Y, "| Webster cycle C0 =", "%.0f s" % c0 if Y < 1 else "none (Y > 1)",
              "| greens at cycle", CYCLE, "=", g)
        webster += webster_program(tl, "webster", g)
        teacher += teacher_program(tl, "teacher")
    open(SC + "/tls_webster.add.xml", "w").write(webster + "</additional>\n")
    open(SC + "/tls_teacher.add.xml", "w").write(teacher + "</additional>\n")
