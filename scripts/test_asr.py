import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.asr import enregistrer_et_transcrire

print("=" * 50)
print("  TEST ASR WHISPER — PTH Tutor")
print("=" * 50)
print("\nCommandes à tester :")
print("  - 'je prends le bistouri'")
print("  - 'j'effectue l'incision'")
print("  - 'quel outil pour cette étape ?'")
print("=" * 50)

while True:
    input("\n⏎  Appuie sur ENTRÉE puis parle (5 secondes)...")
    texte = enregistrer_et_transcrire(duree=5)
    print(f"\n✅ Transcription : {texte}")

    continuer = input("\nContinuer ? (o/n) : ")
    if continuer.lower() == 'n':
        break

print("\n👋 Test terminé !")