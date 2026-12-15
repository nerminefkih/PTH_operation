import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def demarrer_session():
    response = requests.post(f"{BASE_URL}/demarrer", json={"session_id": "chat_test"})
    data = response.json()
    reponse = data["reponse"]
    print("\n" + "="*60)
    print("🏥 PTH_Tutor - Simulation Chirurgicale")
    print("="*60)
    print(f"📍 Etape : {reponse['etape_nom']}")
    print(f"💬 Agent : {reponse['message']}")
    print(f"🔧 Outils requis : {reponse['outils_requis']}")
    print(f"📋 Action : {reponse['action']}")
    print(f"💡 Conseil : {reponse['tool_prompt']}")
    print(f"📊 Progression : {reponse['progression']}%")
    print("="*60)

def interagir(message):
    response = requests.post(f"{BASE_URL}/interagir", json={
        "session_id": "chat_test",
        "input_utilisateur": message
    })
    data = response.json()
    reponse = data["reponse"]
    print(f"\n🤖 PTH_Tutor : {reponse['message']}")
    print(f"📍 Etape courante : {reponse['etape_nom']}")
    print(f"✅ Outil correct : {reponse['outil_correct']}")
    print(f"📊 Progression : {reponse['progression']}%")
    if reponse['etape_terminee']:
        print(f"➡️  Prochaine étape : {reponse['etape_suivante']}")
    print("-"*60)

# ── MAIN ──────────────────────────────────────────────────
print("\n🚀 Démarrage de la session...")
demarrer_session()

print("\n💬 Mode chat activé — tape 'quit' pour arrêter\n")

while True:
    user_input = input("👨‍⚕️ Toi : ").strip()
    if user_input.lower() in ["quit", "exit", "q"]:
        print("\n👋 Session terminée !")
        break
    if not user_input:
        continue
    interagir(user_input)