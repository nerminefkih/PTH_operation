import json
import os
import re
import random
from typing import Literal
from datetime import datetime
from langgraph.graph import StateGraph, END

from core.state import OperationState
from core.tools import (
    get_step_by_name,
    get_step_by_id,
    check_tool,
    get_message,
    get_next_step,
    get_step_message,
    get_common_errors,
    get_first_step,
    get_all_steps,
    is_last_step,
    get_step_action,
    get_tool_prompt,
)
from core.scoring import calculer_score

# ── Configuration LLM ─────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(BASE_DIR, "config", "agent_config.json"), encoding="utf-8") as f:
    CONFIG = json.load(f)

LLM_PROVIDER = CONFIG.get("llm_provider", "ollama")

if LLM_PROVIDER == "groq":
    from groq import Groq
    groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY") or CONFIG["groq"].get("api_key"))
    GROQ_MODEL  = CONFIG["groq"]["model"]
    print(f"✅ LLM Provider : Groq ({GROQ_MODEL})")
else:
    from langchain_ollama import ChatOllama
    llm = ChatOllama(
        model=CONFIG["ollama"]["model"],
        base_url=CONFIG["ollama"]["base_url"],
        temperature=CONFIG["agent"]["temperature"],
    )
    print(f"✅ LLM Provider : Ollama ({CONFIG['ollama']['model']})")


def appeler_llm(prompt: str) -> str:
    if LLM_PROVIDER == "groq":
        try:
            response = groq_client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=CONFIG["agent"]["temperature"],
                max_tokens=CONFIG["agent"]["max_tokens"],
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"❌ Erreur Groq : {e}")
            return ""
    else:
        try:
            response = llm.invoke(prompt)
            return response.content.strip()
        except Exception as e:
            print(f"❌ Erreur Ollama : {e}")
            return ""


# ── Noms lisibles des outils ──────────────────────────────
NOMS_LISIBLES = {
    "tool_bistouri":            "bistouri",
    "tool_ecarteur_farabeuf":   "écarteur de Farabeuf",
    "tool_ecarteur_weitlaner":  "écarteur de Weitlaner",
    "tool_ecarteur_charnley":   "écarteur de Charnley",
    "tool_scie_oscillante":     "scie oscillante",
    "tool_guide_resection_col": "guide de résection du col",
    "tool_lame_scie_courbe":    "lame de scie courbe",
    "tool_extracteur_tete":     "extracteur de tête fémorale",
    "tool_pied_a_coulisse":     "pied à coulisse",
    "tool_fraise_acetabulaire": "fraise acétabulaire",
    "tool_maillet":             "maillet",
    "tool_cupule_acetabulaire": "cupule acétabulaire",
    "tool_inserter_liner":      "inserter liner",
    "tool_porte_cupule":        "porte-cupule",
    "tool_osteotome":           "ostéotome",
    "tool_tige_femorale":       "tige fémorale",
    "tool_prothese_pth":        "prothèse PTH",
    "tool_tete_femorale":       "tête fémorale",
    "tool_impacteur_tete":      "impacteur de tête",
    "tool_decolleur_perioste":  "décolleur périosté",
}

