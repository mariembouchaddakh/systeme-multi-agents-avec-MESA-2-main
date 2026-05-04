from collections import deque
import statistics


class MetricsCollector:
    """
    Collecte et calcule les métriques du SMA à chaque tick.

    Métriques :
    - TTM  : Temps moyen de traversée
    - LMF  : Longueur moyenne des files d'attente
    - TUA  : Taux d'utilisation des axes (% cases occupées)
    - NFA  : Nombre de feux verts inutiles (sans véhicule)
    - VVe  : Vagues vertes actives
    - ΔTT  : Variance des temps de trajet
    """

    def __init__(self):
        self.travel_times   = []   # TTM
        self.queue_lengths  = []   # LMF par tick
        self.wasted_greens  = 0    # NFA cumulé
        self.green_waves    = 0    # VVe cumulé

        # Historique pour graphiques
        self.history = {
            "tick":        [],
            "ttm":         [],  # type: ignore
            "lmf":         [],
            "tua":         [],
            "arrived":     [],
            "waiting":     [],
        }
        self._arrived_count = 0

    def record_arrival(self, vehicle):
        """Appeler quand un véhicule arrive à destination."""
        self.travel_times.append(vehicle.total_ticks)
        self._arrived_count += 1

    def collect(self, model, tick):
        """Snapshot des métriques pour ce tick."""
        from agents.vehicle import VehicleAgent, STATE_WAITING  # type: ignore
        from agents.traffic_light import TrafficLightAgent  # type: ignore

        all_agents  = list(model.agents)
        vehicles    = [a for a in all_agents if type(a).__name__ == "VehicleAgent"]
        lights      = [a for a in all_agents if type(a).__name__ == "TrafficLightAgent"]  # type: ignore

        # LMF
        waiting = [v for v in vehicles if getattr(v, 'state', None) == STATE_WAITING]
        lmf = len(waiting)
        self.queue_lengths.append(lmf)
        avg_lmf = statistics.mean(self.queue_lengths) if self.queue_lengths else 0

        # TUA : % de cases occupées par un véhicule
        total_cells = model.grid.width * model.grid.height
        tua = len(vehicles) / total_cells * 100

        # NFA
        wasted = sum(getattr(l, 'green_wasted_ticks', 0) for l in lights)

        # TTM moyen courant
        ttm = statistics.mean(self.travel_times) if self.travel_times else 0

        # VVe : feux en coordination active (vague verte)
        waves = sum(
            1 for l in lights
            if getattr(l, 'wave_active', False) or getattr(l, 'wave_ticks', 0) > 0
        )

        # Sauvegarder l'historique
        self.history["tick"].append(tick)
        self.history["ttm"].append(round(float(ttm), 2))  # type: ignore
        self.history["lmf"].append(lmf)
        self.history["tua"].append(round(float(tua), 2))  # type: ignore
        self.history["arrived"].append(self._arrived_count)
        self.history["waiting"].append(len(waiting))

        return {
            "tick":    tick,
            "TTM":     round(float(ttm), 2),      # type: ignore
            "LMF":     round(float(avg_lmf), 2),  # type: ignore
            "TUA":     round(float(tua), 2),       # type: ignore
            "NFA":     wasted,
            "VVe":     waves,
            "ΔTT":     round(float(statistics.stdev(self.travel_times)), 2)  # type: ignore
                       if len(self.travel_times) > 1 else 0,
            "arrived": self._arrived_count,
            "total_v": len(vehicles),
        }