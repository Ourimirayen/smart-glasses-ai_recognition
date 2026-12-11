"""
FastAPI server for Smart Glasses API.

POST /predict — accepts image (multipart/form-data) and returns:
  {
    "class": "BONJOUR",
    "confidence": 0.92,
    "translation": "Hello"
  }

GET /health — returns 200 OK if server is running.
"""
import sys
from pathlib import Path

import numpy as np
import cv2

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import uvicorn

# Import ML core
sys_path = Path(__file__).resolve().parent
sys.path.insert(0, str(sys_path))

from ml_core import extract_features, predict
from config import CONFIDENCE_THRESHOLD

app = FastAPI(title="Smart Glasses API", version="1.0")


@app.get("/health")
async def health():
    return {"status": "OK"}


@app.post("/predict")
async def predict_image(file: UploadFile = File(...)):
    if file.content_type not in ["image/png", "image/jpeg", "image/jpg", "image/bmp"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    # Read image bytes
    content = await file.read()
    nparr = np.frombuffer(content, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Cannot decode image")

    result = predict(img, confidence_threshold=CONFIDENCE_THRESHOLD)
    return {
        "class": result['class'],
        "confidence": result['confidence'],
        "translation": result['translation']
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
