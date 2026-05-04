"""
Exécution en ligne de commande (sans interface graphique).
Usage :
    python run.py
    python run.py --scenario rush_hour --ticks 100
"""

import argparse
from model import TrafficModel
from scenarios import SCENARIOS


def run_scenario(name, ticks=100):
    params = SCENARIOS[name]
    print(f"\n{'='*50}")
    print(f"  Scénario : {params['label']}")
    print(f"{'='*50}")

    m = TrafficModel(
        grid_size    = params["grid_size"],
        num_vehicles = params["num_vehicles"],
        light_spacing= params["light_spacing"],
        light_positions = params.get("light_positions"),
        accident_pos = params["accident_pos"],
        coordination = params["coordination"],
        seed         = params["seed"],
    )

    for t in range(ticks):
        if not m.running:
            break
        snap = m.step()

    # Résumé final
    final = m.metrics.collect(m, m.tick)
    print(f"  Ticks      : {m.tick}")
    print(f"  TTM        : {final['TTM']} ticks")
    print(f"  LMF        : {final['LMF']}")
    print(f"  TUA        : {final['TUA']}%")
    print(f"  NFA        : {final['NFA']}")
    print(f"  VarTT      : {final['ΔTT']}")
    print(f"  Arrivés    : {final['arrived']}/{final['total_v']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", default="all")
    parser.add_argument("--ticks", type=int, default=100)
    args = parser.parse_args()

    if args.scenario == "all":
        for name in SCENARIOS:
            run_scenario(name, args.ticks)
    else:
        run_scenario(args.scenario, args.ticks)