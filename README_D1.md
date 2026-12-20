# MoCoM project – Deliverable #1: starting material

You are the road managers of an urban network of **16 signalised intersections** (4x4 grid), shared by
cars, buses and cyclists. In Deliverable #1, you build the multi-modal environment in SUMO, set up a
**fixed-time signal control** on your intersections, and measure its performance with **KPIs**.

## 0. Python environment

All the MoCoM hands-on sessions (Lectures 3, 4 and 5), the practical sessions (TP1–TP3) and the project
use **one** conda environment, named `mocom`. Install it **once**, at the beginning of the course:

```bash
conda env create -f environment-mocom.yml
conda activate mocom
python check_environment.py
```

* The first run of `check_environment.py` prints **one** command that defines `SUMO_HOME` inside the
  environment (needed by `sumo-rl`): run it once, then `conda deactivate` and `conda activate mocom`.
* SUMO 1.28 (`sumo`, `sumo-gui`, `netedit`, TraCI, sumolib) is installed **inside** the environment:
  no separate installation of SUMO is needed.
* The environment already exists? Update it with `conda env update -f environment-mocom.yml --prune`.
* `environment-mocom.yml` is a copy of the file of the same name at the root of the MoCoM repository
  (https://github.com/licit-lab/MoCoM): whatever the copy you use, the environment is called `mocom`.

## 1. Files

| File | Content |
| --- | --- |
| `sumo/ff.net.xml` | road network: 4x4 grid, 16 signalised intersections (B1 … E4), fixed-time plans |
| `sumo/ff_heterogeneous.rou.xml` | dynamic origin-destination demand of the **private cars** (1 hour) |
| `sumo/ff_heterogeneous.sumocfg` | scenario file: `sumo-gui -c sumo/ff_heterogeneous.sumocfg` |
| `environment-mocom.yml` | the MoCoM conda environment `mocom` (section 0) |
| `check_environment.py` | checks the whole environment (packages, SUMO, solvers) |
| `check_installation.py` | quick check of SUMO + TraCI on the scenario of the project |

```bash
conda activate mocom
python check_installation.py
sumo-gui -c sumo/ff_heterogeneous.sumocfg
```

The car demand rises, reaches a peak (about 1 500 s to 2 100 s), then falls.

## 2. Road managers

Each group (7 groups: six pairs and one triplet) manages 2 to 4 intersections. Each intersection
belongs to one group only.

| Road manager | Intersections |
| --- | --- |
| Group 01 | B1, C1 |
| Group 02 | B2, B3 |
| Group 03 | C2, C3 |
| Group 04 (triplet) | B4, C4, D4, E4 |
| Group 05 | D3, E3 |
| Group 06 | D1, D2 |
| Group 07 | E1, E2 |

## 3. Your missions for Deliverable #1

1. **Add three bus services**, in both directions, sharing the road with the cars (no dedicated lane):

   | Service | Route | Frequency | First departure | Stop |
   | --- | --- | --- | --- | --- |
   | #1 | C0 ↔ C5 (North–South) | every 1 min | T = 0 s | – |
   | #2 | E0 ↔ E5 (North–South) | every 3 min | T = 180 s | – |
   | #3 | A4 ↔ F4 (East–West) | every 5 min | T = 60 s | one bus stop between B4 and C4 |

2. **Add bicycle lanes** along B0 ↔ B5 and D0 ↔ D5. Cyclists must stay on these lanes (forbid the
   bicycles on the car lanes of these axes).

3. **Add a stochastic flow of cyclists** on these lanes: a Poisson process in each direction, whose rate
   rises then falls (12-minute periods):

   | 0–12 min | 12–24 min | 24–36 min | 36–48 min | 48–60 min |
   | --- | --- | --- | --- | --- |
   | 0.04 bike/s | 0.07 bike/s | 0.10 bike/s | 0.07 bike/s | 0.04 bike/s |

4. **Set up a fixed-time signal control** on your intersections (cycle, green splits), and justify it.

5. **Measure the performance** with KPIs collected dynamically via TraCI and/or by post-processing the
   SUMO outputs. Cover the three families, for each transport mode (cars, buses, bicycles):
   * traffic efficiency (travel time, time loss, waiting time, stops, queues…);
   * safety (e.g. Surrogate Safety Measures: TTC, PET, DRAC);
   * environmental impact (CO2, NOx, fuel…).

   Give the KPIs for your intersections (local) and for the whole network (global).

## 4. Deliverable #1 – deadline 20/12/2026

* A synthetic report (**5 pages max**): your work to build the multi-modal environment and the fixed-time
  control, the assumptions made to build the fixed phases, the KPIs implemented, the performance achieved.
* Your code: a ZIP file or (better) a GitHub link.
* Late policy: −1 point per 6 h of delay; 5 days of delay = 0.

After Deliverable #1, a **correction** will be shared: the reference scenario and a common Python code base in
which each group writes its controller in a function `groupeXX(...)`. Deliverable #2 (advanced control of your
intersections) will be built on it, and all the controllers will be tested together at the end of the course.

## 5. Useful documentation

* Vehicles, vehicle types, routes and flows (Poisson flows: `period="exp(rate)"`):
  https://sumo.dlr.de/docs/Definition_of_Vehicles,_Vehicle_Types,_and_Routes.html
* Bicycles (lanes, `allow` / `disallow`): https://sumo.dlr.de/docs/Simulation/Bicycles.html
* Public transport (bus stops, stops of the vehicles): https://sumo.dlr.de/docs/Simulation/Public_Transport.html
* Traffic lights: https://sumo.dlr.de/docs/Simulation/Traffic_Lights.html
* TraCI: https://sumo.dlr.de/docs/TraCI.html
* Outputs: trip information (`--tripinfo-output`), emissions (`--device.emissions.probability 1`),
  Surrogate Safety Measures (`--device.ssm.probability 1`): https://sumo.dlr.de/docs/Simulation/Output/index.html
* netedit (edit the network, lanes, permissions): https://sumo.dlr.de/docs/Netedit/index.html
