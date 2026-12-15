from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from agents.surgical_agent import PTH_Tutor
from datetime import datetime
import os

# ── Fonction pour trouver automatiquement l'image d'un outil ──
def get_outil_image(tool_id: str) -> str:
    DOSSIERS = {
        "tool_bistouri":            "Bistouri",
        "tool_decolleur_perioste":  "Decolleur_perioste",
        "tool_ecarteur_farabeuf":   "Ecarteur_Farabeuf",
        "tool_ecarteur_weitlaner":  "Ecarteur_Weitlaner",
        "tool_ecarteur_charnley":   "Ecarteur_Charnley",
        "tool_scie_oscillante":     "Scie_oscillante",
        "tool_guide_resection_col": "Guide_resection_col",
        "tool_lame_scie_courbe":    "Lame_scie_courbe",
        "tool_extracteur_tete":     "Extracteur_tete",
        "tool_pied_a_coulisse":     "Pied_a_coulisse",
        "tool_fraise_acetabulaire": "Fraise_acetabulaire",
        "tool_maillet":             "Maillet",
        "tool_cupule_acetabulaire": "Cupule_acetabulaire",
        "tool_inserter_liner":      "Inserter_liner",
        "tool_porte_cupule":        "Porte_cupule",
        "tool_osteotome":           "Osteotome",
        "tool_tige_femorale":       "Tige_femorale",
        "tool_prothese_pth":        "Prothese_PTH",
        "tool_tete_femorale":       "Tete_femorale",
        "tool_impacteur_tete":      "Impacteur_tete",
    }
    dossier = DOSSIERS.get(tool_id)
    if not dossier:
        return None
    chemin = os.path.join("assets", "tools", dossier)
    if not os.path.exists(chemin):
        return None
    for f in sorted(os.listdir(chemin)):
        if f.lower().endswith(".jpg") or \
           f.lower().endswith(".png"):
            return f"assets/tools/{dossier}/{f}"
    return None


# ── Application FastAPI ───────────────────────────────────
app = FastAPI(
    title="PTH_Tutor API",
    description="API de l'agent tuteur chirurgical PTH",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Sessions actives ──────────────────────────────────────
sessions: dict = {}


# ── Modèles de données ────────────────────────────────────
class DemarrerRequest(BaseModel):
    session_id: Optional[str] = None

class InteragirRequest(BaseModel):
    session_id: str
    input_utilisateur: str

class ResetRequest(BaseModel):
    session_id: str

class InteragirImageRequest(BaseModel):
    session_id:   str
    image_base64: str
    input_texte:  Optional[str] = None

class SyncYoloRequest(BaseModel):
    session_id:   str
    etape_number: int
    confiance:    float = 0.0


# ══════════════════════════════════════════════════════════
#  ENDPOINTS
# ══════════════════════════════════════════════════════════

@app.get("/")
def root():
    return {
        "status":  "✅ PTH_Tutor API en ligne",
        "version": "1.0.0",
        "agent":   "PTH_Tutor"
    }


@app.post("/demarrer")
def demarrer(request: DemarrerRequest):
    tuteur  = PTH_Tutor(session_id=request.session_id)
    reponse = tuteur.demarrer()
    sessions[tuteur.session_id] = tuteur
    return {
        "session_id":  tuteur.session_id,
        "reponse":     reponse,
        "image_outil": None,
    }


@app.post("/interagir")
def interagir(request: InteragirRequest):
    if request.session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail=f"Session {request.session_id} introuvable."
        )
    tuteur  = sessions[request.session_id]
    reponse = tuteur.interagir(request.input_utilisateur)

    outil_donne = reponse.get("outil_donne")
    image_url   = None
    if outil_donne:
        chemin = get_outil_image(outil_donne)
        if chemin:
            image_url = "/" + chemin.replace("\\", "/")

    return {
        "session_id":  request.session_id,
        "reponse":     reponse,
        "image_outil": image_url,
    }


