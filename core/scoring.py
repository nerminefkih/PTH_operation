from datetime import datetime

def calculer_score(
    etapes_completees: list,
    nombre_erreurs:    int,
    temps_debut:       str,
) -> dict:

    total_etapes = 22

    # ── 1. Score progression (40 pts) ─────────────────────
    nb_completees     = len(etapes_completees)
    score_progression = round((nb_completees / total_etapes) * 40)

    # ── 2. Score précision (40 pts) ───────────────────────
    if nombre_erreurs == 0:
        score_precision = 40
    elif nombre_erreurs <= 2:
        score_precision = 35
    elif nombre_erreurs <= 5:
        score_precision = 25
    elif nombre_erreurs <= 10:
        score_precision = 15
    else:
        score_precision = 5

    # ── 3. Score temps (20 pts) ───────────────────────────
    try:
        debut  = datetime.fromisoformat(temps_debut)
        fin    = datetime.now()
        duree  = (fin - debut).total_seconds() / 60
        if duree <= 15:
            score_temps = 20
        elif duree <= 25:
            score_temps = 15
        elif duree <= 40:
            score_temps = 10
        elif duree <= 60:
            score_temps = 5
        else:
            score_temps = 0
    except Exception:
        score_temps = 10
        duree       = 0

    # ── Score total ───────────────────────────────────────
    score_total = score_progression + score_precision + score_temps

    # ── Note ──────────────────────────────────────────────
    if score_total >= 90:
        note    = "A"
        mention = "Excellent"
        emoji   = "🏆"
    elif score_total >= 75:
        note    = "B"
        mention = "Bien"
        emoji   = "⭐"
    elif score_total >= 60:
        note    = "C"
        mention = "Passable"
        emoji   = "✅"
    elif score_total >= 50:
        note    = "D"
        mention = "Insuffisant"
        emoji   = "⚠️"
    else:
        note    = "E"
        mention = "Echec"
        emoji   = "❌"

    return {
        "score_total":       score_total,
        "score_progression": score_progression,
        "score_precision":   score_precision,
        "score_temps":       score_temps,
        "note":              note,
        "mention":           mention,
        "emoji":             emoji,
        "nb_etapes":         nb_completees,
        "nb_erreurs":        nombre_erreurs,
        "duree_minutes":     round(duree, 1),
    }