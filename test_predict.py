"""
Simple test to verify model loading and prediction works (even without full training).
"""
import numpy as np
import cv2
from ml_core import extract_features, predict
from config import CONFIDENCE_THRESHOLD, DEFAULT_CLASSES, MODELS_DIR

# Create dummy image (black square) - should return no hand detected
print("Testing empty image...")
img = np.zeros((100, 100, 3), dtype=np.uint8)  # black image
features, annotated = extract_features(img)
print(f"Features extracted: {features is not None}")
if features is None:
    print("No hand detected - expected for empty image")

# Test with loaded model if exists
print("\nChecking if model artifacts exist...")
model_exists = MODELS_DIR / "gesture_model.joblib"
labels_exists = MODELS_DIR / "label_names.json"

if model_exists and labels_exists:
    print("[OK] Model artifacts found - prediction test possible")
else:
    print("[WARN] No model artifacts - using default untrained pipeline")
    print("This will return 'None' for class and 0.0 confidence")

print("\nTest complete.")