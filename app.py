import solara
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
from matplotlib.colors import ListedColormap
import threading
import time

from model import TrafficModel
from scenarios import SCENARIOS

# ── Palette « carte » (matplotlib imshow de secours) ────────────
# 0=vide, 1=véhicule mobile, 2=véhicule en attente, 3=feu vert, 4=feu rouge, 5=accident, 6=synchronisation
COLORS = ["#e0e0e0", "#4fc3f7", "#e91e63", "#4caf50", "#f44336", "#ff9800", "#9c27b0"]
CMAP   = ListedColormap(COLORS)

# Couleurs type maquette (intersection / îlot / route)
COLOR_INTERSECTION = "#1a6b73"
COLOR_ROAD = "#c8dce8"
COLOR_BLOCK = "#c5e8df"
COLOR_ACCIDENT = "#ff7043"


def _light_positions(model: TrafficModel) -> set[tuple[int, int]]:
    return {tuple(a.pos) for a in model.light_agents}


def _cell_topology(model: TrafficModel, x: int, y: int) -> str:
    """intersection | road_h | road_v | block"""
    lights = _light_positions(model)
    if (x, y) in lights:
        return "intersection"
    xs = sorted({p[0] for p in lights})
    ys = sorted({p[1] for p in lights})
    for ly in ys:
        row_xs = sorted(p[0] for p in lights if p[1] == ly)
        if y == ly and len(row_xs) >= 2:
            for i in range(len(row_xs) - 1):
                if row_xs[i] < x < row_xs[i + 1]:
                    return "road_h"
    for lx in xs:
        col_ys = sorted(p[1] for p in lights if p[0] == lx)
        if x == lx and len(col_ys) >= 2:
            for i in range(len(col_ys) - 1):
                if col_ys[i] < y < col_ys[i + 1]:
                    return "road_v"
    return "block"


def _traffic_light_agent_at(model: TrafficModel, x: int, y: int):
    from agents.traffic_light import TrafficLightAgent  # type: ignore

    for a in model.grid.get_cell_list_contents([(x, y)]):
        if isinstance(a, TrafficLightAgent):
            return a
    return None


def _vehicle_state_at(model: TrafficModel, x: int, y: int):
    from agents.vehicle import VehicleAgent, STATE_ARRIVED  # type: ignore

    for a in model.grid.get_cell_list_contents([(x, y)]):
        if isinstance(a, VehicleAgent) and getattr(a, "state", None) != STATE_ARRIVED:
            return getattr(a, "state", None)
    return None


