"""
PDF Report Generator — Creates a downloadable, multi-section resume analysis PDF
using ReportLab completely in-memory (BytesIO) for serverless compatibility.
"""

from datetime import datetime, timezone
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _p(text, style):
    """Safely XML-escape dynamic text before wrapping in a ReportLab Paragraph."""
    return Paragraph(escape(str(text or "")), style)


def generate_analysis_pdf(analysis_record):
    """
    Generate a professional PDF report from a stored analysis record.
    Returns BytesIO buffer positioned at byte 0.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="Skills Check - Resume Analysis Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#0f2a57"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "ReportSub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#4a5568"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1b73e8"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1a202c"),
        spaceAfter=4,
    )
    muted_style = ParagraphStyle(
        "ReportMuted",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#5a6577"),
        spaceAfter=8,
    )

    result = analysis_record.get("result", analysis_record)
    parsed = result.get("parsed_data", {})
    nlp = result.get("nlp_scores", {})
    jd_match = result.get("jd_match") or {}
    rec_role = result.get("recommended_role") or {}
    suggestions = result.get("improvement_suggestions") or {}
    roadmap = result.get("learning_roadmap") or {}

    filename = analysis_record.get("filename", "Resume")
    job_role = parsed.get("job_role", analysis_record.get("job_role", "Target Role"))
    created_at = analysis_record.get("created_at") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story = []
    story.append(_p("Skills Check — AI Resume Analysis Report", title_style))
    story.append(
        _p(
            f"Candidate File: {filename}  |  Target Role: {job_role}  |  "
            f"Experience: {parsed.get('experience_level', 'N/A')}  |  Generated: {created_at[:19].replace('T', ' ')}",
            subtitle_style,
        )
    )
    story.append(_p(result.get("ats_disclaimer", ""), muted_style))

    # 1. Score Summary Table
    story.append(_p("1. Executive Score Summary", h2_style))
    score_rows = [
        ["Metric", "Score", "Method / Notes"],
        ["ATS Keyword Coverage (Est.)", f"{result.get('ats_score', 0)}%", "Role ATS keyword coverage estimate"],
        ["Role Skills Match", f"{result.get('skills_match_percentage', 0)}%", "Technical & soft skills matched"],
        ["TF-IDF Textual Similarity", f"{nlp.get('tfidf_similarity', 0)}%", "1-2 gram TF-IDF cosine similarity vs role profile"],
        ["Semantic Similarity", f"{nlp.get('semantic_similarity', 0)}%", nlp.get("semantic_method", "Semantic fallback")],
    ]
    if jd_match.get("has_job_description"):
        score_rows.append([
            "Job Description Match",
            f"{jd_match.get('overall_match_score', 0)}%",
            f"{jd_match.get('verdict', '')} (Skill: {jd_match.get('skill_coverage', 0)}%, TF-IDF: {jd_match.get('tfidf_similarity', 0)}%, Semantic: {jd_match.get('semantic_similarity', 0)}%)",
        ])

    score_table = Table(score_rows, colWidths=[2.0 * inch, 0.9 * inch, 4.2 * inch])
    score_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2a57")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(score_table)
    story.append(Spacer(1, 8))
    story.append(_p(f"AI Summary: {result.get('ai_insight', '')}", body_style))

    # 2. Skills Breakdown
    story.append(_p("2. Detected & Missing Skills", h2_style))
    found_tech = ", ".join(parsed.get("found_technical", [])) or "None detected"
    found_soft = ", ".join(parsed.get("found_soft", [])) or "None detected"
    missing_tech = ", ".join(parsed.get("missing_technical", [])[:12]) or "None"
    missing_kw = ", ".join(result.get("missing_keywords", [])) or "None"

    story.append(_p(f"<b>Found Technical Skills:</b> {escape(found_tech)}", styles["Normal"]))
    story.append(Spacer(1, 3))
    story.append(_p(f"<b>Found Soft Skills:</b> {escape(found_soft)}", styles["Normal"]))
    story.append(Spacer(1, 3))
    story.append(_p(f"<b>Missing Technical Skills:</b> {escape(missing_tech)}", styles["Normal"]))
    story.append(Spacer(1, 3))
    story.append(_p(f"<b>Top Missing ATS Keywords:</b> {escape(missing_kw)}", styles["Normal"]))

    # 3. Job Description Match (if available)
    if jd_match.get("has_job_description"):
        story.append(_p("3. Job Description Match Breakdown", h2_style))
        story.append(_p(
            f"Matched JD Skills: {', '.join(jd_match.get('matched_skills', [])) or 'None'}",
            body_style,
        ))
        story.append(_p(
            f"Missing JD Skills: {', '.join(jd_match.get('missing_skills', [])) or 'None'}",
            body_style,
        ))
        for sug in jd_match.get("suggestions", []):
            story.append(_p(f"• {sug}", body_style))

    # 4. Section Analysis & Formatting Recommendations
    story.append(_p("4. Section Scores & Formatting Feedback", h2_style))
    sec_rows = [["Section", "Score", "Status"]]
    for s in result.get("section_scores", []):
        sec_rows.append([s["section"], f"{s['score']}%", s["status"]])
    sec_table = Table(sec_rows, colWidths=[3.0 * inch, 1.2 * inch, 2.9 * inch])
    sec_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b73e8")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(sec_table)
    story.append(Spacer(1, 6))
    for rec in result.get("formatting_recommendations", []):
        story.append(_p(f"• {rec}", body_style))

    # 5. Improvement Suggestions
    story.append(_p("5. Actionable Resume Improvement Suggestions", h2_style))
    all_sugs = (
        suggestions.get("section_improvements", [])
        + suggestions.get("content_weaknesses", [])
        + suggestions.get("missing_skill_recommendations", [])[:3]
        + suggestions.get("project_suggestions", [])
    )
    for item in all_sugs[:10]:
        story.append(_p(f"• {item}", body_style))

    # 6. Recommended Role & Learning Roadmap
    if rec_role:
        story.append(_p("6. Best-Fit Role & Learning Roadmap", h2_style))
        story.append(_p(
            f"Best-Fit Role: {rec_role.get('role', job_role)} (Combined Fit: {rec_role.get('combined_fit_score', rec_role.get('score', 0))}%)",
            body_style,
        ))

    for stage_key in ("beginner", "intermediate", "advanced"):
        stage = roadmap.get(stage_key)
        if not stage:
            continue
        skills_text = ", ".join(
            f"{it['skill']} ({it.get('resource_title', 'Resource')})"
            for it in stage.get("items", [])
        )
        story.append(_p(f"• {stage.get('title')} — {stage.get('subtitle')}: {skills_text}", body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer
