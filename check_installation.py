"""
check_installation.py - MoCoM project: check that SUMO and TraCI work on your computer.

    python check_installation.py

It runs the first 10 minutes of the scenario through TraCI and prints a few numbers.
SUMO must be installed, either from https://sumo.dlr.de (and the environment
variable SUMO_HOME defined), or with pip:   pip install eclipse-sumo traci
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# 1) import TraCI
if "SUMO_HOME" in os.environ:
    sys.path.append(os.path.join(os.environ["SUMO_HOME"], "tools"))
try:
    import traci
except ImportError:
    sys.exit("TraCI not found: define SUMO_HOME, or run  pip install eclipse-sumo traci")

# 2) find the sumo executable
binary = None
if "SUMO_HOME" in os.environ:
    binary = os.path.join(os.environ["SUMO_HOME"], "bin", "sumo")
if not binary or not (os.path.exists(binary) or os.path.exists(binary + ".exe")):
    try:
        import sumo
        binary = os.path.join(sumo.SUMO_HOME, "bin", "sumo")
    except ImportError:
        binary = shutil.which("sumo")
if not binary:
    sys.exit("The executable 'sumo' was not found: define SUMO_HOME, or run  pip install eclipse-sumo")
print("SUMO executable:", binary)

# 3) run 10 minutes of the scenario
traci.start([binary, "-c", os.path.join(HERE, "sumo", "ff_heterogeneous.sumocfg"), "--end", "600", "--no-step-log", "true"])
print("traffic lights:", sorted(traci.trafficlight.getIDList()))
while traci.simulation.getTime() < 600:
    traci.simulationStep()
    if int(traci.simulation.getTime()) % 120 == 0:
        print(f"t = {traci.simulation.getTime():4.0f} s - vehicles in the network: {traci.vehicle.getIDCount()}")
traci.close()
print("Everything works.")