# ── Mots-clés ─────────────────────────────────────────────
TOOL_KEYWORDS = {
    "tool_bistouri":            ["bistouri", "scalpel", "bistorie",
                                 "vistouri", "vistorie", "pistoury",
                                 "bisturi", "bistaurier", "bistourier",
                                 "bistoucle", "bistourle"],
    "tool_decolleur_perioste":  ["décolleur", "decolleur", "perioste"],
    "tool_ecarteur_farabeuf":   ["farabeuf", "faraboeuf", "farabof",
                                 "farah beuf", "farah buff", "farabeuse",
                                 "farabe", "farabuse", "para beuf",
                                 "carteur farabeuf", "écarteur farabeuf",
                                 "carteurs farah", "cartes de farab",
                                 "cartes farah", "cartes de farah",
                                 "fera à bœufs", "fera boeuf", "feraboeuf",
                                 "farabolique", "farabole", "farabeu",
                                 "farabo", "farabu", "rabe"],
    "tool_ecarteur_weitlaner":  ["weitlaner", "autostatique", "weitlanaire",
                                 "veitlaner", "weitlan", "auto statique",
                                 "ecrateur weitlaner", "ecarteur weitlaner"],
    "tool_ecarteur_charnley":   ["charnley", "charnlay", "charnel",
                                 "charnlé", "charné"],
    "tool_scie_oscillante":     ["scie oscillante", "scie", "oscillante"],
    "tool_guide_resection_col": ["guide résection", "guide resection", "guide"],
    "tool_lame_scie_courbe":    ["lame courbe", "lame scie"],
    "tool_extracteur_tete":     ["extracteur", "extirpateur"],
    "tool_pied_a_coulisse":     ["pied à coulisse", "pied a coulisse", "coulisse"],
    "tool_fraise_acetabulaire": ["fraise acétabulaire", "fraise acetabulaire", "fraise"],
    "tool_maillet":             ["maillet", "mallet", "marteau"],
    "tool_cupule_acetabulaire": ["cupule", "cotyle"],
    "tool_inserter_liner":      ["inserter", "liner", "insert"],
    "tool_porte_cupule":        ["porte-cupule", "porte cupule"],
    "tool_osteotome":           ["ostéotome", "osteotome", "ostéotomes"],
    "tool_tige_femorale":       ["tige fémorale", "tige femorale", "tige",
                                 "rape femorale", "râpe fémorale", "rôpe"],
    "tool_prothese_pth":        ["prothèse pth", "prothese pth",
                                 "prothèse", "prothese"],
    "tool_tete_femorale":       ["tête fémorale", "tete femorale"],
    "tool_impacteur_tete":      ["impacteur", "impacter"],
}

ACTION_KEYWORDS = ["effectue", "réalise", "realise", "fais", "fait",
                   "incise", "coupe", "place", "pose", "retire",
                   "mesure", "frappe", "impacte", "réduis", "reduis",
                   "fini"]

PREND_KEYWORDS = ["prends", "prend", "prendre", "saisit", "saisis",
                  "prépare", "prepare", "utilise"]

DONNE_KEYWORDS = [
    "donne-moi", "donne moi", "donnes-moi", "donnes moi",
    "apporte-moi", "apporte moi", "apportes-moi",
    "passe-moi", "passe moi", "passes-moi",
    "je veux", "je voudrais", "j'ai besoin",
    "donne", "apporte",
]

QUESTIONS_SIMPLES = [
    "quel outil", "quoi faire", "que dois",
    "je suis à", "je suis a", "à l'étape",
    "a l'etape",
    "tape", "tapes", "step",
    "faire dans", "cette étape", "cette etape",
    "dans quelle", "on y dans", "où en", "on est",
    "qu'est ce que je fais",
]

QUESTIONS_PEDAGOGIQUES = [
    "pourquoi", "comment", "explique",
    "c'est quoi", "kesako", "dis-moi",
    "aide", "help", "différence", "difference",
    "rôle", "role", "utilité", "utilite",
    "a quoi sert", "à quoi sert",
    "qu'est-ce que", "qu est ce que",
    "quel est le but", "quel est l'interet",
    "c est quoi", "c'est quoi",
]

TERMINE_KEYWORDS = [
    "j'ai terminé", "jai terminé", "j'ai termine",
    "jai termine", "j'ai fini", "jai fini",
    "c'est fait", "c est fait",
    "j'ai complété", "jai complété",
    "j'ai terminé l'étape", "jai terminé l'étape",
    "étape terminée", "etape terminee",
    "opération terminée", "operation terminee",
    "j'ai terminé les", "jai terminé les",
    "j ai terminé", "j ai termine",
    "j ai fini", "j ai complété",
    "terminé", "termine", "fini",
    "c'est bon", "cest bon",
    "j'ai terminé, cet", "j'ai terminé, cette",
    "c'est bon, j'ai terminé",
]

SUIVANTE_KEYWORDS = [
    "quelle est l'étape suivante",
    "quelle est la suite",
    "que faire ensuite",
    "passons à l'étape suivante",
    "étape suivante maintenant",
    "passer à l'étape suivante",
    "je passe à l'étape suivante",
    "on passe à la suite",
]