def _draw_semantic_grid(ax, model: TrafficModel, matrix: list[list[int]]) -> None:
    """Grille lisible : F + feu tricolore, routes en tirets, V sur les véhicules."""
    n = model.grid_size
    ax.set_xlim(0, n)
    ax.set_ylim(n, 0)
    ax.set_aspect("equal")
    ax.axis("off")

    lights = _light_positions(model)
    acc = getattr(model, "accident_pos", None)

    # Fond des cases
    for x in range(n):
        for y in range(n):
            kind = _cell_topology(model, x, y)
            is_acc = acc is not None and (x, y) == tuple(acc)
            if is_acc or matrix[x][y] == 5:
                fc = COLOR_ACCIDENT
            elif kind == "intersection":
                fc = COLOR_INTERSECTION
            elif kind in ("road_h", "road_v"):
                fc = COLOR_ROAD
            else:
                fc = COLOR_BLOCK
            hatch = "////" if is_acc else None
            lw = 3.0 if is_acc else 1.0
            ec = "#1a237e" if is_acc else "#37474f"
            ax.add_patch(
                Rectangle(
                    (x, y),
                    1,
                    1,
                    facecolor=fc,
                    edgecolor=ec,
                    linewidth=lw,
                    hatch=hatch,
                    zorder=1,
                )
            )

    # Routes : tirets directionnels (unités « points » matplotlib)
    dash = (0, (5, 4))
    for x in range(n):
        for y in range(n):
            is_acc = acc is not None and (x, y) == tuple(acc)
            if matrix[x][y] == 5 and not is_acc:
                continue
            if is_acc:
                continue
            k = _cell_topology(model, x, y)
            cx, cy = x + 0.5, y + 0.5
            if k == "road_h":
                ax.plot(
                    [x + 0.12, x + 0.88], [cy, cy],
                    color="#546e7a", linewidth=2.0, linestyle=dash, zorder=2,
                )
            elif k == "road_v":
                ax.plot(
                    [cx, cx], [y + 0.12, y + 0.88],
                    color="#546e7a", linewidth=2.0, linestyle=dash, zorder=2,
                )

    # Intersections : pictogramme feu + F
    for x, y in lights:
        tl = _traffic_light_agent_at(model, x, y)
        green = bool(tl and tl.is_green())
        wave = bool(tl and getattr(tl, "wave_ticks", 0) > 0)
        cx, cy = x + 0.5, y + 0.38
        r = 0.09
        colors = ("#e53935", "#fbc02d", "#43a047")
        if wave:
            colors = ("#e53935", "#ab47bc", "#43a047")
            active = 1
        elif green:
            active = 2
        else:
            active = 0
        for i, col in enumerate(colors):
            alpha = 1.0 if i == active else 0.35
            ax.add_patch(
                Circle(
                    (cx, cy - 0.22 + i * 0.2),
                    r,
                    facecolor=col,
                    edgecolor="white",
                    linewidth=0.6,
                    alpha=alpha,
                    zorder=4,
                )
            )
        ax.text(x + 0.5, y + 0.82, "F", ha="center", va="center", color="white", fontsize=11, fontweight="bold", zorder=4)

    # Véhicules
    for x in range(n):
        for y in range(n):
            st = _vehicle_state_at(model, x, y)
            if st is None:
                continue
            wait = st == "EN_ATTENTE"
            badge = FancyBboxPatch(
                (x + 0.18, y + 0.18),
                0.64,
                0.64,
                boxstyle="round,pad=0.02",
                facecolor="#ff9800" if not wait else "#f4511e",
                edgecolor="white",
                linewidth=2,
                zorder=5,
            )
            ax.add_patch(badge)
            ax.text(x + 0.5, y + 0.52, "V", ha="center", va="center", color="white", fontsize=14, fontweight="bold", zorder=6)

    # Accident : pictogramme très visible (coin si une voiture occupe aussi la case)
    if acc is not None:
        ax_, ay_ = acc
        if 0 <= ax_ < n and 0 <= ay_ < n:
            has_v = _vehicle_state_at(model, ax_, ay_) is not None
            ax.add_patch(
                Rectangle(
                    (ax_ + 0.06, ay_ + 0.06),
                    0.88,
                    0.88,
                    facecolor="none",
                    edgecolor="#ffd600",
                    linewidth=4,
                    zorder=8,
                )
            )
            ax.text(
                ax_ + 0.5,
                ay_ + 0.5,
                "ACC",
                ha="center",
                va="center",
                color="black",
                fontsize=9,
                fontweight="bold",
                zorder=9,
                bbox={"boxstyle": "round,pad=0.15", "facecolor": "#ffeb3b", "edgecolor": "black"},
            )
            if has_v:
                ax.text(
                    ax_ + 0.78,
                    ay_ + 0.22,
                    "X",
                    ha="center",
                    va="center",
                    color="white",
                    fontsize=12,
                    fontweight="bold",
                    zorder=10,
                )
            else:
                ax.text(
                    ax_ + 0.5,
                    ay_ + 0.22,
                    "X",
                    ha="center",
                    va="center",
                    color="white",
                    fontsize=14,
                    fontweight="bold",
                    zorder=10,
                )

    # Arrivées (véhicule retiré de la grille mais position conservée pour la lecture)
    for marker in getattr(model, "arrived_markers", []):
        px, py = marker["pos"]
        if not (0 <= px < n and 0 <= py < n):
            continue
        ax.add_patch(
            Circle(
                (px + 0.5, py + 0.5),
                0.22,
                facecolor="#2e7d32",
                edgecolor="white",
                linewidth=1.4,
                zorder=6,
                alpha=0.92,
            )
        )
        ax.text(
            px + 0.5,
            py + 0.5,
            "OK",
            ha="center",
            va="center",
            color="white",
            fontsize=7,
            fontweight="bold",
            zorder=7,
        )

# ── État réactif global ─────────────────────────────────────────
scenario_name  = solara.reactive("normal")
model_ref      = solara.reactive(None)
tick_count     = solara.reactive(0.0)
is_running     = solara.reactive(False)
play_interval  = solara.reactive(200)    # ms
render_interval = solara.reactive(1)     # steps
use_threads    = solara.reactive(False)

last_metrics   = solara.reactive({})
history_ttm    = solara.reactive([])
history_lmf    = solara.reactive([])
history_vve    = solara.reactive([])

def build_model():
    """Instancie un nouveau modèle selon le scénario sélectionné."""
    is_running.value = False
    params = SCENARIOS[scenario_name.value]
    m = TrafficModel(
        grid_size    = params["grid_size"],
        num_vehicles = params["num_vehicles"],
        light_spacing= params["light_spacing"],
        light_positions = params.get("light_positions"),
        accident_pos = params["accident_pos"],
        coordination = params["coordination"],
        seed         = params["seed"],
    )
    model_ref.value   = m
    tick_count.value  = 0.0
    last_metrics.value = {}
    history_ttm.value  = []
    history_lmf.value  = []
    history_vve.value  = []

