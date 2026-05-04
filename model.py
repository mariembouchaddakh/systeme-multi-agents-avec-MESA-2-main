import random
from mesa import Model  # type: ignore
from mesa.space import MultiGrid  # type: ignore

from agents import VehicleAgent, TrafficLightAgent
from communication import MessageBus
from metrics import MetricsCollector


class TrafficModel(Model):
    """
    Modèle principal du SMA de trafic urbain.

    Paramètres :
    - grid_size     : taille de la grille N×N
    - num_vehicles  : nombre de véhicules à créer
    - light_spacing : espacement entre les feux (intersections)
    - accident_pos  : position bloquée (None = pas d'accident)
    - coordination  : True = feux coordonnés, False = baseline aléatoire
    - seed          : graine pour la reproductibilité
    """

    def __init__(
        self,
        grid_size=10,
        num_vehicles=15,
        light_spacing=3,
        light_positions=None,
        accident_pos=None,
        coordination=True,
        seed=42,
    ):
        super().__init__()
        random.seed(seed)

        self.grid_size    = grid_size
        self.light_spacing = light_spacing
        self.light_positions = light_positions
        self.accident_pos = accident_pos
        self.coordination = coordination
        self.tick         = 0
        self.running      = True

        # Composants principaux
        self.grid     = MultiGrid(grid_size, grid_size, torus=False)
        self.bus      = MessageBus()
        self.metrics  = MetricsCollector()
        # Positions où un véhicule a fini son trajet (affichage carte après disparition de l’agent)
        self.arrived_markers: list[dict] = []

        self._agent_id = 0

        # Initialisation
        self._place_traffic_lights(light_spacing, light_positions)
        self._place_vehicles(num_vehicles)

        # Relier les feux voisins
        if coordination:
            self._link_neighbor_lights()

    # ── Création des agents ─────────────────────────────────────
    def _next_id(self):
        self._agent_id += 1
        return self._agent_id

    def _place_traffic_lights(self, spacing, light_positions=None):
        """Place les feux selon une liste explicite ou un espacement régulier."""
        self.light_agents = []
        if light_positions:
            for x, y in light_positions:
                if not (0 <= x < self.grid_size and 0 <= y < self.grid_size):
                    continue
                light = TrafficLightAgent(self, pos=(x, y))
                self.grid.place_agent(light, (x, y))
                self.light_agents.append(light)
            return

        start = max(1, spacing // 2)
        for x in range(start, self.grid_size, spacing):
            for y in range(start, self.grid_size, spacing):
                light = TrafficLightAgent(self, pos=(x, y))
                self.grid.place_agent(light, (x, y))
                self.light_agents.append(light)

    def _place_vehicles(self, num_vehicles):
        """Crée les véhicules avec origine et destination aléatoires."""
        self.vehicle_agents = []
        blocked = {self.accident_pos} if self.accident_pos else set()

        placed = 0
        attempts = 0
        while placed < num_vehicles and attempts < 500:
            attempts += 1
            origin = (
                random.randint(0, self.grid_size - 1),
                random.randint(0, self.grid_size - 1),
            )
            destination = (
                random.randint(0, self.grid_size - 1),
                random.randint(0, self.grid_size - 1),
            )
            if origin == destination or origin in blocked or destination in blocked:
                continue

            vehicle = VehicleAgent(self, origin, destination)
            self.grid.place_agent(vehicle, origin)  # self.pos est maintenant défini
            vehicle._compute_path()                 # calculer le chemin initial
            self.vehicle_agents.append(vehicle)
            placed += 1

    def _link_neighbor_lights(self):
        """Connecte chaque feu à son plus proche voisin cardinal (N/S/E/W)."""
        light_positions = {l.pos: l for l in self.light_agents}

        for light in self.light_agents:
            x, y = light.pos
            closest = {"N": None, "S": None, "E": None, "W": None}
            for nx, ny in light_positions:
                if (nx, ny) == (x, y):
                    continue

                if ny == y and nx > x:
                    d = nx - x
                    if closest["E"] is None or d < closest["E"][0]:
                        closest["E"] = (d, (nx, ny))
                elif ny == y and nx < x:
                    d = x - nx
                    if closest["W"] is None or d < closest["W"][0]:
                        closest["W"] = (d, (nx, ny))
                elif nx == x and ny > y:
                    d = ny - y
                    if closest["N"] is None or d < closest["N"][0]:
                        closest["N"] = (d, (nx, ny))
                elif nx == x and ny < y:
                    d = y - ny
                    if closest["S"] is None or d < closest["S"][0]:
                        closest["S"] = (d, (nx, ny))

            for entry in closest.values():
                if entry is None:
                    continue
                _, pos = entry
                neighbor_light = light_positions[pos]
                nid = getattr(neighbor_light, "unique_id", None)
                if nid is not None and nid not in light.neighbor_light_ids:
                    light.neighbor_light_ids.append(nid)

    # ── Tick principal ──────────────────────────────────────────
    def step(self):
        """Un tick complet : vider le bus, activer agents, collecter métriques."""
        self.bus.clear()

        # Bloquer la case accident
        if self.accident_pos:
            self._enforce_accident()

        self.agents.do("step")  # type: ignore
        self.tick += 1

        # Métriques
        snapshot = self.metrics.collect(self, self.tick)

        # Arrêter si tous les véhicules sont arrivés
        from agents.vehicle import STATE_ARRIVED  # type: ignore
        all_arrived = (
            len(self.vehicle_agents) > 0
            and all(getattr(v, "state", None) == STATE_ARRIVED for v in self.vehicle_agents)  # type: ignore
        )
        if all_arrived:
            self.running = False

        return snapshot

    def _enforce_accident(self):
        """Déplace tout agent sur la case accident (simule le blocage)."""
        if not self.accident_pos:
            return
        agents_on = self.grid.get_cell_list_contents([self.accident_pos])
        for agent in agents_on:
            if hasattr(agent, "state"):
                # Forcer à attendre
                agent.state = "EN_ATTENTE"

    # ── Accesseurs pour la visualisation ───────────────────────
    def get_grid_snapshot(self):
        """
        Retourne une matrice [x][y] avec le contenu de chaque case.
        Utilisé par Solara pour le rendu.

        Valeurs :
        0 = vide
        1 = véhicule en mouvement
        2 = véhicule en attente
        3 = feu vert
        4 = feu rouge
        5 = accident
        6 = synchronisation (Violet)
        """
        from agents.vehicle import VehicleAgent, STATE_WAITING, STATE_ARRIVED  # type: ignore
        from agents.traffic_light import TrafficLightAgent  # type: ignore

        matrix = [[0] * self.grid_size for _ in range(self.grid_size)]

        if self.accident_pos:
            ax, ay = self.accident_pos
            matrix[ax][ay] = 5

        for content, (x, y) in self.grid.coord_iter():
            has_light = False
            light_val = 0
            for agent in content:
                if isinstance(agent, TrafficLightAgent):
                    has_light = True
                    if getattr(agent, "wave_ticks", 0) > 0:
                        light_val = 6
                    else:
                        light_val = 3 if agent.is_green() else 4
                    break
            # Véhicule au-dessus du feu sur la même case (lisibilité de l’UI)
            for agent in content:
                if isinstance(agent, VehicleAgent):
                    if getattr(agent, "state", None) == STATE_WAITING:
                        matrix[x][y] = 2
                    elif getattr(agent, "state", None) != STATE_ARRIVED:
                        matrix[x][y] = 1
            if matrix[x][y] == 0 and has_light:
                matrix[x][y] = light_val

        return matrix