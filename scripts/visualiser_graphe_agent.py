# scripts/visualiser_graphe_agent.py
import sys
sys.path.insert(0, '.')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patches as FancyBbox
import networkx as nx

G_agent = nx.DiGraph()

noeuds = {
    "START":                 {"color": "#2C3E50", "label": "START"},
    "analyser_input":        {"color": "#1D9E75", "label": "analyser\n_input"},
    "verifier_outil":        {"color": "#2980B9", "label": "verifier\n_outil"},
    "executer_action":       {"color": "#8E44AD", "label": "executer\n_action"},
    "passer_etape_suivante": {"color": "#1D9E75", "label": "passer\n_etape"},
    "signaler_erreur":       {"color": "#E74C3C", "label": "signaler\n_erreur"},
    "END1":                  {"color": "#2C3E50", "label": "END"},
    "END2":                  {"color": "#2C3E50", "label": "END"},
    "END3":                  {"color": "#2C3E50", "label": "END"},
    "END4":                  {"color": "#2C3E50", "label": "END"},
}

for n in noeuds:
    G_agent.add_node(n)

aretes = [
    ("START",                 "analyser_input",        ""),
    ("analyser_input",        "verifier_outil",        ""),
    ("verifier_outil",        "executer_action",       "correct"),
    ("verifier_outil",        "signaler_erreur",       "erreur"),
    ("verifier_outil",        "END1",                  "question"),
    ("executer_action",       "passer_etape_suivante", "terminé"),
    ("executer_action",       "END2",                  "attendre"),
    ("signaler_erreur",       "END3",                  ""),
    ("passer_etape_suivante", "END4",                  ""),
]

for src, dst, label in aretes:
    G_agent.add_edge(src, dst, label=label)

pos = {
    "START":                 (5, 8),
    "analyser_input":        (5, 7),
    "verifier_outil":        (5, 6),
    "executer_action":       (2.5, 5),
    "signaler_erreur":       (7.5, 5),
    "passer_etape_suivante": (2.5, 4),
    "END1":                  (5, 5),
    "END2":                  (1, 3),
    "END3":                  (7.5, 4),
    "END4":                  (2.5, 3),
}

fig, ax = plt.subplots(figsize=(16, 12))
fig.patch.set_facecolor('#FAFAFA')
ax.set_facecolor('#FAFAFA')

for noeud, attrs in noeuds.items():
    nx.draw_networkx_nodes(G_agent, pos, ax=ax,
        nodelist=[noeud],
        node_color=attrs["color"],
        node_size=2500,
        alpha=0.95)

labels = {n: attrs["label"] for n, attrs in noeuds.items()}
nx.draw_networkx_labels(G_agent, pos, labels=labels, ax=ax,
    font_size=8, font_color="white", font_weight="bold")

nx.draw_networkx_edges(G_agent, pos, ax=ax,
    edge_color="#555555",
    arrows=True,
    arrowsize=20,
    arrowstyle="-|>",
    width=1.5,
    connectionstyle="arc3,rad=0.1",
    min_source_margin=30,
    min_target_margin=30)

edge_labels = {(src, dst): lbl
               for src, dst, lbl in aretes if lbl}
nx.draw_networkx_edge_labels(G_agent, pos,
    edge_labels=edge_labels, ax=ax,
    font_size=8, font_color="#E74C3C",
    bbox=dict(boxstyle="round,pad=0.2",
              fc="white", ec="none", alpha=0.8))

# ── OperationState box ────────────────────────────────────
state_fields = [
    ("message",        "String",  "Input utilisateur"),
    ("message_type",   "String",  "donne_outil / question / erreur"),
    ("etape_courante", "Integer", "Etape PTH en cours (1-22)"),
    ("outil_correct",  "Boolean", "Outil valide ?"),
    ("etape_terminee", "Boolean", "Etape completee ?"),
    ("reponse",        "String",  "Reponse generee"),
    ("action",         "String",  "executer / erreur / suivant"),
    ("temps_debut",    "String",  "Timestamp debut session"),
    ("score_final",    "Integer", "Score /100"),
    ("note_finale",    "String",  "Note A-E"),
]

