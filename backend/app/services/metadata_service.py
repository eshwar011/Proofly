"""
Metadata Extraction & Anomaly Detection Service.
Extracts real metadata from:
- Images (EXIF tags, camera make/model, software, timestamps, dimensions, ICC/color mode)
- PDFs (Author, Creator, Producer, CreationDate, ModDate, incremental revision markers)
- DOCX (core.xml author, lastModifiedBy, created/modified, revision count, generator app)
Flags concrete anomalies (editing software traces, AI generator tags, date inversions, stripped metadata).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import ExifTags, Image
from pypdf import PdfReader

EDITING_SOFTWARE_KEYWORDS = [
    "photoshop", "gimp", "canva", "affinity", "pixlr", "photopea",
    "illustrator", "inkscape", "coreldraw", "paint.net", "snapseed",
    "picsart", "lightroom", "facetune", "meitu", "sejda", "ilovepdf",
    "smallpdf", "pdfescape", "foxit pdf editor", "nitro", "wps pdf",
    "libreoffice draw", "inkscape", "fotor", "adobe acrobat",
]

AI_GENERATOR_KEYWORDS = [
    "midjourney", "dall-e", "dalle", "stable diffusion", "stablediffusion",
    "comfyui", "automatic1111", "invokeai", "firefly", "ideogram",
    "flux", "leonardo.ai", "runway", "novelai", "sdxl", "bing image creator",
    "chatgpt", "openai", "imagen", "gemini", "grok", "adobe generative",
]


def _parse_pdf_date(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    m = re.search(r"(\d{4})(\d{2})(\d{2})(\d{2})?(\d{2})?(\d{2})?", str(raw))
    if not m:
        return None
    try:
        vals = [int(m.group(i)) if m.group(i) else (1 if i in (2, 3) else 0) for i in range(1, 7)]
        return datetime(*vals)
    except ValueError:
        return None


def _check_keywords(text: str, keywords: List[str]) -> List[str]:
    lowered = text.lower()
    return [kw for kw in keywords if kw in lowered]


def extract_image_metadata(path: Path) -> Dict[str, Any]:
    fields: Dict[str, Any] = {}
    anomalies: List[Dict[str, str]] = []
    risk_points = 0

    try:
        with Image.open(path) as img:
            fields["format"] = img.format or "Unknown"
            fields["dimensions"] = f"{img.width} x {img.height} px"
            fields["color_mode"] = img.mode
            fields["has_exif"] = False

            # Check PNG text chunks (Stable Diffusion / ComfyUI / Midjourney often embed prompts/params)
            info_text_blob = ""
            if hasattr(img, "info") and isinstance(img.info, dict):
                interesting_keys = [
                    "Software", "parameters", "prompt", "workflow",
                    "Description", "Comment", "Author", "Source", "Creator",
                ]
                for k in interesting_keys:
                    if k in img.info and img.info[k]:
                        val = str(img.info[k])[:300]
                        fields[f"info_{k.lower()}"] = val
                        info_text_blob += " " + val
                if "parameters" in img.info or "workflow" in img.info:
                    anomalies.append({
                        "severity": "high",
                        "title": "AI generation parameter chunk detected",
                        "detail": "Embedded image metadata contains 'parameters' or 'workflow' tags commonly written by Stable Diffusion / ComfyUI pipelines.",
                    })
                    risk_points += 45

            exif_data = img.getexif()
            exif_readable: Dict[str, str] = {}
            if exif_data and len(exif_data) > 0:
                fields["has_exif"] = True
                for tag_id, value in exif_data.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    val_str = str(value)[:200]
                    exif_readable[tag_name] = val_str
                    info_text_blob += " " + val_str

                for key in ("Make", "Model", "Software", "DateTime", "DateTimeOriginal", "Artist"):
                    if key in exif_readable:
                        fields[f"exif_{key.lower()}"] = exif_readable[key]

                fields["exif_tag_count"] = len(exif_readable)
            else:
                fields["exif_tag_count"] = 0
                anomalies.append({
                    "severity": "info",
                    "title": "No EXIF camera metadata present",
                    "detail": "Original camera captures usually retain EXIF headers. Messaging apps, screenshots, web downloads, and AI generators commonly strip them.",
                })
                risk_points += 8

            ai_hits = _check_keywords(info_text_blob, AI_GENERATOR_KEYWORDS)
            if ai_hits:
                anomalies.append({
                    "severity": "high",
                    "title": f"AI generator signature in metadata ({', '.join(set(ai_hits))})",
                    "detail": "Image metadata directly references a known generative AI platform.",
                })
                risk_points += 50

            edit_hits = _check_keywords(info_text_blob, EDITING_SOFTWARE_KEYWORDS)
            if edit_hits:
                anomalies.append({
                    "severity": "medium",
                    "title": f"Image editing software trace ({', '.join(set(edit_hits))})",
                    "detail": "Metadata indicates the image was processed or re-exported through a graphic editing application.",
                })
                risk_points += 24

            # Check raw header bytes for XMP/Photoshop markers (even when EXIF is stripped)
            raw_sample = path.read_bytes()[:262144].decode("latin-1", errors="ignore").lower()
            for marker in ("c2pa", "jumb", "trainedalgorithmicmedia", "digitalSourceType"):
                if marker.lower() in raw_sample:
                    fields["c2pa_or_provenance_marker"] = marker
                    if marker == "trainedalgorithmicmedia":
                        anomalies.append({
                            "severity": "high",
                            "title": "C2PA 'trainedAlgorithmicMedia' provenance flag",
                            "detail": "Embedded Content Credentials explicitly declare this image as AI-generated.",
                        })
                        risk_points += 55

            if img.width < 200 or img.height < 200:
                anomalies.append({
                    "severity": "low",
                    "title": "Low resolution image",
                    "detail": "Small image dimensions limit forensic ELA, OCR, and texture analysis reliability.",
                })
                risk_points += 5

    except Exception as exc:
        anomalies.append({
            "severity": "medium",
            "title": "Metadata parsing error",
            "detail": f"Could not inspect full image metadata: {exc}",
        })

    return {"fields": fields, "anomalies": anomalies, "risk_points": min(risk_points, 75)}


def extract_pdf_metadata(path: Path) -> Dict[str, Any]:
    fields: Dict[str, Any] = {}
    anomalies: List[Dict[str, str]] = []
    risk_points = 0

    try:
        reader = PdfReader(str(path))
        fields["page_count"] = len(reader.pages)
        fields["is_encrypted"] = bool(reader.is_encrypted)

        meta = reader.metadata or {}
        blob = ""
        for k in ("/Title", "/Author", "/Subject", "/Creator", "/Producer", "/CreationDate", "/ModDate"):
            val = meta.get(k)
            if val is not None:
                clean_k = k.lstrip("/").lower()
                fields[clean_k] = str(val)[:200]
                blob += " " + str(val)

        # Count %%EOF occurrences to detect incremental updates (common in edited PDFs)
        raw_bytes = path.read_bytes()
        eof_count = raw_bytes.count(b"%%EOF")
        fields["incremental_revisions"] = max(0, eof_count - 1)
        if eof_count > 2:
            anomalies.append({
                "severity": "medium",
                "title": f"Multiple PDF incremental revisions detected ({eof_count - 1})",
                "detail": "The PDF was modified and re-saved incrementally after initial creation. This can occur during legitimate signing OR post-issuance editing.",
            })
            risk_points += min(28, 12 + (eof_count - 2) * 6)

        # Creation vs modification timestamp comparison
        c_date = _parse_pdf_date(fields.get("creationdate"))
        m_date = _parse_pdf_date(fields.get("moddate"))
        if c_date and m_date:
            if m_date < c_date:
                anomalies.append({
                    "severity": "high",
                    "title": "Inverted PDF timestamps",
                    "detail": "Modification date is earlier than creation date — a classic metadata tampering anomaly.",
                })
                risk_points += 35
            elif (m_date - c_date).total_seconds() > 86400 * 2:
                anomalies.append({
                    "severity": "low",
                    "title": "Document modified days after creation",
                    "detail": f"Created {c_date.strftime('%Y-%m-%d')}, last modified {m_date.strftime('%Y-%m-%d')}.",
                })
                risk_points += 10

        edit_hits = _check_keywords(blob, EDITING_SOFTWARE_KEYWORDS)
        if edit_hits:
            anomalies.append({
                "severity": "medium",
                "title": f"PDF editing tool detected in metadata ({', '.join(set(edit_hits))})",
                "detail": "Producer/Creator tags mention a graphic or PDF editor commonly used to alter issued documents.",
            })
            risk_points += 25

        ai_hits = _check_keywords(blob, AI_GENERATOR_KEYWORDS)
        if ai_hits:
            anomalies.append({
                "severity": "high",
                "title": f"AI tool signature in PDF metadata ({', '.join(set(ai_hits))})",
                "detail": "PDF metadata references a generative AI service.",
            })
            risk_points += 40

        if not fields.get("producer") and not fields.get("creator"):
            anomalies.append({
                "severity": "info",
                "title": "Missing Producer/Creator metadata",
                "detail": "Standard institutional PDF generators normally populate Producer or Creator fields. Stripped metadata alone is not proof of forgery.",
            })
            risk_points += 6

    except Exception as exc:
        anomalies.append({
            "severity": "medium",
            "title": "PDF metadata inspection incomplete",
            "detail": f"Unable to parse PDF headers cleanly: {exc}",
        })

    return {"fields": fields, "anomalies": anomalies, "risk_points": min(risk_points, 75)}


def extract_docx_metadata(path: Path) -> Dict[str, Any]:
    fields: Dict[str, Any] = {}
    anomalies: List[Dict[str, str]] = []
    risk_points = 0

    try:
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
            fields["embedded_media_count"] = sum(1 for n in names if n.startswith("word/media/"))
            fields["xml_parts_count"] = len(names)

            if "docProps/core.xml" in names:
                root = ET.fromstring(zf.read("docProps/core.xml"))
                for elem in root:
                    tag = elem.tag.split("}")[-1]
                    if elem.text and elem.text.strip():
                        fields[tag] = elem.text.strip()[:200]

            if "docProps/app.xml" in names:
                root = ET.fromstring(zf.read("docProps/app.xml"))
                for elem in root:
                    tag = elem.tag.split("}")[-1]
                    if tag in ("Application", "AppVersion", "TotalTime", "Pages", "Words") and elem.text:
                        fields[f"app_{tag.lower()}"] = elem.text.strip()[:120]

            rev_str = fields.get("revision", "")
            if rev_str.isdigit() and int(rev_str) > 15:
                anomalies.append({
                    "severity": "low",
                    "title": f"High revision count ({rev_str})",
                    "detail": "This DOCX file has been saved many times. High revisions can be normal for drafts, though unusual for final issued certificates.",
                })
                risk_points += 10

            if fields.get("creator") and fields.get("lastModifiedBy") and fields["creator"] != fields["lastModifiedBy"]:
                anomalies.append({
                    "severity": "low",
                    "title": "Author and last-modifier mismatch",
                    "detail": f"Created by '{fields['creator']}' and last modified by '{fields['lastModifiedBy']}'.",
                })
                risk_points += 12

            total_time = fields.get("app_totaltime", "")
            if total_time.isdigit() and int(total_time) == 0:
                anomalies.append({
                    "severity": "info",
                    "title": "Zero recorded editing duration",
                    "detail": "Programmatically generated or AI-exported DOCX files often report 0 minutes total editing time.",
                })
                risk_points += 8

    except Exception as exc:
        anomalies.append({
            "severity": "medium",
            "title": "DOCX metadata inspection error",
            "detail": f"Unable to inspect DOCX XML properties: {exc}",
        })

    return {"fields": fields, "anomalies": anomalies, "risk_points": min(risk_points, 75)}


def extract_metadata(path: Path, ext: str) -> Dict[str, Any]:
    if ext in (".jpg", ".jpeg", ".png"):
        return extract_image_metadata(path)
    if ext == ".pdf":
        return extract_pdf_metadata(path)
    if ext == ".docx":
        return extract_docx_metadata(path)
    return {
        "fields": {"format": ext.upper().lstrip("."), "note": "Legacy binary .DOC metadata inspection is limited."},
        "anomalies": [{
            "severity": "info",
            "title": "Legacy .DOC format",
            "detail": "Convert to .DOCX or PDF for deeper structural and font inspection.",
        }],
        "risk_points": 0,
    }