MOTS_CHIRURGICAUX = [
    "bistouri", "écarteur", "ecarteur", "scie", "fraise", "maillet",
    "cupule", "prothèse", "prothese", "fémoral", "femoral", "cotyle",
    "incision", "étape", "etape", "outil", "opération", "operation",
    "chirurgie", "hanche", "pth", "ostéotome", "osteotome", "tige",
    "extracteur", "impacteur", "farabeuf", "charnley", "weitlaner",
    "terminer", "terminé", "termine", "faire", "dois", "aide",
    "quel outil", "quoi faire",
    "prends", "effectue", "place", "pose", "retire", "coupe",
    "comment", "explique", "dis-moi", "j'ai fini", "jai fini",
    "tape", "tapes", "step", "faire dans", "dans les",
    "bistorie", "vistorie", "vistouri", "pistoury", "bisturi",
    "bistaurier", "bistourier", "bistoucle",
    "faraboeuf", "farabof", "charnlay", "charnel", "weitlanaire",
    "farah beuf", "farah buff", "farabeuse", "farabe", "farabuse",
    "fera à bœufs", "fera boeuf", "feraboeuf",
    "carteur", "cartes de", "cartes farah",
    "donne", "donner", "donne-moi", "passe", "passer",
    "besoin", "utiliser", "prendre", "apporte", "apporter",
    "nécessaire", "necessaire", "requis", "faut",
    "incise", "inciser", "découpe", "decoupe", "fraiser",
    "mesurer", "placer", "poser", "retirer", "impacter",
    "visser", "fixer", "réduire", "reduire", "aligner",
    "tester", "vérifier", "verifier", "fermer", "suturer",
    "cette étape", "cette etape", "rôpe",
    "dans quelle", "on y dans", "où en", "on est",
    "j'ai terminé", "jai terminé", "j'ai fini",
    "quelle est l'étape suivante", "étape suivante",
    "j ai terminé", "j ai fini", "terminé", "termine", "fini",
    "autostatique", "auto statique", "pourquoi", "rôle", "role",
    "différence", "difference", "risque", "anatomie", "muscle",
    "os", "articulation", "capsule", "fémur", "femur", "acétabule",
    "ecrateur", "ecarteur weitlaner", "ecrateur weitlaner",
]


# ── Fonctions utilitaires ─────────────────────────────────

def get_nom_lisible(tool_id: str) -> str:
    return NOMS_LISIBLES.get(
        tool_id, tool_id.replace("tool_", "").replace("_", " "))


def detect_tool_from_keywords(text: str):
    text_lower = text.lower()
    for tool_id, keywords in TOOL_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                return tool_id
    return None


def detect_action_done(text: str) -> bool:
    text_lower = text.lower()
    for kw in PREND_KEYWORDS:
        if kw in text_lower:
            return False
    for kw in ACTION_KEYWORDS:
        if kw in text_lower:
            return True
    return False


def detect_step_number(text: str):
    text_lower = text.lower()
    match = re.search(r'[ée]tape\s+(\d+)', text_lower)
    if match:
        return int(match.group(1))
    return None


def detect_termine(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in TERMINE_KEYWORDS)


def detect_suivante(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in SUIVANTE_KEYWORDS)


def detect_donne(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in DONNE_KEYWORDS)


def est_hors_sujet(text: str) -> bool:
    text_lower = text.lower()
    return not any(mot in text_lower for mot in MOTS_CHIRURGICAUX)


def get_step_info_for_question(step_number: int) -> str:
    all_steps = get_all_steps()
    for step in all_steps:
        if step["order"] == step_number:
            nom_lisible = re.sub(
                r'ETAPE_\d+_', '', step["name"]
            ).replace("_", " ").title()
            tools     = step["required_tools"]
            action    = step.get("action", "")
            tools_str = " et ".join(
                [get_nom_lisible(t) for t in tools]
            ) if tools else "aucun outil"

            prompt = f"""Tu es PTH_Tutor, l'assistant chirurgical PTH.
Étape {step_number}/22 : {nom_lisible}
Action : {action}
Outil : {tools_str}

UNE seule phrase naturelle sur cette étape.
PAS d'introduction. Commence directement.
Réponds en français."""

            try:
                reponse = appeler_llm(prompt)
                if reponse:
                    return reponse
            except Exception:
                pass

            if tools:
                return (f"Étape {step_number} : {action} "
                        f"— outil : {tools_str}.")
            return f"Étape {step_number} : {action}"

    return (f"L'étape {step_number} n'existe pas. "
            f"Le protocole PTH contient 22 étapes.")


