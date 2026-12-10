"""
PDF Report Generator Module
---------------------------
Generates a clean, professional PDF analysis report containing all 9 sections
using ReportLab, returning raw PDF bytes so no permanent files need to remain on disk.
"""

import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _safe_text(value: str) -> str:
    """Normalize unsupported glyphs and escape XML characters for ReportLab Paragraphs."""
    if not value:
        return ""
    cleaned = (
        str(value)
        .replace("\u2022", "-")
        .replace("\u25cf", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    # Keep printable ASCII / Latin-1 range for built-in Helvetica font compatibility
    cleaned = cleaned.encode("latin-1", errors="ignore").decode("latin-1")
    return escape(cleaned)


def generate_pdf_report(analysis: dict) -> bytes:
    """
    Build a downloadable PDF report from an analysis dictionary and return bytes.

    Includes all 9 required sections:
    1. Candidate Information
    2. Resume Summary
    3. Extracted Skills
    4. Education and Qualifications
    5. Matching Skills
    6. Missing Skills
    7. Keyword Analysis
    8. Overall Compatibility Score
    9. Improvement Suggestions
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="AI Resume Analysis Report",
    )

    styles = getSampleStyleSheet()
    brand_dark = colors.HexColor("#0f172a")
    brand_purple = colors.HexColor("#6366f1")
    accent_green = colors.HexColor("#15803d")
    accent_red = colors.HexColor("#b91c1c")
    muted_gray = colors.HexColor("#475569")
    light_bg = colors.HexColor("#f8fafc")

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=brand_dark,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=muted_gray,
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=brand_purple,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=brand_dark,
        spaceAfter=4,
    )
    small_muted_style = ParagraphStyle(
        "SmallMuted",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=muted_gray,
        spaceAfter=6,
    )

    resume_info = analysis["resume_info"]
    scores = analysis["scores"]
    comparison = analysis["comparison"]
    suggestions = analysis["improvement_suggestions"]

    elements = []

    # Header
    elements.append(Paragraph("AI-Powered Resume Analysis Report", title_style))
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    elements.append(
        Paragraph(
            f"Generated on {generated_at} | Source File: {_safe_text(analysis.get('filename', 'Resume.pdf'))}",
            subtitle_style,
        )
    )
    elements.append(HRFlowable(width="100%", thickness=1.5, color=brand_purple, spaceAfter=10))

    # 1. Candidate Information
    elements.append(Paragraph("1. Candidate Information", section_style))
    candidate_data = [
        ["Candidate Name", _safe_text(resume_info.get("candidate_name", "Not detected"))],
        ["Email Address", _safe_text(resume_info.get("email", "Not found"))],
        ["Phone Number", _safe_text(resume_info.get("phone", "Not found"))],
        ["Resume Length", f"{resume_info.get('word_count', 0)} words"],
    ]
    cand_table = Table(candidate_data, colWidths=[1.8 * inch, 5.2 * inch])
    cand_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), light_bg),
            ("TEXTCOLOR", (0, 0), (-1, -1), brand_dark),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )
    elements.append(cand_table)

    # 2. Resume Summary
    elements.append(Paragraph("2. Resume Summary", section_style))
    elements.append(Paragraph(_safe_text(resume_info.get("summary", "No summary extracted.")), body_style))

    # 3. Extracted Skills
    elements.append(Paragraph("3. Extracted Skills", section_style))
    skill_groups = [
        ("Programming Languages", resume_info.get("programming_languages", [])),
        ("Frameworks & Libraries", resume_info.get("frameworks_libraries", [])),
        ("Databases, Tools & Cloud", resume_info.get("databases_tools", [])),
        ("Concepts & Soft Skills", resume_info.get("concepts_methodologies", [])),
    ]
    for label, items in skill_groups:
        items_text = ", ".join(items) if items else "None detected"
        elements.append(Paragraph(f"<b>{label}:</b> {_safe_text(items_text)}", body_style))

    # 4. Education and Qualifications
    elements.append(Paragraph("4. Education and Qualifications", section_style))
    edu_items = resume_info.get("education", [])
    if edu_items:
        for edu in edu_items:
            elements.append(Paragraph(f"- {_safe_text(edu)}", body_style))
    else:
        elements.append(Paragraph("No formal education lines detected.", body_style))

    if resume_info.get("certifications"):
        elements.append(Spacer(1, 4))
        elements.append(Paragraph("<b>Certifications:</b>", body_style))
        for cert in resume_info["certifications"]:
            elements.append(Paragraph(f"- {_safe_text(cert)}", body_style))

    # 5. Matching Skills
    elements.append(Paragraph("5. Matching Skills", section_style))
    matched = comparison.get("matching_skills", [])
    matched_text = ", ".join(matched) if matched else "No direct required skill matches found."
    elements.append(
        Paragraph(
            f"<font color='#15803d'><b>Matched ({len(matched)}):</b></font> {_safe_text(matched_text)}",
            body_style,
        )
    )
    if comparison.get("additional_skills"):
        extra_text = ", ".join(comparison["additional_skills"])
        elements.append(
            Paragraph(f"<b>Additional Resume Skills:</b> {_safe_text(extra_text)}", body_style)
        )

    # 6. Missing Skills
    elements.append(Paragraph("6. Missing Skills", section_style))
    missing = comparison.get("missing_skills", [])
    missing_text = ", ".join(missing) if missing else "Great job! All detected job skills are present."
    elements.append(
        Paragraph(
            f"<font color='#b91c1c'><b>Missing ({len(missing)}):</b></font> {_safe_text(missing_text)}",
            body_style,
        )
    )

    # 7. Keyword Analysis
    elements.append(Paragraph("7. Keyword Analysis", section_style))
    match_kw = ", ".join(comparison.get("matching_keywords", [])) or "None"
    miss_kw = ", ".join(comparison.get("missing_keywords", [])) or "None"
    elements.append(Paragraph(f"<b>Matching Keywords:</b> {_safe_text(match_kw)}", body_style))
    elements.append(Paragraph(f"<b>Missing Keywords:</b> {_safe_text(miss_kw)}", body_style))

    # 8. Overall Compatibility Score
    elements.append(Paragraph("8. Overall Compatibility Score", section_style))
    score_data = [
        ["Metric", "Value", "Details"],
        [
            "Overall Match Score",
            f"{scores['overall_score']}%",
            _safe_text(scores["score_tier"]),
        ],
        [
            "Matching Skills",
            f"{scores['matching_skills_pct']}%",
            _safe_text(scores["skills_coverage_text"]),
        ],
        [
            "Keyword Matching",
            f"{scores['keyword_match_pct']}%",
            "Top job description keywords found in resume",
        ],
        [
            "TF-IDF Text Similarity",
            f"{scores['tfidf_similarity_pct']}%",
            "Cosine similarity across preprocessed text",
        ],
    ]
    score_table = Table(score_data, colWidths=[2.0 * inch, 1.1 * inch, 3.9 * inch])
    score_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), brand_dark),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )
    elements.append(score_table)
    elements.append(Spacer(1, 6))
    weights = scores["weights"]
    elements.append(
        Paragraph(
            f"<b>How the score is calculated:</b> {weights['skills_weight']}% Matching Skills + "
            f"{weights['keywords_weight']}% Keyword Match + {weights['tfidf_weight']}% TF-IDF Similarity.",
            small_muted_style,
        )
    )
    elements.append(Paragraph(f"<i>Disclaimer: {_safe_text(scores['disclaimer'])}</i>", small_muted_style))

    # 9. Improvement Suggestions
    elements.append(Paragraph("9. Improvement Suggestions", section_style))
    if suggestions:
        for item in suggestions:
            elements.append(
                Paragraph(
                    f"- <b>{_safe_text(item['skill'])} ({_safe_text(item['priority'])}):</b> {_safe_text(item['tip'])}",
                    body_style,
                )
            )
    else:
        elements.append(
            Paragraph(
                "Your resume already covers the required skills detected in this job description. "
                "Focus on quantifying your project outcomes and preparing for technical interviews.",
                body_style,
            )
        )

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
