import os
import cv2
import base64
import numpy as np
from ultralytics import YOLO

BASE_DIR        = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_ETAPES    = os.path.join(BASE_DIR, "models", "best_etapes_cls.pt")
MODEL_OUTILS    = os.path.join(BASE_DIR, "models", "best_tools_det.pt")

# Mapping classe → étape
CLASS_TO_ETAPE = {
    "ETAPE_01_INCISION":                              "ETAPE_01_INCISION",
    "ETAPE_02_ECARTEMENT_MUSCLE1_FARABEUF":           "ETAPE_02_ECARTEMENT_MUSCLE1_FARABEUF",
    "ETAPE_03_ECARTEMENT_MUSCLE1_AUTOSTATIQUE":       "ETAPE_03_ECARTEMENT_MUSCLE1_AUTOSTATIQUE",
    "ETAPE_04_ECARTEMENT_MUSCLE2_CHARNLEY":           "ETAPE_04_ECARTEMENT_MUSCLE2_CHARNLEY",
    "ETAPE_05_ECARTEMENT_MUSCLE2_SURFACE_CARREE":     "ETAPE_05_ECARTEMENT_MUSCLE2_SURFACE_CARREE",
    "ETAPE_06_DECOUPE_FEMUR_EMPLACEMENT1":            "ETAPE_06_DECOUPE_FEMUR_EMPLACEMENT1",
    "ETAPE_07_ENLEVEMENT_TETE_FEMORALE":              "ETAPE_07_ENLEVEMENT_TETE_FEMORALE",
    "ETAPE_08_MESURE_TETE_FEMORALE":                  "ETAPE_08_MESURE_TETE_FEMORALE",
    "ETAPE_09_FRAISAGE_CAVITE_COTYLOIDEE":            "ETAPE_09_FRAISAGE_CAVITE_COTYLOIDEE",
    "ETAPE_10_TEST_TAILLES_PROTHESE_COTYLE":          "ETAPE_10_TEST_TAILLES_PROTHESE_COTYLE",
    "ETAPE_11_POSE_PROTHESE_DEFINITIVE_COTYLE":       "ETAPE_11_POSE_PROTHESE_DEFINITIVE_COTYLE",
    "ETAPE_12_ECARTEMENT_MUSCLE2_BIS":                "ETAPE_12_ECARTEMENT_MUSCLE2_BIS",
    "ETAPE_13_RETOURNEMENT_JAMBE":                    "ETAPE_13_RETOURNEMENT_JAMBE",
    "ETAPE_14_ENLEVEMENT_PARTIE_RECTANGULAIRE_FEMUR": "ETAPE_14_ENLEVEMENT_PARTIE_RECTANGULAIRE_FEMUR",
    "ETAPE_15_PERCAGE_MOELLE_FEMUR":                  "ETAPE_15_PERCAGE_MOELLE_FEMUR",
    "ETAPE_16_ALESAGE_MOELLE_FEMUR":                  "ETAPE_16_ALESAGE_MOELLE_FEMUR",
    "ETAPE_17_POSE_PROTHESE_TEST":                    "ETAPE_17_POSE_PROTHESE_TEST",
    "ETAPE_18_TEST_PROTHESE_ALIGNMENT":               "ETAPE_18_TEST_PROTHESE_ALIGNMENT",
    "ETAPE_19_RETRAIT_PROTHESE_TEST":                 "ETAPE_19_RETRAIT_PROTHESE_TEST",
    "ETAPE_20_POSE_PROTHESE_FINALE":                  "ETAPE_20_POSE_PROTHESE_FINALE",
    "ETAPE_21_ACCOUPLEMENT_FINAL":                    "ETAPE_21_ACCOUPLEMENT_FINAL",
    "ETAPE_22_FERMETURE":                             "ETAPE_22_FERMETURE",
}

# Mapping classe outil → tool_id
CLASS_TO_TOOL = {
    "Bistouri":            "tool_bistouri",
    "Decolleur_perioste":  "tool_decolleur_perioste",
    "Ecarteur_Charnley":   "tool_ecarteur_charnley",
    "Ecarteur_Farabeuf":   "tool_ecarteur_farabeuf",
    "Ecarteur_Weitlaner":  "tool_ecarteur_weitlaner",
    "Extracteur_tete":     "tool_extracteur_tete",
    "Fraise_acetabulaire": "tool_fraise_acetabulaire",
    "Impacteur_tete":      "tool_impacteur_tete",
    "Lame_scie_courbe":    "tool_lame_scie_courbe",
    "Osteotome":           "tool_osteotome",
    "Pied_a_coulisse":     "tool_pied_a_coulisse",
    "Rape_femorale":       "tool_tige_femorale",
    "Scie_oscillante":     "tool_scie_oscillante",
    "Tete_femorale":       "tool_tete_femorale",
    "Tige_femorale":       "tool_tige_femorale",
}

