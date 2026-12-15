import xml.etree.ElementTree as ET
import shutil
import os

# ============================================================
# CONFIGURATION
# ============================================================
DATASET_DIR = r"C:\Users\MSI\Desktop\PTH_operation\data\dataset_augmente"
BATCH1_XML  = r"C:\Users\MSI\Desktop\PTH_operation\data\batch11_cvat\annotations.xml"
BATCH2_XML  = r"C:\Users\MSI\Desktop\PTH_operation\data\batch22_cvat\annotations.xml"
OUTPUT_DIR  = r"C:\Users\MSI\Desktop\PTH_operation\frames"
# ============================================================

# Table de re-numérotation
LABEL_MAP = {
    "ETAPE_03_INCISION":                               "ETAPE_01_INCISION",
    "ETAPE_04_ECARTEMENT_MUSCLE1_FARABEUF":            "ETAPE_02_ECARTEMENT_MUSCLE1_FARABEUF",
    "ETAPE_05_ECARTEMENT_MUSCLE1_AUTOSTATIQUE":        "ETAPE_03_ECARTEMENT_MUSCLE1_AUTOSTATIQUE",
    "ETAPE_06_ECARTEMENT_MUSCLE2_CHARNLEY":            "ETAPE_04_ECARTEMENT_MUSCLE2_CHARNLEY",
    "ETAPE_07_ECARTEMENT_MUSCLE2_SURFACE_CARREE":      "ETAPE_05_ECARTEMENT_MUSCLE2_SURFACE_CARREE",
    "ETAPE_10_DECOUPE_FEMUR_EMPLACEMENT1":             "ETAPE_06_DECOUPE_FEMUR_EMPLACEMENT1",
    "ETAPE_12_ENLEVEMENT_TETE_FEMORALE":               "ETAPE_07_ENLEVEMENT_TETE_FEMORALE",
    "ETAPE_13_MESURE_TETE_FEMORALE":                   "ETAPE_08_MESURE_TETE_FEMORALE",
    "ETAPE_14_FRAISAGE_CAVITE_COTYLOIDEE":             "ETAPE_09_FRAISAGE_CAVITE_COTYLOIDEE",
    "ETAPE_15_TEST_TAILLES_PROTHESE_COTYLE":           "ETAPE_10_TEST_TAILLES_PROTHESE_COTYLE",
    "ETAPE_16_POSE_PROTHESE_DEFINITIVE_COTYLE":        "ETAPE_11_POSE_PROTHESE_DEFINITIVE_COTYLE",
    "ETAPE_17_ECARTEMENT_MUSCLE2_BIS":                 "ETAPE_12_ECARTEMENT_MUSCLE2_BIS",
    "ETAPE_18_RETOURNEMENT_JAMBE":                     "ETAPE_13_RETOURNEMENT_JAMBE",
    "ETAPE_19_ENLEVEMENT_PARTIE_RECTANGULAIRE_FEMUR":  "ETAPE_14_ENLEVEMENT_PARTIE_RECTANGULAIRE_FEMUR",
    "ETAPE_20_PERCAGE_MOELLE_FEMUR":                   "ETAPE_15_PERCAGE_MOELLE_FEMUR",
    "ETAPE_21_ALESAGE_MOELLE_FEMUR":                   "ETAPE_16_ALESAGE_MOELLE_FEMUR",
    "ETAPE_22_POSE_PROTHESE_TEST":                     "ETAPE_17_POSE_PROTHESE_TEST",
    "ETAPE_24_TEST_PROTHESE_ALIGNMENT":                "ETAPE_18_TEST_PROTHESE_ALIGNMENT",
    "ETAPE_25_RETRAIT_PROTHESE_TEST":                  "ETAPE_19_RETRAIT_PROTHESE_TEST",
    "ETAPE_26_POSE_PROTHESE_FINALE":                   "ETAPE_20_POSE_PROTHESE_FINALE",
    "ETAPE_27_ACCOUPLEMENT_FINAL":                     "ETAPE_21_ACCOUPLEMENT_FINAL",
    "ETAPE_31_FERMETURE":                              "ETAPE_22_FERMETURE",
}
def parse_xml(xml_path):
    """Lit un fichier XML CVAT et retourne {nom_image: label}"""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    mapping = {}
    for image in root.findall("image"):
        name  = image.get("name")
        tag   = image.find("tag")
        if tag is not None:
            label = tag.get("label")
            if label != "A_IGNORER":
                mapping[name] = label
    return mapping

def sort_frames(mapping):
    """Copie chaque frame ET toutes ses versions augmentées dans le bon dossier"""
    copied  = 0
    skipped = 0

    # Construire index : nom_de_base -> nouveau_dossier
    # Ex: "video1_frame_0070" -> "ETAPE_01_ECARTEMENT_MUSCLE1_FARABEUF"
    base_to_folder = {}
    for filename, old_label in mapping.items():
        new_folder = LABEL_MAP.get(old_label)
        if new_folder is None:
            skipped += 1
            continue
        base_name = os.path.splitext(filename)[0]  # enlève .jpg
        base_to_folder[base_name] = new_folder

    # Parcourir TOUS les fichiers dans dataset_augmente
    all_files = os.listdir(DATASET_DIR)
    print(f"   Total fichiers dans dataset_augmente : {len(all_files)}")

    for filename in all_files:
        if not filename.lower().endswith(('.jpg', '.jpeg', '.png')):
            continue

        # Chercher si ce fichier correspond à une frame annotée
        # Ex: "video1_frame_0070_lum_moins.jpg" → match avec base "video1_frame_0070"
        matched_folder = None
        for base_name, folder in base_to_folder.items():
            if filename.startswith(base_name):
                matched_folder = folder
                break

        if matched_folder is None:
            continue  # frame non annotée → ignorée

        src     = os.path.join(DATASET_DIR, filename)
        dst_dir = os.path.join(OUTPUT_DIR, matched_folder)
        dst     = os.path.join(dst_dir, filename)

        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    return copied, skipped

# ── MAIN ──────────────────────────────────────────────────
print("=" * 50)
print("  TRI DES FRAMES PTH - CVAT XML PARSER")
print("=" * 50)

print("\n📂 Lecture batch 1...")
map1 = parse_xml(BATCH1_XML)
print(f"   {len(map1)} frames annotées trouvées")

print("\n📂 Lecture batch 2...")
map2 = parse_xml(BATCH2_XML)
print(f"   {len(map2)} frames annotées trouvées")

full_map = {**map1, **map2}
print(f"\n✅ Total : {len(full_map)} frames de référence")

print("\n🔄 Copie en cours (originales + augmentées)...")
copied, skipped = sort_frames(full_map)

print("\n" + "=" * 50)
print(f"  ✅ Copiées    : {copied}")
print(f"  ⏭️  Ignorées   : {skipped}  (étapes 01-03 supprimées)")
print("=" * 50)

# Résumé par étape
print("\n📊 Résumé par étape :")
from collections import Counter
counts = Counter()
for etape_dir in os.listdir(OUTPUT_DIR):
    full_path = os.path.join(OUTPUT_DIR, etape_dir)
    if os.path.isdir(full_path):
        counts[etape_dir] = len(os.listdir(full_path))

for folder in sorted(counts):
    print(f"   {folder:55s} → {counts[folder]:5d} frames")