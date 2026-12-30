"""
Academic Marks Card & Certificate Verification Service.
Extracts:
- Student name, USN / registration number, institution name, semester
- Subject rows with numeric marks & grades
- Declared total marks vs. ACTUAL arithmetic sum of subject marks!
Flags mismatches, unrealistic marks (> max), missing identifiers, and clearly reports
official university verification API availability.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.core.config import get_settings

settings = get_settings()


def _find_first(patterns: List[str], text: str) -> str:
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE | re.MULTILINE)
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()[:120]
    return ""


def _parse_subjects(text: str) -> List[Dict[str, Any]]:
    """Heuristic line parser for academic subject code/name + marks + optional grade."""
    subjects: List[Dict[str, Any]] = []
    # Matches patterns like: "21CS41 Data Structures 84 A+" or "Mathematics - 78 / 100"
    line_re = re.compile(
        r"^\s*(?:(\d{0,2}[A-Z]{2,5}\s?\d{2,4}[A-Z]?)\s+)?([A-Za-z][A-Za-z &()/\-]{3,42}?)\s+"
        r"(\d{1,3})(?:\s*/\s*(\d{2,3}))?(?:\s+([OABCDEFSP][+-]?|PASS|FAIL))?\s*$",
        re.IGNORECASE,
    )
    skip_words = {
        "total", "grand total", "maximum", "max marks", "percentage", "sgpa", "cgpa",
        "result", "date", "page", "semester", "usn", "roll", "registration", "student name",
    }
    for line in (text or "").splitlines():
        clean = line.strip()
        if len(clean) < 6 or len(clean) > 120 or ":" in clean:
            continue
        m = line_re.match(clean)
        if not m:
            continue
        code, name, marks_str, max_str, grade = m.groups()
        name_clean = re.sub(r"[-:|]+$", "", name).strip()
        if name_clean.lower() in skip_words or any(sw in name_clean.lower() for sw in ("grand total", "semester", "obtained", "student")):
            continue
        marks = int(marks_str)
        max_m = int(max_str) if max_str else 100
        if marks < 0 or marks > 200 or max_m < 20 or max_m > 200:
            continue
        subjects.append({
            "code": (code or "").strip(),
            "subject": name_clean,
            "marks": marks,
            "max_marks": max_m,
            "grade": (grade or "").upper(),
        })
        if len(subjects) >= 20:
            break
    return subjects


def verify_academic_document(text: str) -> Dict[str, Any]:
    raw_text = text or ""
    indicators: List[Dict[str, str]] = []
    risk_points = 0

    student_name = _find_first(
        [
            r"(?:student\s*name|name\s*of\s*(?:the\s*)?(?:student|candidate)|candidate\s*name)\s*[:\-]\s*([A-Za-z .]{3,60})",
        ],
        raw_text,
    )
    usn = _find_first(
        [
            r"(?:usn|university\s*seat\s*no|reg(?:istration)?\.?\s*(?:no|number)|roll\s*(?:no|number)|enrollment\s*no)\s*[:\-#]?\s*([A-Z0-9/\-]{5,24})",
            r"\b([1-4][A-Z]{2}\d{2}[A-Z]{2}\d{3})\b",  # VTU-style USN pattern
        ],
        raw_text,
    )
    institution = _find_first(
        [
            r"([A-Za-z0-9 &.,()'-]{4,80}(?:university|institute\s+of\s+technology|college\s+of|board\s+of\s+(?:secondary|intermediate|technical|higher)))",
        ],
        raw_text,
    )
    semester = _find_first(
        [
            r"(?:semester|sem)\s*[:\-]?\s*([IVX1-8]{1,4}(?:st|nd|rd|th)?)",
            r"\b([1-8](?:st|nd|rd|th)\s+semester)\b",
        ],
        raw_text,
    )
    sgpa = _find_first([r"\bSGPA\s*[:\-]?\s*(\d{1,2}\.\d{1,2})"], raw_text)
    cgpa = _find_first([r"\bCGPA\s*[:\-]?\s*(\d{1,2}\.\d{1,2})"], raw_text)

    total_match = re.search(
        r"(?:grand\s*total|total\s*marks(?:\s*obtained)?|total)\s*[:\-]?\s*(\d{2,4})(?:\s*/\s*(\d{2,4}))?",
        raw_text,
        re.IGNORECASE,
    )
    declared_total: Optional[int] = int(total_match.group(1)) if total_match else None
    declared_max: Optional[int] = int(total_match.group(2)) if (total_match and total_match.group(2)) else None

    subjects = _parse_subjects(raw_text)
    computed_total = sum(s["marks"] for s in subjects) if subjects else None

    arithmetic_status = "NOT_ENOUGH_DATA"
    if subjects and declared_total is not None:
        if computed_total == declared_total:
            arithmetic_status = "MATCH"
            indicators.append({
                "severity": "pass",
                "title": "Subject marks sum matches declared total",
                "detail": f"Sum of {len(subjects)} extracted subject marks ({computed_total}) exactly matches declared total ({declared_total}).",
            })
        else:
            arithmetic_status = "MISMATCH"
            risk_points += 42
            indicators.append({
                "severity": "high",
                "title": "Arithmetic mismatch in marks total",
                "detail": (
                    f"Extracted subject marks sum to {computed_total}, while the declared total reads {declared_total} "
                    f"(difference: {declared_total - computed_total:+d}). This is a strong sign of possible alteration or OCR misread."
                ),
            })

    # Check impossible individual scores
    over_max = [s for s in subjects if s["marks"] > s["max_marks"]]
    if over_max:
        risk_points += 35
        indicators.append({
            "severity": "high",
            "title": f"Impossible marks detected ({len(over_max)} subject(s))",
            "detail": f"Subject '{over_max[0]['subject']}' lists {over_max[0]['marks']} out of max {over_max[0]['max_marks']}.",
        })

    if sgpa:
        try:
            sg = float(sgpa)
            if sg > 10.0 or sg < 0:
                risk_points += 30
                indicators.append({
                    "severity": "high",
                    "title": f"Out-of-range SGPA ({sgpa})",
                    "detail": "SGPA exceeds standard 10.0 grading scale.",
                })
        except ValueError:
            pass

    if not student_name and not usn and not subjects:
        indicators.append({
            "severity": "info",
            "title": "Limited structured academic text extracted",
            "detail": "If this is a scanned marks card image, install Tesseract OCR for automatic field extraction and total-marks cross-checking.",
        })

    has_univ_api = bool(settings.UNIVERSITY_VERIFY_API_URL and settings.UNIVERSITY_VERIFY_API_KEY)
    official_status = "UNAVAILABLE" if has_univ_api else "DEMO_MODE_LOCAL_ONLY"
    official_note = (
        "Authorised university verification API is not connected in this local environment. "
        "No record has been confirmed against an official registrar database."
    )

    return {
        "extracted_fields": {
            "student_name": student_name or "Not detected",
            "usn_or_reg_no": usn or "Not detected",
            "institution": institution or "Not detected",
            "semester": semester or "Not detected",
            "sgpa": sgpa or "Not detected",
            "cgpa": cgpa or "Not detected",
            "declared_total": declared_total,
            "declared_max": declared_max,
            "computed_total": computed_total,
            "arithmetic_check": arithmetic_status,
            "subjects": subjects,
            "official_api_status": official_status,
            "official_api_note": official_note,
        },
        "indicators": indicators,
        "risk_points": min(risk_points, 75),
        "official_status": official_status,
        "is_demo_mode": True,
        "official_note": official_note,
    }
