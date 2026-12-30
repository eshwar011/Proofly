"""
PDF & DOCX Structural Document Analyzer.
Extracts full text, tables, and inspects:
- Font families & sizes (detects mixed/injected fonts & rare outlier fonts typical of edited marks/dates).
- Embedded image counts, annotations, form fields, digital signature dicts.
- Unusual formatting or hidden/microscopic text layers.
- Renders first page of PDF via pypdfium2 for optional visual forensics & OCR fallback.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

import pdfplumber
from docx import Document as DocxDocument
from pypdf import PdfReader


def render_pdf_first_page(pdf_path: Path, output_png: Path, scale: float = 1.6) -> Optional[Path]:
    """Render page 1 of a PDF to PNG using pypdfium2 for visual ELA/noise checks and OCR."""
    try:
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(pdf_path))
        if len(pdf) == 0:
            return None
        page = pdf[0]
        bitmap = page.render(scale=scale)
        pil_img = bitmap.to_pil().convert("RGB")
        pil_img.save(output_png, format="PNG")
        page.close()
        pdf.close()
        return output_png
    except Exception:
        return None


def analyze_pdf_structure(path: Path) -> Dict[str, Any]:
    indicators: List[Dict[str, str]] = []
    risk_points = 0
    extracted_text_parts: List[str] = []
    table_lines: List[str] = []
    fonts_counter: Counter = Counter()
    sizes_counter: Counter = Counter()
    page_count = 0
    image_count = 0
    has_sig_field = False
    annotation_count = 0
    tiny_chars = 0
    total_chars = 0
    is_scanned_like = False

    try:
        reader = PdfReader(str(path))
        page_count = len(reader.pages)
        if reader.is_encrypted:
            return {
                "supported": False,
                "encrypted": True,
                "text": "",
                "table_text": "",
                "page_count": page_count,
                "risk_points": 0,
                "indicators": [{
                    "severity": "info",
                    "title": "Password-protected / encrypted PDF",
                    "detail": "PROOFLY cannot inspect internal fonts or text inside encrypted PDFs. Upload an unlocked copy for full analysis.",
                }],
                "stats": {"page_count": page_count, "encrypted": True},
            }

        for page in reader.pages:
            annots = page.get("/Annots")
            if annots:
                try:
                    for annot_ref in annots:
                        annot = annot_ref.get_object()
                        annotation_count += 1
                        ft = str(annot.get("/FT", ""))
                        if ft == "/Sig":
                            has_sig_field = True
                except Exception:
                    pass
            try:
                image_count += len(page.images)
            except Exception:
                pass
            try:
                extracted_text_parts.append(page.extract_text() or "")
            except Exception:
                pass

        # Use pdfplumber for rich font consistency & table extraction (first 10 pages)
        with pdfplumber.open(str(path)) as pdf:
            for p in pdf.pages[:10]:
                for ch in (p.chars or [])[:8000]:
                    fontname = str(ch.get("fontname", "unknown"))
                    if "+" in fontname:
                        fontname = fontname.split("+", 1)[1]
                    fonts_counter[fontname] += 1
                    total_chars += 1
                    size = round(float(ch.get("size", 0)), 1)
                    if size > 0:
                        sizes_counter[size] += 1
                    if 0 < size < 3.5:
                        tiny_chars += 1

                # Extract structured table rows (great for Indian marks cards!)
                try:
                    for tbl in (p.extract_tables() or []):
                        for row in tbl:
                            cleaned = [str(c).replace("\n", " ").strip() for c in row if c and str(c).strip()]
                            if len(cleaned) >= 2:
                                table_lines.append("  ".join(cleaned))
                except Exception:
                    pass

        unique_fonts = len(fonts_counter)
        top_fonts = [{"font": f, "count": c} for f, c in fonts_counter.most_common(8)]
        full_text = "\n".join(extracted_text_parts).strip()
        table_text = "\n".join(table_lines).strip()

        # Check rare outlier font (e.g., 1-15 characters typed in a completely different font = altered mark/date!)
        rare_fonts = []
        if total_chars >= 80 and unique_fonts >= 2:
            for f, c in fonts_counter.items():
                if 1 <= c <= max(12, int(total_chars * 0.025)):
                    rare_fonts.append((f, c))

        if unique_fonts >= 7:
            risk_points += 26
            indicators.append({
                "severity": "medium",
                "title": f"High font diversity ({unique_fonts} distinct fonts)",
                "detail": "Official certificates and templates normally use 2-4 consistent fonts. Excess fonts can indicate pasted or overwritten text blocks.",
            })
        elif unique_fonts >= 5:
            risk_points += 12
            indicators.append({
                "severity": "low",
                "title": f"Moderate font variation ({unique_fonts} fonts)",
                "detail": "Multiple fonts detected — check whether numbers, names, and dates match surrounding typography.",
            })

        if rare_fonts and len(rare_fonts) <= 3:
            sample_rf = ", ".join(f"{f} ({c} chars)" for f, c in rare_fonts[:3])
            risk_points += 15
            indicators.append({
                "severity": "medium",
                "title": "Localized font substitution detected",
                "detail": f"Tiny isolated text run(s) use a different font than the rest of the document: {sample_rf}. This can occur when individual marks, names, or dates are edited.",
            })

        if tiny_chars > 12:
            risk_points += 22
            indicators.append({
                "severity": "high",
                "title": f"Hidden or microscopic text detected ({tiny_chars} chars < 3.5pt)",
                "detail": "Extremely small font layers are sometimes used to manipulate OCR or hide overlaid edits.",
            })

        if has_sig_field:
            indicators.append({
                "severity": "pass",
                "title": "Embedded PDF signature field present",
                "detail": "A cryptographic signature field exists in the PDF structure. Verify the certificate chain in Adobe Reader for full cryptographic validation.",
            })

        if len(full_text) < 25 and image_count > 0:
            is_scanned_like = True
            indicators.append({
                "severity": "low",
                "title": "Scanned / image-only PDF (no selectable text)",
                "detail": "This PDF stores pages as images rather than embedded digital text, limiting font and text-layer verification. Visual forensics were run on page 1.",
            })

        if annotation_count > 3:
            risk_points += 14
            indicators.append({
                "severity": "medium",
                "title": f"Multiple PDF annotations/overlays ({annotation_count})",
                "detail": "Annotations or form widgets can overlay original document content (e.g., white-out patches or typed text additions).",
            })
        elif annotation_count > 0 and not has_sig_field:
            risk_points += 6
            indicators.append({
                "severity": "low",
                "title": f"PDF contains {annotation_count} annotation/overlay object(s)",
                "detail": "Check whether any annotation covers original text or marks.",
            })

        if not indicators:
            indicators.append({
                "severity": "pass",
                "title": "Consistent PDF structure & fonts",
                "detail": f"Inspected {page_count} page(s), {unique_fonts} font family(ies), {len(full_text.split())} words with no hidden layers or overlay anomalies.",
            })

        return {
            "supported": True,
            "encrypted": False,
            "is_scanned_like": is_scanned_like,
            "text": full_text,
            "table_text": table_text,
            "page_count": page_count,
            "risk_points": min(risk_points, 75),
            "indicators": indicators,
            "stats": {
                "page_count": page_count,
                "character_count": len(full_text),
                "word_count": len(full_text.split()),
                "unique_fonts": unique_fonts,
                "top_fonts": top_fonts,
                "size_variants": len(sizes_counter),
                "rare_fonts_count": len(rare_fonts),
                "embedded_images": image_count,
                "table_rows_found": len(table_lines),
                "annotations": annotation_count,
                "has_signature_field": has_sig_field,
                "microscopic_chars": tiny_chars,
                "is_scanned_like": is_scanned_like,
            },
        }
    except Exception as exc:
        return {
            "supported": False,
            "encrypted": False,
            "is_scanned_like": False,
            "text": "",
            "table_text": "",
            "page_count": 0,
            "risk_points": 0,
            "indicators": [{
                "severity": "medium",
                "title": "PDF structure parsing failed",
                "detail": f"Malformed or unsupported PDF structure: {exc}",
            }],
            "stats": {},
        }


def analyze_docx_structure(path: Path) -> Dict[str, Any]:
    indicators: List[Dict[str, str]] = []
    risk_points = 0
    fonts_counter: Counter = Counter()
    paragraphs_text: List[str] = []

    try:
        doc = DocxDocument(str(path))
        for p in doc.paragraphs:
            if p.text.strip():
                paragraphs_text.append(p.text.strip())
            for run in p.runs:
                if run.font and run.font.name:
                    fonts_counter[run.font.name] += len(run.text or "")

        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    paragraphs_text.append(row_txt)

        full_text = "\n".join(paragraphs_text).strip()
        unique_fonts = len(fonts_counter)
        top_fonts = [{"font": f, "count": c} for f, c in fonts_counter.most_common(8)]

        if unique_fonts >= 6:
            risk_points += 22
            indicators.append({
                "severity": "medium",
                "title": f"Excessive font mixing ({unique_fonts} fonts)",
                "detail": "Multiple explicit run-level fonts may indicate copy-pasted edits from external sources.",
            })

        if not indicators:
            indicators.append({
                "severity": "pass",
                "title": "Clean DOCX XML structure",
                "detail": f"Parsed {len(doc.paragraphs)} paragraph(s) and {len(doc.tables)} table(s) cleanly.",
            })

        return {
            "supported": True,
            "text": full_text,
            "table_text": "",
            "risk_points": min(risk_points, 55),
            "indicators": indicators,
            "stats": {
                "paragraph_count": len(doc.paragraphs),
                "table_count": len(doc.tables),
                "word_count": len(full_text.split()),
                "unique_fonts": unique_fonts,
                "top_fonts": top_fonts,
            },
        }
    except Exception as exc:
        return {
            "supported": False,
            "text": "",
            "table_text": "",
            "risk_points": 0,
            "indicators": [{
                "severity": "medium",
                "title": "DOCX parsing failed",
                "detail": f"Could not read DOCX contents: {exc}",
            }],
            "stats": {},
        }
