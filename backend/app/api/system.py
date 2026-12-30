"""System Health, Engine Capabilities & Honest Limitations API."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings
from app.services.ocr_service import is_ocr_available

settings = get_settings()
router = APIRouter(prefix="/api/system", tags=["System"])


@router.get("/health")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}


@router.get("/capabilities")
def capabilities():
    ocr_ok = is_ocr_available()
    digilocker_ok = bool(settings.DIGILOCKER_CLIENT_ID and settings.DIGILOCKER_CLIENT_SECRET)
    univ_ok = bool(settings.UNIVERSITY_VERIFY_API_URL and settings.UNIVERSITY_VERIFY_API_KEY)
    ai_ext_ok = bool(settings.HIVE_AI_API_KEY or (settings.SIGHTENGINE_API_USER and settings.SIGHTENGINE_API_SECRET))

    return {
        "database_backend": "PostgreSQL" if "postgresql" in settings.DATABASE_URL else "SQLite (PostgreSQL-ready)",
        "max_upload_mb": settings.MAX_UPLOAD_MB,
        "supported_formats": ["PDF", "DOC", "DOCX", "JPG", "JPEG", "PNG"],
        "engines": [
            {
                "name": "Metadata & Provenance Engine",
                "status": "active",
                "mode": "Local Forensic Engine",
                "detail": "EXIF, PNG chunks, C2PA tags, PDF revisions & timestamps, DOCX core.xml.",
            },
            {
                "name": "Image Forensics (ELA / Noise / FFT)",
                "status": "active",
                "mode": "Local OpenCV + Pillow",
                "detail": "Error Level Analysis heatmaps, spatial noise variance, 2D FFT spectral checks.",
            },
            {
                "name": "PDF & DOCX Structure Inspector",
                "status": "active",
                "mode": "Local pdfplumber / python-docx",
                "detail": "Font diversity, microscopic hidden text, overlays, and signature field detection.",
            },
            {
                "name": "Statistical AI-Text Detector",
                "status": "active",
                "mode": "Local NLP Heuristics",
                "detail": "Burstiness CV, lexical diversity, n-gram repetition, formulaic phrasing.",
            },
            {
                "name": "Tesseract OCR Engine",
                "status": "active" if ocr_ok else "demo",
                "mode": "Local Tesseract" if ocr_ok else "Not Installed (Optional)",
                "detail": (
                    "Active for scanned ID cards and marks card images."
                    if ocr_ok else "Install Tesseract OCR and set TESSERACT_CMD in backend/.env for image OCR."
                ),
            },
            {
                "name": "External AI Image Detector API",
                "status": "active" if ai_ext_ok else "demo",
                "mode": "Connected API" if ai_ext_ok else "Demo / Local Heuristics Only",
                "detail": "Configure HIVE_AI_API_KEY or SIGHTENGINE credentials in backend/.env for cloud pretrained models.",
            },
            {
                "name": "Government ID Verification (DigiLocker)",
                "status": "demo" if not digilocker_ok else "configured",
                "mode": "Demo / Local Structural Mode" if not digilocker_ok else "Credentials Configured",
                "detail": (
                    "Performs local Verhoeff/PAN/MRZ checksums only. Does NOT claim official government verification."
                    if not digilocker_ok else "Authorised OAuth flow required per citizen consent."
                ),
            },
            {
                "name": "University Marks Verification API",
                "status": "demo" if not univ_ok else "configured",
                "mode": "Demo / Local Arithmetic Check" if not univ_ok else "Credentials Configured",
                "detail": (
                    "Checks subject sum vs total & PDF fonts locally. Configure UNIVERSITY_VERIFY_API_URL to integrate official records."
                ),
            },
        ],
        "limitations": [
            "Automated analysis provides probabilistic indicators, not absolute legal certainty.",
            "Screenshots, social media compression, and PDF optimizers can legitimately strip EXIF/metadata or add noise.",
            "Identity proofs and academic marks cards are never marked 'Officially Verified' without issuer API confirmation.",
        ],
    }
