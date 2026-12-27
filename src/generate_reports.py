"""
Zippto Night Owl — Generate Publication-Grade PDF Reports:
  1. reports/Zippto_Night_Owl_CFO_Memo.pdf   (standalone 1-page CFO memo)
  2. reports/Zippto_Night_Owl_Full_Report.pdf (8-page report with the 1-page CFO memo as Page 1,
                                               plus M1–M7, Bonus analyses, and links)

All currency symbols inside core PDF fonts use 'Rs.' to avoid missing-glyph boxes.
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable, Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"
REPORTS = ROOT / "reports"

LIVE_URL = "https://8nj4czvbyzyfcmykxjz55q.streamlit.app/"
REPO_URL = "https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-"

# Palette
C_NAVY = colors.HexColor("#0F172A")
C_INDIGO = colors.HexColor("#4338CA")
C_TEAL = colors.HexColor("#0F766E")
C_CORAL = colors.HexColor("#B91C1C")
C_SLATE = colors.HexColor("#475569")
C_MUTED = colors.HexColor("#64748B")
C_LIGHT = colors.HexColor("#F8FAFC")
C_BORDER = colors.HexColor("#CBD5E1")
C_CALLOUT = colors.HexColor("#ECFDF5")
C_INDIGO_BG = colors.HexColor("#EEF2FF")


def clean_txt(val) -> str:
    return str(val).replace("₹", "Rs. ")


def styles():
    return {
        "kicker": ParagraphStyle("kicker", fontName="Helvetica-Bold", fontSize=7.4, textColor=C_INDIGO, spaceAfter=2, leading=9),
        "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=18, textColor=C_NAVY, spaceAfter=4, leading=21),
        "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=9.0, textColor=C_SLATE, spaceAfter=7, leading=12.2),
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=12.5, textColor=C_NAVY, spaceBefore=6, spaceAfter=4, leading=15),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=9.1, textColor=C_INDIGO, spaceBefore=6, spaceAfter=2.5, leading=11.5),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=8.3, textColor=C_NAVY, leading=11.4, spaceAfter=4),
        "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=7.45, textColor=C_NAVY, leading=9.75, leftIndent=10, firstLineIndent=-6, spaceAfter=1.8),
        "small": ParagraphStyle("small", fontName="Helvetica", fontSize=6.85, textColor=C_MUTED, leading=8.9, spaceAfter=2),
        "kpi_lbl": ParagraphStyle("kpi_lbl", fontName="Helvetica-Bold", fontSize=6.5, textColor=C_SLATE, alignment=TA_CENTER, leading=7.8),
        "kpi_sub": ParagraphStyle("kpi_sub", fontName="Helvetica", fontSize=6.2, textColor=C_MUTED, alignment=TA_CENTER, leading=7.3),
        "callout": ParagraphStyle("callout", fontName="Helvetica", fontSize=8.2, textColor=C_NAVY, leading=11.1),
    }


def make_table(data, col_widths, right_cols=None, header_bg=C_NAVY, font_size=6.8, pad=3.0, bold_first_row_html=False):
    right_cols = set(right_cols or [])
    wrapped = []
    for r_idx, row in enumerate(data):
        out = []
        for c_idx, cell in enumerate(row):
            if isinstance(cell, Paragraph):
                out.append(cell)
            elif r_idx == 0:
                out.append(Paragraph(
                    clean_txt(cell),
                    ParagraphStyle("thc", fontName="Helvetica-Bold", fontSize=font_size, textColor=colors.white,
                                   leading=font_size + 1.5, alignment=TA_RIGHT if c_idx in right_cols else TA_LEFT),
                ))
            else:
                out.append(Paragraph(
                    clean_txt(cell),
                    ParagraphStyle("tdc", fontName="Helvetica", fontSize=font_size, textColor=C_NAVY,
                                   leading=font_size + 1.6, alignment=TA_RIGHT if c_idx in right_cols else TA_LEFT),
                ))
        wrapped.append(out)
    t = Table(wrapped, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.35, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def cfo_memo_elements(W, st):
    """Build exact 1-page CFO Decision Memo flowables (used standalone and as Page 1 of Full Report)."""
    elems = []
    hdr = Table(
        [[
            Paragraph("<b>DECISION MEMO  |  ZIPPTO NIGHT OWL (00:00–04:00 IST)</b>",
                      ParagraphStyle("hb", fontName="Helvetica-Bold", fontSize=8.5, textColor=colors.white)),
            Paragraph("23 Nov 2026 (W16 Close)  |  <b>1-PAGE BRIEF</b>",
                      ParagraphStyle("hbr", fontName="Helvetica", fontSize=7.6, textColor=colors.HexColor("#CBD5E1"), alignment=TA_RIGHT)),
        ]],
        colWidths=[W * 0.64, W * 0.36],
    )
    hdr.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
    ]))
    elems.append(hdr)
    elems.append(Spacer(1, 4.5))

    meta = Paragraph(
        "<b>TO:</b> CFO, VP Growth &nbsp;|&nbsp; <b>FROM:</b> Data Analytics &nbsp;|&nbsp; "
        f"<b>LIVE DASHBOARD:</b> <a href='{LIVE_URL}' color='#4338CA'><u>8nj4czvbyzyfcmykxjz55q.streamlit.app</u></a> &nbsp;|&nbsp; "
        f"<b>REPO:</b> <a href='{REPO_URL}' color='#4338CA'><u>GitHub</u></a>",
        ParagraphStyle("meta", fontName="Helvetica", fontSize=7.3, textColor=C_SLATE, spaceAfter=3.5),
    )
    elems.append(meta)

    dec = Table([[Paragraph(
        "<b>DECISION: CONDITIONAL KEEP — DO NOT SHUT DOWN BLINDLY, AND DO NOT KEEP FREE DELIVERY.</b><br/>"
        "End the Rs. 0 free-delivery waiver immediately (restore Rs. 25 fee; test Rs. 35 or Rs. 399 MOV), "
        "<b>keep Bengaluru &amp; Mumbai operating</b> (right-sizing Mumbai hubs), and <b>consolidate Gurugram &amp; Hyderabad from 4 to 2 night hubs</b> "
        "(or pause them if 15-min SLA slips). This flips 8-week night contribution margin from <b>−Rs. 6.32L</b> to an estimated <b>+Rs. 3.24L to +Rs. 6.62L</b> "
        "(<b>+Rs. 21.0L to +Rs. 43.0L annualized</b>, under 20%–0% distance-churn).",
        ParagraphStyle("dec", fontName="Helvetica", fontSize=8.2, textColor=C_NAVY, leading=11.0),
    )]], colWidths=[W])
    dec.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_CALLOUT),
        ("LINEBEFORE", (0, 0), (0, -1), 4, C_TEAL),
        ("BOX", (0, 0), (-1, -1), 0.5, C_TEAL),
        ("TOPPADDING", (0, 0), (-1, -1), 5.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elems.append(dec)
    elems.append(Spacer(1, 5.5))

    kpis = [
        ("NIGHT CM / ORDER", "−Rs. 21.52", "vs +Rs. 97.17 day"),
        ("VARIABLE CM / ORDER", "+Rs. 48.71", "+Rs. 61.99 @ Rs. 25 fee"),
        ("8-WK NIGHT TOTAL CM", "−Rs. 6.32L", "83.8% loss in GGN + HYD"),
        ("FREE-DELIV W16 LIFT", "−0.03%", "down from +36.6% in W9"),
        ("DAY HABIT SPILLOVER", "+0.03 ord", "p = 0.275 (not sig.)"),
    ]
    kt = Table([
        [Paragraph(a, st["kpi_lbl"]) for a, _, _ in kpis],
        [Paragraph(b, ParagraphStyle("kv", fontName="Helvetica-Bold", fontSize=11.0,
                                     textColor=C_CORAL if "−" in b else C_TEAL, alignment=TA_CENTER, leading=13))
         for _, b, _ in kpis],
        [Paragraph(c, st["kpi_sub"]) for _, _, c in kpis],
    ], colWidths=[W / 5] * 5)
    kt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.4, C_BORDER),
        ("LINEABOVE", (0, 0), (-1, 0), 1.5, C_NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    elems.append(kt)
    elems.append(Spacer(1, 5))

    elems.append(Paragraph("THREE PIECES OF EVIDENCE (WHO IS RIGHT? PARTLY THE CFO — GROWTH IS WRONG ON FREE DELIVERY)", st["h2"]))
    ev = [
        "<b>1. Nights burn cash because of LOW STORE DENSITY, not broken unit economics (M2):</b> "
        "Every night order contributes <b>+Rs. 48.71 before fixed store cost</b> (+Rs. 61.99 in the Rs. 25-fee control group; Rs. 113.71 net rev − Rs. 58 rider − Rs. 7 packaging). "
        "The Rs. 2,300/store-night fixed cost (Rs. 20.61L across 896 store-nights) drives the entire −Rs. 6.32L loss. "
        "<b>83.8% of losses come from just two low-density cities:</b> Hyderabad (−Rs. 52.14/ord, 22.6 ord/store-night) and Gurugram (−Rs. 50.65/ord, 23.4). "
        "Bengaluru (45.0 ord/store-night, −Rs. 1.77/ord; SBEN01 already +Rs. 0.25/ord) and Mumbai (40.1 ord/store-night, −Rs. 9.41/ord) "
        "are already near or <b>above the Rs. 25-fee breakeven of ~37.1 orders/store-night</b>.",
        "<b>2. The free-delivery waiver destroys margin and its demand lift completely evaporated (M4):</b> "
        "Across 42,000 randomized users (SRM p = 0.339; 100% fee compliance), free delivery drove +14.855% night orders/user over 8 weeks (p = 1.66e−10), "
        "but <b>variable contribution margin fell −Rs. 12.48/user (−31.0%, p = 5.5e−48)</b> and total Day+Night variable CM fell −Rs. 7.47/user (p = 0.020). "
        "Weekly lift shows <b>severe novelty decay</b> (−4.26 pp/wk, p = 0.0022, R<super>2</super> = 0.815): "
        "<b>+36.6% (W9) → +27.2% (W10) → +12.1% (W11) → +7.5% (W15, NS) → −0.03% (W16, p = 0.994)</b>. "
        "Meanwhile, full-price control orders grew gently from 3,334/wk to 3,539/wk.",
        "<b>3. Growth's daytime habit-building thesis is NOT supported by the data (Bonus A):</b> "
        "Night users do not place more daytime orders than non-night users (pre-launch: 3.45 vs 3.40, p = 0.130; post-launch: 3.44 vs 3.44, p = 0.960; "
        "within-user DiD: −0.053 ord, p = 0.089 — mild substitution risk for 2+ night orderers). "
        "In the randomized experiment, daytime spillover is zero within noise: "
        "+0.033 orders/user (95% CI: [−0.026, +0.091], p = 0.275; CUPED p = 0.112). "
        "High night repeat rate (85.7%) reflects loyal late-night buyers already willing to pay Rs. 25 — not a daytime acquisition funnel.",
    ]
    for e in ev:
        elems.append(Paragraph(e, st["bullet"]))
    elems.append(Spacer(1, 3))

    img1 = Image(str(CHARTS / "03_city_night_cm_and_breakeven.png"), width=W * 0.49, height=W * 0.175)
    img2 = Image(str(CHARTS / "04_experiment_weekly_lift_novelty.png"), width=W * 0.49, height=W * 0.175)
    ctbl = Table([[img1, img2]], colWidths=[W * 0.50, W * 0.50])
    ctbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 1), ("RIGHTPADDING", (0, 0), (-1, -1), 1)]))
    elems.append(ctbl)
    elems.append(Spacer(1, 3))

    elems.append(Paragraph("QUANTIFIED OPTIONS — 8-WEEK PROJECTED NIGHT CONTRIBUTION MARGIN (AT CONTROL ORDER RATE, 42K USERS)", st["h2"]))
    scen_data = [
        ["Option", "Hubs", "Fee", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad", "8-Wk Total CM", "Est. Annualized"],
        ["Status Quo (W9–W16 actual)", "16", "50% Rs.0", "−Rs. 17.8k", "−Rs. 84.4k", "−Rs. 265.4k", "−Rs. 263.9k", "−Rs. 6.32L", "−Rs. 41.1L"],
        ["A. End Free Delivery Only", "16", "Rs. 25", "+Rs. 72.6k", "−Rs. 9.1k", "−Rs. 222.5k", "−Rs. 209.3k", "−Rs. 3.68L", "−Rs. 23.9L"],
        ["B. End Waiver + 2 Hubs/City*", "8", "Rs. 25", "+Rs. 330.2k", "+Rs. 248.5k", "+Rs. 35.1k", "+Rs. 48.3k", "+Rs. 6.62L", "+Rs. 43.0L"],
        ["C. Conservative (20% churn)*", "8", "Rs. 25", "+Rs. 212.5k", "+Rs. 147.3k", "−Rs. 23.4k", "−Rs. 12.9k", "+Rs. 3.24L", "+Rs. 21.0L"],
        ["D. Recommended Hybrid (4/3/2/2)", "11", "Rs. 25", "+Rs. 72.6k", "+Rs. 119.7k", "+Rs. 35.1k", "+Rs. 48.3k", "+Rs. 2.76L", "+Rs. 17.9L"],
    ]
    elems.append(make_table(
        scen_data,
        [W * 0.25, W * 0.06, W * 0.08, W * 0.10, W * 0.10, W * 0.105, W * 0.105, W * 0.10, W * 0.10],
        right_cols={1, 3, 4, 5, 6, 7, 8}, font_size=6.45, pad=2.5,
    ))
    elems.append(Paragraph(
        "<i>*Row B assumes 100% demand retained after closing half the hubs; Row C stress-tests 20% distance-churn. "
        "Row D keeps 4 BLR hubs (protects SLA), 3 MUM, 2 GGN, 2 HYD (saves 5 × 56 × Rs. 2,300 = Rs. 6.44L / 8 wks).</i>",
        st["small"],
    ))
    elems.append(Spacer(1, 3.5))

    elems.append(Paragraph("KEY RISKS &amp; 30-DAY EXECUTION GUARDRAILS", st["h2"]))
    risks = [
        "<b>Hub-consolidation SLA &amp; churn risk:</b> Doubling catchment per hub in GGN/HYD could push delivery times past the 15-min promise (currently 80.3% on-time vs 66.6% day at 10-min promise). "
        "<i>Mitigation:</i> Pilot 4→2 consolidation in HYD &amp; GGN for 4 weeks first; roll back a hub if on-time % drops below 72% or refunds exceed 3.5%.",
        "<b>Experiment blind spot — shared rider pool (SUTVA):</b> Free-delivery and control orders share the same night riders and stores, so free-delivery demand could slightly slow control deliveries (actuals matched: 12.51 vs 12.52 min). Ending the waiver removes this risk.",
        "<b>Data &amp; accounting caveats:</b> Fixed store cost (Rs. 2,300/store-night) applies to 56 exact operating nights (28 Sep–22 Nov 2026; 0 zero-order store-nights). Sensitivity deducting 22% goods margin on refunded GMV lowers night CM/order by Rs. 2.84 (to −Rs. 24.36) — conclusions unchanged.",
        "<b>Next 30 days:</b> (1) Immediately sunset Rs. 0 fee waiver; (2) A/B test Rs. 25 vs Rs. 35 night fee (or Rs. 399 MOV) to cut breakeven from 37 → 32 ord/store-night; (3) Consolidate GGN/HYD to 2 hubs &amp; MUM to 3 hubs, track SLA weekly; (4) Exit GGN/HYD nights only if consolidated hubs still miss 37 ord/store-night after 4 weeks.",
    ]
    for r in risks:
        elems.append(Paragraph(r, st["bullet"]))
    return elems


def draw_report_chrome(canvas, doc):
    """Subtle running header & footer on Pages 2+ of the Full Report (Page 1 is standalone CFO memo)."""
    if doc.page == 1:
        return
    canvas.saveState()
    w, h = A4
    # Header line
    canvas.setStrokeColor(C_BORDER)
    canvas.setLineWidth(0.4)
    canvas.line(1.25 * cm, h - 0.92 * cm, w - 1.25 * cm, h - 0.92 * cm)
    canvas.setFont("Helvetica-Bold", 6.8)
    canvas.setFillColor(C_SLATE)
    canvas.drawString(1.25 * cm, h - 0.78 * cm, "ZIPPTO NIGHT OWL  ·  ANALYTICS REPORT")
    canvas.setFont("Helvetica", 6.8)
    canvas.setFillColor(C_MUTED)
    canvas.drawRightString(w - 1.25 * cm, h - 0.78 * cm, "India AI Open · Round 2 (Data Analyst Build)")

    # Footer
    canvas.line(1.25 * cm, 0.75 * cm, w - 1.25 * cm, 0.75 * cm)
    canvas.setFont("Helvetica", 6.6)
    canvas.drawString(1.25 * cm, 0.48 * cm, "Live Dashboard: 8nj4czvbyzyfcmykxjz55q.streamlit.app  ·  Source SQL: sql/01–05_*.sql")
    canvas.setFont("Helvetica-Bold", 6.8)
    canvas.setFillColor(C_NAVY)
    canvas.drawRightString(w - 1.25 * cm, 0.48 * cm, f"Page {doc.page} of 8")
    canvas.restoreState()


def build_cfo_memo(st):
    out_path = REPORTS / "Zippto_Night_Owl_CFO_Memo.pdf"
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=1.25 * cm, rightMargin=1.25 * cm,
        topMargin=0.85 * cm, bottomMargin=0.75 * cm,
        title="Zippto Night Owl — CFO Decision Memo",
    )
    W = A4[0] - 2.5 * cm
    doc.build(cfo_memo_elements(W, st))
    print(f"Wrote {out_path}")


def build_full_report(st):
    out_path = REPORTS / "Zippto_Night_Owl_Full_Report.pdf"
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=1.25 * cm, rightMargin=1.25 * cm,
        topMargin=1.18 * cm, bottomMargin=0.98 * cm,
        title="Zippto Night Owl — Complete Report (incl. 1-Page CFO Memo)",
    )
    W = A4[0] - 2.5 * cm
    story = []

    # ---- PAGE 1: EMBEDDED 1-PAGE CFO DECISION MEMO (M6) ----
    story.extend(cfo_memo_elements(W, st))
    story.append(PageBreak())

    # ---- PAGE 2: REPORT OVERVIEW + M1 DATA QUALITY ----
    story.append(Paragraph("INDIA AI OPEN  ·  ROUND 2  ·  DATA ANALYST (BUILD)", st["kicker"]))
    story.append(Paragraph("Zippto Night Owl: Full Analysis Report", st["title"]))
    story.append(Paragraph(
        "Complete technical backing for the Page 1 CFO Decision Memo: data cleaning audit (M1), unit economics &amp; breakeven (M2), "
        "SQL-verified answers to all 12 business questions (M3), free-delivery A/B experiment (M4), bonus spillover &amp; 4-week forecast, and AI judgment log (M7).<br/>"
        "<b>Data Window:</b> 3 Aug – 22 Nov 2026 (16 weeks, IST)  |  <b>Launch:</b> 28 Sep 2026 (Week 9)  |  <b>Cities:</b> Bengaluru, Mumbai, Gurugram, Hyderabad<br/>"
        f"<b>Live Dashboard:</b> <a href='{LIVE_URL}' color='#4338CA'><u>{LIVE_URL}</u></a>  |  "
        f"<b>GitHub Repo:</b> <a href='{REPO_URL}' color='#4338CA'><u>Zippto Night Owl Repository</u></a>",
        st["subtitle"],
    ))
    story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))

    story.append(Paragraph("1. Data Quality Audit &amp; Cleaning Pipeline (M1)", st["h1"]))
    story.append(Paragraph(
        "All cleaning executes reproducibly in DuckDB SQL (<b>sql/01_cleaning_and_schema.sql</b>) via <b>src/pipeline.py</b>. "
        "Timestamps (UTC→IST) and city spellings are standardized <i>before</i> deduplicating on <code>order_id</code>, "
        "because 2,569 of the 3,702 duplicate rows differ only in raw city spelling or source timezone format. "
        "All 8 automated post-clean integrity assertions returned <b>0 violations</b>.",
        st["body"],
    ))
    dq_df = pd.read_csv(TABLES / "m1_data_quality_summary.csv")
    dq_rows = [["Issue", "Raw Affected", "After Clean", "Fix & Impact"]]
    for _, r in dq_df.iterrows():
        dq_rows.append([r["issue"], f"{int(r['raw_rows_affected']):,}", str(int(r["after_clean_affected"])), r["fix"]])
    story.append(make_table(dq_rows, [W * 0.25, W * 0.11, W * 0.09, W * 0.55], right_cols={1, 2}, font_size=6.55, pad=3.0))
    story.append(Spacer(1, 7))
    story.append(Image(str(CHARTS / "08_m1_cleaning_waterfall.png"), width=W * 0.96, height=W * 0.37))
    story.append(Paragraph("<i>Figure 1: Row-count waterfall from 340,249 raw CSV rows to 316,981 clean delivered orders. City spellings standardized from 13 raw variants to 4 canonical names with 0 mismatches vs stores.csv.</i>", st["small"]))
    story.append(PageBreak())

    # ---- PAGE 3: M3 THE 12 BUSINESS QUESTIONS ----
    story.append(Paragraph("2. The 12 Business Questions — Verified Answer Table (M3)", st["h1"]))
    story.append(Paragraph(
        "Every answer below is produced directly by executing <b>sql/02_twelve_questions.sql</b> in DuckDB against cleaned, deduplicated, IST-normalized delivered orders. "
        "Night = 00:00–04:00 IST. Since launch = &gt;= 2026-09-28 00:00 IST (8 exact weeks / 56 operating nights).",
        st["body"],
    ))
    q_table = [
        ["#", "Business Question", "Verified Answer", "SQL Logic (sql/02_twelve_questions.sql)"],
        ["1", "Delivered orders after cleaning (all 16 weeks)", "<b>316,981</b> orders", "COUNT(*) FROM fact_delivered_orders"],
        ["2", "Net GMV (GMV − refunds) by city since launch, ranked",
         "1. Bengaluru: <b>Rs. 32,123,771.74</b> (58,749)<br/>2. Mumbai: <b>Rs. 29,164,027.49</b> (53,326)<br/>3. Gurugram: <b>Rs. 17,017,372.66</b> (31,009)<br/>4. Hyderabad: <b>Rs. 16,815,852.52</b> (30,642)",
         "SUM(net_gmv) GROUP BY city ORDER BY net_gmv DESC"],
        ["3", "Share of orders since launch that are night (%)", "<b>16.8904%</b> (29,343 of 173,726 orders)", "100.0 * SUM(day_part='Night') / COUNT(*)"],
        ["4", "Average order value (GMV) night vs day since launch", "Night: <b>Rs. 475.08</b> &nbsp;|&nbsp; Day: <b>Rs. 575.30</b><br/>(Net AOV: Night Rs. 462.16 | Day Rs. 564.89)", "AVG(gmv) GROUP BY day_part"],
        ["5", "On-time % (delivered &lt;= promised min) night vs day", "Night: <b>80.3122%</b> (15m SLA, avg 12.51m)<br/>Day: <b>66.5840%</b> (10m SLA, avg 9.12m)", "100.0 * AVG(is_on_time)"],
        ["6", "Contribution margin / order night vs day (incl. all store-nights)", "Night: <b>−Rs. 21.52</b> (pre-store +Rs. 48.71)<br/>Day: <b>+Rs. 97.17</b><br/>(896 store-nights; 0 empty; Rs. 2,060,800 cost)", "(SUM(cm_before_store) − store_cost) / orders via store_night_spine"],
        ["7", "City with most negative CM per night order", "<b>Hyderabad (−Rs. 52.14/ord)</b><br/>(GGN −50.65 | MUM −9.41 | BLR −1.77)", "GROUP BY city JOIN store_night_spine ORDER BY cm ASC"],
        ["8", "Night repeat rate (% with &gt;=2 night orders since launch)", "<b>85.7159%</b> (7,687 of 8,968 night users)", "COUNT(night_orders &gt;= 2) / COUNT(*) in cust_night"],
        ["9", "Refund rate (refunded GMV / gross GMV) night vs day", "Night: <b>2.7188%</b> (Rs. 378,998.28 / 13.94M)<br/>Day: <b>1.8104%</b> (Rs. 1,503,782.75 / 83.06M)", "Refunds joined via parent_order_id = REPLACE(order_id,'-R','')"],
        ["10", "Duplicate order rows removed", "<b>3,702</b> rows (1,133 exact + 2,569 differing)", "COUNT(*) − COUNT(DISTINCT order_id) FROM raw_orders"],
        ["11", "Raw rows with timestamps stamped in UTC", "<b>102,224</b> rows (30.0439% of raw)", "WHERE source_system='legacy_pos' OR ENDS_WITH(created_at,'Z')"],
        ["12", "Experiment: night orders/user &amp; % lift vs control", "Free Delivery: <b>0.746706</b> (15,754 / 21,098)<br/>Control: <b>0.650129</b> (13,589 / 20,902)<br/>Lift: <b>+14.855%</b> (p = 1.66e−10)", "LEFT JOIN fact_delivered_orders ON dim_experiment"],
    ]
    story.append(make_table(q_table, [W * 0.04, W * 0.30, W * 0.35, W * 0.31], font_size=6.6, pad=3.2))
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        "<i>Operating store-nights note (Q6): 2026-11-23 (00:00–05:03 IST) contains only 36 refund rows (+6h timestamp from Nov 22 evening orders) and 0 delivered orders. "
        "Using the exact 56 operating nights (Sep 28–Nov 22) × 16 night-enabled stores gives 896 store-nights (0 zero-order) and Rs. 2,060,800 total night store cost. "
        "Full executable queries are expandable in Tab 4 of the live dashboard and stored in sql/02_twelve_questions.sql.</i>",
        st["small"],
    ))
    story.append(Spacer(1, 8))
    story.append(Image(str(CHARTS / "07_night_demand_patterns.png"), width=W * 0.96, height=W * 0.35))
    story.append(Paragraph("<i>Figure 2: Post-launch night demand by day of week (Fri–Sun peak) and total weekly delivered night orders (W9–W16).</i>", st["small"]))
    story.append(PageBreak())

    # ---- PAGE 4: M2 UNIT ECONOMICS ----
    story.append(Paragraph("3. Unit Economics &amp; Breakeven Analysis (M2)", st["h1"]))
    story.append(Paragraph(
        "Official margin formula (<code>cost_sheet.json</code>): "
        "<b>Net Revenue = 22% × (GMV − Discount) + Delivery Fee</b>. "
        "<b>Contribution Margin = Net Revenue − Rider Cost − Packaging (Rs. 7) − Allocated Night Store Cost (Rs. 2,300 / store-night orders)</b>. "
        "Rider cost is Rs. 58/order (00–04 IST), Rs. 42/order (04–06 &amp; 22–24 IST), and Rs. 34/order (06–22 IST).",
        st["body"],
    ))
    story.append(Image(str(CHARTS / "01_cm_waterfall_night_vs_day.png"), width=W * 0.95, height=W * 0.365))
    story.append(Paragraph("<i>Figure 3: Margin build-up per order (Day vs. Night, W9–W16). Night delivery earns +Rs. 48.71 variable CM/order before fixed store overhead.</i>", st["small"]))
    story.append(Spacer(1, 6))

    hb = pd.read_csv(TABLES / "m2_ue_by_hour_band.csv")
    hb_rows = [["Hour Band", "Orders", "AOV", "Disc", "Fee", "Net Rev", "Rider", "Store Cost", "CM (var)", "CM (net)", "Total CM"]]
    for _, r in hb.iterrows():
        hb_rows.append([
            r["hour_band"], f"{int(r['orders']):,}", f"{r['avg_gmv']:.1f}", f"{r['avg_discount']:.1f}",
            f"{r['avg_delivery_fee']:.1f}", f"{r['avg_net_revenue']:.2f}", f"{r['avg_rider_cost']:.0f}",
            f"{r['avg_store_cost']:.2f}", f"{r['avg_cm_before_store']:+.2f}", f"{r['avg_cm']:+.2f}", f"Rs. {r['total_cm']:,.0f}",
        ])
    story.append(make_table(hb_rows, [W * 0.17, W * 0.08, W * 0.07, W * 0.06, W * 0.06, W * 0.08, W * 0.06, W * 0.09, W * 0.09, W * 0.09, W * 0.15],
                            right_cols={1, 2, 3, 4, 5, 6, 7, 8, 9, 10}, font_size=6.5, pad=2.8))
    story.append(Spacer(1, 6))
    story.append(Image(str(CHARTS / "02_cm_by_hour_24h.png"), width=W * 0.95, height=W * 0.36))
    story.append(Paragraph("<i>Figure 4: Full 24-hour contribution margin curve (IST). Hours 00–03 are uniformly −Rs. 21.2 to −Rs. 21.8/order after fixed store cost, while remaining +Rs. 48.2 to +Rs. 49.2/order before store cost.</i>", st["small"]))
    story.append(PageBreak())

    # ---- PAGE 5: CITY BREAKEVEN & ALL 16 NIGHT STORES ----
    story.append(Paragraph("3.2 City-Level Breakeven &amp; Full 16-Store Night P&amp;L", st["h1"]))
    be = pd.read_csv(TABLES / "m2_city_breakeven.csv")
    be_rows = [["City", "Night Ord", "Ord/Store-Night", "AOV", "CM var (Blend)", "BE Ord (Blend)", "CM var (Rs.25)", "BE Ord (Rs.25)", "Actual CM/Ord", "Total Night CM"]]
    for _, r in be.iterrows():
        be_rows.append([
            r["city"], f"{int(r['night_orders']):,}", f"{r['orders_per_store_night']:.1f}", f"Rs. {r['avg_gmv']:.1f}",
            f"Rs. {r['avg_cm_var']:.2f}", f"{r['breakeven_orders_per_store_night']:.1f}",
            f"Rs. {r['ctrl_cm_var']:.2f}", f"{r['ctrl_be_orders']:.1f}",
            f"{r['avg_cm_total']:+.2f}", f"Rs. {r['total_cm']:,.0f}",
        ])
    story.append(make_table(be_rows, [W * 0.11, W * 0.09, W * 0.11, W * 0.09, W * 0.10, W * 0.10, W * 0.10, W * 0.10, W * 0.10, W * 0.10],
                            right_cols={1, 2, 3, 4, 5, 6, 7, 8, 9}, font_size=6.35, pad=2.8))
    story.append(Spacer(1, 5))
    story.append(Image(str(CHARTS / "03_city_night_cm_and_breakeven.png"), width=W * 0.95, height=W * 0.34))
    story.append(Paragraph(
        "<b>Sensitivity check (refunds deducted from goods margin):</b> Subtracting 22% gross margin on refunded GMV reduces night CM/order by Rs. 2.84 (from −Rs. 21.52 to −Rs. 24.36) and day CM/order by Rs. 2.29 (+Rs. 97.17 to +Rs. 94.88). "
        "Notice <b>SBEN01 (Bengaluru)</b> is already margin-positive (<b>+Rs. 0.25/order, +Rs. 637 total</b>) even under 50% free delivery.",
        st["body"],
    ))
    st_df = pd.read_csv(TABLES / "m2_ue_by_store.csv")
    st_rows = [["Store ID", "City", "Active Nights", "Night Orders", "Ord/Night", "AOV", "CM var/Ord", "Store Cost/Ord", "CM/Ord", "Total Night CM"]]
    for _, r in st_df.iterrows():
        st_rows.append([
            r["store_id"], r["city"], str(int(r["active_nights"])), f"{int(r['night_orders']):,}",
            f"{r['orders_per_night']:.2f}", f"Rs. {r['avg_gmv']:.1f}", f"Rs. {r['cm_before_store_per_order']:.2f}",
            f"Rs. {r['store_cost_per_order']:.2f}", f"{r['cm_per_order']:+.2f}", f"Rs. {r['total_cm']:,.0f}",
        ])
    story.append(Paragraph("Complete Store-Level Night P&amp;L (All 16 Night-Enabled Dark Stores, W9–W16)", st["h2"]))
    story.append(make_table(st_rows, [W * 0.09, W * 0.11, W * 0.08, W * 0.10, W * 0.09, W * 0.09, W * 0.10, W * 0.11, W * 0.09, W * 0.14],
                            right_cols={2, 3, 4, 5, 6, 7, 8, 9}, font_size=6.2, pad=2.3))
    story.append(PageBreak())

    # ---- PAGE 6: M4 EXPERIMENT READOUT ----
    story.append(Paragraph("4. Free-Delivery Experiment Readout (M4)", st["h1"]))
    story.append(Paragraph(
        "<b>Design:</b> 42,000 existing customers assigned on 28 Sep 2026 to <code>free_delivery</code> (n = 21,098; Rs. 0 night fee) vs. <code>control</code> (n = 20,902; Rs. 25 night fee). "
        "<b>Compliance:</b> 100.0% — all 15,754 treatment night orders paid Rs. 0; all 13,589 control night orders paid Rs. 25; all day orders paid Rs. 15. "
        "<b>SRM &amp; Balance:</b> Overall chi<super>2</super> = 0.91 (p = 0.339), city SRM p = 0.24–0.96, city mix p = 0.493. All pre-launch order/GMV/discount/CM covariates balanced (p &gt; 0.48, |SMD| &lt; 0.007). "
        "One minor flag: account tenure differs by −2.95 days (253.6 vs 256.6, SMD = −0.0255, p = 0.0088) — practically negligible given N = 42,000 and identical prior behavior.",
        st["body"],
    ))
    eff = pd.read_csv(TABLES / "m4_experiment_effects.csv")
    keep_metrics = {
        "Night conversion (% users ≥1 order)",
        "Night repeat (% users ≥2 orders)",
        "Night orders per assigned user",
        "Night orders per assigned user (CUPED)",
        "Night orders per night-ordering user",
        "Night GMV per assigned user (INR)",
        "Night AOV / GMV per order (INR)",
        "Night CM (pre-store) per order (INR)",
        "Night CM (pre-store) per assigned user (INR)",
        "Day orders per assigned user (W9–W16)",
        "Day orders DiD (Post − Pre) per user",
        "TOTAL orders per assigned user (Day+Night)",
        "TOTAL CM (pre-store) per assigned user (INR)",
    }
    eff_sub = eff[eff["metric"].isin(keep_metrics)]
    eff_rows = [["Metric", "Free Deliv", "Control", "Diff", "Lift %", "95% CI", "p-value"]]
    for _, r in eff_sub.iterrows():
        eff_rows.append([
            r["metric"].replace("≥", ">=").replace("−", "-"),
            f"{r['free_delivery']:.4f}", f"{r['control']:.4f}", f"{r['abs_diff']:+.4f}",
            f"{r['rel_lift_pct']:+.2f}%" if pd.notna(r["rel_lift_pct"]) else "-",
            f"[{r['ci_95_low']:+.4f}, {r['ci_95_high']:+.4f}]",
            f"{r['p_value']:.3g}" + ("*" if r["significant_5pct"] else ""),
        ])
    story.append(make_table(eff_rows, [W * 0.33, W * 0.10, W * 0.10, W * 0.09, W * 0.09, W * 0.19, W * 0.10],
                            right_cols={1, 2, 3, 4, 5, 6}, font_size=6.3, pad=2.6))
    story.append(Paragraph("<i>* p &lt; 0.05. Order-level AOV &amp; CM confirmed with customer-clustered SEs (AOV p = 0.708; CM pre-store −Rs. 24.73, p ≈ 0).</i>", st["small"]))
    story.append(Spacer(1, 5))
    story.append(Image(str(CHARTS / "04_experiment_weekly_lift_novelty.png"), width=W * 0.95, height=W * 0.34))
    story.append(Paragraph(
        "<b>Novelty Decay Discovery (CRITICAL):</b> Pooling all 8 weeks hides a textbook novelty collapse. "
        "Treatment lift decays at <b>−4.26 percentage points per week (p = 0.0022, R<super>2</super> = 0.815)</b>: "
        "W9 +36.6% → W10 +27.2% → W11 +12.1% → W12 +14.4% → W13 +10.2% → W14 +12.5% → <b>W15 +7.5% (p = 0.062) → W16 −0.03% (p = 0.994)</b>. "
        "Control order rate drifted upward (+0.00047/user/wk, p = 0.227; 3,334 → 3,539 implied orders/wk), while treatment fell sharply (−0.00291/user/wk, p = 0.0017).",
        st["body"],
    ))
    hte = pd.read_csv(TABLES / "m4_hte_by_city.csv")
    hte_rows = [["City", "n (Treat)", "n (Ctrl)", "Ord/User T", "Ord/User C", "Lift %", "p-val", "CM var Δ/User", "Day Ord Δ"]]
    for _, r in hte.iterrows():
        hte_rows.append([
            r["city"], f"{int(r['n_treat']):,}", f"{int(r['n_ctrl']):,}", f"{r['night_ord_treat']:.4f}", f"{r['night_ord_ctrl']:.4f}",
            f"{r['night_ord_lift_pct']:+.2f}%", f"{r['night_ord_p']:.3g}", f"Rs. {r['night_cm_var_diff_inr']:+.2f}", f"{r['day_ord_diff']:+.4f}",
        ])
    story.append(Paragraph("4.2 Heterogeneous Treatment Effects by City", st["h2"]))
    story.append(make_table(hte_rows, [W * 0.13, W * 0.10, W * 0.10, W * 0.11, W * 0.11, W * 0.10, W * 0.10, W * 0.13, W * 0.12],
                            right_cols={1, 2, 3, 4, 5, 6, 7, 8}, font_size=6.3, pad=2.5))
    story.append(PageBreak())

    # ---- PAGE 7: BONUS ANALYSES ----
    story.append(Paragraph("5. Bonus Analyses: Daytime Spillover &amp; 4-Week Demand Forecast", st["h1"]))
    story.append(Paragraph("5.1 Do Night Users Order More During the Day Too? (Selection vs. Causal Check)", st["h2"]))
    story.append(Image(str(CHARTS / "05_bonus_day_spillover.png"), width=W * 0.96, height=W * 0.35))
    story.append(Paragraph(
        "<b>Finding: NO.</b> Night users (n = 8,968) had virtually identical pre-launch daytime volume vs non-night users (3.45 vs 3.40 orders, p = 0.130) "
        "and identical post-launch daytime volume (3.44 vs 3.44, p = 0.960). "
        "Within-user DiD shows heavy night users (2–3 and 4+ night orders) slightly <i>reduced</i> daytime orders (−0.031 and −0.032, overall DiD p = 0.089 — slight substitution risk). "
        "Causally, the free-delivery nudge produced no significant daytime lift (ITT: +0.033 orders, p = 0.275; DiD: +0.039, p = 0.125; CUPED: +0.037, p = 0.112, 40.1% variance reduction).",
        st["body"],
    ))
    story.append(Spacer(1, 3))
    story.append(Paragraph("5.2 4-Week Night Demand Forecast (Weeks 17–20: 23 Nov – 20 Dec 2026)", st["h2"]))
    story.append(Image(str(CHARTS / "06_bonus_4w_forecast.png"), width=W * 0.96, height=W * 0.51))
    bt = pd.read_csv(TABLES / "bonus_forecast_backtest.csv")
    bt_rows = [["City", "Train Days", "Test Days", "Daily MAE", "Daily RMSE", "Daily MAPE %", "2-Wk Err %", "Trend (ord/wk)"]]
    for _, r in bt.iterrows():
        bt_rows.append([r["city"], str(int(r["train_days"])), str(int(r["test_days"])), f"{r['daily_mae']:.2f}", f"{r['daily_rmse']:.2f}",
                        f"{r['daily_mape_pct']:.2f}%", f"{r['two_week_total_err_pct']:.2f}%", f"{r['trend_orders_per_week']:+.2f}"])
    story.append(make_table(bt_rows, [W * 0.14, W * 0.10, W * 0.10, W * 0.11, W * 0.11, W * 0.13, W * 0.13, W * 0.18],
                            right_cols={1, 2, 3, 4, 5, 6, 7}, font_size=6.5, pad=2.8))
    story.append(Paragraph(
        "<i>Model: City-level OLS with linear time trend + day-of-week fixed effects. Backtest (train W9–W14, test W15–W16) achieved 6.7%–11.0% daily MAPE and 0.6%–5.5% aggregate 2-week error. "
        "Caveat: blended trend slightly slopes downward mainly because W9–W10 included the free-delivery novelty spike; at steady-state control pace (~3,539 ord/wk), Bengaluru and Mumbai stay near/above 37 ord/store-night while Gurugram and Hyderabad remain far below.</i>",
        st["small"],
    ))
    story.append(PageBreak())

    # ---- PAGE 8: M7 AI JUDGMENT, WALKTHROUGH READINESS & ARTIFACT INDEX ----
    story.append(Paragraph("6. AI Judgment &amp; Verification Log (M7)", st["h1"]))
    m7_rows = [
        ["Dimension", "Specific Account (Verified Against Raw Data &amp; DuckDB SQL)"],
        ["<b>Where AI helped</b>",
         "Accelerated end-to-end build: parameterized DuckDB cleaning SQL, integrity assertions, Welch/CUPED/cluster-robust experiment code, OLS day-of-week forecasting with backtest, ReportLab PDF generation, and the interactive Streamlit dashboard with deterministic NL-to-SQL chat."],
        ["<b>How we verified every output</b>",
         "1. Enforced 8 automated SQL assertions (0 unmapped cities, 0 city-vs-store mismatches, 0 timestamp/city conflicts among duplicates, 0 orphan customers, 0 unmatched refunds, 0 negative GMV in delivered).<br/>"
         "2. Independently cross-checked stdlib Python counts against DuckDB SQL for Q1–Q12.<br/>"
         "3. Tested alternative specifications: refund-margin sensitivity (−Rs. 2.84/ord), exact vs order_id dedup, UTC vs IST, clustered SEs, and CUPED variance reduction.<br/>"
         "4. Verified 100% experiment compliance on delivery_fee across all 42,000 users plus SRM and pre-launch balance.<br/>"
         "5. Visually inspected live Streamlit Cloud deployment (0 Python errors; filters tested end-to-end) and rendered PDF pages."],
        ["<b>Concrete places AI was wrong &amp; caught</b>",
         "<b>1. Premature chart title before inspecting CSV:</b> While drafting <code>analyze.py</code>, the initial chart title read <i>'Sustained Lift Over Weeks 9–16 (No Novelty Decay)'</i> before inspecting <code>m4_novelty_by_week.csv</code>. Reading the real output revealed a <b>−4.26 pp/wk novelty collapse (+36.6% → −0.03%)</b> — corrected immediately, flipping the experiment verdict.<br/>"
         "<b>2. Swapped prose direction label in DQ table:</b> Early draft of <code>pipeline.py</code> swapped <code>day→night</code> vs <code>night→day</code> prose descriptions for UTC→IST shifts; verified numerically (8,769 post-launch delivered night orders looked like day in UTC) and corrected.<br/>"
         "<b>3. Naive traps avoided by profiling first:</b> Exact <code>drop_duplicates()</code> misses <b>2,569</b> cross-source/city-variant duplicates (1,133 vs 3,702). Filtering refunds by refund timestamp misstates night refund rate as <b>3.71% vs 2.72% (+36% error)</b> because every refund is stamped exactly +6.00h after its parent order."],
    ]
    story.append(make_table(m7_rows, [W * 0.22, W * 0.78], font_size=7.0, pad=4.5))

    story.append(Spacer(1, 10))
    story.append(Paragraph("7. Walkthrough Readiness &amp; Limitations", st["h1"]))
    wt_rows = [
        ["Walkthrough Topic", "Key Decision / Defense"],
        ["<b>Cleaning decision</b>", "Standardized UTC→IST (+05:30) and 13 city spellings <i>before</i> deduplicating on <code>order_id</code> (preferring <code>app</code> source). This eliminated all 2,569 differing duplicate pairs with 0 conflicts, and caught 8,769 post-launch night orders previously misclassified as day."],
        ["<b>Margin computation</b>", "Followed <code>cost_sheet.json</code> exactly: Net Rev = 22%×(GMV−discount)+fee; subtracted rider (Rs. 58 night / Rs. 42 shoulder / Rs. 34 day), packaging (Rs. 7), and Rs. 2,300/store-night allocated over 56 operating nights via a full store-night spine (896 store-nights, 0 empty; excluded Nov 23 which holds only +6h refund timestamps). Refund-margin sensitivity: −Rs. 2.84/ord."],
        ["<b>Could the experiment be wrong?</b>", "(1) <i>SUTVA/interference:</i> arms share riders &amp; dark stores (though avg delivery times matched: 12.51 vs 12.52 min). (2) <i>Novelty &amp; short horizon:</i> pooled 8-week lift (+14.86%) masks decay to −0.03% in W16; only one season observed. (3) <i>Price point gap:</i> only tested Rs. 0 vs Rs. 25 (test Rs. 35 or Rs. 399 MOV next). (4) <i>Minor tenure imbalance:</i> −2.95 days (p = 0.009, SMD = −0.026 — practically negligible)."],
    ]
    story.append(make_table(wt_rows, [W * 0.24, W * 0.76], font_size=7.0, pad=4.5))

    story.append(Spacer(1, 10))
    story.append(Paragraph("8. Reproducibility &amp; Repository Index", st["h1"]))
    idx_rows = [
        ["Deliverable", "Location / Public Link"],
        ["Live Interactive Dashboard (Streamlit)", f"<a href='{LIVE_URL}' color='#4338CA'><u>{LIVE_URL}</u></a>"],
        ["Public GitHub Repository", f"<a href='{REPO_URL}' color='#4338CA'><u>{REPO_URL}</u></a>"],
        ["Executable DuckDB SQL Scripts", "sql/01_cleaning_and_schema.sql · 02_twelve_questions.sql · 03_unit_economics.sql · 04_experiment_analysis.sql · 05_bonus_spillover.sql"],
        ["Python Pipeline &amp; App", "src/pipeline.py · src/analyze.py · src/ask_data.py · src/generate_reports.py · app.py"],
        ["Rebuild All Locally", "<code>python src/pipeline.py &amp;&amp; python src/analyze.py &amp;&amp; python src/generate_reports.py &amp;&amp; streamlit run app.py</code>"],
    ]
    story.append(make_table(idx_rows, [W * 0.30, W * 0.70], font_size=6.9, pad=3.8))

    doc.build(story, onFirstPage=draw_report_chrome, onLaterPages=draw_report_chrome)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    REPORTS.mkdir(parents=True, exist_ok=True)
    s = styles()
    build_cfo_memo(s)
    build_full_report(s)
