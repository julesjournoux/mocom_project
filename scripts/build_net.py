"""Builds ff_multimodal.net.xml from the teacher's original network (ff_original.net.xml).
 - every edge of axes B and D (B0<->B5, D0<->D5) gets a 4th lane: index 0 (rightmost) = bicycles only
   (1.5 m); the 3 car lanes (index 1..3) forbid bicycles. Teacher's car lane structure is preserved
   (r+s / s / l) by shifting its connections by one lane.
 - bikes go straight along the axis (connection lane 0 -> lane 0).
 - traffic-light programs of the 8 intersections NOT on a bike axis (C*, E*) are the teacher's.
   The 8 intersections on axes B/D get a netconvert default program (link count changed) which is
   replaced for B1 and C1 by our fixed plan (tls_group01_fixed.add.xml, see make_tls.py)."""
import re, subprocess, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = ROOT + "/scenario"; P = H + "/_plain"; os.makedirs(P, exist_ok=True)
subprocess.run(["netconvert", "-s", H + "/ff_original.net.xml", "--plain-output-prefix", P + "/ff"], check=True, capture_output=True)
BIKE = re.compile(r"[BD]\d[BD]\d")  # vertical edges of axes B, D
BIKE_TLS = {f"{a}{i}" for a in "BD" for i in range(1, 5)}

edg = open(P + "/ff.edg.xml").read()
def fix(m):
    if not BIKE.fullmatch(m.group(1)): return m.group(0)
    return (m.group(0).replace('numLanes="3"', 'numLanes="4"').replace("/>", ">")
            + '\n        <lane index="0" allow="bicycle" width="1.5"/>'
            + "".join(f'\n        <lane index="{i}" disallow="bicycle"/>' for i in (1, 2, 3)) + "\n    </edge>")
open(P + "/ff.edg.xml", "w").write(re.sub(r'<edge id="([^"]+)"[^>]*/>', fix, edg))

con = open(P + "/ff.con.xml").read()
def shift(m):
    f, t, fl, tl = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    if BIKE.fullmatch(f): fl += 1
    if BIKE.fullmatch(t): tl += 1
    return f'<connection from="{f}" to="{t}" fromLane="{fl}" toLane="{tl}"/>'
con = re.sub(r'<connection from="(\w+)" to="(\w+)" fromLane="(\d)" toLane="(\d)"/>', shift, con)
bikecon = ""
for ax in "BD":
    for a, b in [(f"{ax}{i}{ax}{i+1}", f"{ax}{i+1}{ax}{i+2}") for i in range(0, 4)] + \
                [(f"{ax}{i}{ax}{i-1}", f"{ax}{i-1}{ax}{i-2}") for i in range(5, 1, -1)]:
        bikecon += f'    <connection from="{a}" to="{b}" fromLane="0" toLane="0"/>\n'
con = con.replace("</connections>", bikecon + "</connections>")
open(P + "/ff.con.xml", "w").write(con)

# keep teacher's tls for non-bike-axis intersections
tll = open(P + "/ff.tll.xml").read()
keep = ""
for m in re.finditer(r'<tlLogic id="(\w+)".*?</tlLogic>', tll, re.S):
    if m.group(1) not in BIKE_TLS: keep += "    " + m.group(0) + "\n"
for m in re.finditer(r'<connection [^>]*tl="(\w+)"[^>]*/>', tll):
    if m.group(1) not in BIKE_TLS: keep += "    " + m.group(0) + "\n"
open(P + "/ff.tll.xml", "w").write('<tlLogics version="1.20">\n' + keep + "</tlLogics>\n")

subprocess.run(["netconvert", "-n", P + "/ff.nod.xml", "-e", P + "/ff.edg.xml", "-x", P + "/ff.con.xml",
                "-i", P + "/ff.tll.xml", "-o", H + "/ff_multimodal.net.xml", "--no-turnarounds", "true",
                "--tls.default-type", "static", "--no-warnings", "true"], check=True)
print("net ok")