# ── Sync YOLOv8 → State session ───────────────────────────
@app.post("/sync_yolo")
def sync_yolo(request: SyncYoloRequest):
    if request.session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail=f"Session {request.session_id} introuvable."
        )

    from core.tools import get_all_steps

    tuteur    = sessions[request.session_id]
    all_steps = get_all_steps()

    target_step = None
    for s in all_steps:
        if s["order"] == request.etape_number:
            target_step = s
            break

    if not target_step:
        raise HTTPException(
            status_code=404,
            detail=f"Étape {request.etape_number} introuvable."
        )

    tuteur.state.update({
        "etape_courante_id":  target_step["id"],
        "etape_courante_nom": target_step["name"],
        "etape_order":        target_step["order"],
        "etape_suivante":     target_step.get("next_step"),
        "outils_requis":      target_step["required_tools"],
        "etape_terminee":     False,
    })

    print(f"🔄 YOLOv8 sync → étape {request.etape_number} : "
          f"{target_step['name']} ({request.confiance:.1f}%)")

    return {
        "success":     True,
        "etape_nom":   target_step["name"],
        "etape_order": request.etape_number,
        "outils":      target_step["required_tools"],
        "confiance":   request.confiance,
    }


# ── Score démo (sans attendre 22 étapes) ──────────────────
@app.post("/score_demo")
def score_demo(request: ResetRequest):
    """
    Calcule et retourne le score à l'état actuel
    de la session sans attendre les 22 étapes.
    Pour démonstration uniquement.
    """
    if request.session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail="Session introuvable"
        )

    from core.scoring import calculer_score

    tuteur = sessions[request.session_id]
    state  = tuteur.state

    score = calculer_score(
        etapes_completees = state.get(
            "etapes_completees", []),
        nombre_erreurs    = state.get(
            "nombre_erreurs", 0),
        temps_debut       = state.get(
            "temps_debut",
            datetime.now().isoformat()),
    )

    print(f"🏆 Score démo : {score['score_total']}/100 "
          f"— Note {score['note']} "
          f"| Étapes : {score['nb_etapes']}/22 "
          f"| Erreurs : {score['nb_erreurs']}")

    return {
        "session_id": request.session_id,
        "score": {
            "message_type": "fin",
            "score_final":  score["score_total"],
            "note_finale":  score["note"],
            "score_detail": score,
            "message":      f"{score['emoji']} Score : "
                            f"{score['score_total']}/100 "
                            f"— Note : {score['note']} "
                            f"({score['mention']})",
        }
    }


@app.get("/etat/{session_id}")
def get_etat(session_id: str):
    if session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} introuvable."
        )
    tuteur = sessions[session_id]
    return {
        "session_id": session_id,
        "etat":       tuteur.get_etat()
    }


@app.post("/reset")
def reset(request: ResetRequest):
    if request.session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail=f"Session {request.session_id} introuvable."
        )
    tuteur  = sessions[request.session_id]
    reponse = tuteur.reset()
    return {
        "session_id":  request.session_id,
        "reponse":     reponse,
        "image_outil": None,
    }


@app.get("/sessions")
def list_sessions():
    return {
        "sessions_actives": list(sessions.keys()),
        "total":            len(sessions)
    }


@app.get("/etapes")
def list_etapes():
    import json
    with open("data/steps.json", encoding="utf-8") as f:
        data = json.load(f)
    return {
        "total_etapes": len(data["steps"]),
        "etapes": [
            {
                "id":    s["id"],
                "order": s["order"],
                "name":  s["name"],
            }
            for s in data["steps"]
        ]
    }


