# Simulation de trafic urbain — système multi-agents (Mesa)

Simulation type **SMA** avec **véhicules** et **feux de circulation** sur une grille, coordination optionnelle entre feuvés, plusieurs scénarios et métriques d’évaluation.  
Interface graphique (**Solara**) + exécution en ligne de commande (**`run.py`**).

## Prérequis

- **Python** 3.10 ou plus récent (testé jusqu’à 3.14)
- Un environnement virtuel est recommandé

## Installation

```bash
cd systeme-multi-agents-avec-MESA-2-main
python -m venv .venv
```

Windows (PowerShell) :

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> **Solara et Starlette** : le fichier `requirements.txt` impose **`starlette<1`** pour éviter l’erreur `on_startup` avec Starlette 1.x.

Linux / macOS :

```bash
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Dépendances principales

| Paquet       | Rôle                                      |
|-------------|-------------------------------------------|
| `mesa`      | Moteur d’agents et grille                   |
| `solara`    | Interface web                             |
| `matplotlib`| Carte et graphiques dans l’UI             |
| `numpy`     | Données pour les graphiques                 |
| `starlette` | ASGI pour Solara (contrainte `&lt; 1`) |

## Utilisation

### Interface web (Solara)

```bash
solara run app.py
```

Ouvre le navigateur sur **http://localhost:8765** (URL affichée dans le terminal).

- Onglet **Carte** : intersections (**F**, feux), routes (tirets), véhicules (**V**), accident (**ACC**) si scénario concerné.
- Changement de **Scenario** reconstruit automatiquement le modèle.
- **STEP** / lecture **Play** pour avancer la simulation ; **RESET** pour réinitialiser.

### Ligne de commande (sans interface)

```bash
python run.py
python run.py --scenario rush_hour --ticks 120
python run.py --scenario accident --ticks 200
python run.py --scenario all --ticks 100
```

Scénarios possibles : `normal`, `rush_hour`, `accident`, `no_coordination`, ou `all`.

## Structure du projet

```
├── app.py                  # Interface Solara + carte graphique
├── run.py                  # CLI : lance TrafficModel avec un scénario
├── model.py                # TrafficModel (grille, tick, liaison des agents)
├── requirements.txt
├── agents/
│   ├── base.py             # Cycle perception → décision → action
│   ├── vehicle.py          # Véhicule (chemin BFS, feux, déviation)
│   └── traffic_light.py    # Feux (phases, coordination)
├── communication/
│   └── message_bus.py      # Messages entre agents (par tick)
├── metrics/
│   └── collector.py        # TTM, LMF, TUA, NFA, VVe, ΔTT…
└── scenarios/
    └── presets.py          # Définitions des scénarios
```

## Scénarios (préréglés)

Les paramètres sont dans `scenarios/presets.py`.

| Clé                | Description courte                          |
|--------------------|---------------------------------------------|
| `normal`           | Trafic modéré, feux coordonnés              |
| `rush_hour`        | Plus de véhicules                           |
| `accident`         | Case bloquée **(5, 5)** + déviations possibles |
| `no_coordination`  | Pas de liaison feu ↔ feu (baseline)        |

Grille par défaut : **10×10**, **12 intersections** fixes (`light_positions`), nombre de véhicules configuré dans chaque preset.

## Communication entre agents

- **`VEHICULE_ICI`** : véhicule → feu (présence / direction grossière)
- **`PHASE`** : feu → feu voisin (coordination)
- **`ACK_SYNC`** : accusé de réception
- **`FEU_ETAT`** : diffusion de l’état du feu (bus broadcast)

Les messages sont remis à zéro en début de tick (`MessageBus.clear()` dans `TrafficModel.step`).

## Métriques principales

| Code      | Signification (résumé)                    |
|-----------|--------------------------------------------|
| **TTM**   | Temps de traversée moyen                  |
| **LMF**   | Longueur moyenne des files (agrégée)       |
| **TUA**   | Taux d’occupation des cases par véhicules |
| **NFA**   | Temps verts « gaspillés » (sans véhicule utile côté feu) |
| **VVe**   | Indicateur lié aux vagues de coordination |
| **ΔTT**   | Dispersion des temps de trajet (écart-type) |

## Conseils Git

```powershell
git init
git add .
git commit -m "Initial commit: SMA trafic Mesa / Solara"
git branch -M main
git remote add origin https://github.com/<utilisateur>/<depot>.git
git push -u origin main
```

Ajouter un `.gitignore` adapté (**`.venv/`**, **`__pycache__/`**, etc.) avant le premier commit.

## Licence

Projet pédagogique — préciser une licence dans le dépôt si besoin.
