"""
SQLAlchemy ORM Models for PROOFLY.
Uses standard SQLAlchemy types compatible with both SQLite and PostgreSQL.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    organization = Column(String(160), default="", nullable=False)
    role_title = Column(String(100), default="Individual Verifier", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # User preferences
    theme = Column(String(16), default="light", nullable=False)
    auto_delete_days = Column(Integer, default=30, nullable=False)  # 0 = keep until manual delete
    mask_sensitive_ids = Column(Boolean, default=True, nullable=False)
    email_notifications = Column(Boolean, default=False, nullable=False)

    records = relationship(
        "VerificationRecord",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(VerificationRecord.created_at)",
    )


class VerificationRecord(Base):
    __tablename__ = "verification_records"

    id = Column(String(36), primary_key=True, index=True)  # UUID string
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # File metadata
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_category = Column(String(40), nullable=False, index=True)
    # Categories: document | image | identity | academic | certificate
    file_subtype = Column(String(60), default="", nullable=False)  # e.g., aadhaar, pan, passport, marks_card
    mime_type = Column(String(120), nullable=False)
    file_extension = Column(String(20), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False, index=True)

    # Optional visual forensics artifact (e.g., ELA heatmap image)
    artifact_filename = Column(String(255), default="", nullable=False)
    noise_artifact_filename = Column(String(255), default="", nullable=False)

    # Core classification (exact spec: GREEN | RED | YELLOW | GREY)
    verdict_color = Column(String(10), nullable=False, index=True)
    verdict_code = Column(String(60), nullable=False)
    verdict_label = Column(String(120), nullable=False)
    assessment = Column(String(280), nullable=False)
    explanation = Column(Text, nullable=False)

    # Quantitative scores computed deterministically from analysis engine
    confidence_score = Column(Integer, nullable=False)  # 0..100
    ai_likelihood_score = Column(Float, nullable=True)  # 0..100 if supported, else None
    manipulation_risk_score = Column(Float, nullable=True)  # 0..100

    # Verification transparency
    verification_method = Column(String(160), nullable=False)
    official_verification_status = Column(String(60), default="NOT_OFFICIALLY_VERIFIED", nullable=False)
    # Values: NOT_OFFICIALLY_VERIFIED | DEMO_MODE_LOCAL_ONLY | UNAVAILABLE | NOT_SUPPORTED | OFFICIALLY_VERIFIED
    is_demo_mode = Column(Boolean, default=True, nullable=False)
    consent_recorded = Column(Boolean, default=False, nullable=False)

    # Structured evidence payloads (JSON)
    indicators = Column(JSON, default=list, nullable=False)
    breakdown = Column(JSON, default=list, nullable=False)
    metadata_report = Column(JSON, default=dict, nullable=False)
    extracted_fields = Column(JSON, default=dict, nullable=False)
    suspicious_regions = Column(JSON, default=list, nullable=False)
    recommendations = Column(JSON, default=list, nullable=False)
    limitations = Column(JSON, default=list, nullable=False)
    ocr_summary = Column(JSON, default=dict, nullable=False)

    # Lifecycle
    file_deleted = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="records")
