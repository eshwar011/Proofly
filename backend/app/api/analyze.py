"""Document, Image, Identity & Academic Upload/Analysis API Routes."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, VerificationRecord
from app.schemas.schemas import DashboardStats, RecordDetail, RecordSummary
from app.services.analysis_engine import run_full_analysis
from app.services.file_storage import MIME_MAP, cleanup_expired_files, save_upload_file

router = APIRouter(tags=["Analysis"])


async def _process_single_file(
    upload: UploadFile,
    category: str,
    subtype: str,
    consent: bool,
    current_user: User,
    db: Session,
) -> VerificationRecord:
    if category == "identity" and not consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user consent is required before uploading or processing an identity proof.",
        )

    record_id, orig_name, stored_name, ext, size_bytes, sha256_hex, saved_path = await save_upload_file(upload)
    result = run_full_analysis(
        file_path=saved_path,
        record_id=record_id,
        ext=ext,
        file_category=category,
        file_subtype=subtype,
        original_filename=orig_name,
    )

    expires_at = None
    if current_user.auto_delete_days and current_user.auto_delete_days > 0:
        expires_at = datetime.now(timezone.utc) + timedelta(days=current_user.auto_delete_days)

    record = VerificationRecord(
        id=record_id,
        user_id=current_user.id,
        original_filename=orig_name,
        stored_filename=stored_name,
        file_category=category,
        file_subtype=subtype,
        mime_type=MIME_MAP.get(ext, "application/octet-stream"),
        file_extension=ext,
        file_size_bytes=size_bytes,
        sha256_hash=sha256_hex,
        artifact_filename=result["artifact_filename"],
        noise_artifact_filename=result["noise_artifact_filename"],
        verdict_color=result["verdict_color"],
        verdict_code=result["verdict_code"],
        verdict_label=result["verdict_label"],
        assessment=result["assessment"],
        explanation=result["explanation"],
        confidence_score=result["confidence_score"],
        ai_likelihood_score=result["ai_likelihood_score"],
        manipulation_risk_score=result["manipulation_risk_score"],
        verification_method=result["verification_method"],
        official_verification_status=result["official_verification_status"],
        is_demo_mode=result["is_demo_mode"],
        consent_recorded=consent,
        indicators=result["indicators"],
        breakdown=result["breakdown"],
        metadata_report=result["metadata_report"],
        extracted_fields=result["extracted_fields"],
        suspicious_regions=result["suspicious_regions"],
        recommendations=result["recommendations"],
        limitations=result["limitations"],
        ocr_summary=result["ocr_summary"],
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post("/api/analyze/upload", response_model=List[RecordDetail])
async def analyze_upload(
    files: List[UploadFile] = File(...),
    category: str = Form("document"),
    subtype: str = Form(""),
    consent: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="Please attach at least one file.")
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files can be analysed in a single batch.")

    allowed_cats = {"document", "image", "identity", "academic", "certificate"}
    cat_norm = category.lower().strip()
    if cat_norm not in allowed_cats:
        cat_norm = "document"

    results: List[RecordDetail] = []
    for f in files:
        rec = await _process_single_file(f, cat_norm, subtype.lower().strip(), consent, current_user, db)
        results.append(RecordDetail.model_validate(rec))
    return results


@router.post("/api/verify/identity", response_model=RecordDetail)
async def verify_identity(
    file: UploadFile = File(...),
    id_type: str = Form("aadhaar"),
    consent: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = await _process_single_file(file, "identity", id_type.lower().strip(), consent, current_user, db)
    return RecordDetail.model_validate(rec)


@router.post("/api/verify/academic", response_model=RecordDetail)
async def verify_academic(
    file: UploadFile = File(...),
    doc_subtype: str = Form("marks_card"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = await _process_single_file(file, "academic", doc_subtype.lower().strip(), True, current_user, db)
    return RecordDetail.model_validate(rec)


@router.get("/api/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cleanup_expired_files(db)
    records = (
        db.query(VerificationRecord)
        .filter(VerificationRecord.user_id == current_user.id)
        .order_by(VerificationRecord.created_at.desc())
        .all()
    )

    total = len(records)
    genuine = sum(1 for r in records if r.verdict_color == "GREEN")
    manipulated = sum(1 for r in records if r.verdict_color == "RED")
    suspicious = sum(1 for r in records if r.verdict_color == "YELLOW")
    unable = sum(1 for r in records if r.verdict_color == "GREY")
    ai_flagged = sum(1 for r in records if (r.ai_likelihood_score is not None and r.ai_likelihood_score >= 58))
    avg_conf = round(sum(r.confidence_score for r in records) / total, 1) if total > 0 else 0.0

    cat_counts = Counter(r.file_category for r in records)
    category_breakdown = [
        {"name": cat.title(), "key": cat, "count": cnt}
        for cat, cnt in cat_counts.items()
    ]

    verdict_breakdown = [
        {"name": "Consistent", "color": "#10B981", "count": genuine},
        {"name": "Suspicious", "color": "#F59E0B", "count": suspicious},
        {"name": "Flagged", "color": "#EF4444", "count": manipulated},
        {"name": "Unable", "color": "#94A3B8", "count": unable},
    ]

    # Build 7-day activity series
    today = datetime.now(timezone.utc).date()
    daily_trend = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_recs = [r for r in records if r.created_at and r.created_at.date() == day]
        daily_trend.append({
            "date": day.strftime("%b %d"),
            "total": len(day_recs),
            "genuine": sum(1 for r in day_recs if r.verdict_color == "GREEN"),
            "flagged": sum(1 for r in day_recs if r.verdict_color in ("RED", "YELLOW")),
        })

    return DashboardStats(
        total_analysed=total,
        genuine_count=genuine,
        manipulated_count=manipulated,
        suspicious_count=suspicious,
        unable_count=unable,
        ai_flagged_count=ai_flagged,
        average_confidence=avg_conf,
        category_breakdown=category_breakdown,
        verdict_breakdown=verdict_breakdown,
        daily_trend=daily_trend,
        recent_records=[RecordSummary.model_validate(r) for r in records[:6]],
    )
