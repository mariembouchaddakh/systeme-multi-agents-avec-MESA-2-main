# Modélisation Multi-Agents et Optimisation Adaptative du Trafic Urbain

## 📌 Contexte du Projet (Recherche & Application Entreprise)
La congestion du trafic urbain représente un défi économique et écologique majeur pour les métropoles.
- **Aspect Recherche** : Ce projet simule la dynamique macroscopique du trafic via l'émergence d'interactions microscopiques (**Agent-Based Modeling**). Il modélise des feux de signalisation dotés de systèmes de communication inter-agents (bus de messages) pour coordonner des "vagues vertes" et compare ces heuristiques avancées avec des systèmes isolés.
- **Aspect Entreprise (Smart City & IoT)** : Plateforme décisionnelle pour les urbanistes et opérateurs d'infrastructures ("Smart Cities"). Elle permet d'estimer le ROI de l'installation de capteurs routiers en quantifiant la réduction du Temps Moyen de Traversée (TTM) et des embouteillages.

## 🏗️ Architecture et Stack Technologique
Le socle technique sépare rigoureusement la logique comportementale, le bus de communication et la visualisation interactive :
- **Framework de Simulation** : Moteur Python **Mesa** adapté pour la simulation discrète à base d'agents.
- **Typologie d'Agents** :
  - `VehicleAgent` : Navigation autonome (algorithme BFS), perception d'état et contournement (scénarios d'accidents).
  - `TrafficLightAgent` : Automates réactifs communicants.
- **Bus de Communication** : Architecture asynchrone par tick (`message_bus.py`) supportant le broadcast (`FEU_ETAT`) et le P2P (`ACK_SYNC`, `PHASE`).
- **Data Visualisation & UI** : Interface web réactive construite avec **Solara** et **Matplotlib** (rendu cartographique sémantique).

## 📊 Métriques d'Évaluation (KPIs)
Un module analytique (`metrics/collector.py`) agrège en temps réel :
1. **TTM** : Temps de traversée moyen (indicateur de fluidité).
2. **LMF** : Longueur moyenne des files (mesure de la congestion).
3. **NFA** : Feux verts "inutiles" (inefficacité du cycle).
4. **VVe** : Vagues Vertes évaluées (synchronisation multi-intersections).

## 🚀 Instructions d'Installation et d'Inférence

### Prérequis
- Python 3.10+ (idéalement dans un environnement virtuel)

### Déploiement Local

1. **Cloner et installer les dépendances** :
   ```bash
   git clone https://github.com/mariembouchaddakh/systeme-multi-agents-avec-MESA-2-main.git
   cd systeme-multi-agents-avec-MESA-2-main
   pip install -r requirements.txt
   ```
   *(Note : `starlette<1` est imposé pour garantir la stabilité de Solara).*

2. **Lancer l'interface de visualisation interactive** :
   ```bash
   solara run app.py
   ```
   L'application sera accessible sur `http://localhost:8765`.

3. **Exécuter l'analyse Data Science (sans interface)** :
   Le fichier `run.py` offre un point d'entrée CLI (Command Line Interface) pour lancer des batchs de simulation selon divers scénarios de stress :
   ```bash
   python run.py --scenario rush_hour --ticks 120
   python run.py --scenario accident --ticks 200
   ```
