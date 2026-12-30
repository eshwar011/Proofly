"""
Identity Proof Format, Checksum & Honest Verification Service.
Supports: Aadhaar, PAN, Driving Licence, Voter ID (EPIC), Passport, Other.

ETHICAL & LEGAL RULES:
- Never claims an identity document is officially verified just because it looks real.
- Masks sensitive ID numbers before returning/persisting display fields.
- Performs genuine mathematical validation where public standards exist:
  * Aadhaar: Verhoeff dihedral group D5 checksum algorithm
  * PAN: Official 10-character structure + 4th-char entity code decoding
  * Passport: ICAO Doc 9303 MRZ check-digit calculation
- Explicitly flags DEMO_MODE_LOCAL_ONLY when DigiLocker / authorised govt API keys are absent.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.core.security import mask_sensitive_value

settings = get_settings()

# --- Verhoeff checksum tables (UIDAI Aadhaar standard) ---
_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]

PAN_ENTITY_CODES = {
    "P": "Individual",
    "C": "Company",
    "H": "Hindu Undivided Family (HUF)",
    "A": "Association of Persons (AOP)",
    "B": "Body of Individuals (BOI)",
    "G": "Government Agency",
    "J": "Artificial Juridical Person",
    "L": "Local Authority",
    "F": "Firm / LLP",
    "T": "Trust",
}

INDIAN_STATE_CODES = {
    "AN", "AP", "AR", "AS", "BR", "CH", "CG", "DD", "DL", "DN", "GA", "GJ",
    "HP", "HR", "JH", "JK", "KA", "KL", "LA", "LD", "MH", "ML", "MN", "MP",
    "MZ", "NL", "OD", "OR", "PB", "PY", "RJ", "SK", "TN", "TR", "TS", "TG",
    "UK", "UP", "WB",
}


def verhoeff_valid(number_str: str) -> bool:
    if not number_str.isdigit() or len(number_str) != 12 or number_str[0] in ("0", "1"):
        return False
    c = 0
    for i, ch in enumerate(reversed(number_str)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def _mrz_char_value(ch: str) -> int:
    if ch.isdigit():
        return int(ch)
    if "A" <= ch <= "Z":
        return ord(ch) - ord("A") + 10
    return 0


def mrz_check_digit(field: str) -> str:
    weights = [7, 3, 1]
    total = sum(_mrz_char_value(c) * weights[i % 3] for i, c in enumerate(field))
    return str(total % 10)


def _extract_dob(text: str) -> Optional[str]:
    m = re.search(r"\b(\d{2}[/-]\d{2}[/-]\d{4})\b", text)
    return m.group(1) if m else None


def verify_identity_document(text: str, id_type: str) -> Dict[str, Any]:
    id_type = (id_type or "other").lower().strip()
    upper = (text or "").upper()
    indicators: List[Dict[str, str]] = []
    extracted: Dict[str, Any] = {"document_type": id_type.upper()}
    format_valid: Optional[bool] = None
    risk_points = 0

    dob = _extract_dob(text or "")
    if dob:
        extracted["dob_detected"] = dob

    if id_type == "aadhaar":
        matches = re.findall(r"\b(\d{4}[\s-]?\d{4}[\s-]?\d{4})\b", upper)
        # Filter out obvious phone/date patterns; prefer ones starting with 2-9
        candidates = [re.sub(r"[\s-]", "", m) for m in matches]
        valid_num = next((c for c in candidates if verhoeff_valid(c)), None)
        if valid_num:
            format_valid = True
            extracted["masked_id_number"] = mask_sensitive_value(valid_num, keep_last=4)
            extracted["verhoeff_checksum"] = "PASS"
            indicators.append({
                "severity": "pass",
                "title": "Aadhaar format & Verhoeff checksum valid",
                "detail": f"Detected masked identifier {extracted['masked_id_number']} passes UIDAI's Verhoeff check-digit algorithm.",
            })
        elif candidates:
            format_valid = False
            extracted["masked_id_number"] = mask_sensitive_value(candidates[0], keep_last=4)
            extracted["verhoeff_checksum"] = "FAIL"
            risk_points += 38
            indicators.append({
                "severity": "high",
                "title": "Aadhaar Verhoeff checksum failed",
                "detail": "The extracted 12-digit number fails the mathematical Verhoeff check digit used by genuine Aadhaar numbers. Possible OCR misread or fabricated number.",
            })
        else:
            indicators.append({
                "severity": "info",
                "title": "No 12-digit Aadhaar number extracted",
                "detail": "Ensure clear lighting/resolution and that Tesseract OCR is installed for image-based extraction.",
            })

    elif id_type == "pan":
        m = re.search(r"\b([A-Z]{5}\d{4}[A-Z])\b", upper)
        if m:
            pan = m.group(1)
            entity_char = pan[3]
            entity_label = PAN_ENTITY_CODES.get(entity_char)
            extracted["masked_id_number"] = mask_sensitive_value(pan, keep_last=3)
            if entity_label:
                format_valid = True
                extracted["entity_type"] = entity_label
                indicators.append({
                    "severity": "pass",
                    "title": f"Valid PAN structure ({entity_label})",
                    "detail": f"Masked PAN {extracted['masked_id_number']} matches Income Tax Department structural rules.",
                })
            else:
                format_valid = False
                risk_points += 32
                indicators.append({
                    "severity": "high",
                    "title": f"Invalid PAN entity code ('{entity_char}')",
                    "detail": "The 4th character of an Indian PAN must denote a recognised taxpayer entity category (P, C, H, F, A, T, B, L, J, G).",
                })
        else:
            indicators.append({
                "severity": "info",
                "title": "No PAN pattern extracted",
                "detail": "Could not locate a 10-character PAN identifier in the extracted text.",
            })

    elif id_type == "driving_licence":
        m = re.search(r"\b([A-Z]{2})[\s-]?(\d{2})[\s-]?((?:19|20)\d{2})[\s-]?(\d{7})\b", upper)
        if m:
            st = m.group(1)
            extracted["masked_id_number"] = f"{st}-{m.group(2)}-{m.group(3)}-XXX{m.group(4)[-4:]}"
            if st in INDIAN_STATE_CODES:
                format_valid = True
                extracted["issuing_state_code"] = st
                indicators.append({
                    "severity": "pass",
                    "title": "Valid Indian Driving Licence format",
                    "detail": f"State code '{st}' and issue year '{m.group(3)}' match Parivahan DL structure.",
                })
            else:
                format_valid = False
                risk_points += 25
                indicators.append({
                    "severity": "medium",
                    "title": f"Unrecognised state code '{st}'",
                    "detail": "The two-letter state prefix does not match standard Indian RTO state codes.",
                })
        else:
            indicators.append({
                "severity": "info",
                "title": "No standard DL number extracted",
                "detail": "Older state-specific DL formats vary; review manually or install OCR if scanning an image.",
            })

    elif id_type == "voter_id":
        m = re.search(r"\b([A-Z]{3}\d{7})\b", upper)
        if m:
            epic = m.group(1)
            format_valid = True
            extracted["masked_id_number"] = mask_sensitive_value(epic, keep_last=4)
            indicators.append({
                "severity": "pass",
                "title": "Valid Voter ID (EPIC) format",
                "detail": f"Masked EPIC {extracted['masked_id_number']} matches the 3-letter + 7-digit structure.",
            })
        else:
            indicators.append({
                "severity": "info",
                "title": "No EPIC number extracted",
                "detail": "Could not detect a standard 10-character Voter ID pattern.",
            })

    elif id_type == "passport":
        # Check MRZ line 2 (44 chars) or standard Indian passport number
        mrz_match = re.search(r"([A-Z0-9<]{9})(\d)([A-Z]{3})(\d{6})(\d)([MF<])(\d{6})(\d)", upper.replace(" ", ""))
        if mrz_match:
            doc_no, doc_cd, nat, dob_mrz, dob_cd, sex, exp_mrz, exp_cd = mrz_match.groups()
            cd_ok = (
                mrz_check_digit(doc_no) == doc_cd
                and mrz_check_digit(dob_mrz) == dob_cd
                and mrz_check_digit(exp_mrz) == exp_cd
            )
            extracted["masked_id_number"] = mask_sensitive_value(doc_no.replace("<", ""), keep_last=3)
            extracted["nationality"] = nat
            extracted["mrz_checksum"] = "PASS" if cd_ok else "FAIL"
            format_valid = cd_ok
            if cd_ok:
                indicators.append({
                    "severity": "pass",
                    "title": "ICAO 9303 MRZ check digits valid",
                    "detail": "Passport number, date of birth, and expiry MRZ check digits are mathematically consistent.",
                })
            else:
                risk_points += 40
                indicators.append({
                    "severity": "high",
                    "title": "Passport MRZ check-digit mismatch",
                    "detail": "One or more Machine Readable Zone check digits fail validation — a strong indicator of OCR error or document alteration.",
                })
        else:
            pnum = re.search(r"\b([A-PR-WYa-pr-wy][1-9]\d\s?\d{4}[1-9])\b", upper)
            if pnum:
                format_valid = True
                extracted["masked_id_number"] = mask_sensitive_value(pnum.group(1), keep_last=3)
                indicators.append({
                    "severity": "pass",
                    "title": "Standard Passport number format matched",
                    "detail": f"Masked number {extracted['masked_id_number']} matches passport structural format (no MRZ line detected).",
                })
            else:
                indicators.append({
                    "severity": "info",
                    "title": "No Passport MRZ or number extracted",
                    "detail": "Upload a sharp, glare-free scan showing the bottom MRZ lines for check-digit validation.",
                })
    else:
        indicators.append({
            "severity": "info",
            "title": "Generic identity document inspection",
            "detail": "Specific government format rules are not defined for 'Other'. Image and metadata forensics were applied.",
        })

    # Official government API availability — STRICTLY HONEST
    has_digilocker = bool(settings.DIGILOCKER_CLIENT_ID and settings.DIGILOCKER_CLIENT_SECRET)
    if has_digilocker:
        official_status = "UNAVAILABLE"
        official_note = (
            "DigiLocker client credentials are detected in .env, however live OAuth issuer consent "
            "flow requires user redirection to the official DigiLocker portal. Document is NOT yet officially verified."
        )
        is_demo = True
    else:
        official_status = "DEMO_MODE_LOCAL_ONLY" if id_type in ("aadhaar", "pan", "driving_licence", "voter_id", "passport") else "NOT_SUPPORTED"
        official_note = (
            "DEMO / LOCAL STRUCTURAL MODE: No authorised government verification API (e.g., DigiLocker / UIDAI / NSDL) "
            "is connected. Results reflect structural format, checksum, and forensics only — NOT official verification."
        )
        is_demo = True

    extracted["format_valid"] = format_valid
    extracted["official_api_status"] = official_status
    extracted["official_api_note"] = official_note

    return {
        "extracted_fields": extracted,
        "indicators": indicators,
        "risk_points": risk_points,
        "official_status": official_status,
        "is_demo_mode": is_demo,
        "official_note": official_note,
    }
