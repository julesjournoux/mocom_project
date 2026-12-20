"""
check_environment.py - MoCoM: check that the conda environment 'mocom' is complete.

    conda activate mocom
    python check_environment.py

Each line prints OK or the problem. It also runs a 60-second SUMO simulation through
TraCI and solves a tiny MPC problem, to check that the solvers and SUMO really work.
"""
import importlib
import os
import shutil
import sys
import tempfile

MODULES = [
    ("numpy", "all exercises"), ("scipy", "Lecture 3 (PID tuning)"), ("pandas", "KPIs"),
    ("matplotlib", "all exercises"), ("seaborn", "lecture demos"), ("sklearn", "Lecture 3 (grid search)"),
    ("lxml", "SUMO outputs"), ("cvxpy", "Lecture 3 (MPC)"), ("casadi", "project (nonlinear MPC)"),
    ("optuna", "Lecture 4 (tuning)"), ("torch", "project (RL)"), ("gymnasium", "project (RL)"),
    ("stable_baselines3", "project (RL)"), ("pettingzoo", "project (multi-agent RL)"),
    ("sumo_rl", "project (RL on SUMO)"), ("traci", "project (SUMO)"), ("sumolib", "project (SUMO)"),
]

# sumo-rl (and some SUMO tools) need the variable SUMO_HOME. With the pip package eclipse-sumo it is
# not defined automatically: define it for this run, and tell how to define it once for all.
sumo_home_hint = None
if not os.environ.get("SUMO_HOME"):
    try:
        import sumo
        os.environ["SUMO_HOME"] = sumo.SUMO_HOME
        sumo_home_hint = sumo.SUMO_HOME
    except ImportError:
        pass

ok = True
print(f"Python {sys.version.split()[0]}  ({sys.executable})")
for name, use in MODULES:
    try:
        m = importlib.import_module(name)
        print(f"  OK   {name:<18s} {getattr(m, '__version__', ''):<12s} {use}")
    except Exception as e:                                     # noqa: BLE001
        ok = False
        print(f"  FAIL {name:<18s} {type(e).__name__}: {e}")

# --- SUMO binary --------------------------------------------------------------
binary = None
if os.environ.get("SUMO_HOME"):
    cand = os.path.join(os.environ["SUMO_HOME"], "bin", "sumo")
    if os.path.exists(cand) or os.path.exists(cand + ".exe"):
        binary = cand
if binary is None:
    try:
        import sumo
        binary = os.path.join(sumo.SUMO_HOME, "bin", "sumo")
    except ImportError:
        binary = shutil.which("sumo")
print(f"\nSUMO executable: {binary}")

# --- 60 s of simulation on a tiny generated network ------------------------------
try:
    import subprocess
    import traci
    tmp = tempfile.mkdtemp()
    netgen = os.path.join(os.path.dirname(binary), "netgenerate")
    subprocess.run([netgen, "--grid", "--grid.number", "2", "--tls.guess", "true", "-o", os.path.join(tmp, "n.net.xml")],
                   check=True, capture_output=True)
    with open(os.path.join(tmp, "r.rou.xml"), "w") as f:
        f.write('<routes><flow id="f" begin="0" end="60" period="3" from="A0B0" to="B0B1"/></routes>')
    print("  ...  starting SUMO (the 'Could not connect' lines while it starts are normal)")
    traci.start([binary, "-n", os.path.join(tmp, "n.net.xml"), "-r", os.path.join(tmp, "r.rou.xml"), "--no-step-log", "true", "--no-warnings", "true"])
    while traci.simulation.getTime() < 60:
        traci.simulationStep()
    traci.close()
    print("  OK   SUMO + TraCI: 60 s simulated on a test network")
except Exception as e:                                         # noqa: BLE001
    ok = False
    print(f"  FAIL SUMO + TraCI: {type(e).__name__}: {e}")

# --- tiny MPC problem (cvxpy + OSQP) ---------------------------------------------
try:
    import cvxpy as cp
    import numpy as np
    x = cp.Variable(5)
    prob = cp.Problem(cp.Minimize(cp.sum_squares(x - np.arange(5))), [x >= 0, x <= 3])
    prob.solve(solver=cp.OSQP)
    print(f"  OK   cvxpy + OSQP: status {prob.status}")
except Exception as e:                                         # noqa: BLE001
    ok = False
    print(f"  FAIL cvxpy + OSQP: {type(e).__name__}: {e}")

if sumo_home_hint:
    print("\nSUMO_HOME is not defined in this environment. Run ONCE (then: conda deactivate && conda activate mocom):")
    print(f'    conda env config vars set SUMO_HOME="{sumo_home_hint}"')
print("\nEverything is ready." if ok else "\nSome packages are missing: see the FAIL lines above.")
sys.exit(0 if ok else 1)
