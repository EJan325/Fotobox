"""Prüft alle Fotos in bilder/ auf Beschädigung:  python3 check_images.py"""
import os

import durable
from config import BILDER_DIR

bad = []
names = sorted(n for n in os.listdir(BILDER_DIR)
               if n.lower().endswith((".png", ".jpg", ".jpeg")))
for name in names:
    if not durable.is_valid_image(os.path.join(BILDER_DIR, name)):
        bad.append(name)
        print("BESCHÄDIGT:", name)
print(f"{len(names)} Fotos geprüft, {len(bad)} beschädigt")
