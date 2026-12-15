import os
import cv2
import numpy as np

# ============================================================
TOOLS_DIR = r"C:\Users\MSI\Desktop\PTH_operation\assets\tools"
TARGET    = 50
# ============================================================

def load_image(path):
    img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    return img

def augment(img):
    """Génère 40+ versions augmentées d'une image"""
    augmented = []
    h, w = img.shape[:2]

    # ── Flips ─────────────────────────────────────────────
    augmented.append(("flip_h",      cv2.flip(img, 1)))
    augmented.append(("flip_v",      cv2.flip(img, 0)))
    augmented.append(("flip_hv",     cv2.flip(img, -1)))

    # ── Rotations ─────────────────────────────────────────
    for angle in [15, -15, 30, -30, 45, -45, 90, 180, -90]:
        M = cv2.getRotationMatrix2D((w//2, h//2), angle, 1)
        augmented.append((f"rot_{angle}", cv2.warpAffine(img, M, (w, h))))

    # ── Luminosité ────────────────────────────────────────
    augmented.append(("lum_plus1",  cv2.convertScaleAbs(img, alpha=1.3, beta=30)))
    augmented.append(("lum_plus2",  cv2.convertScaleAbs(img, alpha=1.6, beta=50)))
    augmented.append(("lum_moins1", cv2.convertScaleAbs(img, alpha=0.7, beta=-30)))
    augmented.append(("lum_moins2", cv2.convertScaleAbs(img, alpha=0.5, beta=-50)))

    # ── Contraste ─────────────────────────────────────────
    augmented.append(("contrast1",  cv2.convertScaleAbs(img, alpha=1.5, beta=0)))
    augmented.append(("contrast2",  cv2.convertScaleAbs(img, alpha=2.0, beta=0)))
    augmented.append(("contrast3",  cv2.convertScaleAbs(img, alpha=0.8, beta=0)))

    # ── Flou ──────────────────────────────────────────────
    augmented.append(("blur1",      cv2.GaussianBlur(img, (3, 3), 0)))
    augmented.append(("blur2",      cv2.GaussianBlur(img, (5, 5), 0)))
    augmented.append(("blur3",      cv2.GaussianBlur(img, (9, 9), 0)))

    # ── Zoom ──────────────────────────────────────────────
    for scale, name in [(1.2, "zoom1"), (1.5, "zoom2"), (0.8, "zoom3")]:
        zoomed   = cv2.resize(img, None, fx=scale, fy=scale)
        zh, zw   = zoomed.shape[:2]
        if scale > 1:
            x1 = (zw - w) // 2
            y1 = (zh - h) // 2
            cropped = zoomed[y1:y1+h, x1:x1+w]
        else:
            cropped = cv2.resize(zoomed, (w, h))
        augmented.append((name, cropped))

    # ── Flip + Rotation ───────────────────────────────────
    flipped = cv2.flip(img, 1)
    for angle in [15, -15, 30, 45]:
        M = cv2.getRotationMatrix2D((w//2, h//2), angle, 1)
        augmented.append((f"flip_rot{angle}", cv2.warpAffine(flipped, M, (w, h))))

    # ── Bruit ─────────────────────────────────────────────
    noise = np.random.normal(0, 15, img.shape).astype(np.int16)
    noisy = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    augmented.append(("noise", noisy))

    # ── Luminosité + Flip ─────────────────────────────────
    bright = cv2.convertScaleAbs(img, alpha=1.3, beta=30)
    augmented.append(("bright_flip", cv2.flip(bright, 1)))

    return augmented


# ── MAIN ──────────────────────────────────────────────────
print("=" * 50)
print("  AUGMENTATION DES OUTILS PTH")
print("=" * 50)

total_created = 0

for tool_name in sorted(os.listdir(TOOLS_DIR)):
    tool_path = os.path.join(TOOLS_DIR, tool_name)
    if not os.path.isdir(tool_path):
        continue

    images = [f for f in os.listdir(tool_path)
              if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.avif', '.jfif'))]

    if not images:
        print(f"  ⚠️  {tool_name} → vide, ignoré")
        continue

    current = len(images)
    needed  = max(0, TARGET - current)
    created = 0

    # Charger la première image originale valide
    img       = None
    base_name = None
    for img_file in images:
        candidate = load_image(os.path.join(tool_path, img_file))
        if candidate is not None:
            img       = candidate
            base_name = os.path.splitext(img_file)[0]
            break

    if img is None:
        print(f"  ❌ {tool_name} → impossible de lire l'image")
        continue

    # Générer les augmentations
    augmentations = augment(img)
    for suffix, aug_img in augmentations:
        if created >= needed:
            break
        out_name = f"{base_name}_{suffix}.jpg"
        out_path = os.path.join(tool_path, out_name)
        # Ne pas écraser si existe déjà
        if not os.path.exists(out_path):
            cv2.imwrite(out_path, aug_img)
            created += 1

    total_created += created
    print(f"  ✅ {tool_name:35s} {current} → {current + created} images (+{created})")

print("\n" + "=" * 50)
print(f"  Total images créées : {total_created}")
print("=" * 50)