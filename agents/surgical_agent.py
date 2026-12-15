import json
import os
from datetime import datetime
from core.graph import surgical_graph
from core.state import OperationState
from core.tools import get_first_step, get_step_by_name, get_step_message


class PTH_Tutor:
    """
    Agent tuteur chirurgical PTH pour étudiants en médecine.
    Utilise LangGraph + Groq pour guider l'étudiant
    pas à pas dans l'opération de prothèse totale de hanche.
    """

    def __init__(self, session_id: str = None):
        self.session_id = session_id or \
            datetime.now().strftime("%Y%m%d_%H%M%S")
        self.graph = surgical_graph
        self.state = self._init_state()
        print(f"✅ PTH_Tutor initialisé — Session : {self.session_id}")

    def _init_state(self) -> OperationState:
        """Initialise l'état de départ."""
        first_step = get_first_step()
        return {
            "etape_courante_id":  first_step["id"],
            "etape_courante_nom": first_step["name"],
            "etape_order":        first_step["order"],
            "etape_terminee":     False,
            "outils_requis":      first_step["required_tools"],
            "outils_optionnels":  first_step.get("optional_tools", []),
            "etape_suivante":     first_step.get("next_step"),
            "preconditions":      first_step.get("preconditions", []),
            "etapes_completees":  [],
            "nombre_erreurs":     0,
            "outil_utilise":      None,
            "outil_correct":      False,
            "outil_donne":        None,
            "message_npc":        None,
            "message_type":       None,
            "input_utilisateur":  None,
            "action_detectee":    None,
            "session_id":         self.session_id,
            "timestamp":          datetime.now().isoformat(),
            "llm_response":       None,
            "temps_debut":        datetime.now().isoformat(),
            "score_final":        None,
            "note_finale":        None,
            "score_detail":       None,
        }

    def demarrer(self) -> dict:
        """Démarre l'opération et retourne le message d'introduction."""
        print(f"\n🏥 Démarrage PTH — Session {self.session_id}")
        print("=" * 60)

        # ── Message d'accueil simplifié ───────────────────
        bienvenue = (
            "Bienvenue dans la simulation PTH ! "
            "Nous allons commencer l'opération "
            "de Prothèse Totale de Hanche."
        )

        self.state = {
            **self.state,
            "message_npc":  bienvenue,
            "message_type": "intro",
            "outil_donne":  None,
            "temps_debut":  datetime.now().isoformat(),
            "score_final":  None,
            "note_finale":  None,
            "score_detail": None,
        }

        return self._formater_reponse()

    def interagir(self, input_utilisateur: str) -> dict:
        """Traite une interaction de l'étudiant."""
        print(f"\n👨‍⚕️ Etudiant : {input_utilisateur}")
        print(f"📍 AVANT — Etape : "
              f"{self.state.get('etape_courante_nom')} | "
              f"Suivante : {self.state.get('etape_suivante')}")

        state_input = {
            **self.state,
            "input_utilisateur": input_utilisateur,
            "timestamp":         datetime.now().isoformat(),
            "outil_donne":       None,
        }

        result = self.graph.invoke(state_input)

        avant = self.state.get("etape_courante_nom")
        apres = result.get("etape_courante_nom")
        if avant != apres:
            print(f"✅ Changement : {avant} → {apres}")

        self.state = result

        print(f"📍 APRÈS — Etape : "
              f"{self.state.get('etape_courante_nom')} | "
              f"Suivante : {self.state.get('etape_suivante')}")

        reponse = self._formater_reponse()
        print(f"🤖 PTH_Tutor : {reponse['message'][:80]}")
        return reponse

    def _formater_reponse(self) -> dict:
        """Formate la réponse de l'agent pour l'interface."""
        etape_nom = self.state.get("etape_courante_nom", "")
        step_data = get_step_by_name(etape_nom)

        return {
            "message":           self.state.get("message_npc", ""),
            "message_npc":       self.state.get("message_npc", ""),
            "message_type":      self.state.get("message_type", ""),
            "etape_id":          self.state.get("etape_courante_id", ""),
            "etape_nom":         etape_nom,
            "etape_order":       self.state.get("etape_order", 0),
            "etape_suivante":    self.state.get("etape_suivante"),
            "etape_terminee":    self.state.get("etape_terminee", False),
            "outils_requis":     self.state.get("outils_requis", []),
            "outil_correct":     self.state.get("outil_correct", False),
            "etapes_completees": self.state.get("etapes_completees", []),
            "nombre_erreurs":    self.state.get("nombre_erreurs", 0),
            "progression":       self._calculer_progression(),
            "action":            step_data.get("action", "")
                                 if step_data else "",
            "tool_prompt":       step_data.get("tool_prompt", "")
                                 if step_data else "",
            "outil_donne":       self.state.get("outil_donne"),
            "score_final":       self.state.get("score_final"),
            "note_finale":       self.state.get("note_finale"),
            "score_detail":      self.state.get("score_detail"),
        }

    def _calculer_progression(self) -> float:
        """Calcule le pourcentage de progression."""
        completees = len(self.state.get("etapes_completees", []))
        total      = 22
        return round((completees / total) * 100, 1)

    def get_etat(self) -> dict:
        """Retourne l'état complet de l'opération."""
        return self.state

    def reset(self):
        """Réinitialise l'opération depuis le début."""
        self.state = self._init_state()
        print(f"🔄 Réinitialisé — Session {self.session_id}")
        return self.demarrer()