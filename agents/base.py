from mesa import Agent # type: ignore

class BaseAgent(Agent): # type: ignore
    """
    Classe de base pour tous les agents du SMA.
    Fournit les méthodes communes : perception, décision, action.
    """

    def __init__(self, model):
        # Mesa attend (unique_id, model). Le modèle fournit _next_id().
        unique_id = model._next_id() if hasattr(model, "_next_id") else id(self)
        super().__init__(unique_id, model) # type: ignore
        self.state = None  # état courant de l'agent

    def perceive(self):
        """Perçoit l'environnement local. À surcharger."""
        raise NotImplementedError

    def decide(self):
        """Prend une décision. À surcharger."""
        raise NotImplementedError

    def act(self):
        """Exécute l'action choisie. À surcharger."""
        raise NotImplementedError

    def step(self):
        """
        Cycle complet d'un tick :
        1. Perception → 2. Décision → 3. Action
        """
        self.perceive()
        self.decide()
        self.act()