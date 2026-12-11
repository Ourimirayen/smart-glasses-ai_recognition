from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "dataset"
MODELS_DIR = BASE_DIR / "models"

DATASET_CSV = DATASET_DIR / "gestures.csv"
DATASET_META = DATASET_DIR / "classes.json"

MODEL_FILE = MODELS_DIR / "gesture_model.joblib"
SCALER_FILE = MODELS_DIR / "scaler.joblib"
LABELS_FILE = MODELS_DIR / "label_names.json"
METRICS_FILE = MODELS_DIR / "metrics.json"

DEFAULT_CLASSES = ["BONJOUR", "MERCI", "AIDE", "INCONNU"]

# MediaPipe Hands configuration
MAX_NUM_HANDS = 1
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.5

# Model configuration
CONFIDENCE_THRESHOLD = 0.6
RANDOM_STATE = 42
TEST_SIZE = 0.2

# MediaPipe hand landmarks produce 21 landmarks * 3 coordinates (x, y, z)
NUM_LANDMARKS = 21
FEATURE_DIM = NUM_LANDMARKS * 3

# Streamlit page config
PAGE_TITLE = "Smart Glasses — Hand Gesture Recognition"
PAGE_ICON = "👓"