"""
Core ML pipeline: MediaPipe hand landmark extraction,
feature normalization, model training/inference.

Hand landmarks (21 points) -> features -> classifier.
Unknown gesture rejection via confidence threshold.
"""
import json
from pathlib import Path

import numpy as np
import cv2
import mediapipe as mp
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
from sklearn.model_selection import train_test_split

from config import (
    CONFIDENCE_THRESHOLD, DEFAULT_CLASSES, FEATURE_DIM, MAX_NUM_HANDS,
    MIN_DETECTION_CONFIDENCE, MIN_TRACKING_CONFIDENCE,
    MODELS_DIR, MODEL_FILE, SCALER_FILE, LABELS_FILE, METRICS_FILE,
)
import dataset_utils as dsu

# MediaPipe tasks API (mediapipe 1.3.0 has no mp.solutions)
mp_vision = mp.tasks.vision
_landmarker = None  # mediapipe HandLandmarker (lazy)
_sklearn_model = None  # trained sklearn pipeline (loaded from disk)
_label_names = None


def _build_landmarker():
    """Lazily initialize MediaPipe HandLandmarker via Tasks API with .task model file."""
    global _landmarker
    if _landmarker is None:
        # Path to the bundled .task model file (downloaded from MediaPipe)
        model_path = Path(__file__).resolve().parent / "models" / "hand_landmarker.task"
        base_options = mp.tasks.BaseOptions(model_asset_path=str(model_path)) if model_path.exists() else mp.tasks.BaseOptions(model_asset_path=None)
        options = mp_vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp_vision.RunningMode.IMAGE,
            num_hands=MAX_NUM_HANDS,
            min_hand_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=MIN_TRACKING_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
        )
        try:
            _landmarker = mp_vision.HandLandmarker.create_from_options(options)
        except Exception as e:
            # If model file is missing or invalid, provide a clear error message
            if model_path.exists():
                raise FileNotFoundError(f"Hand landmarker model file not found at {model_path}. Please ensure the file is present.")
            else:
                raise FileNotFoundError(f"Hand landmarker model file is missing. Please download hand_landmarker.task to {model_path}.")
    return _landmarker


def _draw_landmarks(image, landmarks):
    """Draw 21 hand landmarks and connections using OpenCV (no mp.solutions dependency).
    `landmarks` can be a List[Landmark] or a NormalizedLandmarkList with .landmark."""
    h, w = image.shape[:2]
    pts = []
    lms = getattr(landmarks, 'landmark', landmarks) or []
    for lm in lms:
        cx, cy = int(lm.x * w), int(lm.y * h)
        pts.append((cx, cy))
        cv2.circle(image, (cx, cy), 4, (0, 255, 0), -1)
    # MediaPipe hand connections (parent-child pairs)
    connections = [
        (0, 1), (1, 2), (2, 3), (3, 4),
        (0, 5), (5, 6), (6, 7), (7, 8),
        (0, 9), (9, 10), (10, 11), (11, 12),
        (0, 13), (13, 14), (14, 15), (15, 16),
        (0, 17), (17, 18), (18, 19), (19, 20),
    ]
    for i, j in connections:
        cv2.line(image, pts[i], pts[j], (255, 0, 0), 2)
    return image


def extract_features(image):
    """
    Extract a feature vector from an image for the classifier.
    Returns (features, annotated_image) or (None, None).
    Features: flattened [x, y, z] coordinates of the 21 hand landmarks.
    """
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    results = _build_landmarker().detect(mp_image)
    if not results.hand_landmarks or len(results.hand_landmarks) == 0:
        return None, None
    lm = results.hand_landmarks[0]  # List of 21 Landmark objects (MediaPipe Tasks API)
    vec = []
    for p in lm:  # lm is already a list; iterate directly
        vec.extend([p.x, p.y, p.z])
    annotated = _draw_landmarks(image.copy(), lm)
    return np.array(vec, dtype=float), annotated


def load_model_artifacts():
    """Load trained model + label names. Returns (model, labels_list) or (None, None)."""
    global _sklearn_model, _label_names
    if _sklearn_model is None and MODEL_FILE.exists() and LABELS_FILE.exists():
        from joblib import load
        _sklearn_model = load(MODEL_FILE)
        with open(LABELS_FILE) as f:
            _label_names = json.load(f)
    return _sklearn_model, _label_names


