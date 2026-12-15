# scripts/test_graph.py
import sys
import os
sys.path.insert(0, '.')

from core.tools import (
    get_graph_info,
    get_first_step,
    get_next_step,
    get_all_steps,
    get_path_to_step,
    get_step_neighbors,
    get_step_by_name,
    check_tool,
    is_last_step,
)

print("=" * 50)
print("   TEST GRAPHE DAG — PTH_TUTOR")
print("=" * 50)

# ── 1. Info graphe ────────────────────────────────────────
print("\n📊 INFO GRAPHE :")
info = get_graph_info()
print(f"  Type      : {info['type']}")
print(f"  Direction : {info['direction']}")
print(f"  Noeuds    : {info['nb_noeuds']}")
print(f"  Arêtes    : {info['nb_aretes']}")

# ── 2. Première étape ─────────────────────────────────────
print("\n🏁 PREMIÈRE ÉTAPE :")
first = get_first_step()
print(f"  Nom    : {first['name']}")
print(f"  Ordre  : {first['order']}")
print(f"  Action : {first['action']}")
print(f"  Outils : {first['required_tools']}")

# ── 3. Navigation séquentielle ────────────────────────────
print("\n🔄 NAVIGATION (5 premières étapes) :")
current_name = first["name"]
print(f"  Etape 1 : {current_name}")
for i in range(5):
    next_nom = get_next_step(current_name)
    if next_nom:
        step = get_step_by_name(next_nom)
        print(f"  Etape {i+2} : {next_nom}")
        print(f"           → Action : {step['action']}")
        print(f"           → Outils : {step['required_tools']}")
        current_name = next_nom

# ── 4. Chemin vers étape 10 ───────────────────────────────
print("\n🗺️  CHEMIN VERS ÉTAPE 10 :")
path = get_path_to_step("ETAPE_10_TEST_TAILLES_PROTHESE_COTYLE")
if path:
    for i, p in enumerate(path):
        print(f"  {i+1:02d}. → {p}")
else:
    print("  ❌ Chemin introuvable")

# ── 5. Voisins étape 5 ────────────────────────────────────
print("\n🔗 VOISINS ÉTAPE 5 :")
etape5 = "ETAPE_05_ECARTEMENT_MUSCLE2_SURFACE_CARREE"
voisins = get_step_neighbors(etape5)
print(f"  Précédente : {voisins['precedente']}")
print(f"  Suivante   : {voisins['suivante']}")

# ── 6. Test check_tool ────────────────────────────────────
print("\n🔧 TEST CHECK_TOOL :")
tests = [
    ("tool_bistouri",           "ETAPE_01_INCISION"),
    ("tool_ecarteur_farabeuf",  "ETAPE_02_ECARTEMENT_MUSCLE1_FARABEUF"),
    ("tool_bistouri",           "ETAPE_05_ECARTEMENT_MUSCLE2_SURFACE_CARREE"),
    ("tool_fraise_acetabulaire","ETAPE_09_FRAISAGE_CAVITE_COTYLOIDEE"),
]
for tool, etape in tests:
    result = check_tool(tool, etape)
    emoji  = "✅" if result else "❌"
    print(f"  {emoji} {tool} @ {etape[-15:]}... → {result}")

# ── 7. Dernière étape ─────────────────────────────────────
print("\n🏆 DERNIÈRE ÉTAPE :")
all_steps = get_all_steps()
last = all_steps[-1]
print(f"  Nom       : {last['name']}")
print(f"  Ordre     : {last['order']}")
print(f"  Is last ? : {is_last_step(last['name'])}")

# ── 8. Toutes les étapes ──────────────────────────────────
print("\n📋 TOUTES LES ÉTAPES :")
for step in all_steps:
    tools_str = ", ".join(step['required_tools']) if step['required_tools'] else "aucun"
    print(f"  {step['order']:02d}. {step['name']}")
    print(f"      Outils : {tools_str}")

print("\n" + "=" * 50)
print("   ✅ TEST TERMINÉ")
print("=" * 50)