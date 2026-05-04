"""
Les 4 scénarios de simulation.
Chaque scénario est un dict de paramètres passé à TrafficModel.
"""

SCENARIOS = {
    "normal": {
        "label":         "Trafic Normal",
        "grid_size":     10,
        "num_vehicles":  8,
        "light_spacing": 3,
        "light_positions": [(1, 1), (1, 3), (1, 5), (1, 7),
                            (4, 1), (4, 3), (4, 5), (4, 7),
                            (7, 1), (7, 3), (7, 5), (7, 7)],
        "accident_pos":  None,
        "coordination":  True,
        "seed":          42,
    },
    "rush_hour": {
        "label":         "Heure de Pointe",
        "grid_size":     10,
        "num_vehicles":  15,
        "light_spacing": 3,
        "light_positions": [(1, 1), (1, 3), (1, 5), (1, 7),
                            (4, 1), (4, 3), (4, 5), (4, 7),
                            (7, 1), (7, 3), (7, 5), (7, 7)],
        "accident_pos":  None,
        "coordination":  True,
        "seed":          7,
    },
    "accident": {
        "label":         "Accident (blocage)",
        "grid_size":     10,
        "num_vehicles":  12,
        "light_spacing": 3,
        "light_positions": [(1, 1), (1, 3), (1, 5), (1, 7),
                            (4, 1), (4, 3), (4, 5), (4, 7),
                            (7, 1), (7, 3), (7, 5), (7, 7)],
        "accident_pos":  (5, 5),   # case bloquée
        "coordination":  True,
        "seed":          13,
    },
    "no_coordination": {
        "label":         "Sans Coordination (Baseline)",
        "grid_size":     10,
        "num_vehicles":  8,
        "light_spacing": 3,
        "light_positions": [(1, 1), (1, 3), (1, 5), (1, 7),
                            (4, 1), (4, 3), (4, 5), (4, 7),
                            (7, 1), (7, 3), (7, 5), (7, 7)],
        "accident_pos":  None,
        "coordination":  False,
        "seed":          42,
    },
}