def run_one_tick():
    m = model_ref.value
    if m is None or not m.running:
        return
    snap = m.step()
    if snap is None:
        return
    tick_count.value = float(m.tick)
    last_metrics.value = snap
    history_ttm.value = m.metrics.history["ttm"][:]
    history_lmf.value = m.metrics.history["lmf"][:]
    vve_val = snap.get("VVe", 0)
    history_vve.value = history_vve.value + [vve_val]

_run_thread = None
def _auto_run():
    while is_running.value:
        try:
            run_one_tick()
        except Exception:
            pass
        time.sleep(play_interval.value / 1000.0)

def toggle_run():
    global _run_thread
    if is_running.value:
        is_running.value = False
    else:
        is_running.value = True
        _run_thread = threading.Thread(target=_auto_run, daemon=True)
        _run_thread.start()

@solara.component
def GridView():
    m = model_ref.value
    _ = tick_count.value
    _ = scenario_name.value
    if m is None:
        return solara.Text("Initialisez le modèle.")

    matrix = m.get_grid_snapshot()
    fig, ax = plt.subplots(figsize=(7.2, 7.2), facecolor="#eceff1")
    _draw_semantic_grid(ax, m, matrix)
    plt.tight_layout()
    return solara.FigureMatplotlib(fig)


@solara.component
def MapLegend():
    return solara.Markdown(
        """
**Lecture de la carte**  
- **F** sur fond bleu-vert : intersection avec feu (pastilles R / J / V ; violet = synchronisation « vague verte »).  
- **Tirets** : tronçon routier entre deux feux.  
- **Pastille orange « V »** : véhicule en marche ; **rouge** : en attente (feu ou file).  
- **Pastille verte « OK »** : trajet terminé (le véhicule a été retiré de la grille ; le marqueur reste pour la démo).  
- **Fond vert clair** : îlot / hors réseau routier modélisé.  
- **Case orange hachurée + cadre jaune + « ACC » + X** : zone accident / blocage (scénario *accident*, case (5,5)).
        """,
        style={"fontSize": "13px", "maxWidth": "720px"},
    )

@solara.component
def Chart(data, title, label, color):
    if not data:
        return solara.Text(f"Attente de données {label}...")
    fig, ax = plt.subplots(figsize=(5, 3), facecolor="#f5f5f5")
    ax.plot(data, color=color, label=label)
    ax.set_title(title, fontsize=10)
    ax.legend(loc="upper left", fontsize=8)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    return solara.FigureMatplotlib(fig)

@solara.component
def Page():
    if model_ref.value is None:
        build_model()

    with solara.AppBarTitle():
        solara.Text("Simulation de Trafic Urbain Intelligent")

    with solara.Sidebar():
        with solara.Card("Controls", style={"backgroundColor": "#f0f0f0", "marginBottom": "10px"}):
            solara.SliderInt("Play Interval (ms)", value=play_interval, min=10, max=1000)
            solara.SliderInt("Render Interval (steps)", value=render_interval, min=1, max=10)
            solara.Checkbox(label="Use Threads", value=use_threads)
            with solara.Row(justify="space-around", style={"marginTop": "10px"}):
                solara.Button("RESET", on_click=build_model, color="primary")
                solara.Button(icon_name="play_arrow" if not is_running.value else "pause", on_click=toggle_run, color="primary")
                solara.Button("STEP", on_click=run_one_tick, color="primary")

        with solara.Card("Model Parameters", style={"backgroundColor": "#f0f0f0", "marginBottom": "10px"}):
            solara.Select(
                label="Scenario",
                value=scenario_name,
                values=list(SCENARIOS.keys()),
                on_value=lambda _v: build_model(),
            )
            ap = SCENARIOS[scenario_name.value].get("accident_pos")
            if ap is not None:
                solara.Text(f"Accident sur la case (x={ap[0]}, y={ap[1]}) — visible en orange hachuré + étiquette ACC.")
            else:
                solara.Text("Pas de case accident dans ce scénario.")

        with solara.Card("Information", style={"backgroundColor": "#f0f0f0"}):
            solara.Text(f"Time: {tick_count.value}")

    with solara.Columns([1, 1]):
        with solara.Column():
            with solara.lab.Tabs():
                with solara.lab.Tab("Carte"):
                    GridView()
                    MapLegend()
            Chart(history_lmf.value, "LMF", "LMF", "#bf360c")
        
        with solara.Column():
            Chart(history_ttm.value, "TTM", "TTM", "#0d47a1")
            Chart(history_vve.value, "VVe", "VVe", "#4a148c")