"""
Dataset collection UI for Smart Glasses AI.
Streamlit app for capturing/uploading/inspecting gesture images by class.
Run with: streamlit run dataset_ui.py
"""

import streamlit as st
import cv2
import numpy as np
from pathlib import Path

from config import DATASET_DIR, DEFAULT_CLASSES
import dataset_utils as dsu

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp")

st.set_page_config(page_title="Dataset Collection", page_icon="📸", layout="wide")


def render_sidebar():
    st.sidebar.title("Dataset Collection")
    classes = st.sidebar.multiselect(
        "Classes",
        DEFAULT_CLASSES,
        default=DEFAULT_CLASSES,
        help="Select which gesture classes to collect"
    )
    return classes


def _save_image(class_name: str, data: bytes) -> Path:
    """Save image bytes under dataset/<class>/<CLASS>_<n>.jpg and return the path."""
    class_dir = DATASET_DIR / class_name
    class_dir.mkdir(parents=True, exist_ok=True)
    img_count = len([f for f in class_dir.iterdir() if f.suffix.lower() in IMAGE_EXTS])
    new_path = class_dir / f"{class_name}_{img_count + 1}.jpg"
    if new_path.suffix.lower() == ".jpg":
        # Re-encode through OpenCV so uploads of any format become real JPEGs
        img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Could not decode the uploaded image.")
        if not cv2.imwrite(str(new_path), img):
            raise OSError(f"Failed to write image bytes to {new_path}")
    else:
        new_path.write_bytes(data)
    return new_path


def render_capture_page(classes):
    """Render the capture/upload page."""
    st.title("Collect Gesture Images")
    st.markdown("### Capture from webcam")

    if not classes:
        st.warning("No classes selected — pick at least one class in the sidebar.")
        return

    # Class selector is created BEFORE either branch uses it. (It previously
    # lived inside the left column, so the upload branch hit a NameError
    # whenever a file was uploaded before the selectbox ran.)
    class_name = st.selectbox("Class", classes, key="capture_class")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Capture image", type="primary", width='stretch'):
            try:
                cap = cv2.VideoCapture(0)
                if not cap.isOpened():
                    st.error("Could not open webcam")
                    cap.release()
                else:
                    ret, frame = cap.read()
                    cap.release()
                    if ret:
                        ok, buf = cv2.imencode(".jpg", frame)
                        if not ok:
                            st.error("Failed to encode captured frame")
                        else:
                            saved = _save_image(class_name, buf.tobytes())
                            st.success(f"Image saved: {saved.name} (webcam)")
                            st.rerun()
                    else:
                        st.error("Failed to capture image from webcam")
            except Exception as e:
                st.error(f"Webcam error: {e}")

    with col2:
        st.markdown("### Or upload image")
        upfile = st.file_uploader("Choose image", type=["png", "jpg", "jpeg", "bmp"], key="upload_file")
        if upfile is not None:
            try:
                saved = _save_image(class_name, upfile.getbuffer())
                st.success(f"Image saved: {saved.name} (upload)")
                st.rerun()
            except Exception as e:
                st.error(f"Upload failed: {e}")

    st.markdown("---")
    class_dir = DATASET_DIR / class_name
    count = len([f for f in class_dir.iterdir() if f.suffix.lower() in IMAGE_EXTS]) if class_dir.is_dir() else 0
    st.markdown(f"### Current class: **{class_name}** — {count} image(s) collected")


def render_inspect_page(classes):
    """Render the inspect samples page."""
    st.title("👁️ Inspect Dataset")

    dataset_dir = Path(DATASET_DIR)
    counts = {}

    for cls in classes:
        cdir = dataset_dir / cls
        if cdir.is_dir():
            files = sorted([f for f in cdir.iterdir() if f.suffix.lower() in IMAGE_EXTS])
            counts[cls] = len(files)
        else:
            counts[cls] = 0

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Images per class")
        for cls in classes:
            st.info(f"**{cls}**: {counts.get(cls, 0)} images")

    with col2:
        st.markdown("#### Total")
        st.info(f"**{sum(counts.values())}** images total")

    if st.button("Remove a class"):
        st.session_state.page = "Remove Class"
        st.rerun()


def render_remove_class(classes):
    """Render class removal page."""
    st.title("🗑️ Remove Class")
    cls = st.selectbox("Class to remove", classes, key="remove_class")
    if st.button("Remove", type="secondary"):
        dsu.remove_class(cls)
        st.success(f"Class {cls} removed")
        st.rerun()


def main():
    classes = render_sidebar()

    # Initialize dataset structure
    dsu.ensure_structure(classes)

    # Page navigation
    page = st.radio(
        "Navigation",
        ["Capture/Upload", "Inspect", "Remove Class"],
        index=0,
        key="dataset_nav"
    )

    if page == "Capture/Upload":
        render_capture_page(classes)
    elif page == "Inspect":
        render_inspect_page(classes)
    elif page == "Remove Class":
        render_remove_class(classes)


if __name__ == "__main__":
    main()