"""
Professional PDF Verification Report Generator (ReportLab).
Produces a branded PROOFLY luxury-silver & refined-lavender downloadable PDF report.
"""
from __future__ import annotations

import io
from datetime import timezone
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import get_settings

settings = get_settings()

# Palette: Luxury Silver + Refined Lavender
COLOR_OBSIDIAN = colors.HexColor("#181A22")
COLOR_SILVER_DARK = colors.HexColor("#5B6070")
COLOR_SILVER_BORDER = colors.HexColor("#D2D6E2")
COLOR_SILVER_BG = colors.HexColor("#F4F5F9")
COLOR_LAVENDER = colors.HexColor("#6D5AAE")
COLOR_LAVENDER_SOFT = colors.HexColor("#EFEBF9")

VERDICT_PALETTE = {
    "GREEN": (colors.HexColor("#0F7652"), colors.HexColor("#ECFDF5"), colors.HexColor("#A7F3D0")),
    "RED": (colors.HexColor("#B42318"), colors.HexColor("#FEF3F2"), colors.HexColor("#FECACA")),
    "YELLOW": (colors.HexColor("#A16207"), colors.HexColor("#FEFCE8"), colors.HexColor("#FDE68A")),
    "GREY": (colors.HexColor("#475569"), colors.HexColor("#F1F5F9"), colors.HexColor("#CBD5E1")),
}