def _default_model():
    """Build an untrained pipeline placeholder (for when no model exists yet)."""
    return Pipeline([
        ('scaler', StandardScaler()),
        ('clf', RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1))
    ])


def train(features_by_class, labels, test_size=0.2, random_state=42, classes=None):
    """
    Train classifier on feature vectors grouped by class.

    features_by_class: dict label -> list of np arrays (each len FEATURE_DIM)
    labels: list of class labels (one per sample)
    Returns (pipeline, accuracy, confusion_matrix, report).

    If every class has at least 2 samples a stratified train/validation split is
    used and accuracy is measured on held-out data. Otherwise (too few samples)
    the model is trained on all data, accuracy is reported as None, and the
    metrics file records that no validation was possible.
    """
    from collections import Counter
    import numpy as np
    X_list, y_list = [], []
    for cls in labels:
        for f in features_by_class[cls]:
            X_list.append(np.asarray(f, dtype=float).flatten())
            y_list.append(cls)
    X = np.vstack(X_list)
    y = np.array(y_list)
    classes = list(dict.fromkeys(y)) if classes is None else list(classes)

    per_class = Counter(y_list)
    can_validate = len(per_class) >= 2 and min(per_class.values()) >= 2

    if can_validate:
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )
    else:
        X_train, y_train = X, y
        X_val, y_val = None, None

    pipe = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1))
    ])
    pipe.fit(X_train, y_train)
    # Use the model's own class order (alphabetical) so label_names.json matches
    # model.predict_proba column order exactly. This keeps predictions aligned.
    classes = list(pipe.classes_)

    if can_validate:
        y_pred = pipe.predict(X_val)
        acc = float(accuracy_score(y_val, y_pred))
        conf = confusion_matrix(y_val, y_pred, labels=classes)
        report = classification_report(y_val, y_pred, output_dict=True,
                                       labels=classes, zero_division=0)
        note = "accuracy measured on a held-out validation split"
    else:
        acc = None
        conf = None
        # Report is computed on training data only — clearly marked as such.
        y_pred = pipe.predict(X_train)
        report = classification_report(y_train, y_pred, output_dict=True,
                                       labels=classes, zero_division=0)
        note = ("NO validation possible: every class needs at least 2 samples. "
                "Accuracy on training data is not a measure of real performance. "
                "Collect more real images per class and retrain.")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    from joblib import dump
    dump(pipe, MODEL_FILE)
    with open(LABELS_FILE, 'w') as f:
        json.dump(classes, f, indent=2)
    metrics = {
        'accuracy': round(acc, 4) if acc is not None else None,
        'evaluated_on': 'validation_split' if can_validate else 'training_data_only',
        'note': note,
        'sample_counts': dict(per_class),
        'confusion_matrix': conf.tolist() if conf is not None else None,
        'report': report,
        'classes': classes,
    }
    with open(METRICS_FILE, 'w') as f:
        json.dump(metrics, f, indent=2)

    global _sklearn_model, _label_names
    _sklearn_model = pipe
    _label_names = classes
    return pipe, acc, conf, report


def predict(image, confidence_threshold=CONFIDENCE_THRESHOLD):
    """
    Run inference on an image.
    Returns dict with keys:
      recognized, class, confidence, translation, annotated_image
    Unknown rejection: if max confidence < threshold, recognized=False.
    """
    model, labels = load_model_artifacts()
    if model is None:
        return {'recognized': False, 'class': None, 'confidence': 0.0,
                'translation': None, 'annotated_image': image}
    features, annotated = extract_features(image)
    if features is None:
        return {'recognized': False, 'class': None, 'confidence': 0.0,
                'translation': None, 'annotated_image': image}
    vec = features.reshape(1, -1)
    probs = model.predict_proba(vec)
    idx = int(np.argmax(probs[0]))
    conf = float(probs[0][idx])
    best_label = model.classes_[idx]
    recognized = conf >= confidence_threshold
    if not recognized:
        return {'recognized': False, 'class': None, 'confidence': round(conf, 3),
                'translation': None, 'annotated_image': image}
    return {'recognized': True, 'class': best_label,
            'confidence': round(conf, 3),
            'translation': TRANSLATIONS.get(best_label, best_label),
            'annotated_image': annotated}


# Translations per configured sign language
TRANSLATIONS = {
    "BONJOUR": "Hello",
    "MERCI": "Thank you",
    "AIDE": "I need help",
    "INCONNU": "Unknown",
}