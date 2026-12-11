"""
Dataset collection utilities.

Reads/writes the gestures dataset, labels are configurable:
run with default classes or override with --classes.
"""
import json
import shutil
from pathlib import Path

import pandas as pd

from config import DATASET_CSV, DATASET_META, DEFAULT_CLASSES

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp")


def ensure_structure(classes=None):
    """Create dataset/model directories and default label registry."""
    Path(DATASET_CSV).parent.mkdir(parents=True, exist_ok=True)
    Path(DATASET_META).parent.mkdir(parents=True, exist_ok=True)
    registry = {"classes": list(classes or DEFAULT_CLASSES)}
    if Path(DATASET_META).exists():
        with open(DATASET_META) as f:
            existing = json.load(f)
        existing.setdefault("classes", list(classes or DEFAULT_CLASSES))
        registry = existing
    with open(DATASET_META, "w") as f:
        json.dump(registry, f, indent=2)
    return registry


def get_classes():
    with open(DATASET_META) as f:
        return json.load(f).get("classes", DEFAULT_CLASSES)


def load_dataset():
    """Load gestures.csv into a DataFrame; empty if missing."""
    if not Path(DATASET_CSV).exists():
        return pd.DataFrame(columns=["filename", "class"])
    return pd.read_csv(DATASET_CSV)


def add_samples(file_paths, labels, dataset_dir=None):
    """
    Add samples: file_paths list of image paths, labels list of class names.
    Returns list of (path, label).
    """
    rows = []
    for p, label in zip(file_paths, labels):
        p = Path(p)
        if not p.exists():
            continue
        label = str(label).strip().upper()
        class_list = get_classes()
        if label not in class_list:
            print(f"WARNING: unknown class {label}; not saved")
            continue
        dest_dir = (dataset_dir or Path(DATASET_CSV).parent)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / Path(p).stem
        if dest.exists():
            continue
        shutil.copy(p, dest)
        rows.append((str(p), label))
    # update csv
    if rows:
        df = load_dataset()
        for p, label in rows:
            df.loc[len(df)] = [p, label]
        df.to_csv(DATASET_CSV, index=False)
    return rows


def inspect_samples(dataset_dir=None):
    """List image files per class. Returns dict class -> list of files."""
    d = dataset_dir or Path(DATASET_CSV).parent
    out = {}
    for cls in get_classes():
        cdir = d / cls
        if cdir.is_dir():
            files = sorted(list(cdir.iterdir()))
        else:
            files = []
        out[cls] = [f for f in files if f.suffix.lower() in IMAGE_EXTS]
    return out


def remove_class(cls):
    """Remove a class directory from dataset."""
    d = Path(DATASET_CSV).parent
    shutil.rmtree(d / cls, ignore_errors=True)
    # also remove from classes.json
    with open(DATASET_META) as f:
        data = json.load(f)
    if cls in data.get("classes", []):
        data["classes"].remove(cls)
    with open(DATASET_META, "w") as f:
        json.dump(data, f, indent=2)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Dataset utilities")
    parser.add_argument("--classes", nargs="+", default=None,
                        help="Classes to initialize (default: config defaults)")
    args = parser.parse_args()
    classes = args.classes or DEFAULT_CLASSES
    registry = ensure_structure(classes)
    print(f"Dataset structure initialized with classes: {registry['classes']}")