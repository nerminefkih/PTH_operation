import sys
sys.path.insert(0, '.')
from agents.surgical_agent import PTH_Tutor

tutor = PTH_Tutor('test')
tutor.demarrer()

for i in range(1, 23):  # ← 22 étapes
    print(f"\n{'='*50}")
    print(f"=== ITÉRATION {i} ===")
    print(f"{'='*50}")
    try:
        tutor.interagir("j ai terminé")
        print(f"✅ Etape: {tutor.state.get('etape_courante_nom')}")
        print(f"✅ Suivante: {tutor.state.get('etape_suivante')}")
    except Exception as e:
        print(f"❌ ERREUR: {e}")
        import traceback
        traceback.print_exc()
        break

print("\n✅ Test complet 22 étapes terminé !")