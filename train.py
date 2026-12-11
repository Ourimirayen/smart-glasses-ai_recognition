"""
train.py — Train the hand-gesture recognition model.

Reads images from dataset/ per class folder, extracts MediaPipe hand landmarks,
trains + validates an scikit-learn RandomForest pipeline, and saves:
  models/gesture_model.joblib   trained pipeline
  models/label_names.json       class names
  models/metrics.json           accuracy, confusion matrix, report
"""
from pathlib import Path
import json
import sys
import argparse

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from config import DATASET_DIR, MODELS_DIR, DEFAULT_CLASSES, FEATURE_DIM
import dataset_utils as dsu
import ml_core

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp")


def build_training_samples(dataset_dir, classes):
    """Collect feature vectors per class from dataset images."""
    features_by_class = {cls: [] for cls in classes}
    labels = []
    counts = {cls: 0 for cls in classes}
    import cv2

    for cls in classes:
        class_dir = dataset_dir / cls
        if not class_dir.exists():
            print(f"[warn] missing class folder: {class_dir}")
            continue
        imgs = sorted([p for p in class_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS])
        for img_path in imgs:
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            feat, _ = ml_core.extract_features(img)
            if feat is not None:
                features_by_class[cls].append(feat)
                labels.append(cls)
                counts[cls] += 1
        print(f"Class {cls}: {counts[cls]} samples with detected hands out of {len(imgs)} images")
    return features_by_class, labels, counts


def main():
    parser = argparse.ArgumentParser(description="Train smart glasses gesture model")
    parser.add_argument("--classes", nargs="+", default=None,
                        help="Classes to train (default: config defaults)")
    args = parser.parse_args()

    classes = args.classes or DEFAULT_CLASSES
    dsu.ensure_structure(classes)

    features_by_class, labels, counts = build_training_samples(DATASET_DIR, classes)

    total = sum(counts.values())
    print(f"\nTotal samples with hands: {total}")
    if total < 2:
        print("Not enough data to train. Capture/upload more samples first.")
        return
    if len(set(labels)) < 2:
        print("Need at least 2 classes with samples to train.")
        return

    pipe, acc, conf, report = ml_core.train(
        features_by_class, labels, test_size=0.2, random_state=42, classes=classes
    )
    acc_str = f"{acc:.4f}" if acc is not None else "not computed (too few samples)"
    print(f"\nTraining complete — accuracy: {acc_str}")
    print("Saved models/gesture_model.joblib, label_names.json, metrics.json")


if __name__ == "__main__":
    main()
