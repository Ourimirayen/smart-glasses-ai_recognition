"""
Smart Glasses AI — Hand Gesture Recognition

Streamlit web interface for real-time hand gesture recognition using MediaPipe.
Run with: streamlit run app.py

Navigation:
  - Home            : Dark Vision dashboard (redesigned homepage)
  - Live Recognition: camera / upload recognition (unchanged logic)
"""
import streamlit as st
import cv2
import numpy as np
import time
import json
from pathlib import Path
import sys

# Guard pyttsx3 import
try:
    import pyttsx3
    _TTS_AVAILABLE = True
except Exception:
    pyttsx3 = None
    _TTS_AVAILABLE = False

sys_path = Path(__file__).resolve().parent
sys.path.insert(0, str(sys_path))

from ml_core import extract_features, predict, TRANSLATIONS
from dataset_utils import get_classes, inspect_samples
from config import DEFAULT_CLASSES, CONFIDENCE_THRESHOLD, FEATURE_DIM

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'recognition_history' not in st.session_state:
    st.session_state.recognition_history = []

# ---------------------------------------------------------------------------
# TTS
# ---------------------------------------------------------------------------
engine = None
if _TTS_AVAILABLE:
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)
    except Exception:
        engine = None

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Smart Glasses AI", page_icon="👓", layout="wide")