def get_reponse_generale(step: dict, etape_nom: str) -> str:
    step_order  = step.get("order", "?")
    action      = get_step_action(etape_nom)
    tools       = step.get("required_tools", [])
    nom_lisible = re.sub(
        r'ETAPE_\d+_', '', etape_nom
    ).replace("_", " ").title()

    tools_lisibles  = [get_nom_lisible(t) for t in tools]
    tools_str       = " et ".join(tools_lisibles) \
                      if tools else "aucun outil"
    outil_principal = tools_lisibles[0] \
                      if tools_lisibles else None

    prompt = f"""Tu es PTH_Tutor, le tuteur chirurgical PTH.
Étape {step_order}/22 : {nom_lisible}
Action : {action}
Outil : {tools_str}

UNE seule phrase courte et naturelle.
Dis ce qu'il faut faire et quel outil prendre.
PAS de répétition. PAS de liste.
Commence directement sans introduction.
Réponds en français."""

    try:
        reponse = appeler_llm(prompt)
        if reponse:
            return reponse
    except Exception:
        pass

    if outil_principal:
        return f"Prends le {outil_principal} et {action.lower()}"
    return f"{action}"


def appeler_groq_pedagogique_outil(
        input_user: str, step: dict,
        etape_nom: str, state: dict,
        outil_mentionne: str = None) -> str:
    """Groq — focus utilité chirurgicale."""

    print(f"\n🚀 GROQ PEDA appelé")
    print(f"   Input    : {input_user}")
    print(f"   Outil    : {outil_mentionne}")

    step_order = step.get("order", "?")
    action     = get_step_action(etape_nom)
    tools      = step.get("required_tools", [])
    tools_str  = " et ".join(
        [get_nom_lisible(t) for t in tools]
    ) if tools else "aucun"
    nb_comp    = len(state.get("etapes_completees", []))

    # ── Contexte outil mentionné ──────────────────────────
    contexte_outil = ""
    nom_outil      = ""

    if outil_mentionne:
        nom_outil   = get_nom_lisible(outil_mentionne)
        all_steps   = get_all_steps()
        etape_outil = None
        for s in all_steps:
            if outil_mentionne in s.get("required_tools", []):
                etape_outil = s
                break

        if etape_outil:
            nom_etape_outil = re.sub(
                r'ETAPE_\d+_', '', etape_outil["name"]
            ).replace("_", " ").title()
            contexte_outil = (
                f"Outil concerné : {nom_outil}\n"
                f"Utilisé à l'étape : {nom_etape_outil}"
            )
        else:
            contexte_outil = f"Outil concerné : {nom_outil}"

    # ── Prompt selon type de question ─────────────────────
    if outil_mentionne and any(
        kw in input_user.lower()
        for kw in ["pourquoi", "comment", "rôle", "role",
                   "utilité", "sert", "but", "c'est quoi",
                   "explique", "dis-moi", "kesako"]
    ):
        prompt = f"""Tu es un expert en anatomie chirurgicale PTH.

Question : "{input_user}"
{contexte_outil}

RÈGLE ABSOLUE : Explique UNIQUEMENT le rôle anatomique
de {nom_outil}.

FORMAT OBLIGATOIRE — commence par :
"Le {nom_outil}..." ou "Cet outil..."

INTERDIT :
- Dire "prends le {nom_outil}"
- Dire ce qu'il faut faire avec
- Mentionner d'autres outils
- Introduire avec "Bien sûr" ou "Certainement"

Exemples corrects :
"Le bistouri permet de réaliser une incision
 précise dans la peau et les tissus mous."
"L'écarteur de Farabeuf maintient les muscles
 écartés pour exposer la capsule articulaire."

1-2 phrases max. Réponds en français."""

    else:
        prompt = f"""Tu es PTH_Tutor, tuteur expert PTH.

Étape : {step_order}/22 — {etape_nom}
Action : {action}
Outils : {tools_str}
Progression : {nb_comp}/22
{contexte_outil}

Question : "{input_user}"

RÈGLES :
1. MAX 2 phrases
2. Pédagogique et naturel
3. PTH uniquement
4. PAS d'introduction
5. Commence directement

Réponds en français."""

    try:
        reponse = appeler_llm(prompt)
        print(f"   ✅ Réponse : {reponse[:100]}")
        if not reponse:
            print("   ⚠️ Réponse vide → fallback")
            return get_reponse_generale(step, etape_nom)
        return reponse
    except Exception as e:
        print(f"   ❌ Erreur : {e} → fallback")
        return get_reponse_generale(step, etape_nom)


