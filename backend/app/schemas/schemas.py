"""
Pydantic v2 Schemas for request/response validation across PROOFLY APIs.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# -------------------- Auth & User --------------------

class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    organization: str = Field(default="", max_length=160)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    organization: Optional[str] = Field(default=None, max_length=160)
    role_title: Optional[str] = Field(default=None, max_length=100)


class UserSettingsUpdate(BaseModel):
    theme: Optional[str] = Field(default=None, pattern="^(light|dark)$")
    auto_delete_days: Optional[int] = Field(default=None, ge=0, le=365)
    mask_sensitive_ids: Optional[bool] = None
    email_notifications: Optional[bool] = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    organization: str
    role_title: str
    theme: str
    auto_delete_days: int
    mask_sensitive_ids: bool
    email_notifications: bool
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# -------------------- Verification Records --------------------

class RecordSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    file_category: str
    file_subtype: str
    mime_type: str
    file_extension: str
    file_size_bytes: int
    sha256_hash: str
    verdict_color: str
    verdict_code: str
    verdict_label: str
    assessment: str
    explanation: str
    confidence_score: int
    ai_likelihood_score: Optional[float] = None
    manipulation_risk_score: Optional[float] = None
    verification_method: str
    official_verification_status: str
    is_demo_mode: bool
    indicators: List[Dict[str, Any]]
    file_deleted: bool
    created_at: datetime


class RecordDetail(RecordSummary):
    artifact_filename: str
    noise_artifact_filename: str
    consent_recorded: bool
    breakdown: List[Dict[str, Any]]
    metadata_report: Dict[str, Any]
    extracted_fields: Dict[str, Any]
    suspicious_regions: List[Dict[str, Any]]
    recommendations: List[str]
    limitations: List[str]
    ocr_summary: Dict[str, Any]
    expires_at: Optional[datetime] = None


class DashboardStats(BaseModel):
    total_analysed: int
    genuine_count: int
    manipulated_count: int
    suspicious_count: int
    unable_count: int
    ai_flagged_count: int
    average_confidence: float
    category_breakdown: List[Dict[str, Any]]
    verdict_breakdown: List[Dict[str, Any]]
    daily_trend: List[Dict[str, Any]]
    recent_records: List[RecordSummary]
