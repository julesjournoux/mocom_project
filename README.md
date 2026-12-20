# MoCoM project – Group 01 (Road managers of B1 and C1)

Course project of Mobility Control & Management (Université Gustave Eiffel, 2026–27): a multimodal SUMO model of a 4×4 grid (cars, buses, bicycles) and the control of the traffic lights of intersections **B1** and **C1**.

## Structure
    sumo/          teacher's files (original network and car demand), not modified
    scenario/      our SUMO scenario: networks, bus and bike demand, traffic-light plans, .sumocfg
    scripts/       Python scripts that build the scenario, run the simulations and compute the KPIs
    notebooks/     notebooks that produce the figures and numbers of the reports
    results/d1/    KPI results of deliverable 1 (3 seeds)
    reports/d1/    report of deliverable 1 and its figures
    runs/          raw simulation outputs (not tracked by git)

## Run the scenario
From the project root, in the `mocom` conda environment:

    sumo-gui -c scenario/group01_fixed.sumocfg      # watch it
    sumo -c scenario/group01_fixed.sumocfg          # run it (about 10 s)
    python scripts/analyze_tripinfo.py              # simple KPIs per mode

## What each script does
| Script | What it does |
| --- | --- |
| `build_net.py` | Takes the teacher's network and adds a bike lane on every edge of axes B and D (bikes forbidden on the car lanes). Writes `scenario/ff_multimodal.net.xml`. |
| `make_demand.py` | Writes the 3 bus lines, the bus stop and the Poisson bike flows: `multimodal.rou.xml` and `busstops.add.xml`. |
| `demand_analysis.py` | Counts the cars per movement at B1 and C1 during the peak. Writes `scenario/movements.json`. |
| `make_tls.py` | Computes our plan with Webster's method (`tls_webster.add.xml`) and adapts the teacher's plan to the new lanes (`tls_teacher.add.xml`). |
| `analyze_tripinfo.py` | Reads the SUMO output of one run and prints time loss, waiting time and CO2 per mode (same idea as TP1). |
| `run_sim.py` | Runs one simulation with a given plan and seed, and measures queues and local indicators (B1+C1 zone) with TraCI. |
| `kpi.py` | Turns the outputs of `run_sim.py` into the KPIs of the report (per mode, local and network, safety). |
| `reproduce_d1.py` | Runs both plans with 3 seeds and rewrites `results/d1/`. |

## Rebuild everything
In this order, from the project root:

    python scripts/build_net.py
    python scripts/make_demand.py
    python scripts/demand_analysis.py
    python scripts/make_tls.py
    python scripts/reproduce_d1.py        # about 20 minutes
    jupyter nbconvert --to notebook --execute --inplace notebooks/d1_report_figures.ipynb

The first four scripts give the same files as those in `scenario/`. One simulation reproduces the stored KPIs exactly for the same seed and SUMO version (1.29 used here).

## Main result of deliverable 1
Webster plan (cycle 120 s) against the teacher's reference plan (cycle 174 s), mean of 3 seeds: time loss in the B1–C1 zone 157 ± 31 against 133 ± 1 person·h; on the whole network 646 ± 38 against 639 ± 14 person·h. See `reports/d1/`.

## Use of AI
Claude (Anthropic, model Claude Sonnet 5.5) was used as a coding assistant during this project, mainly to debug the SUMO and Python scripts, to restructure the repository (scenario, scripts, notebooks, results, reports folders) and clean up the code. It also helped with the git workflow and with the wording of the README above. The modelling choices, the simulation runs and the results are ours, and we checked that the stored results can be reproduced with the scripts.

## Authors
Jules Journoux, Nicolas Lapierre.