# ══════════════════════════════════════════════════════════
#  NOEUDS DU GRAPHE
# ══════════════════════════════════════════════════════════

def node_initialiser(state: OperationState) -> OperationState:
    first_step = get_first_step()
    message    = get_step_message(first_step["name"], "intro")
    return {
        **state,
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
        "message_npc":        message,
        "message_type":       "intro",
        "llm_response":       None,
        "outil_donne":        None,
        "temps_debut":        datetime.now().isoformat(),
        "score_final":        None,
        "note_finale":        None,
        "score_detail":       None,
    }


def node_analyser_input(state: OperationState) -> OperationState:
    input_user = state.get("input_utilisateur", "")
    etape_nom  = state.get("etape_courante_nom", "")
    step       = get_step_by_name(etape_nom)

    if not input_user or not step:
        msg = get_step_message(etape_nom, "intro") \
              if etape_nom \
              else "Bienvenue dans la simulation PTH !"
        return {
            **state,
            "action_detectee": "init",
            "message_npc":     msg,
            "message_type":    "question",
            "outil_donne":     None,
        }

    input_lower = input_user.lower()

    print(f"\n📥 INPUT : '{input_user}'")

    # ── 0. Hors sujet ─────────────────────────────────────
    if est_hors_sujet(input_user):
        print("   → Hors sujet")
        refus = [
            "Je suis PTH_Tutor, spécialisé dans l'opération PTH.",
            "Désolé, je guide uniquement l'opération PTH.",
            "Cette question est hors de mon domaine PTH.",
        ]
        return {
            **state,
            "outil_utilise":   None,
            "action_detectee": "hors_sujet",
            "etape_terminee":  False,
            "message_npc":     random.choice(refus),
            "message_type":    "question",
            "llm_response":    "hors_sujet",
            "outil_donne":     None,
        }

    # ── 1. Terminé ────────────────────────────────────────
    if detect_termine(input_user):
        print("   → Terminé")
        return {
            **state,
            "outil_utilise":   None,
            "action_detectee": "termine",
            "etape_terminee":  True,
            "message_npc":     "",
            "message_type":    "completion",
            "llm_response":    "termine",
            "outil_donne":     None,
        }

    # ── 2. Étape suivante ─────────────────────────────────
    if detect_suivante(input_user):
        print("   → Suivante")
        return {
            **state,
            "outil_utilise":   None,
            "action_detectee": "suivante",
            "etape_terminee":  True,
            "message_npc":     "",
            "message_type":    "completion",
            "llm_response":    "suivante",
            "outil_donne":     None,
        }

    # ── 2.5 Donne outil ────────────────────────────────────
    if detect_donne(input_user):
        print("   → Donne outil")
        outil_detecte = detect_tool_from_keywords(input_user)

        if outil_detecte:
            outils_requis = step.get("required_tools", [])

            # ── CORRECTION : vérifier si l'outil est ──────
            # nécessaire pour l'étape courante
            if outil_detecte not in outils_requis:
                nom_outil   = get_nom_lisible(outil_detecte)
                noms_requis = " et ".join(
                    [get_nom_lisible(o) for o in outils_requis]
                ) if outils_requis else "aucun outil"
                print(f"   ⚠️ Outil {outil_detecte} non requis "
                      f"pour cette étape (requis : "
                      f"{outils_requis})")
                return {
                    **state,
                    "outil_utilise":   None,
                    "action_detectee": "outil_non_necessaire",
                    "etape_terminee":  False,
                    "message_npc":     f"Tu n'as pas besoin du "
                                       f"{nom_outil} pour cette "
                                       f"étape. Il te faut : "
                                       f"{noms_requis}.",
                    "message_type":    "question",
                    "outil_donne":     None,
                    "llm_response":    "outil_non_necessaire",
                }

            # ── Outil correct → le donner ───────────────────
            nom_outil = get_nom_lisible(outil_detecte)
            reponses_infirmier = [
                f"Voici le {nom_outil} !",
                f"Je te passe le {nom_outil}.",
                f"Tiens, le {nom_outil} !",
                f"Le {nom_outil} est à toi !",
            ]
            return {
                **state,
                "outil_utilise":   outil_detecte,
                "action_detectee": "donne_outil",
                "etape_terminee":  False,
                "message_npc":     random.choice(reponses_infirmier),
                "message_type":    "donne_outil",
                "outil_donne":     outil_detecte,
                "llm_response":    "donne_outil",
            }
        else:
            outils_requis = step.get("required_tools", [])
            if outils_requis:
                nom_requis = get_nom_lisible(outils_requis[0])
                return {
                    **state,
                    "outil_utilise":   None,
                    "action_detectee": "donne_outil_inconnu",
                    "etape_terminee":  False,
                    "message_npc":     f"Quel outil veux-tu ? "
                                       f"Pour cette étape : {nom_requis}.",
                    "message_type":    "question",
                    "outil_donne":     None,
                    "llm_response":    "outil_inconnu",
                }

    # ── 3. Détection outil EN PREMIER ─────────────────────
    outil_detecte  = detect_tool_from_keywords(input_user)
    etape_terminee = detect_action_done(input_user)

    print(f"   🔧 Outil détecté : {outil_detecte}")

    if outil_detecte:
        is_question_sur_outil = any(
            kw in input_lower
            for kw in QUESTIONS_PEDAGOGIQUES
        )
        print(f"   ❓ Est question pédago : {is_question_sur_outil}")

        if is_question_sur_outil:
            print("   → Question pédagogique sur outil → Groq")
            reponse = appeler_groq_pedagogique_outil(
                input_user, step, etape_nom,
                state, outil_detecte)
            return {
                **state,
                "outil_utilise":   None,
                "action_detectee": "question_pedagogique",
                "etape_terminee":  False,
                "message_npc":     reponse,
                "message_type":    "question",
                "llm_response":    reponse,
                "outil_donne":     None,
            }
        else:
            print("   → Action avec outil → keyword_detection")
            return {
                **state,
                "outil_utilise":   outil_detecte,
                "action_detectee": input_user,
                "etape_terminee":  etape_terminee,
                "llm_response":    "keyword_detection",
                "outil_donne":     None,
            }

    # ── 4. Question pédagogique sans outil ────────────────
    is_question_peda = any(kw in input_lower
                           for kw in QUESTIONS_PEDAGOGIQUES)
    if is_question_peda:
        print("   → Question pédago sans outil → Groq")
        reponse = appeler_groq_pedagogique_outil(
            input_user, step, etape_nom,
            state, None)
        return {
            **state,
            "outil_utilise":   None,
            "action_detectee": "question_pedagogique",
            "etape_terminee":  False,
            "message_npc":     reponse,
            "message_type":    "question",
            "llm_response":    reponse,
            "outil_donne":     None,
        }

    # ── 5. Question simple ────────────────────────────────
    is_question_simple = any(kw in input_lower
                             for kw in QUESTIONS_SIMPLES)
    if is_question_simple:
        print("   → Question simple")
        step_number = detect_step_number(input_user)
        if step_number:
            step_info = get_step_info_for_question(step_number)
        else:
            step_info = get_reponse_generale(step, etape_nom)
        return {
            **state,
            "outil_utilise":   None,
            "action_detectee": "question_simple",
            "etape_terminee":  False,
            "message_npc":     step_info,
            "message_type":    "question",
            "llm_response":    step_info,
            "outil_donne":     None,
        }

    # ── 6. Groq pour tout le reste ────────────────────────
    print("   → Groq question libre")
    reponse = appeler_groq_pedagogique_outil(
        input_user, step, etape_nom,
        state, None)
    return {
        **state,
        "outil_utilise":   None,
        "action_detectee": "question_libre",
        "etape_terminee":  False,
        "message_npc":     reponse,
        "message_type":    "question",
        "llm_response":    reponse,
        "outil_donne":     None,
    }


