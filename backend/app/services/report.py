"""Generate a professional PDF forensic report for a completed scan."""
from __future__ import annotations

import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ..config import settings

NAVY = colors.HexColor("#0b1220")
CYAN = colors.HexColor("#22d3ee")
DANGER = colors.HexColor("#ef4444")
OK = colors.HexColor("#22c55e")
WARN = colors.HexColor("#f59e0b")
MUTED = colors.HexColor("#64748b")


def _verdict_color(verdict: str):
    return {"fake": DANGER, "real": OK, "uncertain": WARN}.get(verdict, MUTED)


def generate_report(scan, analysis: dict, file_meta: dict) -> str:
    os.makedirs(os.path.join(settings.upload_dir, "reports"), exist_ok=True)
    pdf_path = os.path.join(settings.upload_dir, "reports", f"{scan.id}.pdf")

    doc = SimpleDocTemplate(pdf_path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], textColor=NAVY, fontSize=22)
    sub = ParagraphStyle("sub", parent=styles["Normal"], textColor=MUTED, fontSize=9)
    body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10, leading=15)
    section = ParagraphStyle("section", parent=styles["Heading2"], textColor=NAVY, fontSize=13, spaceBefore=14)

    elems = []
    elems.append(Paragraph("AudioShield — Forensic Analysis Report", h1))
    elems.append(Paragraph(f"Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} · Scan ID {scan.id}", sub))
    elems.append(Spacer(1, 6))
    elems.append(HRFlowable(width="100%", color=CYAN, thickness=2))
    elems.append(Spacer(1, 10))

    if analysis.get("demo_mode"):
        elems.append(Paragraph(
            "<b>DEMO MODE:</b> No trained model weights were loaded. The verdict below is "
            "illustrative and must not be relied upon as a validated forensic result.",
            ParagraphStyle("warn", parent=body, textColor=WARN, backColor=colors.HexColor("#fff7ed")),
        ))
        elems.append(Spacer(1, 8))

    # Verdict banner
    verdict = (analysis.get("verdict") or "uncertain").upper()
    vstyle = ParagraphStyle("verdict", parent=styles["Title"], textColor=_verdict_color(analysis.get("verdict")), fontSize=18)
    elems.append(Paragraph(f"Verdict: {verdict}", vstyle))
    elems.append(Paragraph(
        f"Confidence {analysis.get('confidence', 0)*100:.1f}% · "
        f"P(fake) {analysis.get('fake_probability', 0)*100:.1f}% · "
        f"Processed in {analysis.get('processing_ms', 0)} ms", sub))
    elems.append(Spacer(1, 12))

    # Metadata table
    elems.append(Paragraph("Audio Metadata", section))
    meta_rows = [
        ["File name", file_meta.get("original_name", "")],
        ["Duration", f"{file_meta.get('duration_seconds', 0):.2f} s"],
        ["Sample rate", f"{file_meta.get('sample_rate', 0)} Hz"],
        ["Size", f"{file_meta.get('size_bytes', 0)/1024:.1f} KB"],
        ["SHA-256", file_meta.get("sha256", "")[:48] + "..."],
    ]
    elems.append(_kv_table(meta_rows))

    # Forensic metrics
    elems.append(Paragraph("Forensic Metrics", section))
    fm = analysis.get("forensic_metrics", {})
    fm_rows = [[k.replace("_", " ").title(), f"{v:.3f}"] for k, v in fm.items()]
    elems.append(_kv_table(fm_rows))

    # Per-model scores
    elems.append(Paragraph("Model Comparison", section))
    data = [["Model", "P(fake)", "Latency (ms)"]]
    for s in analysis.get("model_scores", []):
        data.append([s["model_name"], f"{s['fake_probability']:.3f}", str(s["latency_ms"])])
    t = Table(data, colWidths=[6 * cm, 4 * cm, 4 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elems.append(t)

    # Suspicious segments
    segs = analysis.get("suspicious_segments", [])
    elems.append(Paragraph("Suspicious Segments", section))
    if segs:
        seg_data = [["Start (s)", "End (s)", "P(fake)", "Reason"]]
        for s in segs:
            seg_data.append([f"{s['start']:.2f}", f"{s['end']:.2f}", f"{s['fake_probability']:.2f}", s["reason"]])
        st = Table(seg_data, colWidths=[2.5 * cm, 2.5 * cm, 2.5 * cm, 6.5 * cm])
        st.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
        ]))
        elems.append(st)
    else:
        elems.append(Paragraph("No high-suspicion segments were flagged.", body))

    # Explanation
    elems.append(Paragraph("Technical Analysis", section))
    elems.append(Paragraph(analysis.get("explanation", ""), body))

    elems.append(Spacer(1, 18))
    elems.append(HRFlowable(width="100%", color=MUTED, thickness=0.5))
    elems.append(Paragraph(
        "This report is produced by AudioShield for informational purposes. Deepfake detection "
        "is probabilistic; corroborate critical decisions with additional evidence.", sub))

    doc.build(elems)
    return pdf_path


def _kv_table(rows: list[list[str]]) -> Table:
    t = Table(rows, colWidths=[5 * cm, 9 * cm])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#e2e8f0")),
    ]))
    return t
