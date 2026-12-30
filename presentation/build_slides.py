"""Build polished 12-slide UPM-branded 16:9 PowerPoint deck directly from pipeline metrics."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from src.utils.config_loader import load_config

NAVY = RGBColor(0x0F, 0x2B, 0x46)
TEAL = RGBColor(0x0E, 0x7C, 0x7B)
CRIMSON = RGBColor(0xC8, 0x3E, 0x4D)
AMBER = RGBColor(0xE0, 0x9F, 0x3E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
MINT = RGBColor(0x5E, 0xEA, 0xD4)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str = "", page_num: int = 0) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.95))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.95), SLIDE_W, Inches(0.06))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.14), Inches(11.3), Inches(0.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Calibri"
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = WHITE

    if subtitle:
        ts = slide.shapes.add_textbox(Inches(0.55), Inches(0.56), Inches(11.3), Inches(0.32))
        ps = ts.text_frame.paragraphs[0]
        rs = ps.add_run()
        rs.text = subtitle
        rs.font.name = "Calibri"
        rs.font.size = Pt(12)
        rs.font.color.rgb = MINT

    if page_num > 0:
        ftr = slide.shapes.add_textbox(Inches(0.55), Inches(7.08), Inches(12.2), Inches(0.3))
        pf = ftr.text_frame.paragraphs[0]
        pf.alignment = PP_ALIGN.RIGHT
        rf = pf.add_run()
        rf.text = f"UPM  |  CCS4406 Big Data Analytics  |  Tmall Double 11 Pipeline        Slide {page_num} / 12"
        rf.font.name = "Calibri"
        rf.font.size = Pt(9.5)
        rf.font.color.rgb = MUTED


def add_card(slide, left: float, top: float, w: float, h: float, title: str, bullets: list[str], border_color: RGBColor = TEAL, bg_color: RGBColor = WHITE, title_size: int = 13, body_size: int = 11.2) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(h))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = bg_color
    box.line.color.rgb = border_color
    box.line.width = Pt(1.5)

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.14), Inches(w - 0.36), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = "Calibri"
    r0.font.size = Pt(title_size)
    r0.font.bold = True
    r0.font.color.rgb = NAVY
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        rb = p.add_run()
        rb.text = "• " + b
        rb.font.name = "Calibri"
        rb.font.size = Pt(body_size)
        rb.font.color.rgb = DARK


def add_kpi_tile(slide, left: float, top: float, w: float, h: float, label: str, value: str, sub: str, accent: RGBColor = TEAL) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(h))
    card.adjustments[0] = 0.06
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    card.line.width = Pt(1.0)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(0.08))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.16), Inches(w - 0.3), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = label.upper()
    r1.font.size = Pt(9.5); r1.font.bold = True; r1.font.color.rgb = MUTED; r1.font.name = "Calibri"
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = value
    r2.font.size = Pt(28); r2.font.bold = True; r2.font.color.rgb = NAVY; r2.font.name = "Calibri"
    p3 = tf.add_paragraph()
    r3 = p3.add_run()
    r3.text = sub
    r3.font.size = Pt(10); r3.font.color.rgb = MUTED; r3.font.name = "Calibri"


def add_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text


def add_pic_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    if not img_path.exists():
        return
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    fw, fh = iw * scale, ih * scale
    cx = left + (max_w - fw) / 2
    cy = top + (max_h - fh) / 2
    slide.shapes.add_picture(str(img_path), Inches(cx), Inches(cy), width=Inches(fw), height=Inches(fh))


def add_table(slide, left: float, top: float, w: float, h: float, headers: list[str], rows: list[list[str]], font_size: int = 10) -> None:
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(w), Inches(h))
    tbl = tbl_shape.table
    for j, htxt in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = htxt
        r.font.name = "Calibri"; r.font.size = Pt(font_size); r.font.bold = True; r.font.color.rgb = WHITE
    for i, rdata in enumerate(rows):
        bg = LIGHT if i % 2 == 1 else WHITE
        for j, val in enumerate(rdata):
            cell = tbl.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = "Calibri"; r.font.size = Pt(font_size); r.font.color.rgb = DARK


def main() -> None:
    cfg = load_config()
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    figs: Path = cfg["abs_paths"]["figures_dir"]
    shots: Path = cfg["abs_paths"]["screenshots_dir"]

    dl = json.loads((metrics_dir / "download_manifest.json").read_text(encoding="utf-8"))
    s1 = json.loads((metrics_dir / "stage1_storage_audit.json").read_text(encoding="utf-8"))
    dq = json.loads((metrics_dir / "data_quality_audit.json").read_text(encoding="utf-8"))
    mm = json.loads((metrics_dir / "model_metrics_summary.json").read_text(encoding="utf-8"))
    seg_df = pd.read_csv(metrics_dir / "segment_profiles.csv")

    gbt = [m for m in mm["models"] if m["model"] == "GBTClassifier"][0]
    boot = mm["bootstrap_top10"]
    ws = mm["within_store_summary"]
    abl = mm["demographic_ablation"]
    sc = s1["storage_comparison"]
    rc = s1["row_counts"]

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # ---------- SLIDE 1: COVER ----------
    s = prs.slides.add_slide(blank)
    set_bg(s, NAVY)
    stripe = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), SLIDE_H)
    stripe.fill.solid(); stripe.fill.fore_color.rgb = TEAL; stripe.line.fill.background()

    # Official UPM logo in crisp white pill at top-right
    logo_path = Path(cfg["project_root"]) / "assets" / "upm_logo.png"
    if logo_path.exists():
        pill = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.05), Inches(0.45), Inches(2.75), Inches(1.22))
        pill.adjustments[0] = 0.12
        pill.fill.solid(); pill.fill.fore_color.rgb = WHITE; pill.line.fill.background()
        add_pic_fit(s, logo_path, 10.22, 0.56, 2.41, 1.0)

    tb = s.shapes.add_textbox(Inches(0.95), Inches(1.25), Inches(9.0), Inches(4.0))
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "UNIVERSITI PUTRA MALAYSIA  ·  FACULTY OF COMPUTER SCIENCE & IT\nCCS4406 BIG DATA ANALYTICS  —  GROUP PROJECT (25%)"
    r.font.size = Pt(14); r.font.bold = True; r.font.color.rgb = MINT; r.font.name = "Calibri"
    p2 = tf.add_paragraph(); p2.space_before = Pt(28)
    r2 = p2.add_run()
    r2.text = "Predicting Repeat Purchases\nAfter Tmall's Double 11"
    r2.font.size = Pt(44); r2.font.bold = True; r2.font.color.rgb = WHITE; r2.font.name = "Calibri"
    p3 = tf.add_paragraph(); p3.space_before = Pt(18)
    r3 = p3.add_run()
    r3.text = "End-to-End Pipeline: Medallion Parquet Lake + MongoDB 7.0 / Atlas + Apache Spark 3.5 (PySpark SQL & MLlib) + Live Streamlit BI Dashboard"
    r3.font.size = Pt(16.5); r3.font.color.rgb = RGBColor(0xD0, 0xE1, 0xF0); r3.font.name = "Calibri"

    add_card(
        s, 0.95, 5.20, 11.4, 1.55,
        "Group 8 Members & Submission Info",
        [
            "PING WENCHAO (226969)  ·  LI JIATONG (226802)  ·  SUMAIA ISLAM (231836)  ·  PAN ZIHENG (226922)  ·  ZHANG JIAQIAN (227179)",
            "Lecturer: Dr. Fatin Izzati binti Ramli    |    Group No.: Group 8    |    Deadline: 3 January 2027, 5:00 PM",
            "GitHub: https://github.com/pingwenchao/CCS4406_Group_Project_Tmall   |   Live App: https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/",
        ],
        border_color=MINT, bg_color=RGBColor(0x16, 0x3A, 0x5A), title_size=13, body_size=11.0,
    )
    # Fix card text color on dark bg
    for para in list(s.shapes)[-1].text_frame.paragraphs:
        for run in para.runs:
            run.font.color.rgb = WHITE
    add_notes(s, "[0:00–0:45 | PING WENCHAO (226969)] Welcome, introduce Group 8 (UPM CCS4406), project goal (Tmall Double 11 repeat-buyer prediction), and full end-to-end integration across Parquet, MongoDB 7.0 / Atlas, Apache Spark 3.5, and live Streamlit BI.")

    # ---------- SLIDE 2: BUSINESS PROBLEM ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Business Problem & Project Objectives", "Translating massive post-festival traffic into targeted customer retention", 2)
    add_kpi_tile(s, 0.6, 1.35, 2.85, 1.45, "Labeled Pairs", f"{rc['train_labels_raw']:,}", "New buyer–merchant links", NAVY)
    add_kpi_tile(s, 3.7, 1.35, 2.85, 1.45, "6-Month Repeat Rate", f"{dq['train_labels_audit']['positive_rate_pct']:.2f}%", f"{dq['train_labels_audit']['positive_repeats']:,} returning pairs", CRIMSON)
    add_kpi_tile(s, 6.8, 1.35, 2.85, 1.45, "Target Capacity", "Top 10%", "Illustrative outreach budget", TEAL)
    add_kpi_tile(s, 9.9, 1.35, 2.85, 1.45, "CLO2 Mandate", "≥3 Tools", "Storage + Spark + Live BI", AMBER)
    add_card(s, 0.6, 3.25, 5.95, 3.35, "Why Merchants Struggle After Double 11", [
        "Double 11 triggers huge spikes in first-time visitors, yet ~94% do not return within six months.",
        "Blanket coupons waste budget on low-intent shoppers and subsidize buyers who would return anyway.",
        "Raw event logs (54.93M rows) exceed Excel (1M limit) and strain single-node scripts.",
    ], border_color=CRIMSON)
    add_card(s, 6.8, 3.25, 5.95, 3.35, "Our End-to-End Solution Objectives", [
        "Build a month-partitioned Medallion Parquet Lake + indexed MongoDB 7.0 operational store.",
        "Engineer 36 leak-free features and compare 3 Spark MLlib supervised classifiers + K-Means.",
        "Deliver a live MongoDB-connected BI dashboard with ROI break-even, store drill-down & What-If.",
    ], border_color=TEAL)
    add_notes(s, "[0:45–1:30 | PING WENCHAO (226969)] Frame the business dilemma: finite outreach budget + 6.12% baseline repeat rate means ranking beats blanket discounting. Highlight CLO2 mandate of integrating 3+ big data tools.")

    # ---------- SLIDE 3: DATASET SCALE ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Why Big Data? Dataset Scale & Provenance", "Alibaba Tianchi IJCAI-15 Cohort (Kaggle Mirror) — SHA-256 Verified", 3)
    add_table(
        s, 0.6, 1.35, 12.1, 2.75,
        ["CSV File", "Size (MiB)", "Data Rows", "Analytical Role"],
        [[f["file"], f"{f['size_mb']:,.2f}", f"{f['row_count_excl_header']:,}",
          "Behavioral logs (May 11 – Nov 12)" if "log" in f["file"] else "Buyer demographics (age/gender)" if "info" in f["file"] else "Labeled train pairs (6-mo target)" if "train" in f["file"] else "Blind test (excluded from eval)"]
         for f in dl["extracted_files"]],
        font_size=12,
    )
    add_card(s, 0.6, 4.45, 3.85, 2.25, "549× Above Threshold", [
        "Group Spec requires ≥100,000 rows.",
        "54.93M event rows exceed it by 549×.",
        "52× larger than Excel's 1.04M row cap.",
    ], border_color=NAVY)
    add_card(s, 4.72, 4.45, 3.85, 2.25, "Real-World Messiness", [
        "46 post-cutoff clicks (Nov 12 leakage).",
        "91,015 missing brand_id entries.",
        "Missing/unknown age & gender fields.",
    ], border_color=CRIMSON)
    add_card(s, 8.85, 4.45, 3.85, 2.25, "Cryptographic Provenance", [
        "Fresh Kaggle API download verified.",
        f"SHA-256: {dl['archive_sha256'][:16]}…",
        "Pseudonymized IDs (PDPA-aligned).",
    ], border_color=TEAL)
    add_notes(s, "[1:30–2:00 | PING WENCHAO (226969)] Emphasize why this dataset genuinely requires distributed big data tools rather than spreadsheets, and point out our SHA-256 provenance manifest.")

    # ---------- SLIDE 4: ARCHITECTURE ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "End-to-End Big Data Architecture Blueprint", "Seamless 4-layer integration across storage, PySpark 3.5, MongoDB 7.0, and live BI", 4)
    add_pic_fit(s, figs / "fig1_architecture_blueprint.png", 0.45, 1.15, 12.43, 5.8)
    add_notes(s, "[2:00–3:00 | LI JIATONG (226802)] Walk left-to-right across the 4 layers: Kaggle raw ingest -> Bronze/Silver/Gold Parquet + MongoDB 7.0 / Atlas -> PySpark SQL & MLlib -> Live Streamlit + Plotly dashboard.")

    # ---------- SLIDE 5: STORAGE & MONGODB ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Stage 1: Partitioned Storage, Star-Schema & MongoDB 7.0", "Combining columnar lake efficiency with indexed operational NoSQL queries", 5)
    add_kpi_tile(s, 0.6, 1.3, 2.85, 1.3, "Raw CSV Log", f"{sc['raw_user_log_csv_mb']:,.1f} MiB", "54.93M rows", NAVY)
    add_kpi_tile(s, 3.7, 1.3, 2.85, 1.3, "Bronze Parquet", f"{sc['bronze_user_log_parquet_mb']:,.1f} MiB", "7 monthly partitions", TEAL)
    add_kpi_tile(s, 6.8, 1.3, 2.85, 1.3, "Compression Ratio", f"{sc['compression_ratio_x']}×", f"{sc['space_saving_pct']:.1f}% disk saved", CRIMSON)
    add_kpi_tile(s, 9.9, 1.3, 2.85, 1.3, "MongoDB Docs", "266,123", "Across 5 collections", AMBER)
    add_table(
        s, 0.6, 2.95, 7.2, 3.55,
        ["MongoDB Collection", "Documents", "Primary Indexes / Pattern"],
        [
            ["scored_pairs", f"{mm['split_stats'][2]['pairs']:,}", "UNIQUE(u,m); (gbt DESC); (m, gbt DESC); (seg, gbt DESC)"],
            ["merchant_kpis", f"{rc['distinct_labeled_merchants']:,}", "UNIQUE(merchant_id); embedded monthly_traffic[]"],
            ["user_profiles", f"{rc['distinct_labeled_buyers']:,}", "UNIQUE(user_id); (segment_id)"],
            ["model_metrics", "2", "UNIQUE(metric_key) — curves, ablation, CI"],
            ["pipeline_runs", "3", "Stage 1 / 2A / 2B execution audits"],
        ],
        font_size=10.5,
    )
    add_card(s, 8.1, 2.95, 4.65, 3.55, "Dimensional Star-Schema", [
        "Fact Table: pair_features / scored_pairs (1 row per buyer–merchant pair).",
        "dim_buyer → user_profiles (demographics + persona).",
        "dim_merchant → merchant_kpis (traffic + Lift).",
        "dim_time → monthly_funnel (May–Nov 2015).",
        "Why dual storage? Parquet excels at 55M-row scans; MongoDB serves sub-second UI lookups.",
    ], border_color=NAVY, body_size=10.8)
    add_notes(s, "[3:00–4:30 | LI JIATONG (226802)] Contrast true NoSQL document design (embedded monthly_traffic[] arrays + compound indexes) against GridFS binary blobs. Highlight 3.84x Snappy compression and star-schema mapping.")

    # ---------- SLIDE 6: DATA CLEANSING ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Stage 2A: Data Quality Audit & Behavioral Traffic Surge", "Comprehensive column-level PySpark validation before feature generation", 6)
    add_pic_fit(s, figs / "fig2_monthly_traffic_funnel.png", 0.45, 1.2, 8.35, 5.45)
    add_card(s, 9.0, 1.35, 3.8, 5.15, "Key Cleansing Actions", [
        "46 post-cutoff clicks (12 Nov) excluded to stop look-ahead leakage.",
        "91,015 missing brand_id rows kept; counted distinct known brands only.",
        "13.75M exact duplicate rows (25.03%) quantified & kept — no event_id or time.",
        "0 invalid action_type codes; 0 nulls in keys/dates.",
        "user_info cleaned (age/gender nulls imputed + missingness flag; 98.7% pair coverage).",
        "Nov (11 days alone!) reaches 20.6M events — 2.4× October's entire month.",
    ], border_color=TEAL, body_size=10.8)
    add_notes(s, "[4:30–5:45 | SUMAIA ISLAM (231836)] Explain each audit decision clearly, especially why missing brands and duplicate clicks were retained intentionally and why 12 Nov events had to be dropped.")

    # ---------- SLIDE 7: FEATURE ENGINEERING ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Stage 2A: 36-Feature Multi-Table PySpark SQL ETL", "Gold matrix: 260,864 pairs × 36 features — 0 nulls / 0 NaNs verified", 7)
    add_table(
        s, 0.6, 1.35, 12.1, 3.45,
        ["Feature Family", "Count", "Key Features", "Business / Technical Signal"],
        [
            ["Buyer-Level (u_*)", "9", "u_total_events, u_buys, u_active_days, u_buy_to_event_ratio", "Overall shopper loyalty & conversion intensity"],
            ["Merchant-Level (m_*)", "6", "m_total_events, m_buys, m_favs, m_distinct_buyers, m_buy_to_event_ratio", "Store popularity, wishlist draw & conversion"],
            ["Pair-Level (um_*)", "14", "um_clicks/carts/buys/favs, um_distinct_items/cats, um_has_prior_touch, um_recency_days", "Relationship depth without 185-day sentinel bias"],
            ["Affinity Ratios", "4", "um_share_of_u_events, um_share_of_u_buys, um_click_share, um_d11_event_share", "Normalizes share of wallet & Double 11 focus"],
            ["Demographics", "3", "age_range_clean (OHE), gender_clean (OHE), has_demographic_info", "Audited & tested via formal ablation study"],
        ],
        font_size=11,
    )
    add_card(s, 0.6, 5.15, 5.85, 1.6, "PySpark Optimization", [
        "LEFT SEMI JOIN scopes pair/buyer aggregations to labeled keys.",
        "BROADCAST JOIN accelerates 1,993-merchant enrichment.",
    ], border_color=NAVY, body_size=11)
    add_card(s, 6.85, 5.15, 5.85, 1.6, "Zero-Leakage Guarantee", [
        "Strict buyer-disjoint 60/20/20 split (asserted 0 overlapping buyers).",
        "um_has_prior_touch flag eliminates linear-model sentinel distortion.",
    ], border_color=CRIMSON, body_size=11)
    add_notes(s, "[5:45–7:00 | SUMAIA ISLAM (231836)] Emphasize the fix over naive 185-day recency padding and highlight Spark SQL semi-join / broadcast join optimizations on 54.93M rows.")

    # ---------- SLIDE 8: MULTI-MODEL COMPARISON ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Stage 2B: Multi-Model Spark MLlib Comparison & Ablation", "PR-AUC (AP) prioritized over misleading 94.07% majority Accuracy", 8)
    add_pic_fit(s, figs / "fig3_pr_roc_curves.png", 0.45, 1.15, 7.65, 4.95)
    m_rows = [[m["model"].replace("Classifier", ""), f"{m['val_ap']:.4f}", f"{m['test_ap']:.4f}", f"{m['test_auc']:.4f}", f"{m['f1']:.4f}"] for m in mm["models"]]
    add_table(s, 8.25, 1.35, 4.6, 2.3, ["Model", "Val AP", "Test AP", "AUC", "F1"], m_rows, font_size=10)
    add_card(s, 8.25, 3.9, 4.6, 2.6, "Why GBT Wins & Ablation Finding", [
        "Champion: GBT (d=5, iter=80, lr=0.07) beats LR & RF on AP, AUC, F1, and Brier (0.0547).",
        "L2-scaled LR beats RF on sparse 6%-imbalanced ratios.",
        f"Ablation (w/ vs w/o user_info): Test AP {abl['test_ap_delta']:+.5f}, AUC {abl['test_auc_delta']:+.5f} — behavioral history dominates!",
    ], border_color=CRIMSON, body_size=10.5)
    add_notes(s, "[7:00–8:15 | ZHANG JIAQIAN (227179)] Directly answer the lecturer's request for multi-model comparison! Explain why Accuracy (94.07%) fails here, why GBT beats LR and RF, and present the demographic ablation.")

    # ---------- SLIDE 9: LIFT & ERRORS ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Operational Lift, Bootstrap CI & Within-Store Validation", "Confirming real business value both platform-wide and inside individual stores", 9)
    add_pic_fit(s, figs / "fig4_confusion_and_lift_deciles.png", 0.45, 1.15, 12.4, 4.2)
    add_kpi_tile(s, 0.6, 5.5, 2.85, 1.35, "Global Top-10% Lift", f"{boot['lift_point']:.2f}×", f"95% CI: {boot['ci_95_low']:.2f}× – {boot['ci_95_high']:.2f}×", CRIMSON)
    add_kpi_tile(s, 3.7, 5.5, 2.85, 1.35, "Top-10% Repeat Rate", f"{boot['selected_repeat_rate_pct']:.2f}%", f"{boot['selected_repeats']:,} / {boot['selected_pairs']:,} pairs", NAVY)
    add_kpi_tile(s, 6.8, 5.5, 2.85, 1.35, "Repeats Captured", f"{boot['repeats_captured_pct']:.1f}%", "In just 10% review capacity", TEAL)
    add_kpi_tile(s, 9.9, 5.5, 2.85, 1.35, f"Within-Store Lift ({ws['eligible_merchants']})", f"{ws['within_store_lift_x']:.2f}×", f"{ws['combined_found_repeats']} vs {ws['expected_random_repeats']:.0f} random", AMBER)
    add_notes(s, "[8:15–9:00 | ZHANG JIAQIAN (227179)] Point out the monotonic decile drop from 13.9% (D1) down to 3.0% (D10), the 1,000x buyer-level bootstrap CI, and the 246-merchant within-store quota proof.")

    # ---------- SLIDE 10: EXPLAINABILITY & K-MEANS ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Explainability & Spark MLlib K-Means Buyer Personas", "What drives repeat purchases and how shoppers cluster into 4 CRM personas", 10)
    add_pic_fit(s, figs / "fig5_feature_importance.png", 0.4, 1.2, 5.95, 5.55)
    add_pic_fit(s, figs / "fig6_kmeans_segmentation.png", 6.5, 1.2, 6.45, 3.45)
    seg_rows = [[r.segment_name, f"{int(r.test_buyers):,}", f"{r.median_events:.0f}", f"{r.mean_buy_ratio_pct:.1f}%", f"{r.repeat_rate_pct:.2f}%"] for r in seg_df.itertuples(index=False)]
    add_table(s, 6.55, 4.78, 6.3, 1.95, ["Persona", "Buyers", "Med. Ev.", "Buy Ratio", "Repeat"], seg_rows, font_size=9.5)
    add_notes(s, "[9:00–9:45 | ZHANG JIAQIAN (227179)] Highlight top predictors (item breadth, store conversion ratio, pair buys). Explain K=2 max silhouette vs K=4 actionable personas (note Focused Buyers' 28.6% buy ratio vs Power Shoppers' 7.31% repeat rate).")

    # ---------- SLIDE 11: LIVE DASHBOARD & VERIFICATION ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Stage 3: Live MongoDB Dashboard & Execution Evidence", "Live Cloud URL: ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app  (MongoDB Atlas Live)", 11)
    add_pic_fit(s, shots / "dashboard_live_overview.png", 0.4, 1.2, 6.55, 4.85)
    add_pic_fit(s, shots / "terminal_verification_evidence.png", 7.1, 1.2, 5.8, 4.85)
    add_card(s, 0.4, 6.08, 12.5, 0.90, "6 Upgraded Cloud Modules (Global Persona Filter + Live GBT / LR / RF Model Switcher)", [
        "1. Campaign & ROI Attribution   ·   2. Personas & Demographics   ·   3. Merchant Scatter & Drill-Down   ·   4. Threshold Explorer   ·   5. Timed MongoDB Lookup & What-If   ·   6. Lineage, Samples & MongoDB Inspector",
    ], border_color=TEAL, title_size=11, body_size=9.9)
    add_notes(s, "[9:45–11:15 | PAN ZIHENG (226922)] Show live dashboard screenshot and terminal verification side-by-side, then switch screen to the live cloud dashboard (https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/) for the 2–3 minute interactive demo walkthrough covering global filters, ROI attribution, timed MongoDB lookup, and Tab 6 Visual Data Lineage & MongoDB Inspector!")

    # ---------- SLIDE 12: BUSINESS RECOMMENDATIONS ----------
    s = prs.slides.add_slide(blank); set_bg(s, LIGHT)
    add_header(s, "Business Recommendations, Rollout & Live Demo", "Turning predictive Lift into safe, measurable retention ROI", 12)
    add_table(
        s, 0.6, 1.3, 12.1, 2.95,
        ["Target Group", "Recommended Action", "Risk / Governance Guardrail"],
        [
            ["Decile D1 (Top 10%, 2.34× Lift)", "Prioritize paid reminder / voucher trial budget", "Deduplicate 263 overlapping multi-store buyers"],
            ["Active Explorers (High Saves)", "Personalized bundle / wishlist expiry nudges", "Cap contact frequency to minimize opt-outs"],
            ["Focused & Power Shoppers", "VIP early access & loyalty perks (not deep discounts)", "Avoid subsidizing organic returning buyers"],
            ["Casual Browsers (D6–D10)", "Zero-cost app feed / email automation only", "Check ROI break-even slider before spending"],
        ],
        font_size=11,
    )
    add_card(s, 0.6, 4.55, 5.9, 2.15, "Causal Limitations & Ethics (Ch8)", [
        "Observational logs lack prices, margins & randomized control.",
        "Never claim predictive Lift equals guaranteed extra revenue.",
        "Pseudonymized IDs only — aligned with Malaysia PDPA 2010.",
    ], border_color=CRIMSON, body_size=11)
    add_card(s, 6.8, 4.55, 5.9, 2.15, "Phased Rollout (Ch7: Start → Prove → Scale)", [
        "1. Pilot: Randomized within-store A/B holdout on D1–D2.",
        "2. Prove: Measure incremental repeat rate, net margin & opt-outs.",
        "3. Scale: Expand deciles only where net ROI > break-even.",
    ], border_color=TEAL, body_size=11)
    add_notes(s, "[11:15–12:30 | All Group 8 Members] Summarize actionable playbooks, causal honesty, and Ch7 phased rollout. Invite questions for Q&A (12:30–15:00) using prepared answers in Presentation_Script_15min.md.")

    out_path = Path(cfg["project_root"]) / "presentation" / "CCS4406_Group_Project_Presentation.pptx"
    prs.save(str(out_path))
    print(f"[slides] Saved {out_path} ({len(prs.slides)} slides, {out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
