import pathlib
import cv2
import numpy as np
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ml_core

for cls in ['BONJOUR','MERCI','AIDE']:
    d = pathlib.Path('dataset') / cls
    files = sorted(d.glob('*.jpg'))[:5]
    print(f"== {cls} ==")
    for f in files:
        img = cv2.imread(str(f))
        if img is None:
            print(f.name, 'unreadable')
            continue
        feat, _ = ml_core.extract_features(img)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        print(f"  {f.name}: mean={gray.mean():.0f} std={gray.std():.0f} hand={'YES' if feat is not None else 'NO'}")
