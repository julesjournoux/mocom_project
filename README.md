# MoCoM project – Group 01 (Road managers of B1 and C1)

Course project of Mobility Control & Management (Université Gustave Eiffel, 2026–27): a multimodal SUMO model of a 4×4 grid (cars, buses, bicycles) and the control of the traffic lights of intersections **B1** and **C1**.

## Status
| Deliverable | Content | Where |
| --- | --- | --- |
| D1 | multimodal environment, fixed-time (Webster) plan, KPIs | `scenario/`, `results/d1/`, `reports/d1/` |
| D2 | adaptive control | to do |

## Structure
    sumo/          teacher's files (original network and car demand) – not modified
    scenario/      our SUMO scenario: networks, bus and bike demand, traffic-light plans, .sumocfg
    scripts/       Python scripts that build the scenario, run the simulations and compute the KPIs
    notebooks/     notebooks that produce the figures and numbers of the reports
    results/d1/    KPI results of deliverable 1 (3 seeds)
    reports/d1/    report of deliverable 1 and its figures
    runs/          raw simulation outputs (not tracked by git)

## Run the deliverable 1 scenario
From the project root, in the `mocom` conda environment:

    sumo-gui -c scenario/group01_fixed.sumocfg            # watch it
    sumo -c scenario/group01_fixed.sumocfg                # run it (about 10 s)
    python scripts/analyze_tripinfo.py                    # simple KPIs per mode

## Rebuild everything (deliverable 1)
    python scripts/build_net.py        # scenario/ff_multimodal.net.xml (bike lanes on axes B and D)
    python scripts/make_demand.py      # scenario/multimodal.rou.xml and busstops.add.xml
    python scripts/demand_analysis.py  # scenario/movements.json (peak volumes at B1 and C1)
    python scripts/make_tls.py         # traffic-light plans (Webster plan = group01_fixed)
    python scripts/reproduce_d1.py     # 2 plans x 3 seeds -> results/d1/*.json (about 20 min)
    jupyter nbconvert --to notebook --execute --inplace notebooks/d1_report_figures.ipynb

`build_net.py`, `make_demand.py` and `make_tls.py` give the same files as the ones in `scenario/`; one simulation reproduces the stored KPIs exactly for the same seed and SUMO version (1.29 used here).

## Main result of D1
Webster plan (cycle 120 s) against the teacher's reference plan (cycle 174 s), mean of 3 seeds: time loss in the B1–C1 zone 157 ± 31 against 133 ± 1 person·h; on the whole network 646 ± 38 against 639 ± 14 person·h. See `reports/d1/`.

## Authors
Jules Journoux, Nicolas Lapierre.