def generate_pdf_report(record: Any) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title=f"PROOFLY Report - {record.original_filename}",
        author="PROOFLY Verification Platform",
    )

    styles = getSampleStyleSheet()
    s_brand = ParagraphStyle("Brand", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=18, textColor=COLOR_OBSIDIAN, leading=22)
    s_tag = ParagraphStyle("Tag", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, textColor=COLOR_LAVENDER, leading=11)
    s_h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, textColor=COLOR_OBSIDIAN, spaceBefore=10, spaceAfter=4)
    s_body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#2D3140"), leading=13)
    s_muted = ParagraphStyle("Muted", parent=styles["Normal"], fontName="Helvetica", fontSize=7.8, textColor=COLOR_SILVER_DARK, leading=10.5)
    s_verdict = ParagraphStyle("Verdict", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, leading=14)

    story = []

    # Header bar
    created_str = record.created_at.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if record.created_at else "—"
    hdr_table = Table(
        [
            [
                Paragraph("PROOFLY", s_brand),
                Paragraph(f"<b>Verification Report</b><br/>ID: {record.id[:13]}…<br/>{created_str}", s_muted),
            ],
            [Paragraph("Trust What You See. Verify What You Receive.", s_tag), ""],
        ],
        colWidths=[118 * mm, 60 * mm],
    )
    hdr_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("SPAN", (0, 1), (1, 1)),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(hdr_table)
    story.append(HRFlowable(width="100%", thickness=1.2, color=COLOR_LAVENDER, spaceBefore=4, spaceAfter=10))

    # Verdict Summary Box
    fg, bg, border = VERDICT_PALETTE.get(record.verdict_color, VERDICT_PALETTE["GREY"])
    s_verdict_colored = ParagraphStyle("VerdictCol", parent=s_verdict, textColor=fg)
    verdict_box = Table(
        [
            [
                Paragraph(f"<b>{record.verdict_color}: {record.verdict_label}</b>", s_verdict_colored),
                Paragraph(f"<font size='16'><b>{record.confidence_score}%</b></font><br/><font size='7'>Confidence</font>", ParagraphStyle("Conf", parent=s_body, alignment=2, textColor=fg)),
            ],
            [Paragraph(record.assessment, s_body), ""],
            [Paragraph(f"<i>{record.explanation}</i>", s_muted), ""],
        ],
        colWidths=[140 * mm, 38 * mm],
    )
    verdict_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 1, border),
        ("SPAN", (0, 1), (1, 1)),
        ("SPAN", (0, 2), (1, 2)),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(verdict_box)
    story.append(Spacer(1, 8))

    # File Details Summary Table
    story.append(Paragraph("Document Profile", s_h2))
    ai_str = f"{record.ai_likelihood_score:.1f}%" if record.ai_likelihood_score is not None else "N/A (not applicable)"
    risk_str = f"{record.manipulation_risk_score:.1f} / 100" if record.manipulation_risk_score is not None else "N/A"
    info_rows = [
        ["File Name", record.original_filename, "Category", record.file_category.title()],
        ["File Size", f"{record.file_size_bytes / 1024:.1f} KB", "Official Status", record.official_verification_status.replace("_", " ").title()],
        ["AI Signal", ai_str, "Risk Index", risk_str],
        ["Method", record.verification_method, "Demo Mode", "Yes (Local Forensics)" if record.is_demo_mode else "No"],
        ["SHA-256", record.sha256_hash[:40] + "…", "Format", record.file_extension.upper().lstrip(".")],
    ]
    info_tbl = Table(info_rows, colWidths=[28 * mm, 66 * mm, 30 * mm, 54 * mm])
    info_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), COLOR_SILVER_BG),
        ("BACKGROUND", (2, 0), (2, -1), COLOR_SILVER_BG),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.8),
        ("TEXTCOLOR", (0, 0), (-1, -1), COLOR_OBSIDIAN),
        ("GRID", (0, 0), (-1, -1), 0.5, COLOR_SILVER_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(info_tbl)
    story.append(Spacer(1, 8))

    # Module Breakdown Table
    if record.breakdown:
        story.append(Paragraph("Analysis Module Breakdown", s_h2))
        b_rows = [["Module", "Integrity Score", "Status", "Finding Summary"]]
        for item in record.breakdown:
            b_rows.append([
                item.get("module", "—"),
                f"{int(item.get('score', 0))}/100",
                str(item.get("status", "info")).upper(),
                Paragraph(str(item.get("summary", "")), s_muted),
            ])
        b_tbl = Table(b_rows, colWidths=[48 * mm, 24 * mm, 18 * mm, 88 * mm])
        b_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_OBSIDIAN),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, COLOR_SILVER_BORDER),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_SILVER_BG]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(b_tbl)
        story.append(Spacer(1, 6))

    # Visual Forensics ELA Heatmap (if image record & exists on disk)
    ela_path = settings.artifacts_path / Path(record.artifact_filename).name if record.artifact_filename else None
    if ela_path and ela_path.exists():
        story.append(Paragraph("Error Level Analysis (ELA) Heatmap", s_h2))
        try:
            rl_img = RLImage(str(ela_path), width=110 * mm, height=70 * mm, kind="proportional")
            story.append(rl_img)
            story.append(Paragraph("Brighter regions indicate higher JPEG recompression residuals. Compare against the original image preview inside PROOFLY.", s_muted))
            story.append(Spacer(1, 6))
        except Exception:
            pass

    # Key Indicators / Evidence
    if record.indicators:
        story.append(Paragraph("Evidence & Detection Indicators", s_h2))
        ind_rows = [["Severity", "Indicator", "Evidence Detail"]]
        for ind in record.indicators[:12]:
            ind_rows.append([
                str(ind.get("severity", "info")).upper(),
                Paragraph(f"<b>{ind.get('title', '')}</b>", s_muted),
                Paragraph(str(ind.get("detail", "")), s_muted),
            ])
        ind_tbl = Table(ind_rows, colWidths=[20 * mm, 52 * mm, 106 * mm])
        ind_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_LAVENDER_SOFT),
            ("TEXTCOLOR", (0, 0), (-1, 0), COLOR_OBSIDIAN),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.8),
            ("GRID", (0, 0), (-1, -1), 0.5, COLOR_SILVER_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(ind_tbl)
        story.append(Spacer(1, 6))

    # Extracted fields (masked IDs / academic summary)
    if record.extracted_fields:
        story.append(Paragraph("Extracted Fields (Sensitive IDs Masked)", s_h2))
        ef_rows = []
        for k, v in record.extracted_fields.items():
            if k in ("subjects", "official_api_note"):
                continue
            ef_rows.append([k.replace("_", " ").title(), str(v)[:140]])
        if ef_rows:
            ef_tbl = Table(ef_rows, colWidths=[56 * mm, 122 * mm])
            ef_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, -1), COLOR_SILVER_BG),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("GRID", (0, 0), (-1, -1), 0.5, COLOR_SILVER_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(ef_tbl)
            story.append(Spacer(1, 6))

    # Recommendations & Limitations
    if record.recommendations:
        story.append(Paragraph("Recommendations", s_h2))
        for rec_txt in record.recommendations:
            story.append(Paragraph(f"• {rec_txt}", s_body))
        story.append(Spacer(1, 6))

    story.append(HRFlowable(width="100%", thickness=0.6, color=COLOR_SILVER_BORDER, spaceBefore=6, spaceAfter=5))
    story.append(Paragraph("<b>Important Disclaimer & Limitations</b>", s_muted))
    for lim in (record.limitations or []):
        story.append(Paragraph(f"– {lim}", s_muted))
    story.append(Paragraph("Generated by PROOFLY • Automated scores reflect local forensic heuristics unless official verification is explicitly shown.", s_muted))

    doc.build(story)
    return buffer.getvalue()
