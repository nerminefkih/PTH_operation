import sys
import time
sys.path.insert(0, '.')

from agents.surgical_agent import PTH_Tutor

# ── Dataset de test ───────────────────────────────────────
TEST_CASES = [
    # (input, expected_action, description)
    ("je prends le bistouri",           "outil",    "Détection outil correct"),
    ("donne moi le farabeuf",           "outil",    "Détection outil demande"),
    ("j ai terminé",                    "termine",  "Détection terminé"),
    ("que dois-je faire ?",             "question", "Question générale"),
    ("quel outil pour l étape 5 ?",     "question", "Question étape spécifique"),
    ("je prends la scie oscillante",    "outil",    "Outil étape 6"),
    ("donne moi la météo",              "hors_sujet","Hors sujet"),
    ("j effectue l incision",           "action",   "Action chirurgicale"),
    ("je prends l écarteur de charnley","outil",    "Outil avec variante"),
    ("c est fait",                      "termine",  "Terminé variante"),
]

def tester_modele(model_name: str):
    print(f"\n{'='*60}")
    print(f"TEST MODELE : {model_name}")
    print(f"{'='*60}")

    # Changer le modèle dans config
    import json
    with open("config/agent_config.json", encoding="utf-8") as f:
        config = json.load(f)
    config["ollama"]["model"] = model_name
    with open("config/agent_config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    # Recharger le module
    import importlib
    import core.graph
    importlib.reload(core.graph)
    import agents.surgical_agent
    importlib.reload(agents.surgical_agent)
    from agents.surgical_agent import PTH_Tutor

    tutor = PTH_Tutor('test_compare')
    tutor.demarrer()

    resultats = []
    temps_total = 0

    for input_text, expected, description in TEST_CASES:
        debut = time.time()
        try:
            reponse = tutor.interagir(input_text)
            duree   = time.time() - debut
            temps_total += duree

            action  = tutor.state.get("action_detectee", "")
            msg_type = tutor.state.get("message_type", "")

            resultats.append({
                "description": description,
                "input":       input_text,
                "expected":    expected,
                "msg_type":    msg_type,
                "duree":       duree,
                "message":     reponse.get("message", "")[:60],
            })

            print(f"✅ {description:35s} → {msg_type:15s} ({duree:.2f}s)")

        except Exception as e:
            duree = time.time() - debut
            print(f"❌ {description:35s} → ERREUR: {e}")
            resultats.append({
                "description": description,
                "input":       input_text,
                "expected":    expected,
                "msg_type":    "erreur",
                "duree":       duree,
                "message":     str(e)[:60],
            })

    print(f"\n📊 RÉSULTATS {model_name}")
    print(f"Temps moyen par réponse : {temps_total/len(TEST_CASES):.2f}s")
    print(f"Temps total             : {temps_total:.2f}s")

    return resultats


def comparer():
    resultats_qwen     = tester_modele("qwen2.5:1.5b-instruct")
    resultats_meditron = tester_modele("meditron")

    print(f"\n{'='*60}")
    print("COMPARAISON FINALE")
    print(f"{'='*60}")
    print(f"{'Test':<35} {'Qwen':^20} {'Meditron':^20}")
    print("-" * 75)

    for i, test in enumerate(TEST_CASES):
        q = resultats_qwen[i]
        m = resultats_meditron[i]
        print(f"{test[2]:<35} {q['msg_type']:^15} {q['duree']:.1f}s  |  {m['msg_type']:^15} {m['duree']:.1f}s")

    # Temps moyens
    tq = sum(r['duree'] for r in resultats_qwen) / len(resultats_qwen)
    tm = sum(r['duree'] for r in resultats_meditron) / len(resultats_meditron)

    print(f"\n⏱️  Temps moyen Qwen     : {tq:.2f}s")
    print(f"⏱️  Temps moyen Meditron : {tm:.2f}s")
    print(f"🏆 Modèle plus rapide   : {'Qwen' if tq < tm else 'Meditron'}")


if __name__ == "__main__":
    comparer()