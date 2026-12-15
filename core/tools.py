import json
import random
import os
import networkx as nx
from typing import Optional


# ── Chargement des données JSON ───────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

with open(os.path.join(BASE_DIR, "data", "steps.json"), encoding="utf-8") as f:
    STEPS_DATA = json.load(f)

with open(os.path.join(BASE_DIR, "data", "tools.json"), encoding="utf-8") as f:
    TOOLS_DATA = json.load(f)

with open(os.path.join(BASE_DIR, "data", "messages.json"), encoding="utf-8") as f:
    MESSAGES_DATA = json.load(f)

# ── Construction du graphe DAG ────────────────────────────
G = nx.DiGraph()

# Ajout des noeuds
for step in STEPS_DATA["steps"]:
    G.add_node(
        step["name"],
        id             = step["id"],
        order          = step["order"],
        required_tools = step.get("required_tools", []),
        optional_tools = step.get("optional_tools", []),
        action         = step.get("action", ""),
        tool_prompt    = step.get("tool_prompt", ""),
        messages       = step.get("messages", {}),
        common_errors  = step.get("common_errors", []),
        preconditions  = step.get("preconditions", []),
        next_step      = step.get("next_step"),
    )

# Ajout des arêtes (transitions séquentielles)
for step in STEPS_DATA["steps"]:
    if step.get("next_step"):
        G.add_edge(
            step["name"],
            step["next_step"],
            condition = "terminé",
            type      = "sequence",
        )

# Index rapide tools
TOOLS_INDEX = {tool["id"]: tool for tool in TOOLS_DATA["tools"]}

print(f"✅ Graphe PTH : {G.number_of_nodes()} noeuds, "
      f"{G.number_of_edges()} arêtes")


# ══════════════════════════════════════════════════════════
#  FONCTIONS D'ACCÈS AU GRAPHE
# ══════════════════════════════════════════════════════════

def get_graph() -> nx.DiGraph:
    """Retourne le graphe complet."""
    return G


def get_graph_info() -> dict:
    """Retourne les infos du graphe."""
    return {
        "nb_noeuds": G.number_of_nodes(),
        "nb_aretes": G.number_of_edges(),
        "type":      "DAG (Directed Acyclic Graph)",
        "direction": "Unidirectionnel",
    }


def get_step_by_name(name: str) -> Optional[dict]:
    """Retourne les données d'une étape par son nom."""
    if name in G.nodes:
        return {"name": name, **dict(G.nodes[name])}
    return None


def get_step_by_id(step_id: str) -> Optional[dict]:
    """Retourne les données d'une étape par son ID."""
    for node, data in G.nodes(data=True):
        if data.get("id") == step_id:
            return {"name": node, **data}
    return None


def get_tool_by_id(tool_id: str) -> Optional[dict]:
    """Retourne les données d'un outil par son ID."""
    return TOOLS_INDEX.get(tool_id)


def get_message(message_key: str) -> str:
    """
    Retourne un message aléatoire parmi les formulations disponibles.
    Ex: get_message("msg_step_01_intro") → une des formulations
    """
    messages = MESSAGES_DATA["messages"]
    if message_key not in messages:
        return f"Message introuvable : {message_key}"
    msg = messages[message_key]
    if isinstance(msg, list):
        return random.choice(msg)
    return msg


def check_tool(tool_used: str, step_name: str) -> bool:
    """
    Vérifie si l'outil utilisé est correct pour l'étape courante.
    Retourne True si correct, False sinon.
    """
    if step_name not in G.nodes:
        return False
    required = G.nodes[step_name].get("required_tools", [])
    optional = G.nodes[step_name].get("optional_tools", [])
    return tool_used in required or tool_used in optional


def get_next_step(step_name: str) -> Optional[str]:
    """Retourne le nom de l'étape suivante via les arêtes du graphe."""
    successors = list(G.successors(step_name))
    if successors:
        return successors[0]
    return None


def get_step_message(step_name: str, message_type: str) -> str:
    """
    Retourne le message NPC d'une étape selon le type.
    message_type: "intro" / "wrong_tool" / "completion"
    """
    if step_name not in G.nodes:
        return "Etape introuvable."
    messages = G.nodes[step_name].get("messages", {})
    msg = messages.get(message_type, "")
    if not msg:
        return "Message non disponible."
    if isinstance(msg, str) and msg.startswith("msg_"):
        return get_message(msg)
    return msg


def get_common_errors(step_name: str) -> list:
    """Retourne la liste des erreurs fréquentes pour une étape."""
    if step_name not in G.nodes:
        return []
    return G.nodes[step_name].get("common_errors", [])


def get_all_steps() -> list:
    """Retourne toutes les étapes triées par ordre."""
    steps = []
    for node, data in G.nodes(data=True):
        steps.append({"name": node, **data})
    return sorted(steps, key=lambda x: x.get("order", 0))


def get_first_step() -> dict:
    """Retourne la première étape (order=1)."""
    for node, data in G.nodes(data=True):
        if data.get("order") == 1:
            return {"name": node, **data}
    return None


def is_last_step(step_name: str) -> bool:
    """Vérifie si c'est la dernière étape (pas de successeur)."""
    return len(list(G.successors(step_name))) == 0


def get_step_action(step_name: str) -> str:
    """Retourne l'action à effectuer pour une étape."""
    if step_name not in G.nodes:
        return ""
    return G.nodes[step_name].get("action", "")


def get_tool_prompt(step_name: str) -> str:
    """Retourne le tool_prompt d'une étape."""
    if step_name not in G.nodes:
        return ""
    return G.nodes[step_name].get("tool_prompt", "")


def get_path_to_step(target_step: str) -> list:
    """Retourne le chemin depuis la 1ère étape jusqu'à target_step."""
    first = get_first_step()
    if not first:
        return []
    try:
        return nx.shortest_path(G, first["name"], target_step)
    except nx.NetworkXNoPath:
        return []


def get_step_neighbors(step_name: str) -> dict:
    """Retourne les étapes précédente et suivante."""
    predecessors = list(G.predecessors(step_name))
    successors   = list(G.successors(step_name))
    return {
        "precedente": predecessors[0] if predecessors else None,
        "suivante":   successors[0]   if successors   else None,
    }