# ---------------------------------------------------------------------------
# Dark Vision CSS (glassmorphism, cinematic dark atmosphere)
# ---------------------------------------------------------------------------
DARK_VISION_CSS = """
<style>
:root {
  --bg: #080B12;
  --bg-secondary: #101827;
  --cyan: #00D4FF;
  --violet: #8B7CFF;
  --text: #FFFFFF;
  --text-secondary: #A0AEC0;
}

/* App background */
.stApp {
  background: var(--bg);
  color: var(--text);
}

/* Hide Streamlit default chrome for a premium look */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}

/* Sidebar */
section[data-testid="stSidebar"] {
  background: var(--bg-secondary);
  border-right: 1px solid rgba(0, 212, 255, 0.08);
}
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stSlider label {
  color: var(--text-secondary) !important;
  font-size: 0.85rem;
  letter-spacing: 0.4px;
  text-transform: uppercase;
}

/* Navigation radio */
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
  background: transparent !important;
  color: var(--text-secondary) !important;
  border: none !important;
  border-radius: 10px !important;
  padding: 0.75rem 1rem !important;
  margin: 0.25rem 0.5rem !important;
  cursor: pointer;
  transition: all 0.25s ease;
  display: flex;
  align-items: center;
  gap: 0.6rem;
  font-size: 0.9rem;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label[data-selected="true"],
section[data-testid="stSidebar"] div[role="radiogroup"] > label[aria-checked="true"] {
  background: rgba(0, 212, 255, 0.10) !important;
  color: var(--cyan) !important;
  border-left: 3px solid var(--cyan) !important;
  box-shadow: 0 0 20px rgba(0, 212, 255, 0.10);
}

/* Glass card */
.glass-card {
  background: rgba(16, 24, 39, 0.55);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(0, 212, 255, 0.12);
  border-radius: 16px;
  padding: 1.5rem;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
  transition: transform 0.3s ease, border-color 0.3s ease;
}
.glass-card:hover {
  border-color: rgba(0, 212, 255, 0.35);
  transform: translateY(-2px);
}

/* Hero */
.hero {
  position: relative;
  padding: 3rem 0 4rem 0;
  overflow: hidden;
}
.hero-inner {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  text-align: left;
}
.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.45rem 1rem;
  border-radius: 999px;
  background: rgba(0, 212, 255, 0.10);
  border: 1px solid rgba(0, 212, 255, 0.25);
  color: var(--cyan);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 1.6px;
  text-transform: uppercase;
  margin-bottom: 1.5rem;
  box-shadow: 0 0 15px rgba(0, 212, 255, 0.12);
}
.hero-badge .dot {
  width: 7px;
  height: 7px;
  background: var(--cyan);
  border-radius: 50%;
  box-shadow: 0 0 8px var(--cyan);
  animation: pulse 2s infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.45; }
}
.hero h1 {
  font-family: 'Space Grotesk', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  font-size: 3.6rem;
  font-weight: 800;
  line-height: 1.05;
  letter-spacing: -1px;
  margin: 0 0 1rem 0;
  color: var(--text);
  background: linear-gradient(135deg, #FFFFFF 0%, var(--cyan) 45%, var(--violet) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.hero .slogan {
  font-size: 1.75rem;
  font-weight: 600;
  color: var(--cyan);
  letter-spacing: 0.5px;
  margin: 0 0 0.75rem 0;
}
.hero .desc {
  font-size: 1.15rem;
  color: var(--text-secondary);
  margin: 0 0 1.25rem 0;
  line-height: 1.6;
  max-width: 560px;
}
.hero .support {
  font-size: 0.95rem;
  color: var(--text-secondary);
  margin: 0 0 2rem 0;
  line-height: 1.6;
  max-width: 520px;
  opacity: 0.9;
}

/* Start button (Streamlit styled) */
.start-btn-wrapper {
  margin-top: 0.5rem;
}
.stButton > button[kind="secondary"] {
  background: var(--cyan) !important;
  color: #00212A !important;
  border: none !important;
  border-radius: 12px !important;
  padding: 0.9rem 2rem !important;
  font-size: 1rem !important;
  font-weight: 700 !important;
  letter-spacing: 0.5px !important;
  text-transform: uppercase !important;
  width: auto !important;
  box-shadow: 0 0 25px rgba(0, 212, 255, 0.35) !important;
  transition: all 0.3s ease !important;
}
.stButton > button[kind="secondary"]:hover {
  background: #33E0FF !important;
  box-shadow: 0 0 40px rgba(0, 212, 255, 0.55) !important;
  transform: translateY(-2px) !important;
}

/* Stat cards grid */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
  margin: 2rem 0 0 0;
}
.stat-card .stat-value {
  font-size: 2rem;
  font-weight: 800;
  color: var(--cyan);
  line-height: 1.1;
  margin: 0;
}
.stat-card .stat-label {
  font-size: 0.8rem;
  color: var(--text-secondary);
  letter-spacing: 0.8px;
  text-transform: uppercase;
  margin: 0.35rem 0 0 0;
}

/* Section headings */
.section-title {
  font-size: 1.25rem;
  font-weight: 700;
  letter-spacing: 0.4px;
  color: var(--text);
  margin: 0 0 1rem 0;
  display: flex;
  align-items: center;
  gap: 0.6rem;
}
.section-title .tick {
  width: 8px;
  height: 8px;
  background: var(--cyan);
  border-radius: 50%;
  box-shadow: 0 0 10px var(--cyan);
}

/* Capability list */
.cap-list li {
  color: var(--text-secondary);
  margin: 0.55rem 0;
  line-height: 1.5;
  font-size: 0.95rem;
  display: flex;
  align-items: center;
  gap: 0.7rem;
}
.cap-list li::before {
  content: "";
  width: 6px;
  height: 6px;
  background: var(--violet);
  border-radius: 50%;
  box-shadow: 0 0 8px var(--violet);
  flex-shrink: 0;
}

/* Hero visual wrapper */
.hero-visual {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
}
.hero-visual svg {
  filter: drop-shadow(0 20px 40px rgba(0, 0, 0, 0.5));
}
</style>
"""

