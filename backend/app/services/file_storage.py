"""
Secure File Storage & Validation Service.
- Validates extensions AND binary magic bytes (protects against disguised executables).
- Generates UUID stored filenames (prevents path traversal).
- Computes SHA-256 digest for integrity tracking.
- Supports safe deletion and expired-file auto-cleanup.
"""
from __future__ import annotations

import hashlib
import re
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings

settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".jpg", ".jpeg", ".png"}

MIME_MAP = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


def sanitize_display_filename(filename: str) -> str:
    name = Path(filename or "uploaded_file").name
    name = re.sub(r"[^\w\s.\-()]", "_", name).strip()
    return name[:180] or "uploaded_file"


def validate_magic_bytes(ext: str, header: bytes, full_path: Path) -> bool:
    """Verify file signature matches declared extension to block malicious uploads."""
    if ext == ".pdf":
        return header.startswith(b"%PDF-")
    if ext in (".jpg", ".jpeg"):
        return header.startswith(b"\xff\xd8\xff")
    if ext == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if ext == ".docx":
        # DOCX is a ZIP container with word/document.xml
        if not header.startswith(b"PK\x03\x04"):
            return False
        try:
            with zipfile.ZipFile(full_path, "r") as zf:
                names = zf.namelist()
                return any(n.startswith("word/") for n in names)
        except zipfile.BadZipFile:
            return False
    if ext == ".doc":
        # Legacy OLE Compound Document signature
        return header.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1") or header.startswith(b"PK\x03\x04")
    return False


async def save_upload_file(upload: UploadFile) -> Tuple[str, str, str, str, int, str, Path]:
    """
    Persist an uploaded file safely and return:
    (record_id, original_filename, stored_filename, ext, size_bytes, sha256_hex, saved_path)
    """
    settings.ensure_storage_dirs()
    original_name = sanitize_display_filename(upload.filename or "document")
    ext = Path(original_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext or 'unknown'}'. Allowed: PDF, DOC, DOCX, JPG, JPEG, PNG.",
        )

    record_id = str(uuid.uuid4())
    stored_filename = f"{record_id}{ext}"
    saved_path = (settings.uploads_path / stored_filename).resolve()

    # Path traversal safeguard
    if settings.uploads_path.resolve() not in saved_path.parents:
        raise HTTPException(status_code=400, detail="Invalid storage path.")

    sha256 = hashlib.sha256()
    total_bytes = 0
    header = b""

    try:
        with open(saved_path, "wb") as out:
            while chunk := await upload.read(1024 * 1024):
                total_bytes += len(chunk)
                if total_bytes > settings.max_upload_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
                    )
                if len(header) < 16:
                    header += chunk[: 16 - len(header)]
                sha256.update(chunk)
                out.write(chunk)
    except HTTPException:
        saved_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Failed to store uploaded file securely.") from exc

    if total_bytes == 0:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if not validate_magic_bytes(ext, header, saved_path):
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File content signature does not match extension '{ext}'. Upload rejected for security.",
        )

    mime_type = MIME_MAP.get(ext, upload.content_type or "application/octet-stream")
    return record_id, original_name, stored_filename, ext, total_bytes, sha256.hexdigest(), saved_path


def delete_record_files(stored_filename: str, artifact_filename: str = "", noise_filename: str = "") -> None:
    """Securely remove stored upload and derived forensics artifacts."""
    for folder, fname in (
        (settings.uploads_path, stored_filename),
        (settings.artifacts_path, artifact_filename),
        (settings.artifacts_path, noise_filename),
    ):
        if fname:
            target = (folder / Path(fname).name).resolve()
            if folder.resolve() in target.parents and target.exists():
                target.unlink(missing_ok=True)


def cleanup_expired_files(db: Session) -> int:
    """Delete stored files whose retention window has expired."""
    from app.models.models import VerificationRecord

    now = datetime.now(timezone.utc)
    expired = (
        db.query(VerificationRecord)
        .filter(
            VerificationRecord.file_deleted.is_(False),
            VerificationRecord.expires_at.isnot(None),
            VerificationRecord.expires_at <= now,
        )
        .all()
    )
    cleaned = 0
    for rec in expired:
        delete_record_files(rec.stored_filename, rec.artifact_filename, rec.noise_artifact_filename)
        rec.file_deleted = True
        cleaned += 1
    if cleaned:
        db.commit()
    return cleaned