def node_verifier_outil(state: OperationState) -> OperationState:
    if state.get("message_type") == "donne_outil":
        return {**state, "outil_correct": False}
    if state.get("message_type") == "completion" \
            and state.get("etape_terminee"):
        return {**state, "outil_correct": True}
    if state.get("message_type") == "question":
        return {**state, "outil_correct": False}

    outil     = state.get("outil_utilise")
    etape_nom = state.get("etape_courante_nom", "")
    step      = get_step_by_name(etape_nom)

    if not outil or not step:
        return {
            **state,
            "outil_correct": False,
            "message_npc":   get_step_message(
                etape_nom, "wrong_tool"),
            "message_type":  "wrong_tool",
        }

    correct = check_tool(outil, etape_nom)
    if correct:
        return {
            **state,
            "outil_correct": True,
            "message_npc":   get_tool_prompt(etape_nom),
            "message_type":  "tool_prompt",
        }
    else:
        nb_erreurs = state.get("nombre_erreurs", 0) + 1
        return {
            **state,
            "outil_correct":  False,
            "nombre_erreurs": nb_erreurs,
            "message_npc":    get_step_message(
                etape_nom, "wrong_tool"),
            "message_type":   "wrong_tool",
        }


def node_executer_action(state: OperationState) -> OperationState:
    etape_nom      = state.get("etape_courante_nom", "")
    etape_terminee = state.get("etape_terminee", False)
    action         = get_step_action(etape_nom)

    if state.get("message_type") == "completion" \
            and etape_terminee:
        etapes_completees = \
            state.get("etapes_completees", []) + [etape_nom]
        return {
            **state,
            "etapes_completees": etapes_completees,
            "etape_terminee":    True,
            "message_type":      "completion",
        }

    if not etape_terminee:
        encouragements = [
            "Bravo ! Procède maintenant.",
            "Parfait ! À toi de jouer.",
            "Bien ! Effectue le geste.",
            "Excellent choix !",
            "Super ! Continue.",
        ]
        return {
            **state,
            "message_npc":  random.choice(encouragements),
            "message_type": "action",
        }

    completion_msgs = [
        get_step_message(etape_nom, "completion"),
        f"Bravo ! {get_step_message(etape_nom, 'completion')}",
        f"Excellent ! {get_step_message(etape_nom, 'completion')}",
    ]
    etapes_completees = \
        state.get("etapes_completees", []) + [etape_nom]
    return {
        **state,
        "etapes_completees": etapes_completees,
        "message_npc":       random.choice(completion_msgs),
        "message_type":      "completion",
    }


