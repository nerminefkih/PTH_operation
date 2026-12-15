import whisper
import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav
import tempfile
import os

# ── Configuration ─────────────────────────────────────────
MODEL_SIZE  = "small"
SAMPLE_RATE = 16000
CHANNELS    = 1
LANGUAGE    = "fr"

# ── Prompt médical ────────────────────────────────────────
MEDICAL_PROMPT = (
    "Opération chirurgicale PTH Prothèse Totale de Hanche. "
    "Instruments : bistouri, écarteur de Farabeuf, Farabeuf, "
    "écarteur de Weitlaner, Weitlaner, autostatique, "
    "écarteur de Charnley, Charnley, "
    "fraise acétabulaire, scie oscillante, maillet, ostéotome, "
    "tige fémorale, tête fémorale, cupule acétabulaire, "
    "extracteur de tête, pied à coulisse, impacteur. "
    "Actions : inciser, écarter, fraiser, impacter, réduire, fermer. "
    "Commandes : donne-moi le, je prends le, j'ai terminé, étape suivante. "
    "Farabeuf Weitlaner Charnley bistouri ostéotome acétabulaire fémoral."
)

# ── Corrections post-transcription ────────────────────────
CORRECTIONS = {
    # Farabeuf
    "fera à bœufs":     "farabeuf",
    "fera boeuf":       "farabeuf",
    "feraboeuf":        "farabeuf",
    "para boeuf":       "farabeuf",
    "farabolique":      "farabeuf",
    "farabole":         "farabeuf",
    "faraboeuf":        "farabeuf",
    "farabof":          "farabeuf",
    "farah beuf":       "farabeuf",
    "farah buff":       "farabeuf",
    "farabeuse":        "farabeuf",
    "cartes de farab":  "farabeuf",
    "cartes farah":     "farabeuf",
    "para beuf":        "farabeuf",
    # Weitlaner
    "veitlaner":        "weitlaner",
    "weitlan":          "weitlaner",
    "auto statique":    "autostatique",
    "weitlanaire":      "weitlaner",
    # Charnley
    "charné":           "charnley",
    "charnlé":          "charnley",
    "charnlay":         "charnley",
    "charnel":          "charnley",
    # Bistouri
    "bistoucle":        "bistouri",
    "bistaurier":       "bistouri",
    "bistourier":       "bistouri",
    "bistorie":         "bistouri",
    "vistouri":         "bistouri",
    "pistoury":         "bistouri",
    "bisturi":          "bistouri",
    # Ostéotome
    "ostéotôme":        "ostéotome",
    "ostéotômes":       "ostéotome",
    # Acétabulaire
    "acétabullaire":    "acétabulaire",
    "acetabulaire":     "acétabulaire",
    # Autres
    "cotyloïdien":      "cotyloïde",
    "fémoral":          "fémorale",
    "tige femoral":     "tige fémorale",
    "tête femoral":     "tête fémorale",
    "j ai terminé":     "j'ai terminé",
    "j ai fini":        "j'ai fini",
    "cest bon":         "c'est bon",
    "jai terminé":      "j'ai terminé",
}


def corriger_transcription(texte: str) -> str:
    """Corrige les erreurs de transcription connues."""
    texte_corrige = texte.lower()
    for faute, correction in CORRECTIONS.items():
        texte_corrige = texte_corrige.replace(faute, correction)
    if texte_corrige != texte.lower():
        print(f"📝 Original  : {texte}")
        print(f"✅ Corrigé   : {texte_corrige}")
    return texte_corrige


# ── Lazy loading du modèle ────────────────────────────────
_model = None

def get_model():
    global _model
    if _model is None:
        print("⏳ Chargement de Whisper small...")
        _model = whisper.load_model(MODEL_SIZE)
        print("✅ Whisper prêt !")
    return _model


def enregistrer_audio(duree: int = 7) -> np.ndarray:
    """Enregistre l'audio depuis le microphone."""
    print(f"🎤 Parlez maintenant... ({duree} secondes)")
    audio = sd.rec(
        int(duree * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype='float32'
    )
    sd.wait()
    print("✅ Enregistrement terminé !")
    return audio.flatten()


def transcrire_audio(audio: np.ndarray) -> str:
    """Transcrit un tableau numpy audio en texte français."""
    model = get_model()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
        wav.write(tmp_path, SAMPLE_RATE, (audio * 32767).astype(np.int16))

    try:
        result = model.transcribe(
            tmp_path,
            language=LANGUAGE,
            fp16=False,
            verbose=False,
            initial_prompt=MEDICAL_PROMPT
        )
        texte = result["text"].strip()
        texte = corriger_transcription(texte)
        print(f"📝 Transcription : {texte}")
        return texte
    finally:
        os.unlink(tmp_path)


def transcrire_fichier(audio_path: str) -> str:
    """Transcrit un fichier audio en texte français."""
    model = get_model()
    result = model.transcribe(
        audio_path,
        language=LANGUAGE,
        fp16=False,
        verbose=False,
        initial_prompt=MEDICAL_PROMPT
    )
    texte = result["text"].strip()
    return corriger_transcription(texte)


def transcrire_bytes(audio_bytes: bytes) -> str:
    """Transcrit des bytes audio depuis l'interface web en texte."""
    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        model = get_model()
        result = model.transcribe(
            tmp_path,
            language=LANGUAGE,
            fp16=False,
            verbose=False,
            initial_prompt=MEDICAL_PROMPT
        )
        texte = result["text"].strip()
        texte = corriger_transcription(texte)
        print(f"📝 Transcription Whisper : {texte}")
        return texte
    finally:
        os.unlink(tmp_path)


def enregistrer_et_transcrire(duree: int = 7) -> str:
    """Enregistre depuis le micro et retourne la transcription."""
    audio = enregistrer_audio(duree)
    return transcrire_audio(audio)