import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.vision import get_model_outils
import cv2

model = get_model_outils()

val_dir = r"data\yolo_tools_dataset\images\val"
images  = os.listdir(val_dir)[:5]

for img_name in images:
    img_path = os.path.join(val_dir, img_name)
    img      = cv2.imread(img_path)
    
    if img is None:
        print(f"❌ {img_name} → impossible à lire !")
        continue
    
    print(f"✅ {img_name} → taille: {img.shape}")
    
    # Tester avec conf très bas
    results = model(img, conf=0.01, verbose=True)
    
    for result in results:
        if result.boxes is not None and len(result.boxes) > 0:
            for box in result.boxes:
                classe = model.names[int(box.cls[0])]
                conf   = float(box.conf[0])
                print(f"   → {classe} ({conf:.3f})")
        else:
            print(f"   → aucune détection")