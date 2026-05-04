import random
from .base import BaseAgent

# ── États possibles du feu ──────────────────────────────────────
STATE_GREEN  = "PHASE_VERTE"
STATE_RED    = "PHASE_ROUGE"
STATE_TRANS  = "TRANSITION"
STATE_WAVE   = "SYNC_VAGUE"


class TrafficLightAgent(BaseAgent):
    """
    Feu de signalisation positionné à une intersection.

    Responsabilités :
    - Alterner vert/rouge selon une durée de base
    - Adapter la durée en fonction de la densité de véhicules
    - Synchroniser avec les feux voisins (vagues vertes)
    - Émettre FEU_ETAT vers le bus de messages
    """

    # Durées par défaut (en ticks)
    BASE_GREEN_DURATION = 8
    BASE_RED_DURATION   = 8
    MIN_DURATION        = 3
    MAX_DURATION        = 20

    def __init__(self, model, pos: tuple):
        super().__init__(model)
        # self.pos will be set by grid.place_agent

        # Phase initiale aléatoire pour éviter que tous les feux soient synchrones
        self.state    = random.choice([STATE_GREEN, STATE_RED])
        self.timer    = random.randint(0, self.BASE_GREEN_DURATION)
        self.duration = self.BASE_GREEN_DURATION if self.state == STATE_GREEN else self.BASE_RED_DURATION

        # Compteurs de véhicules par direction (remplis lors de la perception)
        self.vehicle_counts = {"N": 0, "S": 0, "E": 0, "W": 0}

        # Identifiants des feux voisins (initialisés par le modèle)
        self.neighbor_light_ids = []

        # Vague verte : compteur pour affichage visuel
        self.wave_ticks = 0
        self.wave_active = False

        # Statistiques internes
        self.green_wasted_ticks = 0  # vert sans véhicule → NFA

    # ── Perception ─────────────────────────────────────────────
    def perceive(self):
        """
        Lit les messages VEHICULE_ICI reçus depuis le bus
        pour compter les véhicules en attente par direction.
        """
        msgs = self.model.bus.get_messages(self.unique_id, "VEHICULE_ICI")
        self.vehicle_counts = {"N": 0, "S": 0, "E": 0, "W": 0}
        for msg in msgs:
            direction = msg.get("direction", "N")
            if direction in self.vehicle_counts:
                self.vehicle_counts[direction] += 1

        # Gérer les messages PHASE (coordination des voisins)
        phase_msgs = self.model.bus.get_messages(self.unique_id, "PHASE")
        for p_msg in phase_msgs:
            # Répondre par un ACK_SYNC pour confirmer la réception
            self.model.bus.send(
                sender=self.unique_id,
                recipient=p_msg["sender"],
                msg_type="ACK_SYNC",
                data={}
            )
            # Logique de Vague Verte - si activée
            if self.model.coordination and p_msg["data"]["state"] == STATE_GREEN:
                 self.wave_ticks = 3  # Allumer en violet pour 3 ticks
                 if self.state == STATE_RED:
                     # Forcer le feu rouge à se terminer beaucoup plus vite (déclenchement en cascade)
                     self.timer += self.BASE_RED_DURATION // 2

        # Vérifier ACK_SYNC des voisins
        acks = self.model.bus.get_messages(self.unique_id, "ACK_SYNC")
        if len(acks) > 0:
            self.wave_ticks = 3

    # ── Décision ───────────────────────────────────────────────
    def decide(self):
        """
        Adapte la durée de la phase en fonction de la densité.
        Décide du changement de phase selon le timer.
        """
        total_vehicles = sum(self.vehicle_counts.values())

        # Adapter la durée selon la densité
        if self.state == STATE_GREEN:
            if total_vehicles == 0:
                self.green_wasted_ticks += 1
                # Réduire le vert si personne n'attend
                self.duration = max(self.MIN_DURATION, self.duration - 1)
            else:
                # Étendre le vert si beaucoup de véhicules
                extra = min(total_vehicles, 4)
                self.duration = min(self.MAX_DURATION, self.BASE_GREEN_DURATION + extra)

        elif self.state == STATE_RED:
            if total_vehicles > 5:
                # Raccourcir le rouge si embouteillage
                self.duration = max(self.MIN_DURATION, self.BASE_RED_DURATION - 2)
            else:
                self.duration = self.BASE_RED_DURATION

    # ── Action ─────────────────────────────────────────────────
    def act(self):
        """
        Décrémente le timer ; change de phase à 0.
        Envoie FEU_ETAT aux véhicules et PHASE aux voisins.
        """
        self.timer += 1
        if self.wave_ticks > 0:
            self.wave_ticks -= 1
        self.wave_active = self.wave_ticks > 0

        if self.timer >= self.duration:
            self._switch_phase()
            self.timer = 0


        # Diffuser l'état aux véhicules sur la même case
        self._broadcast_state()

    # ── Méthodes internes ──────────────────────────────────────
    def _switch_phase(self):
        if self.state == STATE_GREEN:
            self.state = STATE_RED
            self.duration = self.BASE_RED_DURATION
        else:
            self.state = STATE_GREEN
            self.duration = self.BASE_GREEN_DURATION
            if self.model.coordination:
                self._sync_neighbors()

    def _broadcast_state(self):
        """Envoie FEU_ETAT sur le bus pour que les véhicules le lisent."""
        self.model.bus.send(
            sender=self.unique_id,
            recipient="BROADCAST",
            msg_type="FEU_ETAT",
            data={"pos": self.pos, "state": self.state}
        )

    def _sync_neighbors(self):
        """Envoie PHASE aux feux voisins pour coordination de vague verte."""
        for nid in self.neighbor_light_ids:
            self.model.bus.send(
                sender=self.unique_id,
                recipient=nid,
                msg_type="PHASE",
                data={"state": self.state, "duration": self.duration}
            )

    def is_green(self):
        return self.state == STATE_GREEN