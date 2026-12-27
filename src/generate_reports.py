"""
Zippto Night Owl — Generate Publication-Grade PDF Reports:
  1. reports/Zippto_Night_Owl_CFO_Memo.pdf   (strictly 1 page — M6)
  2. reports/Zippto_Night_Owl_Full_Report.pdf (complete report — M1–M7 + Bonus)

Uses ReportLab with DejaVu / clean Helvetica typography and embedded Matplotlib PNG charts.
Note: Uses 'Rs.' / 'INR' where standard PDF core fonts lack the ₹ glyph so rendering is 100% crisp.
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, inch
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"
REPORTS = ROOT / "reports"

# Palette
C_NAVY = colors.HexColor("#0F172A")
C_INDIGO = colors.HexColor("#4338CA")
C_TEAL = colors.HexColor("#0D9488")
C_CORAL = colors.HexColor("#DC2626")
C_SLATE = colors.HexColor("#475569")
C_LIGHT = colors.HexColor("#F1F5F9")
C_BORDER = colors.HexColor("#CBD5E1")
C_CALLOUT = colors.HexColor("#ECFDF5")
C_WARN = colors.HexColor("#FEF2F2")


def styles():
    ss = getSampleStyleSheet()
    return {
        "kicker": ParagraphStyle("kicker", fontName="Helvetica-Bold", fontSize=7.5, textColor=C_INDIGO, spaceAfter=2, leading=9),
        "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=18, textColor=C_NAVY, spaceAfter=4, leading=21),
        "memo_title": ParagraphStyle("memo_title", fontName="Helvetica-Bold", fontSize=15, textColor=C_NAVY, spaceAfter=2, leading=18),
        "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=9.5, textColor=C_SLATE, spaceAfter=8, leading=12),
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=12.5, textColor=C_NAVY, spaceBefore=10, spaceAfter=4, leading=15),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=9.5, textColor=C_INDIGO, spaceBefore=7, spaceAfter=2, leading=12),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=8.5, textColor=C_NAVY, leading=11.5, spaceAfter=4),
        "memo_body": ParagraphStyle("memo_body", fontName="Helvetica", fontSize=8.2, textColor=C_NAVY, leading=10.8, spaceAfter=3),
        "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=8.1, textColor=C_NAVY, leading=10.6, leftIndent=11, firstLineIndent=-7, spaceAfter=2.2),
        "small": ParagraphStyle("small", fontName="Helvetica", fontSize=7.0, textColor=C_SLATE, leading=9.0),
        "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=7.2, textColor=colors.white, leading=8.8),
        "td": ParagraphStyle("td", fontName="Helvetica", fontSize=7.1, textColor=C_NAVY, leading=8.7),
        "td_r": ParagraphStyle("td_r", fontName="Helvetica", fontSize=7.1, textColor=C_NAVY, leading=8.7, alignment=TA_RIGHT),
        "td_b": ParagraphStyle("td_b", fontName="Helvetica-Bold", fontSize=7.1, textColor=C_NAVY, leading=8.7),
        "kpi_lbl": ParagraphStyle("kpi_lbl", fontName="Helvetica-Bold", fontSize=6.8, textColor=C_SLATE, alignment=TA_CENTER, leading=8),
        "kpi_val": ParagraphStyle("kpi_val", fontName="Helvetica-Bold", fontSize=12.5, textColor=C_NAVY, alignment=TA_CENTER, leading=15),
        "kpi_sub": ParagraphStyle("kpi_sub", fontName="Helvetica", fontSize=6.4, textColor=C_SLATE, alignment=TA_CENTER, leading=7.5),
        "callout": ParagraphStyle("callout", fontName="Helvetica", fontSize=8.4, textColor=C_NAVY, leading=11.2),
        "code": ParagraphStyle("code", fontName="Courier", fontSize=6.0, textColor=C_NAVY, leading=7.2),
    }


def make_table(data, col_widths, st, right_cols=None, header_bg=C_NAVY, font_size=7.0, pad=3.5):
    right_cols = set(right_cols or [])
    wrapped = []
    for r_idx, row in enumerate(data):
        out = []
        for c_idx, cell in enumerate(row):
            if isinstance(cell, Paragraph):
                out.append(cell)
            elif r_idx == 0:
                out.append(Paragraph(str(cell), ParagraphStyle("thc", fontName="Helvetica-Bold", fontSize=font_size, textColor=colors.white, leading=font_size + 1.5, alignment=TA_RIGHT if c_idx in right_cols else TA_LEFT)))
            else:
                txt = str(cell).replace("₹", "Rs. ")
                out.append(Paragraph(txt, ParagraphStyle("tdc", fontName="Helvetica", fontSize=font_size, textColor=C_NAVY, leading=font_size + 1.5, alignment=TA_RIGHT if c_idx in right_cols else TA_LEFT)))
        wrapped.append(out)
    t = Table(wrapped, colWidths=col_widths, repeatRows=1)
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.35, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    t.setStyle(TableStyle(ts))
    return t


def build_cfo_memo(st):
    out_path = REPORTS / "Zippto_Night_Owl_CFO_Memo.pdf"
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=1.25 * cm, rightMargin=1.25 * cm,
        topMargin=0.85 * cm, bottomMargin=0.8 * cm,
        title="Zippto Night Owl — CFO Decision Memo",
    )
    W = A4[0] - 2.5 * cm
    story = []

    # Header bar
    hdr = Table(
        [[
            Paragraph("<b>DECISION MEMO  |  ZIPPTO NIGHT OWL (00:00–04:00 IST)</b>", ParagraphStyle("hb", fontName="Helvetica-Bold", fontSize=8.5, textColor=colors.white)),
            Paragraph("Date: 23 Nov 2026 (W16 Close)  |  <b>1-PAGE BRIEF</b>", ParagraphStyle("hbr", fontName="Helvetica", fontSize=7.8, textColor=colors.HexColor("#CBD5E1"), alignment=TA_RIGHT)),
        ]],
        colWidths=[W * 0.65, W * 0.35],
    )
    hdr.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
    ]))
    story.append(hdr)
    story.append(Spacer(1, 5))

    meta = Paragraph(
        "<b>TO:</b> CFO, VP Growth &nbsp;|&nbsp; <b>FROM:</b> Data Analytics &nbsp;|&nbsp; "
        "<b>LIVE DASHBOARD:</b> <a href='https://8nj4czvbyzyfcmykxjz55q.streamlit.app/' color='#4338CA'><u>8nj4czvbyzyfcmykxjz55q.streamlit.app</u></a> &nbsp;|&nbsp; "
        "<b>REPO:</b> <a href='https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-' color='#4338CA'><u>GitHub</u></a>",
        ParagraphStyle("meta", fontName="Helvetica", fontSize=7.4, textColor=C_SLATE, spaceAfter=3.5),
    )
    story.append(meta)

    # Decision box
    dec = Table([[Paragraph(
        "<b>DECISION: CONDITIONAL KEEP — DO NOT SHUT DOWN BLINDLY, AND DO NOT KEEP FREE DELIVERY.</b><br/>"
        "End the Rs. 0 free-delivery waiver immediately (restore Rs. 25 fee; test Rs. 35 or Rs. 399 free-ship threshold), "
        "<b>keep Bengaluru &amp; Mumbai operating</b> (right-sizing Mumbai hubs), and <b>consolidate Gurugram &amp; Hyderabad from 4 to 2 night hubs</b> "
        "(or pause them if 15-min SLA slips). This flips 8-week night contribution margin from <b>−Rs. 6.32L</b> to an estimated <b>+Rs. 3.3L to +Rs. 6.6L</b> "
        "(<b>+Rs. 21L to +Rs. 43L annualized</b>, depending on 20%–0% distance-churn).",
        ParagraphStyle("dec", fontName="Helvetica", fontSize=8.4, textColor=C_NAVY, leading=11.4),
    )]], colWidths=[W])
    dec.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_CALLOUT),
        ("LINEBEFORE", (0, 0), (0, -1), 4, C_TEAL),
        ("BOX", (0, 0), (-1, -1), 0.5, C_TEAL),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
    ]))
    story.append(dec)
    story.append(Spacer(1, 6))

    # KPI strip
    kpis = [
        ("NIGHT CM / ORDER", "−Rs. 21.52", "vs +Rs. 97.17 day"),
        ("VARIABLE CM / ORDER", "+Rs. 48.71", "+Rs. 61.99 @ Rs. 25 fee"),
        ("8-WK NIGHT TOTAL CM", "−Rs. 6.32L", "83.8% loss in GGN + HYD"),
        ("FREE-DELIV W16 LIFT", "−0.03%", "down from +36.6% in W9"),
        ("DAY HABIT SPILLOVER", "+0.03 ord", "p = 0.275 (not sig.)"),
    ]
    kt = Table([
        [Paragraph(a, st["kpi_lbl"]) for a, _, _ in kpis],
        [Paragraph(b, ParagraphStyle("kv", fontName="Helvetica-Bold", fontSize=11.2, textColor=C_CORAL if "−" in b else C_TEAL, alignment=TA_CENTER, leading=13)) for _, b, _ in kpis],
        [Paragraph(c, st["kpi_sub"]) for _, _, c in kpis],
    ], colWidths=[W / 5] * 5)
    kt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.4, C_BORDER),
        ("LINEABOVE", (0, 0), (-1, 0), 1.5, C_NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story.append(kt)
    story.append(Spacer(1, 6))

    # Three pieces of evidence
    story.append(Paragraph("THREE PIECES OF EVIDENCE (WHO IS RIGHT? PARTLY THE CFO — GROWTH IS WRONG ON FREE DELIVERY)", st["h2"]))
    ev = [
        "<b>1. Nights burn cash because of LOW STORE DENSITY, not broken unit economics (M2):</b> "
        "Every night order contributes <b>+Rs. 48.71 before fixed store cost</b> (+Rs. 61.99 in the Rs. 25-fee control group; Rs. 113.71 net rev − Rs. 58 rider − Rs. 7 packaging). "
        "The Rs. 2,300/store-night fixed cost (Rs. 20.61L across 896 store-nights) drives the entire −Rs. 6.32L loss. "
        "<b>83.8% of losses come from just two low-density cities:</b> Hyderabad (−Rs. 52.14/ord, 22.6 ord/store-night) and Gurugram (−Rs. 50.65/ord, 23.4). "
        "Bengaluru (45.0 ord/store-night, −Rs. 1.77/ord; SBEN01 already +Rs. 0.25/ord) and Mumbai (40.1 ord/store-night, −Rs. 9.41/ord) "
        "are already near or <b>above the Rs. 25-fee breakeven of ~37.1 orders/store-night</b>.",
        "<b>2. The free-delivery waiver destroys margin and its demand lift completely evaporated (M4):</b> "
        "Across 42,000 randomized users (SRM p = 0.339; 100% fee compliance), free delivery drove +14.85% night orders/user over 8 weeks (p = 1.7e−10), "
        "but <b>variable contribution margin fell −Rs. 12.48/user (−31.0%, p = 5.5e−48)</b> and total Day+Night variable CM fell −Rs. 7.47/user (p = 0.020). "
        "Crucially, weekly lift shows <b>severe novelty decay</b> (−4.26 pp/wk, p = 0.0022, R<super>2</super> = 0.81): "
        "<b>+36.6% (W9) → +27.2% (W10) → +12.1% (W11) → +7.5% (W15, NS) → −0.03% (W16, p = 0.994)</b>. "
        "Meanwhile, full-price control orders grew gently from 3,334/wk to 3,539/wk.",
        "<b>3. Growth's daytime habit-building thesis is NOT supported by the data (Bonus A):</b> "
        "Night users do not place more daytime orders than non-night users (pre-launch: 3.45 vs 3.40, p = 0.130; post-launch: 3.44 vs 3.44, p = 0.960; "
        "within-user DiD: −0.053 ord, p = 0.089 — mild substitution risk for 2+ night orderers). "
        "In the randomized experiment, daytime spillover is statistically indistinguishable from zero: "
        "+0.033 orders/user (95% CI: [−0.026, +0.091], p = 0.275; CUPED p = 0.112). "
        "High night repeat rate (85.7%) reflects loyal late-night buyers already willing to pay Rs. 25 — not a daytime acquisition funnel.",
    ]
    bullet_compact = ParagraphStyle("bc", fontName="Helvetica", fontSize=7.55, textColor=C_NAVY, leading=9.8, leftIndent=10, firstLineIndent=-6, spaceAfter=1.8)
    for e in ev:
        story.append(Paragraph(e, bullet_compact))
    story.append(Spacer(1, 2.5))

    # Mini side-by-side chart (embedded)
    img1 = Image(str(CHARTS / "03_city_night_cm_and_breakeven.png"), width=W * 0.49, height=W * 0.175)
    img2 = Image(str(CHARTS / "04_experiment_weekly_lift_novelty.png"), width=W * 0.49, height=W * 0.175)
    ctbl = Table([[img1, img2]], colWidths=[W * 0.50, W * 0.50])
    ctbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("LEFTPADDING", (0, 0), (-1, -1), 1), ("RIGHTPADDING", (0, 0), (-1, -1), 1)]))
    story.append(ctbl)
    story.append(Spacer(1, 3))

    # Action plan / Scenario P&L table
    story.append(Paragraph("QUANTIFIED OPTIONS — 8-WEEK PROJECTED NIGHT CONTRIBUTION MARGIN (AT CONTROL ORDER RATE, 42K USERS)", st["h2"]))
    scen_data = [
        ["Option", "Hubs", "Fee", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad", "8-Wk Total CM", "Est. Annualized"],
        ["Status Quo (W9–W16 actual)", "16", "50% Rs.0", "−Rs. 17.8k", "−Rs. 84.4k", "−Rs. 265.4k", "−Rs. 263.9k", "−Rs. 6.32L", "−Rs. 41.1L"],
        ["A. End Free Delivery Only", "16", "Rs. 25", "+Rs. 72.6k", "−Rs. 9.1k", "−Rs. 222.5k", "−Rs. 209.3k", "−Rs. 3.68L", "−Rs. 23.9L"],
        ["B. End Waiver + 2 Hubs/City*", "8", "Rs. 25", "+Rs. 330.2k", "+Rs. 248.5k", "+Rs. 35.1k", "+Rs. 48.3k", "+Rs. 6.62L", "+Rs. 43.0L"],
        ["C. Conservative (20% churn)*", "8", "Rs. 25", "+Rs. 212.5k", "+Rs. 147.3k", "−Rs. 23.4k", "−Rs. 12.9k", "+Rs. 3.24L", "+Rs. 21.0L"],
        ["D. Recommended Hybrid (4/3/2/2)", "11", "Rs. 25", "+Rs. 72.6k", "+Rs. 119.7k", "+Rs. 35.1k", "+Rs. 48.3k", "+Rs. 2.76L", "+Rs. 17.9L"],
    ]
    story.append(make_table(
        scen_data,
        [W * 0.25, W * 0.06, W * 0.08, W * 0.10, W * 0.10, W * 0.105, W * 0.105, W * 0.10, W * 0.10],
        st, right_cols={1, 3, 4, 5, 6, 7, 8}, font_size=6.5, pad=2.6,
    ))
    story.append(Paragraph(
        "<i>*Upper-bound assumes 100% demand retained after closing half the hubs; Row C stress-tests 20% distance-churn. "
        "Row D keeps 4 BLR hubs (protects SLA), 3 MUM, 2 GGN, 2 HYD (saves 5 × 56 × Rs. 2,300 = Rs. 6.44L / 8 wks).</i>",
        st["small"],
    ))
    story.append(Spacer(1, 5))

    # Risks & 30-day execution guardrails
    story.append(Paragraph("KEY RISKS &amp; 30-DAY EXECUTION GUARDRAILS", st["h2"]))
    risks = [
        "<b>Hub-consolidation SLA &amp; churn risk:</b> Doubling catchment per hub in GGN/HYD could push delivery times past the 15-min promise (currently 80.3% on-time vs 66.6% day at 10-min promise). "
        "<i>Mitigation:</i> Pilot 4→2 consolidation in HYD &amp; GGN for 4 weeks first; roll back a hub if on-time % drops below 72% or refunds exceed 3.5%.",
        "<b>Experiment blind spot — shared rider pool (SUTVA):</b> Free-delivery and control orders share the same night riders and stores, so free-delivery demand could slightly slow control deliveries (though actuals were identical: 12.51 vs 12.52 min). Ending the waiver removes this risk.",
        "<b>Data &amp; accounting caveats:</b> Fixed store cost (Rs. 2,300/store-night) applies to 56 exact operating nights (28 Sep–22 Nov 2026; 0 zero-order store-nights). Sensitivity deducting 22% goods margin on refunded GMV lowers night CM/order by Rs. 2.84 (from −Rs. 21.52 to −Rs. 24.36) — conclusions unchanged. Competitor night pricing response should be monitored after restoring Rs. 25.",
        "<b>Next 30 days:</b> (1) Immediately sunset Rs. 0 fee waiver for all users; (2) A/B test Rs. 25 vs Rs. 35 night fee (or Rs. 399 MOV for free delivery) to shift breakeven from 37 to 32 ord/store-night; (3) Consolidate GGN/HYD to 2 hubs &amp; MUM to 3 hubs, track SLA weekly; (4) Re-evaluate full shutdown in GGN/HYD only if consolidated hubs still miss 37 ord/store-night after 4 weeks.",
    ]
    for r in risks:
        story.append(Paragraph(r, bullet_compact))

    doc.build(story)
    print(f"Wrote {out_path}")


def build_full_report(st):
    out_path = REPORTS / "Zippto_Night_Owl_Full_Report.pdf"
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=1.4 * cm, rightMargin=1.4 * cm,
        topMargin=1.4 * cm, bottomMargin=1.4 * cm,
        title="Zippto Night Owl — Full Analysis Report",
    )
    W = A4[0] - 2.8 * cm
    story = []

    # ---- COVER / EXECUTIVE SUMMARY ----
    story.append(Paragraph("INDIA AI OPEN  |  ROUND 2  |  DATA ANALYST (BUILD)", st["kicker"]))
    story.append(Paragraph("Zippto Night Owl: Midnight Delivery Analytics", st["title"]))
    story.append(Paragraph(
        "Settling the CFO vs. Growth debate with cleaned SQL pipelines, store-night unit economics, "
        "causal A/B experimentation, spillover testing, and 4-week demand forecasting.<br/>"
        "<b>Data Window:</b> 3 Aug – 22 Nov 2026 (16 weeks, IST)  |  <b>Launch:</b> 28 Sep 2026 (Week 9)  |  <b>Cities:</b> Bengaluru, Mumbai, Gurugram, Hyderabad<br/>"
        "<b>Live Dashboard:</b> <a href='https://8nj4czvbyzyfcmykxjz55q.streamlit.app/' color='#4338CA'><u>https://8nj4czvbyzyfcmykxjz55q.streamlit.app/</u></a>  |  "
        "<b>GitHub Repo:</b> <a href='https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-' color='#4338CA'><u>Zippto Night Owl</u></a>",
        st["subtitle"],
    ))
    story.append(Spacer(1, 4))

    # Executive Summary Callout
    exec_box = Table([[Paragraph(
        "<b>Executive Verdict: Conditional Keep — Reprice &amp; Consolidate Low-Density Hubs.</b><br/>"
        "On 316,981 cleaned delivered orders (29,343 night orders since launch), night delivery is <b>variable-margin positive (+Rs. 48.71/order; +Rs. 61.99 at Rs. 25 fee)</b> "
        "but <b>net-margin negative (−Rs. 21.52/order, −Rs. 6.32L total)</b> solely due to fixed store overhead (Rs. 2,300/store-night) spread thinly in Gurugram and Hyderabad. "
        "The Rs. 0 free-delivery waiver generated <b>+14.85%</b> lift over 8 weeks, but suffered <b>severe novelty decay (+36.6% W9 → −0.03% W16)</b> and destroyed <b>Rs. 12.48/user</b> in variable margin — "
        "with <b>no statistically significant daytime habit spillover</b>. End the waiver, focus density in Bengaluru &amp; Mumbai, and consolidate Gurugram &amp; Hyderabad from 4 to 2 hubs.",
        st["callout"],
    )]], colWidths=[W])
    exec_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_CALLOUT),
        ("LINEBEFORE", (0, 0), (0, -1), 4, C_TEAL),
        ("BOX", (0, 0), (-1, -1), 0.5, C_TEAL),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(exec_box)
    story.append(Spacer(1, 8))

    # ---- SECTION 1: M1 DATA QUALITY ----
    story.append(Paragraph("1. Data Quality Audit &amp; Cleaning Pipeline (M1)", st["h1"]))
    story.append(Paragraph(
        "All cleaning executes reproducibly in DuckDB SQL (<b>sql/01_cleaning_and_schema.sql</b>) via <b>src/pipeline.py</b>. "
        "Crucially, timestamps (UTC→IST) and city spellings are standardized <i>before</i> deduplicating on <code>order_id</code>, "
        "because 2,569 of the 3,702 duplicate rows differ only in raw city spelling or source timezone format. "
        "All 8 automated post-clean integrity assertions returned <b>0 violations</b>.",
        st["body"],
    ))
    dq_df = pd.read_csv(TABLES / "m1_data_quality_summary.csv")
    dq_rows = [["Issue", "Raw Affected", "After Clean", "Fix & Impact"]]
    for _, r in dq_df.iterrows():
        dq_rows.append([r["issue"], f"{int(r['raw_rows_affected']):,}", str(int(r["after_clean_affected"])), r["fix"]])
    story.append(make_table(dq_rows, [W * 0.25, W * 0.11, W * 0.09, W * 0.55], st, right_cols={1, 2}, font_size=6.6, pad=3))
    story.append(Spacer(1, 6))
    story.append(Image(str(CHARTS / "08_m1_cleaning_waterfall.png"), width=W * 0.96, height=W * 0.37))
    story.append(Paragraph("<i>Figure 1: Row-count waterfall from 340,249 raw CSV rows to 316,981 clean delivered orders. City spellings standardized from 13 raw variants to 4 canonical names with 0 mismatches vs stores.csv.</i>", st["small"]))

    story.append(PageBreak())

    # ---- SECTION 2: M3 THE 12 BUSINESS QUESTIONS ----
    story.append(Paragraph("2. The 12 Business Questions — Verified Answer Table (M3)", st["h1"]))
    story.append(Paragraph(
        "Computed directly via DuckDB SQL in <b>sql/02_twelve_questions.sql</b> on cleaned, deduplicated, IST-normalized delivered orders. "
        "Night = 00:00–04:00 IST. Since launch = ≥ 2026-09-28 00:00 IST (8 exact weeks / 56 operating nights).",
        st["body"],
    ))
    q_table = [
        ["#", "Business Question", "Verified Answer", "SQL Logic / Source"],
        ["1", "Delivered orders after cleaning (all 16 weeks)", "<b>316,981</b> orders", "COUNT(*) FROM fact_delivered_orders"],
        ["2", "Net GMV (GMV − refunds) by city since launch, ranked",
         "1. Bengaluru: <b>Rs. 32,123,771.74</b> (58,749)<br/>2. Mumbai: <b>Rs. 29,164,027.49</b> (53,326)<br/>3. Gurugram: <b>Rs. 17,017,372.66</b> (31,009)<br/>4. Hyderabad: <b>Rs. 16,815,852.52</b> (30,642)",
         "SUM(gmv - refund_amount) GROUP BY city ORDER BY net_gmv DESC"],
        ["3", "Share of orders since launch that are night (%)", "<b>16.8904%</b> (29,343 of 173,726 orders)", "100.0 * SUM(day_part='Night') / COUNT(*)"],
        ["4", "Average order value (GMV) night vs day since launch", "Night: <b>Rs. 475.08</b> &nbsp;|&nbsp; Day: <b>Rs. 575.30</b><br/>(Net AOV: Night Rs. 462.16 | Day Rs. 564.89)", "AVG(gmv) GROUP BY day_part"],
        ["5", "On-time % (delivered ≤ promised min) night vs day", "Night: <b>80.31%</b> (15m SLA, avg 12.51m)<br/>Day: <b>66.58%</b> (10m SLA, avg 9.12m)", "100.0 * AVG(delivered_minutes <= promised_minutes)"],
        ["6", "Contribution margin / order night vs day (incl. all store-nights)", "Night: <b>−Rs. 21.52</b> (pre-store +Rs. 48.71)<br/>Day: <b>+Rs. 97.17</b><br/>(896 store-nights; 0 empty; Rs. 20.61L cost)", "(SUM(cm_before_store) - store_cost) / orders via store_night_spine"],
        ["7", "City with most negative CM per night order", "<b>Hyderabad (−Rs. 52.14/ord)</b><br/>(GGN −50.65 | MUM −9.41 | BLR −1.77)", "GROUP BY city JOIN store_night_spine ORDER BY cm_per_order ASC"],
        ["8", "Night repeat rate (% with ≥2 night orders since launch)", "<b>85.72%</b> (7,687 of 8,968 night users)", "COUNT(orders>=2) / COUNT(*) in cust_night CTE"],
        ["9", "Refund rate (refunded GMV / gross GMV) night vs day", "Night: <b>2.7188%</b> (Rs. 378,998 / 13.94M)<br/>Day: <b>1.8104%</b> (Rs. 1.50M / 83.06M)", "Refunds joined via parent_order_id = REPLACE(order_id,'-R','')"],
        ["10", "Duplicate order rows removed", "<b>3,702</b> rows (1,133 exact + 2,569 differing)", "COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders"],
        ["11", "Raw rows with timestamps stamped in UTC", "<b>102,224</b> rows (30.04% of raw)", "WHERE source_system='legacy_pos' OR ENDS_WITH(created_at,'Z')"],
        ["12", "Experiment: night orders/user &amp; % lift vs control", "Free Delivery: <b>0.7467</b> (15,754 / 21,098)<br/>Control: <b>0.6501</b> (13,589 / 20,902)<br/>Lift: <b>+14.855%</b> (p = 1.66e−10)", "LEFT JOIN fact_delivered_orders ON dim_experiment"],
    ]
    story.append(make_table(
        [[Paragraph(str(c), ParagraphStyle("qt", fontName="Helvetica-Bold" if r == 0 else "Helvetica", fontSize=6.7, textColor=colors.white if r == 0 else C_NAVY, leading=8.5)) for c in row] for r, row in enumerate(q_table)],
        [W * 0.04, W * 0.30, W * 0.35, W * 0.31], st, font_size=6.7, pad=3.2,
    ))
    story.append(Spacer(1, 5))
    story.append(Paragraph("<i>Note on Q6 operating store-nights: 2026-11-23 (00:00–05:03 IST) contains only 36 refund rows (+6h timestamp from Nov 22 evening orders) and 0 delivered orders. Using the exact 56 operating nights (Sep 28–Nov 22) × 16 night-enabled stores gives 896 store-nights (0 with zero orders) and Rs. 2,060,800 total night store cost. Full SQL queries are in sql/02_twelve_questions.sql and expandable in the Streamlit dashboard.</i>", st["small"]))

    story.append(Spacer(1, 6))
    story.append(Image(str(CHARTS / "07_night_demand_patterns.png"), width=W * 0.94, height=W * 0.34))
    story.append(Paragraph("<i>Figure 2: Post-launch night demand by day of week (strong Fri–Sun peak) and total weekly orders (W9–W16).</i>", st["small"]))
    story.append(PageBreak())

    # ---- SECTION 3: M2 UNIT ECONOMICS ----
    story.append(Paragraph("3. Unit Economics &amp; Breakeven Analysis (M2)", st["h1"]))
    story.append(Paragraph(
        "Official margin formula (<code>cost_sheet.json</code>): "
        "<b>Net Revenue = 22% × (GMV − Discount) + Delivery Fee</b>. "
        "<b>Contribution Margin = Net Revenue − Rider Cost − Packaging (Rs. 7) − Allocated Night Store Cost (Rs. 2,300 / store-night orders)</b>. "
        "Rider cost is Rs. 58/order (00–04 IST), Rs. 42/order (04–06 &amp; 22–24 IST), and Rs. 34/order (06–22 IST).",
        st["body"],
    ))
    story.append(Image(str(CHARTS / "01_cm_waterfall_night_vs_day.png"), width=W * 0.94, height=W * 0.36))
    story.append(Paragraph("<i>Figure 3: Margin build-up per order (Day vs. Night, W9–W16). Night delivery generates +Rs. 48.71 variable CM/order before fixed store overhead.</i>", st["small"]))
    story.append(Spacer(1, 5))

    # Hour band table
    hb = pd.read_csv(TABLES / "m2_ue_by_hour_band.csv")
    hb_rows = [["Hour Band", "Orders", "AOV", "Disc", "Fee", "Net Rev", "Rider", "Store Cost", "CM (var)", "CM (net)", "Total CM"]]
    for _, r in hb.iterrows():
        hb_rows.append([
            r["hour_band"], f"{int(r['orders']):,}", f"{r['avg_gmv']:.1f}", f"{r['avg_discount']:.1f}",
            f"{r['avg_delivery_fee']:.1f}", f"{r['avg_net_revenue']:.2f}", f"{r['avg_rider_cost']:.0f}",
            f"{r['avg_store_cost']:.2f}", f"{r['avg_cm_before_store']:+.2f}", f"{r['avg_cm']:+.2f}", f"Rs. {r['total_cm']:,.0f}"
        ])
    story.append(make_table(hb_rows, [W*0.17, W*0.08, W*0.07, W*0.06, W*0.06, W*0.08, W*0.06, W*0.09, W*0.09, W*0.09, W*0.15],
                            st, right_cols={1,2,3,4,5,6,7,8,9,10}, font_size=6.4, pad=2.6))
    story.append(Spacer(1, 5))
    story.append(Image(str(CHARTS / "02_cm_by_hour_24h.png"), width=W * 0.94, height=W * 0.35))
    story.append(Paragraph("<i>Figure 4: Full 24-hour contribution margin curve (IST). Hours 00–03 are uniformly −Rs. 21.2 to −Rs. 21.8/order after fixed store cost, while remaining +Rs. 48.2 to +Rs. 49.2/order before store cost.</i>", st["small"]))

    story.append(PageBreak())

    story.append(Paragraph("3.2 City-Level Breakeven &amp; Store Performance", st["h2"]))
    be = pd.read_csv(TABLES / "m2_city_breakeven.csv")
    be_rows = [["City", "Night Ord", "Ord/Store-Night", "AOV", "CM var (Blend)", "BE Ord (Blend)", "CM var (Rs.25)", "BE Ord (Rs.25)", "Actual CM/Ord", "Total Night CM"]]
    for _, r in be.iterrows():
        be_rows.append([
            r["city"], f"{int(r['night_orders']):,}", f"{r['orders_per_store_night']:.1f}", f"Rs. {r['avg_gmv']:.1f}",
            f"Rs. {r['avg_cm_var']:.2f}", f"{r['breakeven_orders_per_store_night']:.1f}",
            f"Rs. {r['ctrl_cm_var']:.2f}", f"{r['ctrl_be_orders']:.1f}",
            f"{r['avg_cm_total']:+.2f}", f"Rs. {r['total_cm']:,.0f}"
        ])
    story.append(make_table(be_rows, [W*0.11, W*0.09, W*0.11, W*0.09, W*0.10, W*0.10, W*0.10, W*0.10, W*0.10, W*0.10],
                            st, right_cols={1,2,3,4,5,6,7,8,9}, font_size=6.3, pad=2.7))
    story.append(Spacer(1, 5))
    story.append(Image(str(CHARTS / "03_city_night_cm_and_breakeven.png"), width=W * 0.94, height=W * 0.34))
    story.append(Paragraph(
        "<b>Sensitivity check (refunds deducted from goods margin):</b> Subtracting 22% gross margin on refunded GMV reduces night CM/order by Rs. 2.84 (from −Rs. 21.52 to −Rs. 24.36) and day CM/order by Rs. 2.29 (+Rs. 97.17 to +Rs. 94.88). "
        "Store <b>SBEN01 (Bengaluru)</b> is already margin-positive (<b>+Rs. 0.25/order, +Rs. 637 total</b>) even under 50% free delivery.",
        st["body"],
    ))
    st_df = pd.read_csv(TABLES / "m2_ue_by_store.csv")
    st_rows = [["Store ID", "City", "Orders (56n)", "Ord/Night", "AOV", "CM var/Ord", "Store Cost/Ord", "CM/Ord", "Total Night CM"]]
    for _, r in pd.concat([st_df.head(4), st_df.tail(4)]).iterrows():
        st_rows.append([
            r["store_id"], r["city"], f"{int(r['night_orders']):,}", f"{r['orders_per_night']:.1f}",
            f"Rs. {r['avg_gmv']:.1f}", f"Rs. {r['cm_before_store_per_order']:.2f}", f"Rs. {r['store_cost_per_order']:.2f}",
            f"{r['cm_per_order']:+.2f}", f"Rs. {r['total_cm']:,.0f}"
        ])
    story.append(Paragraph("Bottom 4 vs. Top 4 Night-Enabled Stores (full 16-store table in dashboard):", st["h2"]))
    story.append(make_table(st_rows, [W*0.10, W*0.12, W*0.11, W*0.10, W*0.10, W*0.11, W*0.12, W*0.10, W*0.14],
                            st, right_cols={2,3,4,5,6,7,8}, font_size=6.3, pad=2.6))
    story.append(PageBreak())

    # ---- SECTION 4: M4 EXPERIMENT READOUT ----
    story.append(Paragraph("4. Free-Delivery Experiment Readout (M4)", st["h1"]))
    story.append(Paragraph(
        "<b>Design:</b> 42,000 existing customers assigned on 28 Sep 2026 to <code>free_delivery</code> (n = 21,098; Rs. 0 night fee) vs. <code>control</code> (n = 20,902; Rs. 25 night fee). "
        "<b>Compliance:</b> 100.0% — all 15,754 treatment night orders paid Rs. 0; all 13,589 control night orders paid Rs. 25; all day orders paid Rs. 15. "
        "<b>SRM &amp; Balance:</b> Overall χ<super>2</super> = 0.91 (p = 0.339), city SRM p = 0.24–0.96, city mix p = 0.493. All pre-launch order/GMV/discount/CM covariates balanced (p &gt; 0.48, |SMD| &lt; 0.007). "
        "One minor flag: account tenure differs by −2.95 days (253.6 vs 256.6, SMD = −0.0255, p = 0.0088) — practically negligible given N = 42,000 and balanced behavior.",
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
    story.append(make_table(eff_rows, [W*0.33, W*0.10, W*0.10, W*0.09, W*0.09, W*0.19, W*0.10],
                            st, right_cols={1,2,3,4,5,6}, font_size=6.3, pad=2.5))
    story.append(Paragraph("<i>* p &lt; 0.05. Order-level AOV &amp; CM per order confirmed with customer-clustered SEs (AOV p = 0.708; CM pre-store −Rs. 24.73, p ≈ 0).</i>", st["small"]))
    story.append(Spacer(1, 5))

    story.append(Image(str(CHARTS / "04_experiment_weekly_lift_novelty.png"), width=W * 0.93, height=W * 0.33))
    story.append(Paragraph(
        "<b>Novelty Decay Discovery (CRITICAL):</b> Pooling all 8 weeks hides a textbook novelty collapse. "
        "Treatment lift decays at <b>−4.26 percentage points per week (p = 0.0022, R<super>2</super> = 0.815)</b>: "
        "W9 +36.6% → W10 +27.2% → W11 +12.1% → W12 +14.4% → W13 +10.2% → W14 +12.5% → <b>W15 +7.5% (p = 0.062) → W16 −0.03% (p = 0.994)</b>. "
        "Control order rate actually drifted upward (+0.00047/user/wk, p = 0.227; 3,334 → 3,539 implied orders/wk), "
        "while treatment fell sharply (−0.00291/user/wk, p = 0.0017).",
        st["body"],
    ))
    story.append(Spacer(1, 2))
    hte = pd.read_csv(TABLES / "m4_hte_by_city.csv")
    hte_rows = [["City", "n (Treat)", "n (Ctrl)", "Ord/User T", "Ord/User C", "Lift %", "p-val", "CM var Δ/User", "Day Ord Δ"]]
    for _, r in hte.iterrows():
        hte_rows.append([
            r["city"], f"{int(r['n_treat']):,}", f"{int(r['n_ctrl']):,}", f"{r['night_ord_treat']:.4f}", f"{r['night_ord_ctrl']:.4f}",
            f"{r['night_ord_lift_pct']:+.2f}%", f"{r['night_ord_p']:.3g}", f"Rs. {r['night_cm_var_diff_inr']:+.2f}", f"{r['day_ord_diff']:+.4f}"
        ])
    story.append(Paragraph("4.2 Heterogeneous Treatment Effects by City", st["h2"]))
    story.append(make_table(hte_rows, [W*0.13, W*0.10, W*0.10, W*0.11, W*0.11, W*0.10, W*0.10, W*0.13, W*0.12],
                            st, right_cols={1,2,3,4,5,6,7,8}, font_size=6.2, pad=2.2))

    story.append(PageBreak())

    # ---- SECTION 5: BONUS ANALYSES ----
    story.append(Paragraph("5. Bonus Analyses: Daytime Spillover &amp; 4-Week Demand Forecast", st["h1"]))
    story.append(Paragraph("5.1 Do Night Users Order More During the Day Too? (Selection vs. Causal Check)", st["h2"]))
    story.append(Image(str(CHARTS / "05_bonus_day_spillover.png"), width=W * 0.95, height=W * 0.36))
    story.append(Paragraph(
        "<b>Finding: NO.</b> Night users (n = 8,968) had virtually the same pre-launch daytime volume as non-night users (3.45 vs 3.40 orders, p = 0.130) "
        "and identical post-launch daytime volume (3.44 vs 3.44, p = 0.960). "
        "Within-user DiD shows heavy night users (2–3 and 4+ night orders) actually slightly <i>reduced</i> daytime orders (−0.031 and −0.032, overall DiD p = 0.089 — slight substitution risk). "
        "Causally, the free-delivery nudge produced no significant daytime lift (ITT: +0.033 orders, p = 0.275; DiD: +0.039, p = 0.125; CUPED: +0.037, p = 0.112, 40.1% variance reduction).",
        st["body"],
    ))

    story.append(Paragraph("5.2 4-Week Night Demand Forecast (Weeks 17–20: 23 Nov – 20 Dec 2026)", st["h2"]))
    story.append(Image(str(CHARTS / "06_bonus_4w_forecast.png"), width=W * 0.96, height=W * 0.52))
    bt = pd.read_csv(TABLES / "bonus_forecast_backtest.csv")
    bt_rows = [["City", "Train Days", "Test Days", "Daily MAE", "Daily RMSE", "Daily MAPE %", "2-Wk Err %", "Trend (ord/wk)"]]
    for _, r in bt.iterrows():
        bt_rows.append([r["city"], str(int(r["train_days"])), str(int(r["test_days"])), f"{r['daily_mae']:.2f}", f"{r['daily_rmse']:.2f}", f"{r['daily_mape_pct']:.2f}%", f"{r['two_week_total_err_pct']:.2f}%", f"{r['trend_orders_per_week']:+.2f}"])
    story.append(make_table(bt_rows, [W*0.14, W*0.10, W*0.10, W*0.11, W*0.11, W*0.13, W*0.13, W*0.18], st, right_cols={1,2,3,4,5,6,7}, font_size=6.6, pad=2.8))
    story.append(Paragraph(
        "<i>Model: City-level OLS with linear time trend + day-of-week fixed effects. Backtest (train W9–W14, test W15–W16) achieved 6.7%–11.0% daily MAPE and 0.6%–5.5% aggregate 2-week error. "
        "Caveat: blended trend slightly slopes downward mainly because W9–W10 included the free-delivery novelty spike; at steady-state control pace (~3,539 ord/wk), Bengaluru and Mumbai stay near/above 37 ord/store-night while Gurugram and Hyderabad remain far below.</i>",
        st["small"],
    ))

    story.append(PageBreak())
    # ---- SECTION 6: M7 AI JUDGMENT ----
    story.append(Paragraph("6. AI Judgment &amp; Verification Log (M7)", st["h1"]))
    m7_rows = [
        ["Dimension", "Specific Account (Verified Against Raw Data &amp; DuckDB SQL)"],
        ["<b>Where AI helped</b>",
         "Accelerated full-stack analytics delivery: wrote parameterized DuckDB cleaning SQL, integrity assertions, Welch/CUPED/cluster-robust experiment code, OLS day-of-week forecasting with backtest, ReportLab PDF generator, and an interactive Streamlit dashboard + deterministic NL-to-SQL chat."],
        ["<b>How we verified every output</b>",
         "1. Enforced 8 automated SQL assertions (0 unmapped cities, 0 city-vs-store mismatches, 0 timestamp/city conflicts among duplicates, 0 orphan customers, 0 unmatched refunds, 0 negative GMV in delivered).<br/>"
         "2. Cross-checked stdlib Python counts independently against DuckDB SQL for Q1–Q12.<br/>"
         "3. Tested alternative specifications: refund-margin sensitivity (−Rs. 2.84/ord), exact vs order_id dedup, UTC vs IST, clustered SEs, and CUPED variance reduction.<br/>"
         "4. Verified 100% experiment compliance on delivery_fee across all 42k users and audited SRM + pre-launch balance."],
        ["<b>Concrete places AI was wrong &amp; caught</b>",
         "<b>1. Premature chart title before reading output:</b> While writing <code>analyze.py</code>, the initial chart title template optimistically read <i>'Sustained Lift Over Weeks 9–16 (No Novelty Decay)'</i> before inspecting <code>m4_novelty_by_week.csv</code>. Reading the actual CSV caught a massive <b>−4.26 pp/wk novelty decay (+36.6% → −0.03%)</b> — immediately fixed and flipped the experiment conclusion!<br/>"
         "<b>2. Direction label swap in DQ table text:</b> In <code>pipeline.py</code>, the first draft swapped prose labels for UTC→IST boundary flips (<code>day→night</code> vs <code>night→day</code>); verified numerically (8,769 post-launch delivered night orders looked like day in UTC) and corrected.<br/>"
         "<b>3. Subtle naive traps avoided by profiling first:</b> Naive <code>drop_duplicates()</code> misses <b>2,569</b> cross-source/city-variant duplicates (1,133 vs 3,702). Naive refund timestamp filtering misstates night refund rate as <b>3.71% vs 2.72% (+36% error)</b> because every refund is stamped +6.00h after its parent order."],
    ]
    story.append(make_table(m7_rows, [W * 0.22, W * 0.78], st, font_size=6.8, pad=4))

    story.append(Spacer(1, 8))
    story.append(Paragraph("7. Walkthrough Readiness &amp; Limitations", st["h1"]))
    story.append(Paragraph(
        "<b>• Why could the experiment result still be wrong?</b> (1) <i>SUTVA / interference:</i> treatment and control share riders &amp; dark stores, though average delivery times match (12.51 vs 12.52 min). "
        "(2) <i>Short horizon &amp; seasonality:</i> only 8 weeks in one season (no festive/monsoon holdout). "
        "(3) <i>Metric mismatch:</i> measuring order lift alone hides the −Rs. 24.73/order subsidy and the −4.26 pp/wk novelty collapse. "
        "(4) <i>No customer-level fee elasticity beyond Rs. 0 vs Rs. 25:</i> Rs. 35 or MOV threshold tests are needed next.<br/>"
        "<b>• Reproducibility &amp; Links:</b> Run <code>python src/pipeline.py &amp;&amp; python src/analyze.py &amp;&amp; python src/generate_reports.py</code> then <code>streamlit run app.py</code>.<br/>"
        "<b>• Live Dashboard:</b> <a href='https://8nj4czvbyzyfcmykxjz55q.streamlit.app/' color='#4338CA'><u>https://8nj4czvbyzyfcmykxjz55q.streamlit.app/</u></a> &nbsp;|&nbsp; "
        "<b>Source Code:</b> <a href='https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-' color='#4338CA'><u>GitHub Repository</u></a>",
        st["body"],
    ))

    doc.build(story)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    REPORTS.mkdir(parents=True, exist_ok=True)
    s = styles()
    build_cfo_memo(s)
    build_full_report(s)
