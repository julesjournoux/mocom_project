# MoCoM – Projet : contrôle d'un réseau multimodal (Groupe 01)

Projet du cours **Mobility Control & Management (MoCoM)**, Université Gustave Eiffel, 3A.
Ce dépôt contient le **livrable 1** du groupe 01 (Road Manager des carrefours **B1** et **C1**) : un environnement SUMO multimodal, un plan de feux à temps fixe et ses indicateurs de performance.

## Objectif

Construire une simulation SUMO d'une grille 4×4 avec voitures, bus et vélos, puis régler et évaluer le contrôle à temps fixe de deux carrefours à feux, en comparant les trois modes.

## Le scénario

| Élément | Contenu |
| --- | --- |
| Réseau | grille 4×4 du prof ; sur les axes B et D, une 4ᵉ voie réservée aux vélos (1,5 m), vélos interdits sur les voies voiture |
| Voitures | demande hétérogène du prof (≈ 6 500 voitures sur 1 h), inchangée |
| Bus | ligne 1 : C0↔C5 toutes les 1 min ; ligne 2 : E0↔E5 toutes les 3 min (départ à 180 s) ; ligne 3 : A4↔F4 toutes les 5 min (départ à 60 s), arrêt de 20 s entre B4 et C4 |
| Vélos | flux de Poisson sur les axes B et D, dans les deux sens : 0,04 → 0,07 → 0,10 → 0,07 → 0,04 vélo/s par tranches de 12 min |
| Durée | 3 600 s |

## Le contrôle

Plan à 4 phases sur B1 et C1 (nord-sud tout droit, nord-sud gauche, est-ouest tout droit, est-ouest gauche), cycle commun de 120 s dimensionné avec la méthode de **Webster** à partir des volumes de la période de pointe. Les tourne-à-droite restent en vert permissif. Ce plan est comparé au plan de référence du prof (cycle de 174 s).

## Résultats (3 graines)

| | Plan Webster 120 s | Plan du prof 174 s |
| --- | --- | --- |
| Temps perdu, zone B1+C1 (pers·h) | 156,8 ± 25,5 | 133,3 ± 0,6 |
| Temps perdu, réseau entier (pers·h) | 646,1 ± 30,9 | 638,6 ± 11,0 |
| Temps perdu par véhicule, zone : voiture / bus / vélo (s) | 91 / 85 / 89 | 81 / 68 / 71 |

Le plan du prof est meilleur dans la zone et plus stable. Voir le rapport pour l'analyse, les hypothèses et les limites.

## Structure du dépôt

    groupe01_livrable1/
    ├── ff_original.net.xml        réseau du prof (sans voie vélo)
    ├── ff_heterogeneous.rou.xml   demande voitures du prof
    ├── build_net.py               -> ff_multimodal.net.xml (voies vélo)
    ├── make_demand.py             -> multimodal.rou.xml, busstops.add.xml
    ├── demand_analysis.py         -> movements.json (volumes par mouvement)
    ├── make_tls.py                -> plan de feux (Webster) et variantes
    ├── group01_fixed.sumocfg      scénario complet avec notre plan
    ├── analyze_tripinfo.py        KPI par mode (durée, attente, temps perdu, CO2)
    ├── run_sim.py, kpi.py         mesures détaillées du rapport (locales, sécurité SSM)
    └── results/                   résultats bruts des 3 graines

## Utilisation

    conda activate mocom
    cd groupe01_livrable1
    sumo-gui -c group01_fixed.sumocfg          # visualiser
    sumo -c group01_fixed.sumocfg              # simuler (≈ 10 s), écrit results/tripinfo_fixed.xml
    python analyze_tripinfo.py                 # KPI par mode

Pour régénérer les fichiers depuis zéro :

    python build_net.py && python make_demand.py && python demand_analysis.py && python make_tls.py

## Hypothèses principales

Débits de saturation (1 800 veh/h/voie tout droit, 1 700 à gauche), équivalent voiture du bus = 2, occupations (voiture 1,3 ; bus 25 ; vélo 1 personne), demande acheminée par plus court chemin, un quai d'arrêt de bus par sens. Les autres carrefours des axes B et D ont le plan par défaut de 90 s.

## Équipe

Groupe 01 – MoCoM, 2026–2027.
