from collections import defaultdict


class MessageBus:
    """
    Bus de messages centralisé pour le SMA.

    Types de messages :
    - VEHICULE_ICI  : Véhicule → Feu
    - PHASE         : Feu → Voisins
    - ACK_SYNC      : Voisin → Feu
    - FEU_ETAT      : Feu → BROADCAST (tous lisent)

    Les messages sont réinitialisés à chaque tick.
    """

    def __init__(self):
        # Structure : {recipient_id: {msg_type: [data, ...]}}
        self._inbox = defaultdict(lambda: defaultdict(list))

    def send(self, sender, recipient, msg_type, data):
        """Dépose un message dans la boîte du destinataire."""
        self._inbox[recipient][msg_type].append({
            "sender": sender,
            "data": data
        })

    def get_messages(self, recipient, msg_type):
        """Récupère tous les messages d'un type pour un destinataire."""
        return self._inbox[recipient].get(msg_type, [])

    def clear(self):
        """Vide tous les messages (appelé à chaque tick)."""
        self._inbox.clear()