def node_passer_etape_suivante(
        state: OperationState) -> OperationState:
    etape_suivante_nom = state.get("etape_suivante")

    if not etape_suivante_nom:
        score = calculer_score(
            etapes_completees = state.get(
                "etapes_completees", []),
            nombre_erreurs    = state.get(
                "nombre_erreurs", 0),
            temps_debut       = state.get(
                "temps_debut",
                datetime.now().isoformat()),
        )
        message_fin = (
            f"{score['emoji']} Félicitations ! "
            f"Opération PTH terminée ! "
            f"Score : {score['score_total']}/100 — "
            f"Note : {score['note']} ({score['mention']}) | "
            f"Étapes : {score['nb_etapes']}/22 | "
            f"Erreurs : {score['nb_erreurs']} | "
            f"Durée : {score['duree_minutes']} min"
        )
        return {
            **state,
            "message_npc":  message_fin,
            "message_type": "fin",
            "score_final":  score["score_total"],
            "note_finale":  score["note"],
            "score_detail": score,
        }

    next_step = get_step_by_name(etape_suivante_nom)
    if not next_step:
        return {**state,
                "message_npc": "Etape suivante introuvable."}

    next_next_nom = next_step.get("next_step")
    nom_lisible   = re.sub(
        r'ETAPE_\d+_', '', etape_suivante_nom
    ).replace("_", " ").title()
    tools     = next_step.get("required_tools", [])
    tools_str = " et ".join(
        [get_nom_lisible(t) for t in tools]
    ) if tools else "aucun outil"
    action = get_step_action(etape_suivante_nom)

    prompt_transition = f"""Tu es PTH_Tutor, l'assistant chirurgical PTH.

Nouvelle étape {next_step['order']}/22 : {nom_lisible}
Action : {action}
Outil : {tools_str}

UNE seule phrase pour annoncer cette étape.
Mentionne l'outil UNE SEULE FOIS.
PAS d'introduction.
Commence directement.
Réponds en français."""

    try:
        msg_transition = appeler_llm(prompt_transition)
        if not msg_transition:
            raise Exception("vide")
    except Exception:
        msg_transition = (
            f"Étape {next_step['order']} : "
            f"{nom_lisible}. {action} "
            f"Outil : {tools_str}."
        )

    return {
        **state,
        "etape_courante_id":  next_step["id"],
        "etape_courante_nom": next_step["name"],
        "etape_order":        next_step["order"],
        "etape_terminee":     False,
        "outils_requis":      next_step["required_tools"],
        "outils_optionnels":  next_step.get(
            "optional_tools", []),
        "etape_suivante":     next_next_nom,
        "preconditions":      next_step.get(
            "preconditions", []),
        "outil_utilise":      None,
        "outil_correct":      False,
        "nombre_erreurs":     0,
        "message_npc":        msg_transition,
        "message_type":       "intro",
        "outil_donne":        None,
    }


