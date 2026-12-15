import os
import shutil
import random

# ── Configuration ─────────────────────────────────────────
BATCH1_LABELS = r"C:\Users\MSI\Desktop\PTH_operation\data\yolo_tools1\obj_train_data"
BATCH2_LABELS = r"C:\Users\MSI\Desktop\PTH_operation\data\yolo_tools2\obj_train_data"
IMAGES_DIR    = r"C:\Users\MSI\Desktop\PTH_operation\data\dataset_augmente"
OUTPUT_DIR    = r"C:\Users\MSI\Desktop\PTH_operation\data\yolo_tools_dataset"
NAMES_FILE    = r"C:\Users\MSI\Desktop\PTH_operation\data\yolo_tools1\obj.names"
SPLIT         = 0.8

# ── Créer structure ───────────────────────────────────────
for split in ["train", "val"]:
    os.makedirs(f"{OUTPUT_DIR}/images/{split}", exist_ok=True)
    os.makedirs(f"{OUTPUT_DIR}/labels/{split}", exist_ok=True)

print("=" * 50)
print("  PREPARATION DATASET YOLO OUTILS PTH")
print("=" * 50)

# ── Collecter toutes les annotations non vides ────────────
annotations = {}

for batch_dir in [BATCH1_LABELS, BATCH2_LABELS]:
    for txt_file in os.listdir(batch_dir):
        if not txt_file.endswith(".txt"):
            continue
        txt_path = os.path.join(batch_dir, txt_file)
        if os.path.getsize(txt_path) == 0:
            continue
        base_name = os.path.splitext(txt_file)[0]
        if base_name not in annotations:
            annotations[base_name] = txt_path

print(f"\n✅ {len(annotations)} annotations non vides trouvées")

# ── Chercher les images correspondantes ───────────────────
matched = []
not_found = []

for base_name, txt_path in annotations.items():
    found = False
    for ext in ['.jpg', '.jpeg', '.png']:
        img_path = os.path.join(IMAGES_DIR, base_name + ext)
        if os.path.exists(img_path):
            matched.append((img_path, txt_path))
            found = True
            break
    if not found:
        not_found.append(base_name)

print(f"✅ {len(matched)} images trouvées avec annotations")
if not_found:
    print(f"⚠️  {len(not_found)} images non trouvées")

# ── Split train/val ───────────────────────────────────────
random.shuffle(matched)
split_idx  = int(len(matched) * SPLIT)
train_data = matched[:split_idx]
val_data   = matched[split_idx:]

# ── Copier fichiers ───────────────────────────────────────
def copy_data(data, split):
    for img_path, txt_path in data:
        img_name = os.path.basename(img_path)
        txt_name = os.path.splitext(img_name)[0] + ".txt"
        shutil.copy2(img_path, f"{OUTPUT_DIR}/images/{split}/{img_name}")
        shutil.copy2(txt_path, f"{OUTPUT_DIR}/labels/{split}/{txt_name}")

copy_data(train_data, "train")
copy_data(val_data,   "val")

print(f"✅ Train : {len(train_data)} images")
print(f"✅ Val   : {len(val_data)} images")

# ── Lire les noms des classes ─────────────────────────────
with open(NAMES_FILE) as f:
    names = [line.strip() for line in f.readlines() if line.strip()]

# ── Créer data.yaml ───────────────────────────────────────
yaml_content = f"""path: /content/drive/MyDrive/PFE/yolo_tools_dataset
train: images/train
val: images/val

nc: {len(names)}
names: {names}
"""

with open(f"{OUTPUT_DIR}/data.yaml", "w") as f:
    f.write(yaml_content)

print(f"\n✅ data.yaml créé avec {len(names)} classes !")
print(f"✅ Dataset prêt dans : {OUTPUT_DIR}")
print("=" * 50)