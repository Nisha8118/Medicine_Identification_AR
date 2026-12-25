"""
Scientific Pharmaceutical Research Report Generator (ReportLab PDF).
Generates a multi-page structured A4 PDF for any identified or selected medicine,
containing all 15 requested scientific, AI-diagnostic, and safety elements.
"""

import base64
import datetime
import io
import textwrap
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


NAVY = colors.HexColor("#13294B")
BLUE = colors.HexColor("#0284C7")
TEAL = colors.HexColor("#0F766E")
RED_BG = colors.HexColor("#FEF2F2")
RED_BORDER = colors.HexColor("#DC2626")
AMBER_BG = colors.HexColor("#FFFBEB")
AMBER_BORDER = colors.HexColor("#D97706")
SLATE_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
MUTED = colors.HexColor("#475569")


def _safe(text) -> str:
    return escape(str(text if text is not None else "Not verified")).replace("\n", "<br/>")


def _decode_data_url_to_rl_image(data_url: str, max_w_cm: float = 5.6, max_h_cm: float = 4.6):
    if not data_url or not isinstance(data_url, str):
        return None
    try:
        if "," in data_url and data_url.startswith("data:"):
            b64 = data_url.split(",", 1)[1]
        else:
            b64 = data_url
        raw = base64.b64decode(b64)
        pil_im = Image.open(io.BytesIO(raw)).convert("RGB")
        w, h = pil_im.size
        if w <= 0 or h <= 0:
            return None
        out = io.BytesIO()
        pil_im.save(out, format="JPEG", quality=88)
        out.seek(0)
        ratio = min((max_w_cm * cm) / w, (max_h_cm * cm) / h)
        return RLImage(out, width=w * ratio, height=h * ratio)
    except Exception:
        return None


