"""Verification History, File Previews, ELA Artifacts, Deletion & PDF Report Routes."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, VerificationRecord
from app.schemas.schemas import RecordDetail, RecordSummary
from app.services.file_storage import delete_record_files
from app.services.pdf_report import generate_pdf_report

settings = get_settings()
router = APIRouter(prefix="/api/history", tags=["History & Reports"])


def _get_owned_record(record_id: str, user: User, db: Session) -> VerificationRecord:
    rec = (
        db.query(VerificationRecord)
        .filter(VerificationRecord.id == record_id, VerificationRecord.user_id == user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification record not found.")
    return rec


@router.get("", response_model=List[RecordSummary])
def list_history(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    verdict: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(VerificationRecord).filter(VerificationRecord.user_id == current_user.id)
    if category and category != "all":
        q = q.filter(VerificationRecord.file_category == category.lower())
    if verdict and verdict != "all":
        q = q.filter(VerificationRecord.verdict_color == verdict.upper())
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        q = q.filter(VerificationRecord.original_filename.ilike(pattern))
    records = q.order_by(VerificationRecord.created_at.desc()).limit(200).all()
    return [RecordSummary.model_validate(r) for r in records]


@router.get("/{record_id}", response_model=RecordDetail)
def get_record_detail(
    record_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecordDetail.model_validate(_get_owned_record(record_id, current_user, db))


@router.get("/{record_id}/file")
def preview_original_file(
    record_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _get_owned_record(record_id, current_user, db)
    if rec.file_deleted:
        raise HTTPException(status_code=404, detail="Original file was deleted per user or retention policy.")
    path = (settings.uploads_path / Path(rec.stored_filename).name).resolve()
    if settings.uploads_path.resolve() not in path.parents or not path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found.")
    return FileResponse(path, media_type=rec.mime_type, filename=rec.original_filename)


@router.get("/{record_id}/artifact/{kind}")
def get_forensic_artifact(
    record_id: str,
    kind: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _get_owned_record(record_id, current_user, db)
    fname = rec.artifact_filename if kind == "ela" else (rec.noise_artifact_filename if kind == "noise" else "")
    if not fname:
        raise HTTPException(status_code=404, detail="Forensic heatmap artifact not available for this record.")
    path = (settings.artifacts_path / Path(fname).name).resolve()
    if settings.artifacts_path.resolve() not in path.parents or not path.exists():
        raise HTTPException(status_code=404, detail="Artifact file missing.")
    return FileResponse(path, media_type="image/png")


@router.get("/{record_id}/report.pdf")
def download_pdf_report(
    record_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _get_owned_record(record_id, current_user, db)
    pdf_bytes = generate_pdf_report(rec)
    safe_stem = Path(rec.original_filename).stem[:60].replace('"', "")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="PROOFLY_Report_{safe_stem}.pdf"'},
    )


@router.delete("/{record_id}")
def delete_record(
    record_id: str,
    delete_metadata: bool = Query(default=True, description="Delete DB record as well as stored file"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _get_owned_record(record_id, current_user, db)
    delete_record_files(rec.stored_filename, rec.artifact_filename, rec.noise_artifact_filename)
    if delete_metadata:
        db.delete(rec)
        db.commit()
        return {"message": "Verification record and uploaded file permanently deleted."}
    rec.file_deleted = True
    db.commit()
    return {"message": "Uploaded file deleted. Report summary retained."}
