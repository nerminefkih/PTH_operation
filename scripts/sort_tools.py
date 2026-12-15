import shutil
import os

# ============================================================
# CONFIGURATION
# ============================================================
TOOLS_DIR  = r"C:\Users\MSI\Desktop\PTH_operation\data\outils PTH"
OUTPUT_DIR = r"C:\Users\MSI\Desktop\PTH_operation\assets\tools"
# ============================================================

# Correspondance nom de fichier → dossier outil
FILE_TO_TOOL = {
    "bistouri.jpg":                    "Bistouri",
    "Pied à coulisse .jpg":            "Pied_a_coulisse",
    "Ecarteur_Charnley.avif":          "Ecarteur_Charnley",
    "amis-charnley.png":               "Ecarteur_Charnley",
    "Ecrateur_Weitlaner.jpg":          "Ecarteur_Weitlaner",
    "ecarteurs-autostatiques.jpg":     "Ecarteur_Weitlaner",
    "Ecarteur_Farabeuf.webp":          "Ecarteur_Farabeuf",
    "Decolleur_perioste.png":          "Decolleur_perioste",
    "Scie_oscillante.png":             "Scie_oscillante",
    "Lame_scie_courbe.png":            "Lame_scie_courbe",
    "Guide_resection_col.png":         "Guide_resection_col",
    "Extracteur_tete.png":             "Extracteur_tete",
    "Osteotome.png":                   "Osteotome",
    "Fraise_acetabulaire.png":         "Fraise_acetabulaire",
    "Porte_cupule.png":                "Porte_cupule",
    "Inserter_liner.png":              "Inserter_liner",
    "Impacteur_tete.png":              "Impacteur_tete",
    "Tige Fémorale.png":               "Tige_femorale",
    "tete et tige fémorale.png":       "Tete_femorale",
    "product_5525941b.jpg":            "Maillet",
    "Capture d'écran 2026-05-05 093903.png": "Rape_femorale",
    "Capture d'écran 2026-05-05 095303.png": "Poincon_femoral",
    "jcm-12-05444-g001.png":           "Prothese_PTH",
    "images.jfif":                     "Cupule_acetabulaire",
}

# ── MAIN ──────────────────────────────────────────────────
print("=" * 50)
print("  TRI DES OUTILS PTH")
print("=" * 50)

copied   = 0
notfound = 0
unknown  = 0

for filename, tool in FILE_TO_TOOL.items():
    src = os.path.join(TOOLS_DIR, filename)
    dst_dir = os.path.join(OUTPUT_DIR, tool)
    dst = os.path.join(dst_dir, filename)

    if not os.path.exists(src):
        print(f"  ⚠️  Introuvable : {filename}")
        notfound += 1
        continue

    os.makedirs(dst_dir, exist_ok=True)
    shutil.copy2(src, dst)
    print(f"  ✅ {filename} → {tool}")
    copied += 1

print("\n" + "=" * 50)
print(f"  ✅ Copiées     : {copied}")
print(f"  ❌ Introuvables: {notfound}")
print("=" * 50)

print("\n📊 Résumé par outil :")
for outil_dir in sorted(os.listdir(OUTPUT_DIR)):
    full_path = os.path.join(OUTPUT_DIR, outil_dir)
    if os.path.isdir(full_path):
        count = len(os.listdir(full_path))
        if count > 0:
            print(f"   {outil_dir:35s} → {count:3d} images")