# Lazy loading des modèles
_model_etapes = None
_model_outils = None


def get_model_etapes():
    global _model_etapes
    if _model_etapes is None or _model_etapes.task != 'classify':
        if not os.path.exists(MODEL_ETAPES):
            raise FileNotFoundError(f"Modèle étapes introuvable : {MODEL_ETAPES}")
        _model_etapes = YOLO(MODEL_ETAPES)
        print(f"✅ Modèle étapes chargé : {_model_etapes.task}")
    return _model_etapes


def get_model_outils():
    global _model_outils
    if _model_outils is None or _model_outils.task != 'detect':
        if not os.path.exists(MODEL_OUTILS):
            raise FileNotFoundError(f"Modèle outils introuvable : {MODEL_OUTILS}")
        _model_outils = YOLO(MODEL_OUTILS)
        print(f"✅ Modèle outils chargé : {_model_outils.task}")
    return _model_outils


def load_image(image_path=None, image_base64=None):
    """Charge une image depuis un chemin ou base64."""
    if image_base64:
        img_data  = base64.b64decode(image_base64)
        img_array = np.frombuffer(img_data, dtype=np.uint8)
        return cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    elif image_path:
        return cv2.imread(image_path)
    return None


def detect_etape_from_image(
    image_path: str = None,
    image_base64: str = None,
    confidence: float = 0.4
) -> dict:
    """Détecte l'étape chirurgicale dans une image."""
    image = load_image(image_path, image_base64)
    if image is None:
        return {"etape_detectee": None, "confiance": 0.0, "toutes_les_etapes": []}

    model   = get_model_etapes()
    results = model(image, verbose=False)

    detections = []
    for result in results:
        if result.probs is not None:
            probs    = result.probs.data.cpu().numpy()
            top5_idx = probs.argsort()[-5:][::-1]
            for idx in top5_idx:
                class_name = model.names[idx]
                conf       = float(probs[idx])
                etape_id   = CLASS_TO_ETAPE.get(class_name, class_name)
                if conf >= confidence:
                    detections.append({
                        "etape_detectee": etape_id,
                        "classe":         class_name,
                        "confiance":      round(conf * 100, 1),
                    })

    if not detections:
        return {"etape_detectee": None, "confiance": 0.0, "toutes_les_etapes": []}

    best = detections[0]
    return {
        "etape_detectee":    best["etape_detectee"],
        "confiance":         best["confiance"],
        "toutes_les_etapes": detections
    }


def detect_tools_from_image(
    image_path: str = None,
    image_base64: str = None,
)pconfidence: float = 0.4
) -> dict:
    """Détecte les outils chirurgicaux dans une image."""
    image = load_image(image_path, image_base64)
    if image is None:
        return {"outil_detecte": None, "confiance": 0.0, "tous_les_outils": []}

    model   = get_model_outils()
    results = model(image, conf=confidence, verbose=False)

    detections = []
    for result in results:
        if result.boxes is None:
            continue
        for box in result.boxes:
            class_id   = int(box.cls[0])
            class_name = model.names[class_id]
            conf       = float(box.conf[0])
            tool_id    = CLASS_TO_TOOL.get(class_name)
            if tool_id:
                detections.append({
                    "outil_detecte": tool_id,
                    "classe":        class_name,
                    "confiance":     round(conf * 100, 1),
                    "bbox":          box.xyxy[0].tolist()
                })

    if not detections:
        return {"outil_detecte": None, "confiance": 0.0, "tous_les_outils": []}

    best = max(detections, key=lambda x: x["confiance"])
    return {
        "outil_detecte":   best["outil_detecte"],
        "confiance":       best["confiance"],
        "tous_les_outils": detections
    }


def analyze_image(
    image_path: str = None,
    image_base64: str = None
) -> dict:
    """
    Analyse complète d'une image :
    - Détecte l'étape chirurgicale
    - Détecte les outils présents
    """
    etape_result = detect_etape_from_image(image_path, image_base64)
    outil_result = detect_tools_from_image(image_path, image_base64)

    return {
        "etape_detectee":    etape_result.get("etape_detectee"),
        "confiance_etape":   etape_result.get("confiance", 0.0),
        "outil_detecte":     outil_result.get("outil_detecte"),
        "confiance_outil":   outil_result.get("confiance", 0.0),
        "tous_les_outils":   outil_result.get("tous_les_outils", []),
        "toutes_les_etapes": etape_result.get("toutes_les_etapes", []),
    }


def is_model_available() -> bool:
    """Vérifie si les modèles sont disponibles."""
    return os.path.exists(MODEL_ETAPES)


def is_tools_model_available() -> bool:
    """Vérifie si le modèle outils est disponible."""
    return os.path.exists(MODEL_OUTILS)