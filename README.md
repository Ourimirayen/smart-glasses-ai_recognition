# Smart Glasses AI — PC-Only Gesture Recognition Prototype

A hardware-free AI prototype that simulates the gesture-recognition capabilities of smart glasses entirely on a Windows 11 PC.

The system uses computer vision and machine learning to recognize hand gestures, classify them, display their predicted meaning, and optionally convert recognized text into speech.

**No physical hardware is required.** The entire prototype runs locally using a standard PC, Python, and an optional webcam. Images can also be uploaded manually.

--

## Project Overview

The project is organized into five main components:

### Part A — AI Gesture Recognition
- Python-based computer vision pipeline.
- OpenCV for image processing.
- MediaPipe Hand Landmarker for hand landmark detection.
- Scikit-learn RandomForest classifier.
- Real-time webcam recognition and image-based prediction.

### Part B — Dataset Collection
- Capture gesture images using a webcam.
- Upload existing images.
- Assign labels to gesture classes.
- Organize and store images locally.
- Inspect collected samples.

### Part C — Machine Learning Pipeline
- Hand landmark extraction and normalization.
- Training and validation data splitting.
- RandomForest model training.
- Model serialization and loading.
- Accuracy evaluation and confusion matrix.
- Prediction confidence threshold.
- Unknown gesture rejection.
- Model retraining.

### Part D — Streamlit User Interface
- Webcam-based gesture recognition.
- Image upload and prediction.
- Hand landmark visualization.
- Predicted gesture and confidence score.
- Gesture translation display.
- Text-to-speech using pyttsx3.
- Recognition history.

### Part E — FastAPI Backend
- `GET /health` — Check server status.
- `POST /predict` — Submit an image and receive a gesture prediction, confidence score, and translation.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main development language |
| OpenCV | Image processing |
| MediaPipe | Hand landmark detection |
| Scikit-learn | Machine learning classification |
| NumPy | Numerical operations |
| Streamlit | Interactive web interface |
| FastAPI | Prediction API |
| Uvicorn | API server |
| pyttsx3 | Text-to-speech |
| Joblib | Model serialization |

---

## Project Structure

```text
smart-glasses-ai/
│
├── app.py                  # Streamlit gesture recognition interface
├── dataset_ui.py           # Dataset collection interface
├── dataset_utils.py        # Dataset management utilities
├── ml_core.py              # Core machine learning pipeline
├── train.py                # Model training script
├── predict.py              # Prediction testing script
├── server.py               # FastAPI backend
├── diag_check.py           # Diagnostic utility
├── test_predict.py         # Prediction tests
├── test_training.py        # Training tests
├── requirements.txt        # Python dependencies
├── run.bat                 # Windows launcher
├── README.md               # Project documentation
│
├── dataset/
│   ├── classes.json
│   ├── BONJOUR/
│   ├── MERCI/
│   ├── AIDE/
│   └── INCONNU/
│
├── models/
│   ├── gesture_model.joblib
│   ├── hand_landmarker.task
│   ├── label_names.json
│   └── metrics.json
│
└── wokwi/
    ├── PROJECT_SUMMARY.md
    ├── README.md
    ├── diagram.json
    ├── libraries.txt
    └── sketch.ino
```

*Note: The directory structure reflects the main project files. Additional generated files may appear during execution.*

---

## Prerequisites

- Windows 11 (64-bit).
- Python 3.11 recommended.
- pip package manager.
- Webcam (optional if using image uploads).
- Internet connection for initial dependency installation and MediaPipe model acquisition, if not already available.

No ESP32, ESP32-CAM, sensors, microphones, speakers, or electronic components are required.

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Ourimirayen/smart-glasses-ai_recognition.git
cd smart-glasses-ai_recognition
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## Running the Project

### Step 1 — Initialize the dataset

```bash
python dataset_utils.py
```

### Step 2 — Collect gesture images

```bash
streamlit run dataset_ui.py
```

Capture or upload images for each gesture class.

Default classes:

- BONJOUR
- MERCI
- AIDE
- INCONNU

### Step 3 — Train the machine learning model

```bash
python train.py
```

The training process generates or updates the model artifacts in `models/`.

### Step 4 — Launch the recognition interface

```bash
streamlit run app.py
```

### Alternative — One-click launch

```powershell
.\run.bat
```

### Step 5 — Start the FastAPI backend

```bash
python server.py
```

API endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Server health check |
| POST | `/predict` | Image-based gesture prediction |

Local API address:

`http://localhost:8000`

Interactive API documentation:

`http://localhost:8000/docs`

---

## Model Behavior and Evaluation

### Gesture Classification

The system extracts hand landmarks using MediaPipe and passes the resulting features to a trained RandomForest classifier.

### Confidence Threshold

Predictions below the configured confidence threshold (default: `0.6`) are rejected as unknown gestures.

### Model Evaluation

After training, evaluation metrics are saved in:

```text
models/metrics.json
```

Use these metrics to assess model performance rather than assuming that every prediction is correct.

### Translation Limitations

The default gesture labels are demonstration classes. Accurate sign-language translation requires a properly defined sign language, representative training data, and independent evaluation.

A single recognized gesture should not be presented as a complete sign-language translation system.

---

## Important Technical Notes

- MediaPipe 1.3.0 uses the Tasks API (`mp.tasks.vision.HandLandmarker`).
- The legacy `mp.solutions` API is not available in this version.
- Text-to-speech uses `pyttsx3` and Windows SAPI voices.
- If speech synthesis is unavailable, the application should continue operating without audio output.
- Training requires real, representative gesture images for each target class.
- Webcam access is optional because image upload is supported.

---

## Future Improvements

- Support additional gesture classes.
- Improve classification accuracy with larger datasets.
- Add temporal gesture recognition for dynamic movements.
- Implement multilingual text-to-speech.
- Improve real-time recognition performance.
- Integrate the recognition API with future smart-glasses hardware.

---

## Project Goal

Demonstrate the core AI capabilities of a smart-glasses gesture recognition system through a complete PC-only software prototype, combining computer vision, machine learning, dataset management, interactive visualization, and API development.

**Developed as a hardware-free AI prototype using Python and open-source technologies.**