@app.post("/interagir_image")
def interagir_image(request: InteragirImageRequest):
    if request.session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail=f"Session {request.session_id} introuvable."
        )

    from core.vision import (analyze_image,
                             is_model_available,
                             is_tools_model_available)
    from core.tools import get_all_steps

    vision_result = {
        "etape_detectee":    None,
        "confiance_etape":   0.0,
        "outil_detecte":     None,
        "confiance_outil":   0.0,
        "tous_les_outils":   [],
        "toutes_les_etapes": []
    }

    if is_model_available():
        try:
            vision_result = analyze_image(
                image_base64=request.image_base64)
        except Exception as e:
            print(f"❌ Erreur vision : {e}")

    tuteur = sessions[request.session_id]

    # ── SYNC AUTOMATIQUE : YOLOv8 → State ─────────────────
    etape_detectee = vision_result.get("etape_detectee")
    confiance_E    = float(
        vision_result.get("confiance_etape", 0))

    if etape_detectee and confiance_E > 50:
        import re
        match = re.search(r'(\d+)', etape_detectee)
        if match:
            etape_num   = int(match.group(1))
            all_steps   = get_all_steps()
            target_step = None
            for s in all_steps:
                if s["order"] == etape_num:
                    target_step = s
                    break

            if target_step:
                tuteur.state.update({
                    "etape_courante_id":  target_step["id"],
                    "etape_courante_nom": target_step["name"],
                    "etape_order":        target_step["order"],
                    "etape_suivante":     target_step.get(
                        "next_step"),
                    "outils_requis":      target_step[
                        "required_tools"],
                    "etape_terminee":     False,
                })
                print(f"🔄 Auto-sync → étape {etape_num} : "
                      f"{target_step['name']} "
                      f"({confiance_E:.1f}%)")

    # ── Message pour l'agent ──────────────────────────────
    if request.input_texte:
        input_combine = request.input_texte
    elif etape_detectee and confiance_E > 50:
        input_combine = "quel outil dois-je utiliser ?"
    elif vision_result.get("outil_detecte"):
        outil_nom     = vision_result["outil_detecte"]\
                        .replace("tool_", "")\
                        .replace("_", " ")
        input_combine = f"je prends le {outil_nom}"
    else:
        input_combine = "image reçue sans détection"

    reponse = tuteur.interagir(input_combine)

    outil_donne = reponse.get("outil_donne")
    image_url   = None
    if outil_donne:
        chemin = get_outil_image(outil_donne)
        if chemin:
            image_url = "/" + chemin.replace("\\", "/")

    return {
        "session_id":    request.session_id,
        "vision":        vision_result,
        "input_combine": input_combine,
        "reponse":       reponse,
        "image_outil":   image_url,
    }


@app.get("/vision/status")
def vision_status():
    from core.vision import (is_model_available,
                             is_tools_model_available)
    return {
        "modele_etapes": is_model_available(),
        "modele_outils": is_tools_model_available(),
        "message":       "✅ Modèles prêts !"
                         if is_model_available()
                         else "⏳ Modèles non disponibles"
    }


@app.post("/interagir_voix")
async def interagir_voix(request: Request):
    from core.asr import transcrire_bytes
    import json as json_lib
    import base64

    body      = await request.body()
    body_json = json_lib.loads(body)

    session_id   = body_json.get("session_id")
    audio_base64 = body_json.get("audio_base64")

    if not audio_base64 or not session_id:
        raise HTTPException(
            status_code=400,
            detail="session_id et audio_base64 requis")

    if session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail="Session introuvable")

    audio_bytes = base64.b64decode(audio_base64)

    try:
        texte = transcrire_bytes(audio_bytes)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur ASR : {str(e)}")

    tuteur  = sessions[session_id]
    reponse = tuteur.interagir(texte)

    outil_donne = reponse.get("outil_donne")
    image_url   = None
    if outil_donne:
        chemin = get_outil_image(outil_donne)
        if chemin:
            image_url = "/" + chemin.replace("\\", "/")

    return {
        "session_id":    session_id,
        "transcription": texte,
        "reponse":       reponse,
        "image_outil":   image_url,
    }


# ── Fichiers statiques ────────────────────────────────────
app.mount("/assets",    StaticFiles(directory="assets"),
          name="assets")
app.mount("/interface", StaticFiles(
    directory="interface", html=True), name="interface")