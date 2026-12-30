"""
OCR Service using Tesseract (pytesseract) with honest availability detection.
If Tesseract is not installed on the local machine, gracefully reports availability=False
so the rest of the pipeline keeps running cleanly without crashing.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict

import cv2
import numpy as np
from PIL import Image

from app.core.config import get_settings

settings = get_settings()

try:
    import pytesseract

    if settings.TESSERACT_CMD and Path(settings.TESSERACT_CMD).exists():
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
    _TESS_AVAILABLE = bool(
        (settings.TESSERACT_CMD and Path(settings.TESSERACT_CMD).exists())
        or shutil.which("tesseract")
    )
except Exception:
    pytesseract = None
    _TESS_AVAILABLE = False


def is_ocr_available() -> bool:
    return _TESS_AVAILABLE and pytesseract is not None


def _preprocess_for_ocr(image_path: Path) -> Image.Image:
    """Apply gentle grayscale + adaptive contrast enhancement for sharper OCR."""
    img = cv2.imread(str(image_path))
    if img is None:
        return Image.open(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Upscale small scans so characters remain crisp
    h, w = gray.shape[:2]
    if max(h, w) < 1200:
        scale = 1200 / max(h, w)
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    denoised = cv2.bilateralFilter(gray, 7, 50, 50)
    return Image.fromarray(denoised)


def extract_text_from_image(image_path: Path) -> Dict[str, Any]:
    if not is_ocr_available():
        return {
            "available": False,
            "engine": "unavailable",
            "text": "",
            "word_count": 0,
            "mean_confidence": None,
            "note": (
                "Tesseract OCR binary is not installed on this machine. Install Tesseract "
                "(instructions in README.md) and set TESSERACT_CMD in backend/.env to enable live OCR on images."
            ),
        }

    try:
        pil_img = _preprocess_for_ocr(image_path)
        data = pytesseract.image_to_data(pil_img, output_type=pytesseract.Output.DICT)
        words = []
        confs = []
        for word, conf in zip(data.get("text", []), data.get("conf", [])):
            w = (word or "").strip()
            if w:
                words.append(w)
                try:
                    c = float(conf)
                    if c >= 0:
                        confs.append(c)
                except ValueError:
                    pass
        full_text = pytesseract.image_to_string(pil_img).strip()
        mean_conf = round(float(np.mean(confs)), 1) if confs else None
        return {
            "available": True,
            "engine": "Tesseract OCR",
            "text": full_text,
            "word_count": len(words),
            "mean_confidence": mean_conf,
            "note": f"Extracted {len(words)} words via Tesseract OCR.",
        }
    except Exception as exc:
        return {
            "available": False,
            "engine": "error",
            "text": "",
            "word_count": 0,
            "mean_confidence": None,
            "note": f"OCR encountered an error: {exc}",
        }