def node_signaler_erreur(
        state: OperationState) -> OperationState:
    etape_nom  = state.get("etape_courante_nom", "")
    nb_erreurs = state.get("nombre_erreurs", 0)
    erreurs    = get_common_errors(etape_nom)

    conseil = ""
    if erreurs:
        conseil = f" Attention : {erreurs[0]['consequence']}"

    message = get_step_message(etape_nom, "wrong_tool")
    if nb_erreurs >= 3:
        message += f" Tu as fait {nb_erreurs} erreurs.{conseil}"

    return {
        **state,
        "message_npc":  message,
        "message_type": "erreur",
        "outil_donne":  None,
    }


# ══════════════════════════════════════════════════════════
#  CONDITIONS DE ROUTAGE
# ══════════════════════════════════════════════════════════

def router_apres_verification(
        state: OperationState
) -> Literal["executer", "erreur", "fin_question"]:
    if state.get("message_type") == "donne_outil":
        return "fin_question"
    if state.get("message_type") == "completion" \
            and state.get("etape_terminee"):
        return "executer"
    if state.get("message_type") == "question":
        return "fin_question"
    if state.get("outil_correct"):
        return "executer"
    return "erreur"


def router_apres_execution(
        state: OperationState
) -> Literal["suivant", "attendre"]:
    if state.get("etape_terminee"):
        return "suivant"
    return "attendre"


# ══════════════════════════════════════════════════════════
#  CONSTRUCTION DU GRAPHE
# ══════════════════════════════════════════════════════════

def build_graph():
    graph = StateGraph(OperationState)

    graph.add_node("initialiser",
                   node_initialiser)
    graph.add_node("analyser_input",
                   node_analyser_input)
    graph.add_node("verifier_outil",
                   node_verifier_outil)
    graph.add_node("executer_action",
                   node_executer_action)
    graph.add_node("passer_etape_suivante",
                   node_passer_etape_suivante)
    graph.add_node("signaler_erreur",
                   node_signaler_erreur)

    graph.set_entry_point("analyser_input")

    graph.add_edge("signaler_erreur",       END)
    graph.add_edge("passer_etape_suivante", END)

    graph.add_conditional_edges(
        "verifier_outil",
        router_apres_verification,
        {
            "executer":     "executer_action",
            "erreur":       "signaler_erreur",
            "fin_question": END,
        }
    )

    graph.add_conditional_edges(
        "executer_action",
        router_apres_execution,
        {
            "suivant":  "passer_etape_suivante",
            "attendre": END,
        }
    )

    graph.add_edge("analyser_input", "verifier_outil")

    return graph.compile()


surgical_graph = build_graph()