box_x = 8.2
box_y_top = 7.8
box_w = 4.5
row_h = 0.38
header_h = 0.5
total_h   = header_h + len(state_fields) * row_h + 0.2

# Fond box
box = plt.Rectangle((box_x, box_y_top - total_h),
                     box_w, total_h,
                     linewidth=1.5,
                     edgecolor='#2C3E50',
                     facecolor='#EBF5FB',
                     zorder=5)
ax.add_patch(box)

# Header box
header = plt.Rectangle((box_x, box_y_top - header_h),
                        box_w, header_h,
                        linewidth=0,
                        facecolor='#2C3E50',
                        zorder=6)
ax.add_patch(header)

ax.text(box_x + box_w/2, box_y_top - header_h/2,
        "OperationState",
        ha='center', va='center',
        fontsize=10, fontweight='bold',
        color='white', zorder=7)

ax.text(box_x + box_w/2, box_y_top - header_h - 0.15,
        "Etat partage entre tous les noeuds",
        ha='center', va='center',
        fontsize=7.5, color='#2980B9',
        style='italic', zorder=7)

# Colonnes header
col_labels = ["Champ", "Type", "Description"]
col_x = [box_x + 0.08, box_x + 1.3, box_x + 2.1]
y_col = box_y_top - header_h - 0.38

for i, cl in enumerate(col_labels):
    ax.text(col_x[i], y_col, cl,
            fontsize=7, fontweight='bold',
            color='#2C3E50', zorder=7)

# Ligne séparation
ax.plot([box_x + 0.05, box_x + box_w - 0.05],
        [y_col - 0.1, y_col - 0.1],
        color='#ADB5BD', linewidth=0.8, zorder=7)

# Lignes champs
for i, (champ, typ, desc) in enumerate(state_fields):
    y = y_col - 0.22 - i * row_h
    bg_color = '#FFFFFF' if i % 2 == 0 else '#D6EAF8'
    row_rect = plt.Rectangle(
        (box_x + 0.03, y - 0.12),
        box_w - 0.06, row_h - 0.04,
        linewidth=0, facecolor=bg_color,
        zorder=6, alpha=0.7)
    ax.add_patch(row_rect)

    ax.text(col_x[0], y, champ,
            fontsize=7, color='#154360',
            fontweight='bold', zorder=7)
    ax.text(col_x[1], y, typ,
            fontsize=7, color='#1A5276',
            style='italic', zorder=7)
    ax.text(col_x[2], y, desc,
            fontsize=6.5, color='#2C3E50', zorder=7)

# Flèche OperationState → verifier_outil
ax.annotate("",
    xy=(5.5, 6.0),
    xytext=(box_x, 5.5),
    arrowprops=dict(
        arrowstyle="-|>",
        color="#2980B9",
        lw=1.5,
        linestyle="dashed",
        connectionstyle="arc3,rad=-0.2"),
    zorder=8)

ax.text(7.2, 5.9,
        "partagé entre\ntous les noeuds",
        fontsize=7.5, color='#2980B9',
        style='italic', ha='center')

ax.set_title("Graphe DAG Agent PTH_Tutor — LangGraph + OperationState",
             fontsize=14, fontweight='bold', pad=20)
ax.axis("off")

ax.set_xlim(-0.5, 13.5)
ax.set_ylim(2, 9)

patches = [
    mpatches.Patch(color='#1D9E75', label='Noeud principal'),
    mpatches.Patch(color='#2980B9', label='Verification'),
    mpatches.Patch(color='#8E44AD', label='Execution'),
    mpatches.Patch(color='#E74C3C', label='Erreur'),
    mpatches.Patch(color='#2C3E50', label='START / END'),
    mpatches.Patch(color='#EBF5FB',
                   label='OperationState (etat partage)',
                   ec='#2C3E50'),
]
ax.legend(handles=patches, loc='lower right',
          fontsize=9, framealpha=0.9)

plt.tight_layout()
plt.savefig("figures/graphe_agent_operationstate.png",
            dpi=150, bbox_inches='tight',
            facecolor='#FAFAFA')
plt.show()
print("✅ figures/graphe_agent_operationstate.png")