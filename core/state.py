from typing import Optional
from typing_extensions import TypedDict


class OperationState(TypedDict):
    """
    Etat global de l'opération PTH partagé entre tous les noeuds du graphe.
    """

    # ── Contexte chirurgical ──────────────────────────────
    etape_courante_id:   str            # "step_01"
    etape_courante_nom:  str            # "ETAPE_01_INCISION"
    etape_order:         int            # 1, 2, 3...
    etape_terminee:      bool           # True / False

    # ── Outil ─────────────────────────────────────────────
    outil_utilise:       Optional[str]  # "tool_bistouri"
    outil_correct:       bool           # True / False
    outils_requis:       list           # ["tool_bistouri"]
    outils_optionnels:   list           # ["tool_lame_scie_courbe"]
    outil_donne: Optional[str]  # outil donné par l'infirmier
    # ── Progression ───────────────────────────────────────
    etape_suivante:      Optional[str]  # "ETAPE_02_ECARTEMENT..."
    preconditions:       list           # ["ETAPE_01_INCISION"]
    etapes_completees:   list           # ["ETAPE_01_INCISION", ...]
    nombre_erreurs:      int            # 0, 1, 2...

    # ── Messages NPC ──────────────────────────────────────
    message_npc:         Optional[str]  # message à afficher
    message_type:        Optional[str]  # "intro" / "wrong_tool" / "completion" / "error"

    # ── Entrée utilisateur ────────────────────────────────
    input_utilisateur:   Optional[str]  # commande vocale ou action
    action_detectee:     Optional[str]  # action interprétée

    # ── Métadonnées ───────────────────────────────────────
    session_id:          Optional[str]  # ID de session
    timestamp:           Optional[str]  # horodatage
    llm_response:        Optional[str]  # réponse brute du LLM
    temps_debut:    Optional[str]  # timestamp début session
    score_final:    Optional[int]  # score /100
    note_finale:    Optional[str]  # A, B, C, D, E