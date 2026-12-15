# scripts/visualiser_graphe_dataset.py
import sys
sys.path.insert(0, '.')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
from core.tools import G, get_all_steps

fig, ax = plt.subplots(1, 1, figsize=(14, 8))

# Layout linéaire (DAG unidirectionnel)
pos = {}
steps = get_all_steps()
for step in steps:
    order = step["order"]
    row   = (order - 1) // 7
    col   = (order - 1) % 7
    pos[step["name"]] = (col * 2, -row * 3)

# Dessiner arêtes
nx.draw_networkx_edges(G, pos, ax=ax,
    edge_color="#1D9E75",
    arrows=True,
    arrowsize=20,
    arrowstyle="-|>",
    width=2,
    connectionstyle="arc3,rad=0.1")

# Dessiner noeuds
nx.draw_networkx_nodes(G, pos, ax=ax,
    node_color="#1D9E75",
    node_size=1800,
    alpha=0.9)

# Labels courts
labels = {
    step["name"]: f"E{step['order']:02d}\n{step['name'].split('_')[2][:8]}"
    for step in steps
}
nx.draw_networkx_labels(G, pos, labels=labels, ax=ax,
    font_size=7,
    font_color="white",
    font_weight="bold")

ax.set_title("Graphe DAG Dataset PTH — 22 noeuds, 21 arêtes",
             fontsize=14, fontweight='bold', pad=20)
ax.axis("off")

patch1 = mpatches.Patch(color='#1D9E75', label='Noeud étape PTH')
ax.legend(handles=[patch1], loc='upper right', fontsize=10)

plt.tight_layout()
plt.savefig("figures/graphe_dataset_pth.png", dpi=150,
            bbox_inches='tight')
plt.show()
print("✅ Sauvegardé : figures/graphe_dataset_pth.png")