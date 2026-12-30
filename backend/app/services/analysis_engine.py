"""
PROOFLY Master Analysis Orchestrator (v2 — Deep Forensic Scoring).
Combines:
- Specimen / fictional / mock / template watermark & filename checks
- Metadata & authoring-tool provenance checks
- PDF/DOCX structural, table, font-diversity, and localized font-substitution checks
- PDF page-1 rendering (pypdfium2) -> REAL OpenCV ELA / Noise / FFT visual forensics
- Tesseract OCR fallback (when installed)
- Automatic content-type detection (auto-runs ID checksum & academic marks checks even on General Document!)
- Multi-factor weighted confidence scoring (never flatly returns 83% for different files!)
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from app.core.config import get_settings
from app.core.security import redact_sensitive_text
from app.services.academic_verifier import verify_academic_document
from app.services.doc_analyzer import analyze_docx_structure, analyze_pdf_structure, render_pdf_first_page
from app.services.id_verifier import verify_identity_document
from app.services.image_forensics import analyze_image_forensics
from app.services.metadata_service import extract_metadata
from app.services.ocr_service import extract_text_from_image, is_ocr_available
from app.services.text_ai_detector import analyze_text_authenticity

settings = get_settings()

STANDARD_LIMITATIONS = [
    "No automated forensic or AI-detection engine can guarantee 100% certainty. Results are probabilistic indicators, not legal proof.",
    "Messaging apps (WhatsApp, Telegram), scanners, and PDF compressors legitimately strip metadata and introduce recompression noise.",
    "Official authenticity of government IDs and university marks cards can ONLY be confirmed by the issuing authority or an authorised API.",
]

# Keywords indicating a non-genuine specimen / fictional / mock / sample document
SPECIMEN_PHRASES = [
    "fictional", "fictitious", "specimen", "sample only", "for demonstration",
    "for testing", "for educational", "dummy", "mock document", "not a valid",
    "not valid", "not real", "unofficial", "fake", "placeholder", "demo only",
    "do not use", "test sample", "example only", "void", "simulated",
]

NON_OFFICIAL_TOOLS = [
    "canva", "reportlab", "fpdf", "wkhtmltopdf", "weasyprint", "libreoffice",
    "microsoft word", "google docs", "wps", "photoshop", "gimp", "ilovepdf",
    "sejda", "smallpdf", "pdfescape", "pillow", "pypdf", "skia/pdf",
]


def _detect_specimen_markers(text: str, filename: str) -> Dict[str, Any]:
    lower_text = (text or "").lower()
    lower_name = (filename or "").lower().replace("_", " ").replace("-", " ")

    text_hits = [p for p in SPECIMEN_PHRASES if p in lower_text]
    name_hits = [p for p in SPECIMEN_PHRASES if p in lower_name]
    all_hits = sorted(set(text_hits + name_hits))

    if not all_hits:
        return {"found": False, "hits": [], "risk_points": 0, "indicators": []}

    # Strong flag if inside document text itself, medium-high if filename only
    is_in_text = bool(text_hits)
    risk = 55 if is_in_text else 34
    sev = "high" if is_in_text else "medium"
    where = "inside the document text" if is_in_text else "in the file name"
    detail_hits = ", ".join(f'"{h}"' for h in all_hits[:5])

    return {
        "found": True,
        "hits": all_hits,
        "risk_points": risk,
        "indicators": [{
            "severity": sev,
            "title": f"Specimen / fictional / sample indicator detected ({all_hits[0].title()})",
            "detail": (
                f"Detected non-official marker(s) {where}: {detail_hits}. "
                "Genuine government IDs and issued certificates do not contain fictional/sample/mock labels."
            ),
        }],
    }


def _auto_detect_id_type(text: str, filename: str) -> str:
    blob = f"{filename} {text}".lower()
    if "aadhaar" in blob or "aadhar" in blob or "uidai" in blob or "unique identification" in blob:
        return "aadhaar"
    if "income tax department" in blob or "permanent account number" in blob or re.search(r"\b[A-Z]{5}\d{4}[A-Z]\b", text or ""):
        return "pan"
    if "driving licence" in blob or "driving license" in blob or "parivahan" in blob:
        return "driving_licence"
    if "election commission" in blob or "elector's photo" in blob or "voter id" in blob or "epic" in blob:
        return "voter_id"
    if "passport" in blob and ("republic of india" in blob or "p<ind" in blob or "mrz" in blob):
        return "passport"
    return ""


def _auto_detect_academic(text: str, filename: str) -> bool:
    blob = f"{filename} {text}".lower()
    terms = ("marks card", "marksheet", "sgpa", "cgpa", "usn", "semester", "grand total", "result", "transcript", "grade sheet", "percentage")
    matches = sum(1 for t in terms if t in blob)
    return matches >= 2 or "marks" in filename.lower() or "result" in filename.lower()


def _check_authoring_tool_for_official_doc(meta_fields: Dict[str, Any], is_official_type: bool) -> List[Dict[str, str]]:
    if not is_official_type:
        return []
    blob = f"{meta_fields.get('creator', '')} {meta_fields.get('producer', '')} {meta_fields.get('exif_software', '')}".lower()
    hits = [t for t in NON_OFFICIAL_TOOLS if t in blob]
    if not hits:
        return []
    return [{
        "severity": "medium",
        "title": f"Non-official authoring tool on sensitive doc ({', '.join(hits[:3])})",
        "detail": (
            f"Metadata indicates this ID/academic file was created or exported with {', '.join(hits[:3])}. "
            "Verify directly with the issuing portal or authority rather than trusting visual appearance."
        ),
    }]


def run_full_analysis(
    file_path: Path,
    record_id: str,
    ext: str,
    file_category: str,
    file_subtype: str = "",
    original_filename: str = "",
) -> Dict[str, Any]:
    category = (file_category or "document").lower().strip()
    subtype = (file_subtype or "").lower().strip()
    display_name = original_filename or file_path.name

    all_indicators: List[Dict[str, str]] = []
    breakdown: List[Dict[str, Any]] = []
    extracted_fields: Dict[str, Any] = {}
    suspicious_regions: List[Dict[str, Any]] = []
    recommendations: List[str] = []
    ocr_summary: Dict[str, Any] = {"available": is_ocr_available(), "word_count": 0, "text_preview": ""}
    artifact_filename = ""
    noise_artifact_filename = ""

    extracted_text = ""
    table_text = ""
    total_risk = 0.0
    ai_likelihood_score = None
    official_status = "NOT_OFFICIALLY_VERIFIED"
    is_demo_mode = True
    analysis_completed = False
    is_scanned_like = False
    verified_positive_signals = 0
    methods_used: List[str] = []
    evidence_coverage = 0.0  # 0..1 reflects how much real data was actually inspectable

    # 1. Metadata inspection (all formats)
    meta = extract_metadata(file_path, ext)
    meta_fields = meta.get("fields", {})
    meta_risk = float(meta.get("risk_points", 0))
    total_risk += meta_risk * 0.72
    all_indicators.extend(meta.get("anomalies", []))
    methods_used.append("Metadata Inspection")
    rich_meta_keys = len([k for k, v in meta_fields.items() if v not in (None, "", 0, False)])
    if rich_meta_keys >= 4 and meta_risk < 10:
        verified_positive_signals += 1
    evidence_coverage += 0.22 if rich_meta_keys >= 3 else 0.10
    breakdown.append({
        "module": "Metadata & Provenance",
        "score": round(max(0, 100 - meta_risk * 1.25), 0),
        "status": "flag" if meta_risk >= 24 else ("warn" if meta_risk >= 10 else "pass"),
        "summary": f"Extracted {rich_meta_keys} populated metadata field(s); {len(meta.get('anomalies', []))} finding(s).",
    })

    # 2. Format-specific structural & visual analysis
    if ext in (".jpg", ".jpeg", ".png"):
        img_res = analyze_image_forensics(file_path, record_id)
        if img_res["success"]:
            analysis_completed = True
            evidence_coverage += 0.45
            methods_used.append("ELA / Noise / FFT Forensics")
            artifact_filename = img_res["artifact_filename"]
            noise_artifact_filename = img_res["noise_artifact_filename"]
            suspicious_regions = img_res["suspicious_regions"]
            manip_risk = float(img_res["manipulation_risk"] or 0)
            ai_likelihood_score = img_res["ai_hint_score"]
            total_risk += manip_risk * 0.78
            if manip_risk < 18:
                verified_positive_signals += 1
            all_indicators.extend(img_res["indicators"])
            meta_fields.update({f"forensics_{k}": v for k, v in img_res["metrics"].items()})
            breakdown.append({
                "module": "Image Forensics (ELA & Noise)",
                "score": round(max(0, 100 - manip_risk), 0),
                "status": "flag" if manip_risk >= 45 else ("warn" if manip_risk >= 24 else "pass"),
                "summary": f"ELA peak {img_res['metrics'].get('ela_peak_ratio', '—')}x; noise CV {img_res['metrics'].get('noise_cv', '—')}; {len(suspicious_regions)} zone(s).",
            })
            breakdown.append({
                "module": "Spectral / Synthetic Indicators",
                "score": round(max(0, 100 - (ai_likelihood_score or 0)), 0),
                "status": "flag" if (ai_likelihood_score or 0) >= 60 else ("warn" if (ai_likelihood_score or 0) >= 40 else "pass"),
                "summary": f"FFT HF energy ratio {img_res['metrics'].get('fft_hf_ratio', '—')}; sharpness {img_res['metrics'].get('sharpness_laplacian', '—')}.",
            })

        ocr_res = extract_text_from_image(file_path)
        ocr_summary = {
            "available": ocr_res["available"],
            "engine": ocr_res["engine"],
            "word_count": ocr_res["word_count"],
            "mean_confidence": ocr_res["mean_confidence"],
            "note": ocr_res["note"],
            "text_preview": redact_sensitive_text((ocr_res["text"] or "")[:600]),
        }
        if ocr_res["text"]:
            extracted_text = ocr_res["text"]
            evidence_coverage += 0.22
            methods_used.append("Tesseract OCR")

    elif ext == ".pdf":
        doc_res = analyze_pdf_structure(file_path)
        analysis_completed = doc_res["supported"]
        is_scanned_like = bool(doc_res.get("is_scanned_like", False))
        methods_used.append("PDF Structural & Font Analysis")
        doc_risk = float(doc_res.get("risk_points", 0))
        total_risk += doc_risk * 0.80
        all_indicators.extend(doc_res.get("indicators", []))
        extracted_text = doc_res.get("text", "")
        table_text = doc_res.get("table_text", "")
        stats = doc_res.get("stats", {})
        meta_fields["pdf_stats"] = stats

        if doc_res["supported"]:
            if not is_scanned_like and len(extracted_text.split()) >= 15:
                evidence_coverage += 0.34
                if doc_risk < 10:
                    verified_positive_signals += 1
            else:
                evidence_coverage += 0.12
            if stats.get("has_signature_field"):
                verified_positive_signals += 1
                evidence_coverage += 0.12

        breakdown.append({
            "module": "PDF Structure & Font Consistency",
            "score": round(max(0, 100 - doc_risk * 1.25), 0) if doc_res["supported"] else 0,
            "status": "info" if not doc_res["supported"] else ("flag" if doc_risk >= 24 else ("warn" if doc_risk >= 10 else "pass")),
            "summary": (
                f"{stats.get('page_count', 0)} page(s), {stats.get('unique_fonts', 0)} font(s), "
                f"{stats.get('word_count', 0)} words, {stats.get('annotations', 0)} annotation(s)."
                if doc_res["supported"] else "Encrypted or unreadable PDF."
            ),
        })

        # Render page 1 via pypdfium2 for visual forensics & optional OCR on scanned PDFs!
        if doc_res["supported"]:
            temp_page_png = settings.artifacts_path / f"{record_id}_p1_tmp.png"
            rendered = render_pdf_first_page(file_path, temp_page_png)
            if rendered and rendered.exists():
                vis_res = analyze_image_forensics(rendered, record_id)
                if vis_res["success"]:
                    artifact_filename = vis_res["artifact_filename"]
                    noise_artifact_filename = vis_res["noise_artifact_filename"]
                    suspicious_regions = vis_res["suspicious_regions"]
                    evidence_coverage += 0.18
                    methods_used.append("PDF Visual Render Forensics")
                    # Weight PDF render noise lightly (rendered PDFs are lossless PNG)
                    vis_risk = float(vis_res["manipulation_risk"] or 0) * 0.35
                    total_risk += vis_risk
                    meta_fields.update({f"page1_{k}": v for k, v in vis_res["metrics"].items()})
                    breakdown.append({
                        "module": "Page 1 Visual Inspection",
                        "score": round(max(0, 100 - vis_risk * 1.6), 0),
                        "status": "warn" if vis_risk >= 18 else "pass",
                        "summary": f"Rendered {vis_res['metrics'].get('resolution', '')}; noise CV {vis_res['metrics'].get('noise_cv', '—')}, sharpness {vis_res['metrics'].get('sharpness_laplacian', '—')}.",
                    })
                # Run OCR if PDF is scanned / has almost no selectable text
                if is_scanned_like or len(extracted_text.split()) < 10:
                    ocr_res = extract_text_from_image(rendered)
                    ocr_summary = {
                        "available": ocr_res["available"],
                        "engine": ocr_res["engine"],
                        "word_count": ocr_res["word_count"],
                        "mean_confidence": ocr_res["mean_confidence"],
                        "note": ocr_res["note"],
                        "text_preview": redact_sensitive_text((ocr_res["text"] or "")[:600]),
                    }
                    if ocr_res["text"]:
                        extracted_text = ocr_res["text"]
                        evidence_coverage += 0.20
                        methods_used.append("Tesseract OCR (PDF Page 1)")
                rendered.unlink(missing_ok=True)

        if extracted_text and not ocr_summary.get("text_preview"):
            ocr_summary = {
                "available": True,
                "engine": "Embedded PDF Text Layer",
                "word_count": len(extracted_text.split()),
                "mean_confidence": 100.0,
                "note": "Extracted directly from digital PDF text layer.",
                "text_preview": redact_sensitive_text(extracted_text[:600]),
            }

    elif ext == ".docx":
        doc_res = analyze_docx_structure(file_path)
        analysis_completed = doc_res["supported"]
        methods_used.append("DOCX XML & Font Analysis")
        doc_risk = float(doc_res.get("risk_points", 0))
        total_risk += doc_risk * 0.78
        all_indicators.extend(doc_res.get("indicators", []))
        extracted_text = doc_res.get("text", "")
        stats = doc_res.get("stats", {})
        meta_fields["docx_stats"] = stats
        if doc_res["supported"]:
            evidence_coverage += 0.36 if len(extracted_text.split()) >= 15 else 0.14
            if doc_risk < 10:
                verified_positive_signals += 1
        breakdown.append({
            "module": "DOCX Structure & Fonts",
            "score": round(max(0, 100 - doc_risk * 1.25), 0) if doc_res["supported"] else 0,
            "status": "flag" if doc_risk >= 20 else ("warn" if doc_risk >= 10 else "pass"),
            "summary": f"{stats.get('paragraph_count', 0)} paragraphs, {stats.get('table_count', 0)} tables, {stats.get('unique_fonts', 0)} explicit fonts.",
        })
        if extracted_text:
            ocr_summary = {
                "available": True,
                "engine": "DOCX XML Text Extraction",
                "word_count": len(extracted_text.split()),
                "mean_confidence": 100.0,
                "note": "Extracted directly from Word XML body and tables.",
                "text_preview": redact_sensitive_text(extracted_text[:600]),
            }
    elif ext == ".doc":
        analysis_completed = False
        breakdown.append({
            "module": "Legacy .DOC Structure",
            "score": 50,
            "status": "info",
            "summary": "Legacy binary Word format has limited forensic support. Convert to DOCX or PDF for deep checks.",
        })

    # 3. Specimen / Fictional / Sample / Dummy Marker Scan (ALL files & filenames!)
    spec_res = _detect_specimen_markers(extracted_text, display_name)
    if spec_res["found"]:
        total_risk += spec_res["risk_points"]
        all_indicators.extend(spec_res["indicators"])
        methods_used.append("Specimen/Sample Screening")
        breakdown.append({
            "module": "Specimen / Fictional Screening",
            "score": 15 if spec_res["risk_points"] >= 50 else 38,
            "status": "flag",
            "summary": f"Matched marker(s): {', '.join(spec_res['hits'][:3])}.",
        })

    # 4. Auto-detect sensitive document types even when uploaded under "General Document"
    auto_id_type = _auto_detect_id_type(extracted_text, display_name)
    auto_is_academic = _auto_detect_academic(extracted_text, display_name)
    effective_category = category
    effective_subtype = subtype

    if category == "document":
        if auto_id_type:
            effective_category = "identity"
            effective_subtype = auto_id_type
        elif auto_is_academic:
            effective_category = "academic"
            effective_subtype = "marks_card"

    # Check authoring software for official ID / academic docs
    author_flags = _check_authoring_tool_for_official_doc(
        meta_fields, effective_category in ("identity", "academic", "certificate")
    )
    if author_flags:
        total_risk += 22
        all_indicators.extend(author_flags)

    # 5. Statistical AI text detection (when sufficient prose exists)
    word_count = len(extracted_text.split())
    if word_count >= 35 and effective_category not in ("identity",):
        text_res = analyze_text_authenticity(extracted_text)
        if text_res["supported"]:
            evidence_coverage += 0.14
            methods_used.append("Statistical AI-Text Heuristics")
            ai_likelihood_score = text_res["ai_likelihood"]
            all_indicators.extend(text_res["indicators"])
            text_risk = max(0.0, (ai_likelihood_score - 32.0) * 0.65)
            total_risk += text_risk
            breakdown.append({
                "module": "AI-Generated Text Likelihood",
                "score": round(max(0, 100 - ai_likelihood_score), 0),
                "status": "flag" if ai_likelihood_score >= 65 else ("warn" if ai_likelihood_score >= 45 else "pass"),
                "summary": (
                    f"AI phrasing signal: {ai_likelihood_score:.0f}% "
                    f"(burstiness CV={text_res['metrics']['burstiness_cv']}, TTR={text_res['metrics']['lexical_diversity_ttr']})."
                ),
            })

    # 6. Domain-specific verification (runs for explicit OR auto-detected ID/academic files!)
    if effective_category == "identity":
        id_res = verify_identity_document(extracted_text, effective_subtype)
        extracted_fields = id_res["extracted_fields"]
        if category == "document" and auto_id_type:
            extracted_fields["auto_detected_as"] = f"Identity ({auto_id_type.upper()})"
        all_indicators.extend(id_res["indicators"])
        total_risk += float(id_res["risk_points"])
        official_status = id_res["official_status"]
        is_demo_mode = id_res["is_demo_mode"]
        methods_used.append("ID Format & Checksum Check")
        fmt_ok = extracted_fields.get("format_valid")
        if fmt_ok is True:
            verified_positive_signals += 1
            evidence_coverage += 0.18
        elif fmt_ok is False:
            evidence_coverage += 0.18
        breakdown.append({
            "module": "ID Format & Checksum",
            "score": 90 if fmt_ok is True else (20 if fmt_ok is False else 40),
            "status": "pass" if fmt_ok is True else ("flag" if fmt_ok is False else "info"),
            "summary": (
                f"Checksum valid for masked {extracted_fields.get('masked_id_number', 'ID')} (NOT officially verified)."
                if fmt_ok is True else (
                    "Format or mathematical checksum FAILED."
                    if fmt_ok is False else "Could not extract ID number for checksum verification."
                )
            ),
        })

    elif effective_category in ("academic", "certificate"):
        combined_academic_text = f"{extracted_text}\n{table_text}".strip()
        acad_res = verify_academic_document(combined_academic_text)
        extracted_fields = acad_res["extracted_fields"]
        if category == "document" and auto_is_academic:
            extracted_fields["auto_detected_as"] = "Academic Marks Card"
        all_indicators.extend(acad_res["indicators"])
        total_risk += float(acad_res["risk_points"])
        official_status = acad_res["official_status"]
        is_demo_mode = acad_res["is_demo_mode"]
        methods_used.append("Academic Marks & Arithmetic Check")
        arith = extracted_fields.get("arithmetic_check")
        subj_count = len(extracted_fields.get("subjects") or [])
        if arith == "MATCH":
            verified_positive_signals += 1
            evidence_coverage += 0.22
        elif arith == "MISMATCH":
            evidence_coverage += 0.22
        breakdown.append({
            "module": "Academic Marks Consistency",
            "score": 94 if arith == "MATCH" else (18 if arith == "MISMATCH" else 42),
            "status": "pass" if arith == "MATCH" else ("flag" if arith == "MISMATCH" else "info"),
            "summary": (
                f"{subj_count} subject(s) sum to {extracted_fields.get('computed_total')} = declared {extracted_fields.get('declared_total')}."
                if arith == "MATCH" else (
                    f"MISMATCH: {subj_count} subject(s) sum to {extracted_fields.get('computed_total')} vs declared {extracted_fields.get('declared_total')}."
                    if arith == "MISMATCH" else f"Only {subj_count} subject row(s) extracted — cannot confirm total arithmetic."
                )
            ),
        })

    # 7. Deterministic Multi-Factor Risk & Confidence Calculation (NO flat 83%!)
    manipulation_risk_score = round(max(0.0, min(98.0, total_risk)), 1)
    coverage_clamped = max(0.10, min(1.0, evidence_coverage))

    high_flags = sum(1 for ind in all_indicators if ind.get("severity") == "high")
    med_flags = sum(1 for ind in all_indicators if ind.get("severity") == "medium")
    low_flags = sum(1 for ind in all_indicators if ind.get("severity") == "low")

    # Domain data missing check: if an academic/ID upload yielded ZERO extractable text/fields, be honest!
    domain_empty = (
        effective_category in ("academic", "identity")
        and word_count < 12
        and not extracted_fields.get("masked_id_number")
        and not (extracted_fields.get("subjects") or [])
    )

    if not analysis_completed:
        verdict_color = "GREY"
        verdict_code = "UNABLE_TO_ANALYSE"
        verdict_label = "UNABLE TO ANALYSE"
        assessment = "File could not be parsed reliably for authenticity inspection."
        explanation = (
            "The uploaded file is encrypted, corrupted, or in a legacy format. "
            "Upload an unlocked PDF, modern DOCX, or crisp JPG/PNG image for forensic checks."
        )
        confidence_score = 26
    elif domain_empty and high_flags == 0 and med_flags == 0:
        verdict_color = "GREY"
        verdict_code = "INSUFFICIENT_EXTRACTABLE_DATA"
        verdict_label = "INSUFFICIENT TEXT TO VERIFY"
        assessment = "Image-only or unreadable document — key fields could not be extracted automatically."
        explanation = (
            f"PROOFLY inspected visual layers & metadata of {display_name}, but found too little selectable text "
            f"({word_count} words) to verify numbers, checksums, or marks. "
            "Upload a digital PDF or enable Tesseract OCR in backend/.env for scanned documents."
        )
        confidence_score = int(round(32 + coverage_clamped * 24))
    elif manipulation_risk_score >= 48 or high_flags >= 2 or (high_flags >= 1 and med_flags >= 1) or spec_res["found"] and spec_res["risk_points"] >= 50:
        verdict_color = "RED"
        verdict_code = "STRONG_INDICATORS"
        verdict_label = "STRONG INDICATORS OF MANIPULATION / SAMPLE"
        assessment = "Strong forensic, structural, or non-official markers indicate this file should NOT be trusted as genuine."
        explanation = (
            f"Detected {high_flags} high-severity and {med_flags} medium-severity indicator(s) "
            f"(composite risk {manipulation_risk_score:.0f}/100 across {len(methods_used)} checks). "
            "Do not accept without primary-source confirmation from the issuing authority."
        )
        confidence_score = int(round(max(64, min(95, 58 + manipulation_risk_score * 0.34 + high_flags * 3))))
    elif manipulation_risk_score >= 18 or high_flags == 1 or med_flags >= 1 or spec_res["found"] or (ai_likelihood_score is not None and ai_likelihood_score >= 56):
        verdict_color = "YELLOW"
        verdict_code = "SUSPICIOUS_INCONCLUSIVE"
        verdict_label = "SUSPICIOUS OR INCONCLUSIVE EVIDENCE"
        assessment = "Notable anomalies or limited verification evidence were found — treat with caution."
        explanation = (
            f"Found {high_flags} high, {med_flags} medium, and {low_flags} low-severity note(s) "
            f"(risk index {manipulation_risk_score:.0f}/100, evidence coverage {int(coverage_clamped * 100)}%). "
            "Manual cross-checking or official portal verification is strongly recommended."
        )
        confidence_score = int(round(max(44, min(82, 46 + coverage_clamped * 22 + min(14, med_flags * 4 + high_flags * 7)))))
    else:
        verdict_color = "GREEN"
        verdict_code = "NO_OBVIOUS_MANIPULATION"
        verdict_label = "NO OBVIOUS MANIPULATION DETECTED"
        assessment = "Local forensic checks found no obvious editing traces — still not officially verified."
        explanation = (
            f"Evaluated {len(methods_used)} module(s) with {int(coverage_clamped * 100)}% evidence coverage "
            f"and {verified_positive_signals} passed consistency signal(s) (risk index {manipulation_risk_score:.0f}/100). "
            "Note: automated checks cannot confirm official issuance."
        )
        # Differentiated earned confidence score tied to actual coverage, metadata richness, word depth & risk
        depth_bonus = min(6.0, word_count / 60.0) if word_count >= 20 else 0.0
        meta_bonus = min(5.0, rich_meta_keys * 0.6)
        raw_conf = 52.0 + (coverage_clamped * 24.0) + (verified_positive_signals * 3.5) + depth_bonus + meta_bonus - (manipulation_risk_score * 0.85) - (low_flags * 3.5)
        confidence_score = int(round(max(55, min(91, raw_conf))))

    # 8. Actionable recommendations
    if verdict_color == "RED":
        recommendations = [
            "Reject or hold this file pending primary-source verification from the issuing government/university portal.",
            "Review the highlighted high-severity evidence items and ELA/noise maps in the Detailed Report.",
            "Request the original digitally signed PDF directly from the issuer.",
        ]
    elif verdict_color == "YELLOW":
        recommendations = [
            "Ask for the original unedited digital file (avoid WhatsApp forwards or re-screenshots).",
            "Manually cross-check totals, dates, ID numbers, and font styling against an authentic template.",
            "Confirm issuance through DigiLocker, university portal, or the issuing authority.",
        ]
    elif verdict_color == "GREY":
        recommendations = [
            "Upload a digital PDF (with selectable text) or a higher-resolution JPG/PNG scan.",
            "Install Tesseract OCR and set TESSERACT_CMD in backend/.env to extract text from scanned marks cards and IDs.",
        ]
    else:
        recommendations = [
            "Local forensic checks are consistent; retain the SHA-256 hash below for audit integrity.",
            "For high-stakes KYC, admissions, or hiring, still confirm directly with the issuing authority.",
        ]

    return {
        "verdict_color": verdict_color,
        "verdict_code": verdict_code,
        "verdict_label": verdict_label,
        "assessment": assessment,
        "explanation": explanation,
        "confidence_score": confidence_score,
        "ai_likelihood_score": ai_likelihood_score,
        "manipulation_risk_score": manipulation_risk_score,
        "verification_method": " + ".join(methods_used) if methods_used else "Basic File Inspection",
        "official_verification_status": official_status,
        "is_demo_mode": is_demo_mode,
        "artifact_filename": artifact_filename,
        "noise_artifact_filename": noise_artifact_filename,
        "indicators": all_indicators,
        "breakdown": breakdown,
        "metadata_report": meta,
        "extracted_fields": extracted_fields,
        "suspicious_regions": suspicious_regions,
        "recommendations": recommendations,
        "limitations": STANDARD_LIMITATIONS,
        "ocr_summary": ocr_summary,
    }
