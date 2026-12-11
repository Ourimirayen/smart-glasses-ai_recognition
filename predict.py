"""
Predict module for Smart Glasses API
"""
import numpy as np
import cv2
from ml_core import extract_features, predict, TRANSLATIONS
from config import CONFIDENCE_THRESHOLD

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Smart Glasses prediction test")
    parser.add_argument("--image", required=True, help="Path to image file")
    args = parser.parse_args()

    img = cv2.imread(args.image)
    if img is None:
        print("Error: Could not read image")
        return

    result = predict(img, confidence_threshold=CONFIDENCE_THRESHOLD)
    print(f"Class: {result['class']}")
    print(f"Confidence: {result['confidence']}")
    print(f"Translation: {result['translation']}")
    print(f"Recognized: {result['recognized']}")

if __name__ == "__main__":
    main()