from collections import deque
from .base import BaseAgent

# ── États du véhicule ───────────────────────────────────────────
STATE_MOVING   = "EN_MOUVEMENT"
STATE_WAITING  = "EN_ATTENTE"
STATE_DETOURING = "EN_DEVIATION"
STATE_ARRIVED  = "ARRIVÉ"

# Seuil de file pour déclencher une déviation
QUEUE_THRESHOLD = 3


class VehicleAgent(BaseAgent):
    """
    Véhicule autonome qui navigue de son origine à sa destination.

    Stratégie de déplacement :
    - BFS pour calculer le chemin le plus court
    - Attente si feu rouge ou case occupée
    - Déviation si la file dépasse le seuil
    - Communication : envoie VEHICULE_ICI au feu de sa case
    """

    def __init__(self, model, origin: tuple, destination: tuple):
        super().__init__(model)  # type: ignore
        # self.pos will be set by grid.place_agent
        self.origin      = origin
        self.destination = destination
        self.state       = STATE_MOVING

        # Chemin calculé par BFS
        self.path        = deque()
        self.wait_ticks  = 0      # nombre de ticks en attente
        self.total_ticks = 0      # durée totale du trajet
        self.detour_count = 0     # nombre de déviations

        # Infos perçues
        self._light_state = None   # état du feu sur la case courante
        self._next_free   = True   # case suivante libre ?
        self._queue_length = 0     # longueur de file estimée
        self._arrival_finalized = False

        # Le chemin sera calculé après grid.place_agent() (self.pos est None ici)

    # ── Perception ─────────────────────────────────────────────
    def perceive(self):
        """
        1. Lit FEU_ETAT depuis le bus pour connaître l'état du feu
        2. Vérifie si la case suivante est occupée
        3. Estime la longueur de la file
        """
        if self.state == STATE_ARRIVED:
            return

        # Lire l'état du feu sur la PROCHAINE case pour s'arrêter AVANT l'intersection
        feu_msgs = self.model.bus.get_messages("BROADCAST", "FEU_ETAT")
        self._light_state = None
        
        target_pos = self.path[0] if self.path else self.pos
        for msg in feu_msgs:
            if msg["data"]["pos"] == target_pos:
                self._light_state = msg["data"]["state"]
                break
        
        # Si on est bloqué SUR l'intersection, appliquer aussi la contrainte
        if self._light_state is None:
            for msg in feu_msgs:
                if msg["data"]["pos"] == self.pos:
                    self._light_state = msg["data"]["state"]
                    break

        # Vérifier disponibilité de la case suivante
        if self.path:
            next_pos = self.path[0]
            occupants = self.model.grid.get_cell_list_contents([next_pos])
            self._next_free = not any(
                isinstance(a, VehicleAgent) for a in occupants
            )

        # Estimer la file : compter véhicules en attente autour
        neighbors = self.model.grid.get_neighbors(
            self.pos, moore=False, include_center=False, radius=2
        )
        self._queue_length = sum(
            1 for a in neighbors
            if isinstance(a, VehicleAgent) and a.state == STATE_WAITING
        )

        # Signaler sa présence au feu
        self._notify_light()

    # ── Décision ───────────────────────────────────────────────
    def decide(self):
        """
        Décide de l'action à effectuer ce tick.
        """
        if self.state == STATE_ARRIVED:
            return

        if self.pos == self.destination:
            self._finalize_arrival()
            return

        # Conditions de blocage
        light_blocks = (self._light_state == "PHASE_ROUGE")
        path_blocks  = not self._next_free

        if light_blocks or (path_blocks and not light_blocks):
            self.state = STATE_WAITING
        elif self._queue_length >= QUEUE_THRESHOLD:
            self.state  = STATE_DETOURING
            self.detour_count += 1
            self._compute_path(avoid_crowded=True)
        else:
            self.state = STATE_MOVING

    # ── Action ─────────────────────────────────────────────────
    def act(self):
        """
        Exécute le déplacement si possible.
        """
        if self.state == STATE_ARRIVED:
            return

        self.total_ticks += 1

        if self.state == STATE_WAITING:
            self.wait_ticks += 1
            return

        # Avancer d'un pas sur le chemin
        if self.path and self._next_free:
            next_pos = self.path.popleft()
            self.model.grid.move_agent(self, next_pos)
            self.pos = next_pos

            if self.pos == self.destination:
                self._finalize_arrival()

    def _finalize_arrival(self):
        """Arrivée : métriques, marqueur carte, retrait grille & scheduler (idempotent)."""
        if self._arrival_finalized:
            return
        self._arrival_finalized = True
        self.state = STATE_ARRIVED
        self.model.metrics.record_arrival(self)
        pos = tuple(self.pos) if self.pos is not None else None
        if pos is not None:
            # tick affiché = tick courant + 1 (incrémenté en fin de step du modèle)
            self.model.arrived_markers.append({"pos": pos, "tick": self.model.tick + 1})
        try:
            self.model.grid.remove_agent(self)
        except Exception:
            pass
        try:
            self.model.agents.remove(self)
        except Exception:
            pass

    # ── Méthodes internes ──────────────────────────────────────
    def _notify_light(self):
        """Envoie VEHICULE_ICI au feu présent devant soi ou sur cette case."""
        target_pos = self.path[0] if self.path else self.pos
        light_on_cell = [
            a for a in self.model.grid.get_cell_list_contents([target_pos])
            if hasattr(a, 'is_green')
        ]
        
        if not light_on_cell and target_pos != self.pos:
            light_on_cell = [
                a for a in self.model.grid.get_cell_list_contents([self.pos])
                if hasattr(a, 'is_green')
            ]
            
        if light_on_cell:
            direction = self._get_direction_to_destination()
            self.model.bus.send(
                sender=getattr(self, "unique_id", 0),
                recipient=getattr(light_on_cell[0], "unique_id", 0),
                msg_type="VEHICULE_ICI",
                data={"direction": direction}
            )

    def _get_direction_to_destination(self):
        """Retourne N/S/E/W selon la destination relative."""
        dx = self.destination[0] - self.pos[0]
        dy = self.destination[1] - self.pos[1]
        if abs(dx) >= abs(dy):
            return "E" if dx > 0 else "W"
        return "N" if dy > 0 else "S"

    def _compute_path(self, avoid_crowded=False):
        """
        BFS depuis pos vers destination.
        Si avoid_crowded=True, pénalise les cases avec beaucoup de véhicules.
        """
        path = self._bfs(self.pos, self.destination, avoid_crowded)
        if path and len(path) > 1:
            self.path = deque(path[1:])
        else:
            self.path = deque()

    def _bfs(self, start, goal, avoid_crowded=False):
        """BFS sur la grille. Retourne le chemin ou []."""
        from collections import deque as DQ
        visited = {start}
        queue   = DQ([[start]])

        while queue:
            path = queue.popleft()
            current = path[-1]
            if current == goal:
                return path

            x, y = current
            for nx, ny in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
                if (nx, ny) not in visited and self._in_bounds(nx, ny):
                    ap = getattr(self.model, "accident_pos", None)
                    if ap is not None and (nx, ny) == ap:
                        continue
                    if avoid_crowded:
                        agents = self.model.grid.get_cell_list_contents([(nx,ny)])
                        if len(agents) > 2:
                            continue
                    visited.add((nx, ny))
                    queue.append(path + [(nx, ny)])
        return []

    def _in_bounds(self, x, y):
        w = self.model.grid.width
        h = self.model.grid.height
        return 0 <= x < w and 0 <= y < h