def generate_medicine_pdf_report(profile: dict, ai_payload: dict | None = None, uploaded_image_data_url: str | None = None) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.6 * cm,
        title=f"{profile['medicine']} - Pharmaceutical Scientific Report",
        author="AI Medicine Identification & Pharmaceutical Research Platform",
    )

    styles = getSampleStyleSheet()
    st_title = ParagraphStyle("RepTitle", parent=styles["Heading1"], fontSize=16, leading=20, textColor=NAVY, alignment=TA_LEFT, spaceAfter=4)
    st_sub = ParagraphStyle("RepSub", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=MUTED, spaceAfter=8)
    st_h2 = ParagraphStyle("SecH2", parent=styles["Heading2"], fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=10, spaceAfter=4)
    st_body = ParagraphStyle("BodyTxt", parent=styles["Normal"], fontSize=9.2, leading=13, textColor=colors.HexColor("#1E293B"), alignment=TA_JUSTIFY, spaceAfter=4)
    st_small = ParagraphStyle("SmallTxt", parent=styles["Normal"], fontSize=8.4, leading=11.5, textColor=MUTED, spaceAfter=3)
    st_tbl = ParagraphStyle("TblCell", parent=styles["Normal"], fontSize=8.4, leading=11.2, textColor=colors.HexColor("#0F172A"))
    st_tbl_b = ParagraphStyle("TblCellB", parent=st_tbl, fontName="Helvetica-Bold")

    med = profile["medicine"]
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_id = f"MED-{med[:3].upper()}-{datetime.datetime.now().strftime('%Y%m%d%H%M')}"

    story = []

    # 1. Project Header & Metadata
    story.append(Paragraph("AI-BASED MEDICINE IDENTIFICATION &amp; PHARMACEUTICAL RESEARCH REPORT", st_title))
    story.append(Paragraph(
        f"<b>Target Subject:</b> {_safe(med)} ({_safe(profile['brandName'])}) &nbsp;|&nbsp; "
        f"<b>Report ID:</b> {report_id} &nbsp;|&nbsp; <b>Generated:</b> {now_str}",
        st_sub,
    ))

    # 15. Early Visible Safety Disclaimer Box (also summarized at end)
    disc_tbl = Table(
        [[Paragraph(
            "<b>EDUCATIONAL &amp; RESEARCH DISCLAIMER:</b> This report compiles AI visual screening scores alongside verified "
            "pharmacological references for educational visualization. An SVM image classifier cannot confirm the chemical identity, "
            "dosage strength, or safety of any physical pill. Never start, stop, or alter medication based on this application.",
            st_small,
        )]],
        colWidths=[17.8 * cm],
    )
    disc_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), RED_BG),
        ("BOX", (0, 0), (-1, -1), 0.9, RED_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(disc_tbl)
    story.append(Spacer(1, 8))

    # 2, 3, 4. Uploaded Image + AI Prediction & Top-3 Margin Scores + Limitations
    story.append(Paragraph("1. AI Visual Screening Result &amp; Model Limitations", st_h2))
    ai_payload = ai_payload or {}
    img_flow = _decode_data_url_to_rl_image(uploaded_image_data_url, max_w_cm=5.2, max_h_cm=4.2)
    xai_flow = _decode_data_url_to_rl_image((ai_payload.get("explanation") or {}).get("heatmapDataUrl"), max_w_cm=5.2, max_h_cm=4.2)

    if ai_payload and ai_payload.get("top_predictions"):
        pred_label = ai_payload.get("predicted_medicine") or med
        rejected = bool(ai_payload.get("rejected"))
        status_note = (
            "REJECTED / OUT-OF-DISTRIBUTION (does not reliably match the 5 trained classes)"
            if rejected else ("Low-confidence boundary match" if ai_payload.get("low_confidence") else "Matched trained LinearSVC class")
        )
        top3_lines = "<br/>".join(
            f"#{item.get('rank')}: <b>{_safe(item.get('medicine'))}</b> — Margin Score: {item.get('decisionScore')} "
            f"(Relative indicator: {item.get('relativeStrengthPct')}%)"
            for item in ai_payload.get("top_predictions", [])
        )
        qual = ai_payload.get("quality") or {}
        qual_str = (
            f"Quality: <b>{_safe(qual.get('status', 'n/a')).upper()}</b> "
            f"({qual.get('width', '?')}x{qual.get('height', '?')} px, sharpness {qual.get('sharpnessScore', '?')}, brightness {qual.get('brightnessMean', '?')})"
        )
    else:
        pred_label = f"{med} (Selected Directly in Research Dashboard)"
        status_note = "Selected manually without image classification run in this export."
        top3_lines = "No uploaded image SVM ranking attached (research mode selection)."
        qual_str = "No uploaded photo metrics attached."

    ai_text = Paragraph(
        f"<b>AI Output:</b> {_safe(pred_label)}<br/>"
        f"<b>Screening Status:</b> {_safe(status_note)}<br/>"
        f"<b>Top-3 LinearSVC Decision Margins:</b><br/>{top3_lines}<br/>"
        f"<b>Image Diagnostics:</b> {qual_str}<br/>"
        "<i>Limitation Note: LinearSVC hyperplane decision scores are uncalibrated geometric margins, NOT calibrated probabilities. "
        "Model training covers only Acemiz, Meftal 250 DT, Melecobalamine, Montair, and Zincovit (94.01% raw validation accuracy; "
        "sensitive to severe rotation/lighting distortion).</i>",
        st_small,
    )

    if img_flow and xai_flow:
        img_tbl = Table(
            [
                [Paragraph("<b>Uploaded Medicine Photo</b>", st_tbl_b), Paragraph("<b>SVM HOG+RGB Explainability Overlay</b>", st_tbl_b), Paragraph("<b>Classification Summary</b>", st_tbl_b)],
                [img_flow, xai_flow, ai_text],
            ],
            colWidths=[5.4 * cm, 5.4 * cm, 7.0 * cm],
        )
    elif img_flow:
        img_tbl = Table(
            [
                [Paragraph("<b>Uploaded Medicine Photo</b>", st_tbl_b), Paragraph("<b>Classification Summary</b>", st_tbl_b)],
                [img_flow, ai_text],
            ],
            colWidths=[5.8 * cm, 12.0 * cm],
        )
    else:
        img_tbl = Table([[ai_text]], colWidths=[17.8 * cm])

    img_tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("BACKGROUND", (0, 0), (-1, 0), SLATE_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(img_tbl)

    # 5. Medicine Profile & Formulation Overview
    story.append(Paragraph("2. Verified Medicine Information &amp; Formulation Overview", st_h2))
    safety = profile["safety"]
    ov_rows = [
        [Paragraph("<b>Brand / Manufacturer</b>", st_tbl_b), Paragraph(_safe(profile["brandName"]), st_tbl)],
        [Paragraph("<b>Generic Composition</b>", st_tbl_b), Paragraph(_safe(profile["genericName"]), st_tbl)],
        [Paragraph("<b>Therapeutic Category</b>", st_tbl_b), Paragraph(_safe(profile["category"]), st_tbl)],
        [Paragraph("<b>Dosage Form &amp; Strip</b>", st_tbl_b), Paragraph(_safe(f"{profile['dosageForm']} | {safety['tabletCountPerStrip']} ({safety['stripType']})"), st_tbl)],
        [Paragraph("<b>Tablet Appearance</b>", st_tbl_b), Paragraph(_safe(profile["tabletAppearance"]), st_tbl)],
        [Paragraph("<b>Prescribed Conditions</b>", st_tbl_b), Paragraph(_safe("; ".join(safety["prescribedFor"])), st_tbl)],
        [Paragraph("<b>Excipients &amp; Coating</b>", st_tbl_b), Paragraph(_safe(safety["excipientsSummary"]), st_tbl)],
    ]
    ov_tbl = Table(ov_rows, colWidths=[4.6 * cm, 13.2 * cm])
    ov_tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("BACKGROUND", (0, 0), (0, -1), SLATE_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(ov_tbl)

    # 6, 7, 8, 9. Active Ingredients, Chemical Formulas, Molecular Weights & Structure Data
    story.append(Paragraph("3. Active Ingredients, Chemical Formulas &amp; Molecular Structure Data", st_h2))
    mol_header = [
        Paragraph("<b>Active Ingredient &amp; Strength</b>", st_tbl_b),
        Paragraph("<b>Formula</b>", st_tbl_b),
        Paragraph("<b>Mol. Weight / TPSA</b>", st_tbl_b),
        Paragraph("<b>Verified 3D Structure &amp; Atoms</b>", st_tbl_b),
    ]
    mol_rows = [mol_header]
    for m in profile["activeMolecules"]:
        elems = ", ".join(f"{e['symbol']}{e['count']}" for e in m.get("elements", []))
        mol_rows.append([
            Paragraph(f"<b>{_safe(m['name'])}</b><br/>{_safe(m['strength'])}<br/><i>{_safe(m['role'])}</i>", st_tbl),
            Paragraph(f"<b>{_safe(m['formula'])}</b><br/>CID: {_safe(m.get('cid', 'N/A'))}", st_tbl),
            Paragraph(f"MW: {_safe(m['molecularWeight'])}<br/>Exact: {_safe(m.get('exactMass', 'N/A'))}<br/>TPSA: {_safe(m.get('tpsa', 'N/A'))} A²", st_tbl),
            Paragraph(f"Atoms: {m['atomCount']} | Bonds: {m['bondCount']}<br/>Elements: {_safe(elems)}<br/>Source: {_safe(m.get('dataSource'))}", st_tbl),
        ])
    mol_tbl = Table(mol_rows, colWidths=[5.1 * cm, 3.0 * cm, 3.8 * cm, 5.9 * cm], repeatRows=1)
    mol_tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("BACKGROUND", (0, 0), (-1, 0), SLATE_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(mol_tbl)
    if profile.get("moleculeDisclaimer"):
        story.append(Spacer(1, 3))
        story.append(Paragraph(f"<i>Molecular Note: {_safe(profile['moleculeDisclaimer'])}</i>", st_small))

    # 10. Mechanism of Action
    story.append(Paragraph("4. Mechanism of Action &amp; Cellular Targets", st_h2))
    moa = profile["mechanismOfAction"]
    story.append(Paragraph(f"<b>{_safe(moa.get('title'))}:</b> {_safe(moa.get('biologicalEffect'))}", st_body))
    if moa.get("targets"):
        story.append(Paragraph("<b>Primary Targets:</b> " + _safe("; ".join(moa["targets"])), st_body))
    if moa.get("steps"):
        story.append(Paragraph("<b>Key Pathway Steps:</b> " + _safe(" -> ".join(moa["steps"])), st_body))

    # 11. Digestion and Absorption
    story.append(Paragraph("5. Formulation Disintegration, Digestion &amp; Absorption", st_h2))
    fsci = profile.get("formulationScience", {})
    story.append(Paragraph(
        f"<b>Disintegration Behavior:</b> {_safe(fsci.get('disintegrationBehavior'))}<br/>"
        f"<b>Absorption Profile:</b> {_safe(safety['absorptionSummary'])}",
        st_body,
    ))
    dig_rows = [[Paragraph("<b>Stage</b>", st_tbl_b), Paragraph("<b>Organ</b>", st_tbl_b), Paragraph("<b>Verified Physiological Summary</b>", st_tbl_b)]]
    for ds in profile.get("digestionStages", []):
        dig_rows.append([
            Paragraph(f"{ds.get('stage')}. {_safe(ds.get('title'))}", st_tbl),
            Paragraph(_safe(ds.get("organ")), st_tbl),
            Paragraph(_safe(ds.get("summary")), st_tbl),
        ])
    dig_tbl = Table(dig_rows, colWidths=[4.2 * cm, 3.8 * cm, 9.8 * cm], repeatRows=1)
    dig_tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("BACKGROUND", (0, 0), (-1, 0), SLATE_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    story.append(dig_tbl)

    # 12. Metabolism and Elimination
    story.append(Paragraph("6. Hepatic Metabolism &amp; Elimination Pathways", st_h2))
    met = profile["metabolismElimination"]
    elim = met.get("elimination", {})
    story.append(Paragraph(
        "<b>Hepatic Enzymes &amp; Biotransformation:</b> " + _safe(" | ".join(met.get("liverPathways", []))) + "<br/>"
        f"<b>Renal Excretion:</b> {_safe(elim.get('renalPct'))}<br/>"
        f"<b>Biliary / Fecal Excretion:</b> {_safe(elim.get('fecalPct'))}<br/>"
        f"<b>Plasma Half-Life / Turnover:</b> {_safe(elim.get('halfLife'))}",
        st_body,
    ))

    # 13. Important Precautions, Contraindications & Side Effects
    story.append(Paragraph("7. Contraindications, Interactions &amp; Important Precautions", st_h2))
    prec_tbl = Table(
        [
            [Paragraph("<b>Must Avoid (Contraindications)</b>", st_tbl_b), Paragraph(_safe("; ".join(safety["mustAvoid"])), st_tbl)],
            [Paragraph("<b>Consult Doctor First</b>", st_tbl_b), Paragraph(_safe("; ".join(safety["consultDoctorFirst"])), st_tbl)],
            [Paragraph("<b>Drug &amp; Food Interactions</b>", st_tbl_b), Paragraph(_safe("; ".join(safety["interactions"])), st_tbl)],
            [Paragraph("<b>Common Side Effects</b>", st_tbl_b), Paragraph(_safe("; ".join(safety["commonSideEffects"])), st_tbl)],
            [Paragraph("<b>Supervision &amp; Safety Summary</b>", st_tbl_b), Paragraph(_safe(f"{safety['clinicalSupervision']} {profile['safetySummary']}"), st_tbl)],
        ],
        colWidths=[4.6 * cm, 13.2 * cm],
    )
    prec_tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("BACKGROUND", (0, 0), (0, -1), AMBER_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(prec_tbl)

    # 14. Scientific References
    story.append(Paragraph("8. Scientific References &amp; Official Regulatory Sources", st_h2))
    for i, src in enumerate(profile.get("sources", []), start=1):
        story.append(Paragraph(f"[{i}] <b>{_safe(src.get('label'))}</b> — {_safe(src.get('url'))}", st_small))

    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "<b>Final Educational Notice:</b> All 3D tablet models, manufacturing sequences, molecular coordinates (PubChem / RCSB PDB), "
        "and electron probability cloud animations in this platform are educational research aids. Do not use this report for self-diagnosis or clinical dosing.",
        st_small,
    ))

    doc.build(story)
    return buf.getvalue()