st.markdown(DARK_VISION_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
def _load_metrics():
    p = Path(sys_path) / "models" / "metrics.json"
    if p.exists():
        try:
            with open(p) as f:
                return json.load(f)
        except Exception:
            pass
    return None


def _model_status():
    return (Path(sys_path) / "models" / "gesture_model.joblib").exists() and \
           (Path(sys_path) / "models" / "label_names.json").exists()


def _dataset_counts():
    classes = get_classes()
    counts, total = {}, 0
    for cls in classes:
        cls_dir = Path(sys_path) / "dataset" / cls
        if cls_dir.exists():
            files = [f for f in cls_dir.iterdir()
                     if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp")]
            counts[cls] = len(files)
            total += len(files)
        else:
            counts[cls] = 0
    return counts, total


# ---------------------------------------------------------------------------
# HERO SVG SILHOUETTE (local asset, no external URL)
# ---------------------------------------------------------------------------
HERO_SVG = """
<svg viewBox="0 0 520 380" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="heroGlow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00D4FF" stop-opacity="0.25"/>
      <stop offset="50%" stop-color="#8B7CFF" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#080B12" stop-opacity="0.0"/>
    </linearGradient>
    <radialGradient id="lensGlow" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="rgba(0,212,255,0.55)"/>
      <stop offset="70%" stop-color="rgba(0,212,255,0.0)"/>
    </radialGradient>
  </defs>

  <!-- ambient glow behind the figure -->
  <circle cx="300" cy="150" r="200" fill="url(#heroGlow)"/>

  <!-- silhouette: shoulders / torso -->
  <path d="M 130 260 Q 130 220 170 200 L 210 200 Q 250 200 250 260 Z" fill="#0B101A"/>
  <path d="M 210 200 Q 250 200 250 260 L 290 260 Q 330 260 330 200 L 370 200 Q 410 200 410 260 Z" fill="#0B101A"/>
  <path d="M 170 200 Q 210 170 250 200" fill="none" stroke="rgba(0,212,255,0.12)" stroke-width="1"/>

  <!-- neck -->
  <path d="M 250 170 Q 250 145 250 130 Q 250 120 265 120 Q 280 120 280 135 Q 280 160 280 170 Z" fill="#0B101A"/>

  <!-- head -->
  <circle cx="270" cy="95" r="48" fill="#0B101A"/>
  <!-- face profile subtle contour -->
  <path d="M 230 90 Q 225 75 250 65 Q 275 60 290 85 Q 295 105 290 125" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="1"/>

  <!-- sunglasses band -->
  <path d="M 225 85 Q 250 82 290 86 Q 315 90 315 100 Q 315 108 295 110 Q 250 105 225 105 Z" fill="#05070C"/>
  <path d="M 228 88 Q 255 86 288 89 Q 312 93 312 101" fill="none" stroke="rgba(0,212,255,0.30)" stroke-width="2"/>

  <!-- cyan lens reflection (left lens) -->
  <ellipse cx="244" cy="93" rx="12" ry="7" fill="url(#lensGlow)" opacity="0.9"/>
  <!-- violet lens reflection (right lens) -->
  <ellipse cx="296" cy="93" rx="12" ry="7" fill="rgba(139,124,255,0.45)" opacity="0.85"/>

  <!-- hair top edge -->
  <path d="M 222 52 Q 270 42 318 52" fill="none" stroke="#030509" stroke-width="14" stroke-linecap="round"/>
</svg>
"""


# ---------------------------------------------------------------------------
# PAGE: HOME (Dark Vision dashboard)
# ---------------------------------------------------------------------------
def render_home():
    counts, total = _dataset_counts()
    model_ready = _model_status()
    metrics = _load_metrics()

    # Hero
    st.markdown(
        f"""
        <div class="hero">
          <div style="display:flex; gap:2rem; align-items:center;">
            <div class="hero-inner" style="flex:1;">
              <div class="hero-badge">
                <span class="dot"></span>
                AI SYSTEM &mdash; READY
              </div>
              <h1>SMART GLASSES AI</h1>
              <p class="slogan">&ldquo;SEE BEYOND WORDS.&rdquo;</p>
              <p class="desc">Breaking communication barriers through Artificial Intelligence.</p>
              <p class="support">An intelligent vision system that transforms French Sign Language (LSF) gestures into understandable text and spoken French.</p>
              <div class="start-btn-wrapper"></div>
            </div>
            <div class="hero-visual" style="flex:0 0 340px;">
              {HERO_SVG}
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # START RECOGNITION button
    if st.button("START RECOGNITION", key="home_start_recognition", type="secondary"):
        st.session_state.page = 'recognition'
        st.rerun()

    st.markdown('<div style="height:1rem;"></div>', unsafe_allow_html=True)

    # Stats row
    acc = metrics.get('accuracy') if metrics else None
    acc_display = f"{acc:.1%}" if acc is not None else "—"

    st.markdown(
        f"""
        <div class="stats-grid">
          <div class="glass-card stat-card">
            <p class="stat-value">{len(get_classes())}</p>
            <p class="stat-label">Gesture Classes</p>
          </div>
          <div class="glass-card stat-card">
            <p class="stat-value">{total}</p>
            <p class="stat-label">Dataset Images</p>
          </div>
          <div class="glass-card stat-card">
            <p class="stat-value">{acc_display}</p>
            <p class="stat-label">Model Accuracy</p>
          </div>
          <div class="glass-card stat-card">
            <p class="stat-value">{'Trained' if model_ready else 'Not trained'}</p>
            <p class="stat-label">Model Status</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Overview / capabilities columns
    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown(
            '<div class="glass-card">'
            '<div class="section-title"><span class="tick"></span>Project Overview</div>'
            '<p style="color:var(--text-secondary); line-height:1.6; margin:0.5rem 0;">'
            'Smart Glasses AI is a fully local, privacy-first vision system running entirely on '
            'Windows 11 with no physical hardware required. It uses MediaPipe hand landmarking and a '
            'scikit-learn classifier to recognize French Sign Language (LSF) gestures in real time '
            'through your webcam or uploaded images.</p>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="glass-card" style="margin-top:1rem;">'
            '<div class="section-title"><span class="tick"></span>Dataset Statistics</div>'
            + "".join(
                f'<p style="color:var(--text-secondary); margin:0.4rem 0; display:flex; justify-content:space-between;">'
                f'<span>{cls.title()}</span>'
                f'<span style="color:var(--cyan); font-weight:700;">{counts.get(cls, 0)} images</span>'
                f'</p>'
                for cls in get_classes()
            )
            + f'<p style="color:var(--text-secondary); margin:0.6rem 0 0 0; display:flex; justify-content:space-between; border-top:1px solid rgba(0,212,255,0.12); padding-top:0.6rem;">'
            f'<span style="font-weight:700; color:var(--text);">Total</span>'
            f'<span style="color:var(--cyan); font-weight:700;">{total} images</span>'
            f'</p>'
            '</div>',
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            '<div class="glass-card">'
            '<div class="section-title"><span class="tick"></span>AI System Status</div>'
            + (
                f'<p style="color:var(--text-secondary); margin:0.4rem 0;">'
                f'<span style="color:var(--cyan); font-weight:700;">&#9679;</span> Model artifacts: <b>loaded</b></p>'
                f'<p style="color:var(--text-secondary); margin:0.4rem 0;">'
                f'<span style="color:var(--cyan); font-weight:700;">&#9679;</span> Landmarker model: <b>present</b></p>'
                f'<p style="color:var(--text-secondary); margin:0.4rem 0;">'
                f'<span style="color:var(--cyan); font-weight:700;">&#9679;</span> Classes: <b>{", ".join(c.title() for c in get_classes())}</b></p>'
            ) if model_ready else
            '<p style="color:var(--text-secondary); margin:0.4rem 0;">'
            '<span style="color:#F56565; font-weight:700;">&#9679;</span> Model: <b>not trained yet</b> &mdash; '
            'collect images and run training to enable recognition.</p>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="glass-card" style="margin-top:1rem;">'
            '<div class="section-title"><span class="tick"></span>Main Capabilities</div>'
            '<ul class="cap-list">'
            '<li>Real-time hand-gesture recognition via webcam</li>'
            '<li>Image upload and file-based prediction</li>'
            '<li>Confidence thresholding with unknown-gesture rejection</li>'
            '<li>Text-to-speech translation of recognized signs</li>'
            '<li>Recognition history within the session</li>'
            '<li>Local model training and persistence</li>'
            '<li>FastAPI endpoint for future ESP32-CAM integration</li>'
            '</ul>'
            '</div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# PAGE: LIVE RECOGNITION (existing logic, unchanged)
# ---------------------------------------------------------------------------
def render_recognition():
    st.title("👓 Smart Glasses AI — Live Recognition")

    # Sidebar config
    st.sidebar.header("Config")
    classes = st.sidebar.multiselect("Classes", DEFAULT_CLASSES, default=DEFAULT_CLASSES)
    confidence_threshold = st.sidebar.slider("Confidence", 0.0, 1.0, CONFIDENCE_THRESHOLD)
    language = st.sidebar.selectbox("Language", ["French", "English"], index=0)

    # Main: Camera input
    st.markdown("### Camera")
    frame = st.camera_input("Webcam", key="live_cam")

    result = None
    if frame is not None:
        bytes_data = np.asarray(bytearray(frame.read()), dtype=np.uint8)
        img = cv2.imdecode(bytes_data, cv2.IMREAD_COLOR)
        result = predict(img, confidence_threshold=confidence_threshold)

    if result and result['recognized']:
        col1, col2 = st.columns(2)
        with col1:
            if result.get('annotated_image') is not None:
                st.image(cv2.cvtColor(result['annotated_image'], cv2.COLOR_BGR2RGB),
                         channels="RGB", width='stretch')
            else:
                st.image(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), channels="RGB", width='stretch')
        with col2:
            st.markdown(f"**Detected:** `{result['class']}`")
            st.markdown(f"**Translation:** {result['translation']}")
            st.markdown(f"**Confidence:** {result['confidence']:.1%}")
            if engine:
                engine.say(result['translation'])
                engine.runAndWait()
            st.session_state.recognition_history.append({
                'class': result['class'], 'confidence': result['confidence'],
                'translation': result['translation'],
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
            })
    elif result:
        st.warning("No gesture recognized — confidence below threshold or no hand detected.")
    else:
        st.info("Show your hand to the webcam above.")

    # Upload
    st.markdown("### Upload Image")
    upfile = st.file_uploader("Choose image", type=["png", "jpg", "jpeg", "bmp"], key="upload")
    if upfile is not None:
        bytes_data = np.asarray(bytearray(upfile.read()), dtype=np.uint8)
        img = cv2.imdecode(bytes_data, cv2.IMREAD_COLOR)
        st.image(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), channels="RGB", width='stretch')
        result = predict(img, confidence_threshold=confidence_threshold)
        if result and result['recognized']:
            st.success(f"✅ {result['class']} — {result['translation']} ({result['confidence']:.1%})")
            if engine:
                engine.say(result['translation']); engine.runAndWait()
            st.session_state.recognition_history.append({
                'class': result['class'], 'confidence': result['confidence'],
                'translation': result['translation'],
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
            })
        else:
            st.warning("❓ No recognized gesture.")

    # History
    st.markdown("### Recognition History")
    hist = st.session_state.recognition_history
    if hist:
        for entry in hist[-10:]:
            st.markdown(f"- **{entry['class']}** — {entry['translation']} ({entry['confidence']:.0%}) — {entry['timestamp']}")
    else:
        st.caption("No recognitions yet.")


# ---------------------------------------------------------------------------
# Sidebar navigation (single mechanism for the whole app)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        '<div style="padding: 1rem 0.5rem 1.5rem 0.5rem;">'
        '<div style="font-size:1.25rem; font-weight:800; letter-spacing:-0.5px; color:#FFFFFF;">👓 SMART GLASSES AI</div>'
        '<div style="font-size:0.7rem; color:var(--text-secondary); letter-spacing:1.2px; text-transform:uppercase; margin-top:0.25rem;">Dark Vision</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    page = st.radio(
        "Navigation",
        ["Home", "Live Recognition"],
        index=0 if st.session_state.page == 'home' else 1,
        key="nav_radio",
        label_visibility="collapsed",
    )
    if page == "Home" and st.session_state.page != 'home':
        st.session_state.page = 'home'
        st.rerun()
    elif page == "Live Recognition" and st.session_state.page != 'recognition':
        st.session_state.page = 'recognition'
        st.rerun()

# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------
if st.session_state.page == 'recognition':
    render_recognition()
else:
    render_home()
