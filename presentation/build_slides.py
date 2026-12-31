"""Build clean, authentic UPM academic 12-slide 16:9 PowerPoint deck (zero AI SaaS look)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

from src.utils.config_loader import load_config

# Restrained authentic UPM FCSIT palette: white canvas, UPM Maroon single accent, black/gray ink
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MAROON = RGBColor(0x8B, 0x1D, 0x24)
INK = RGBColor(0x1A, 0x1A, 0x1A)
SUB_GRAY = RGBColor(0x55, 0x55, 0x55)
PANEL_BG = RGBColor(0xF6, 0xF6, 0xF6)
ROW_ALT = RGBColor(0xF2, 0xF2, 0xF2)
BORDER = RGBColor(0xCC, 0xCC, 0xCC)
GRID_HEX = "999999"

FONT = "Calibri"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_bg(slide, color: RGBColor = WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def disable_shadow(shape) -> None:
    shape.shadow.inherit = False
    spPr = shape._element.spPr
    old = spPr.find(qn("a:effectLst"))
    if old is not None:
        spPr.remove(old)
    spPr.append(OxmlElement("a:effectLst"))


def set_cell_borders(cell, hex_color: str = GRID_HEX, width_emu: str = "6350") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
        ln = OxmlElement(tag)
        ln.set("w", width_emu)
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        sf = OxmlElement("a:solidFill")
        srgb = OxmlElement("a:srgbClr")
        srgb.set("val", hex_color)
        sf.append(srgb)
        ln.append(sf)
        tcPr.append(ln)


def add_rect(slide, left: float, top: float, w: float, h: float, fill_color: RGBColor, line_color: RGBColor | None = None, line_pt: float = 0.75):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if line_color is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line_color
        sh.line.width = Pt(line_pt)
    disable_shadow(sh)
    return sh


def add_header(slide, title: str, subtitle: str = "", page_num: int = 0) -> None:
    # Clean white header area with single crisp UPM Maroon rule
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.26), Inches(12.1), Inches(0.46))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(23)
    r.font.bold = True
    r.font.color.rgb = INK

    if subtitle:
        ts = slide.shapes.add_textbox(Inches(0.6), Inches(0.69), Inches(12.1), Inches(0.28))
        ts.text_frame.margin_left = ts.text_frame.margin_right = ts.text_frame.margin_top = ts.text_frame.margin_bottom = 0
        ps = ts.text_frame.paragraphs[0]
        rs = ps.add_run()
        rs.text = subtitle
        rs.font.name = FONT
        rs.font.size = Pt(11.5)
        rs.font.color.rgb = SUB_GRAY

    add_rect(slide, 0.6, 1.03, 12.13, 0.025, MAROON)

    if page_num > 0:
        # Subtle thin rule and plain gray academic footer
        add_rect(slide, 0.6, 7.03, 12.13, 0.01, BORDER)
        fl = slide.shapes.add_textbox(Inches(0.6), Inches(7.09), Inches(9.0), Inches(0.28))
        fl.text_frame.margin_left = fl.text_frame.margin_top = 0
        pl = fl.text_frame.paragraphs[0]
        rl = pl.add_run()
        rl.text = "UPM  |  CCS4406 Big Data Analytics  |  Group 8  —  Tmall Double 11 Repeat-Buyer Pipeline"
        rl.font.name = FONT
        rl.font.size = Pt(9.5)
        rl.font.color.rgb = SUB_GRAY

        fr = slide.shapes.add_textbox(Inches(10.6), Inches(7.09), Inches(2.13), Inches(0.28))
        fr.text_frame.margin_right = fr.text_frame.margin_top = 0
        pr = fr.text_frame.paragraphs[0]
        pr.alignment = PP_ALIGN.RIGHT
        rr = pr.add_run()
        rr.text = f"Slide {page_num} / 12"
        rr.font.name = FONT
        rr.font.size = Pt(9.5)
        rr.font.color.rgb = SUB_GRAY


def add_section_bullets(slide, left: float, top: float, w: float, h: float, title: str, bullets: list[str], title_size: float = 13.5, body_size: float = 11.5, boxed: bool = False) -> None:
    if boxed:
        add_rect(slide, left, top, w, h, PANEL_BG, BORDER, 0.75)
        add_rect(slide, left, top, w, 0.04, MAROON)
        pad_x, pad_y = 0.2, 0.16
    else:
        add_rect(slide, left, top + 0.30, w, 0.015, BORDER)
        pad_x, pad_y = 0.0, 0.0

    tb = slide.shapes.add_textbox(Inches(left + pad_x), Inches(top + pad_y), Inches(w - 2 * pad_x), Inches(h - 2 * pad_y))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(10 if not boxed else 6)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT
    r0.font.size = Pt(title_size)
    r0.font.bold = True
    r0.font.color.rgb = MAROON if not boxed else INK

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(6)
        p.line_spacing = 1.18
        rb = p.add_run()
        rb.text = "•  " + b
        rb.font.name = FONT
        rb.font.size = Pt(body_size)
        rb.font.color.rgb = INK


def add_kpi_tile(slide, left: float, top: float, w: float, h: float, label: str, value: str, sub: str) -> None:
    add_rect(slide, left, top, w, h, PANEL_BG, BORDER, 0.75)
    add_rect(slide, left, top, w, 0.045, MAROON)

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.16), Inches(w - 0.34), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = label.upper()
    r1.font.name = FONT
    r1.font.size = Pt(9.0)
    r1.font.bold = True
    r1.font.color.rgb = SUB_GRAY

    p2 = tf.add_paragraph()
    p2.space_before = Pt(3)
    p2.space_after = Pt(2)
    r2 = p2.add_run()
    r2.text = value
    r2.font.name = FONT
    r2.font.size = Pt(27)
    r2.font.bold = True
    r2.font.color.rgb = INK

    p3 = tf.add_paragraph()
    r3 = p3.add_run()
    r3.text = sub
    r3.font.name = FONT
    r3.font.size = Pt(9.8)
    r3.font.color.rgb = SUB_GRAY


def add_pic_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float, border: bool = False) -> None:
    if not img_path.exists():
        return
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    fw, fh = iw * scale, ih * scale
    cx = left + (max_w - fw) / 2
    cy = top + (max_h - fh) / 2
    pic = slide.shapes.add_picture(str(img_path), Inches(cx), Inches(cy), width=Inches(fw), height=Inches(fh))
    if border:
        pic.line.color.rgb = BORDER
        pic.line.width = Pt(0.75)


def add_table(
    slide,
    left: float,
    top: float,
    w: float,
    h: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
    font_size: float = 10.5,
    header_fill: RGBColor = MAROON,
    header_text_color: RGBColor = WHITE,
    first_col_bold: bool = False,
) -> None:
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(w), Inches(h))
    tbl = tbl_shape.table
    # Turn off built-in PowerPoint banding/shading effects
    tblPr = tbl._tbl.tblPr
    for attr in ("bandRow", "firstRow"):
        tblPr.set(attr, "0")

    if col_widths:
        for j, cw in enumerate(col_widths):
            tbl.columns[j].width = Inches(cw)

    for j, htxt in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_fill
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        set_cell_borders(cell, "777777", "6350")
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = htxt
        r.font.name = FONT
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = header_text_color

    for i, rdata in enumerate(rows):
        bg = ROW_ALT if i % 2 == 1 else WHITE
        for j, val in enumerate(rdata):
            cell = tbl.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            set_cell_borders(cell, GRID_HEX, "6350")
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT
            r.font.size = Pt(font_size)
            r.font.bold = (first_col_bold and j == 0)
            r.font.color.rgb = INK


def add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def main() -> None:
    cfg = load_config()
    root_dir = Path(cfg["project_root"])
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    figs: Path = cfg["abs_paths"]["figures_dir"]
    shots: Path = cfg["abs_paths"]["screenshots_dir"]
    logo_path = root_dir / "assets" / "upm_logo.png"

    dl = json.loads((metrics_dir / "download_manifest.json").read_text(encoding="utf-8"))
    s1 = json.loads((metrics_dir / "stage1_storage_audit.json").read_text(encoding="utf-8"))
    dq = json.loads((metrics_dir / "data_quality_audit.json").read_text(encoding="utf-8"))
    mm = json.loads((metrics_dir / "model_metrics_summary.json").read_text(encoding="utf-8"))
    seg_df = pd.read_csv(metrics_dir / "segment_profiles.csv")

    boot = mm["bootstrap_top10"]
    ws = mm["within_store_summary"]
    abl = mm["demographic_ablation"]
    sc = s1["storage_comparison"]
    rc = s1["row_counts"]

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # ---------- SLIDE 1: CLEAN WHITE ACADEMIC UPM COVER ----------
    s = prs.slides.add_slide(blank)
    set_bg(s, WHITE)
    add_rect(s, 0.0, 0.0, 13.333, 0.12, MAROON)

    add_pic_fit(s, logo_path, 5.20, 0.55, 2.93, 1.35)

    tb_u = s.shapes.add_textbox(Inches(1.0), Inches(2.02), Inches(11.333), Inches(0.85))
    tf_u = tb_u.text_frame
    tf_u.word_wrap = True
    p_u = tf_u.paragraphs[0]
    p_u.alignment = PP_ALIGN.CENTER
    ru = p_u.add_run()
    ru.text = "UNIVERSITI PUTRA MALAYSIA"
    ru.font.name = FONT; ru.font.size = Pt(15); ru.font.bold = True; ru.font.color.rgb = INK
    p_f = tf_u.add_paragraph()
    p_f.alignment = PP_ALIGN.CENTER
    p_f.space_before = Pt(2)
    rf = p_f.add_run()
    rf.text = "Faculty of Computer Science and Information Technology  |  CCS4406 Big Data Analytics (Group Project)"
    rf.font.name = FONT; rf.font.size = Pt(12); rf.font.color.rgb = SUB_GRAY

    tb_t = s.shapes.add_textbox(Inches(1.0), Inches(2.98), Inches(11.333), Inches(1.45))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    pt.alignment = PP_ALIGN.CENTER
    rt = pt.add_run()
    rt.text = "Predicting Repeat Purchases After Tmall's Double 11"
    rt.font.name = FONT; rt.font.size = Pt(34); rt.font.bold = True; rt.font.color.rgb = INK
    psub = tf_t.add_paragraph()
    psub.alignment = PP_ALIGN.CENTER
    psub.space_before = Pt(10)
    rsub = psub.add_run()
    rsub.text = "Medallion Parquet Lake  ·  MongoDB 7.0 / Atlas  ·  Apache Spark 3.5 (PySpark SQL & MLlib)  ·  Streamlit Cloud Dashboard"
    rsub.font.name = FONT; rsub.font.size = Pt(13.5); rsub.font.color.rgb = MAROON

    add_table(
        s, 1.35, 4.70, 10.63, 2.15,
        ["Field", "Details"],
        [
            ["Group & Lecturer", "Group 8   |   Lecturer: Dr. Fatin Izzati binti Ramli   |   Submission: 3 January 2027 (Sem 1, 2026/2027)"],
            ["Group Members", "PING WENCHAO (226969)  ·  LI JIATONG (226802)  ·  SUMAIA ISLAM (231836)  ·  PAN ZIHENG (226922)  ·  ZHANG JIAQIAN (227179)"],
            ["GitHub Repository", "https://github.com/pingwenchao/CCS4406_Group_Project_Tmall"],
            ["Live Cloud Dashboard", "https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/"],
        ],
        col_widths=[2.25, 8.38],
        font_size=10.2,
        header_fill=PANEL_BG,
        header_text_color=INK,
        first_col_bold=True,
    )
    add_notes(s, "[0:00–0:45 | PING WENCHAO (226969)] Welcome, introduce Group 8 (UPM CCS4406), project goal (Tmall Double 11 repeat-buyer prediction), and end-to-end integration across Parquet, MongoDB 7.0 / Atlas, Apache Spark 3.5, and live Streamlit Cloud BI.")

    # ---------- SLIDE 2: BUSINESS PROBLEM ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Business Problem and Project Objectives", "Translating Double 11 visitor spikes into targeted customer retention", 2)
    add_kpi_tile(s, 0.6, 1.38, 2.84, 1.38, "Labeled Pairs", f"{rc['train_labels_raw']:,}", "New buyer-merchant links")
    add_kpi_tile(s, 3.70, 1.38, 2.84, 1.38, "6-Month Repeat Rate", f"{dq['train_labels_audit']['positive_rate_pct']:.2f}%", f"{dq['train_labels_audit']['positive_repeats']:,} returning pairs")
    add_kpi_tile(s, 6.80, 1.38, 2.84, 1.38, "Target Capacity", "Top 10%", "Illustrative outreach budget")
    add_kpi_tile(s, 9.90, 1.38, 2.83, 1.38, "Multi-Tool Stack", "4 Tools", "Parquet, MongoDB, Spark, BI")

    add_section_bullets(s, 0.6, 3.30, 5.82, 3.20, "Why Merchants Struggle After Double 11", [
        "Double 11 drives massive first-time traffic, yet roughly 94% of new buyers do not return within six months.",
        "Blanket coupon campaigns waste budget on low-intent browsers and subsidize organic returning shoppers.",
        "Raw behavioral logs (54.93M rows) exceed Excel's 1.04M limit and strain single-node scripts.",
    ], title_size=14, body_size=12.5)
    add_section_bullets(s, 6.91, 3.30, 5.82, 3.20, "Our End-to-End Solution Objectives", [
        "Build a month-partitioned Medallion Parquet Lake paired with an indexed MongoDB 7.0 / Atlas store.",
        "Engineer 36 leak-free features and benchmark three Spark MLlib classifiers plus K-Means personas.",
        "Deliver a live MongoDB Atlas dashboard with ROI attribution, store drill-down, and data lineage checks.",
    ], title_size=14, body_size=12.5)
    add_notes(s, "[0:45–1:30 | PING WENCHAO (226969)] Frame the business dilemma: finite outreach budget + 6.12% historical baseline repeat rate means ranking beats blanket discounting.")

    # ---------- SLIDE 3: DATASET SCALE ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Dataset Scale and Provenance", "Alibaba Tianchi IJCAI-15 Cohort (Kaggle Mirror) — SHA-256 Verified", 3)
    add_table(
        s, 0.6, 1.38, 12.13, 2.72,
        ["CSV File", "Size (MiB)", "Data Rows (excl. header)", "Analytical Role"],
        [
            [
                f["file"],
                f"{f['size_mb']:,.2f}",
                f"{f['row_count_excl_header']:,}",
                "Behavioral logs (May 11 - Nov 12)" if "log" in f["file"]
                else "Buyer demographics (age, gender)" if "info" in f["file"]
                else "Labeled train pairs (6-month target)" if "train" in f["file"]
                else "Blind competition test (excluded from eval)",
            ]
            for f in dl["extracted_files"]
        ],
        col_widths=[2.65, 1.45, 2.55, 5.48],
        font_size=11.5,
        first_col_bold=True,
    )
    add_section_bullets(s, 0.6, 4.55, 3.82, 2.15, "549x Above Minimum", [
        "Specification requires >=100,000 rows.",
        "54.93M log rows exceed it by 549x.",
        "52x larger than Excel's row limit.",
    ], title_size=12.5, body_size=11.2, boxed=True)
    add_section_bullets(s, 4.75, 4.55, 3.82, 2.15, "Real-World Data Issues", [
        "46 post-cutoff clicks (Nov 12 leakage).",
        "91,015 missing brand_id entries.",
        "Unknown age and gender records.",
    ], title_size=12.5, body_size=11.2, boxed=True)
    add_section_bullets(s, 8.91, 4.55, 3.82, 2.15, "Cryptographic Provenance", [
        "Kaggle mirror verified by checksum.",
        f"SHA-256: {dl['archive_sha256'][:16]}...",
        "Pseudonymized IDs (PDPA-aligned).",
    ], title_size=12.5, body_size=11.2, boxed=True)
    add_notes(s, "[1:30–2:00 | PING WENCHAO (226969)] Emphasize why this dataset genuinely requires distributed big data tools rather than spreadsheets, and point out our SHA-256 provenance manifest.")

    # ---------- SLIDE 4: ARCHITECTURE ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "End-to-End Architecture Blueprint", "Four connected layers spanning storage, PySpark 3.5, MongoDB 7.0 / Atlas, and Streamlit Cloud", 4)
    add_pic_fit(s, figs / "fig1_architecture_blueprint.png", 0.55, 1.25, 12.23, 5.55, border=True)
    add_notes(s, "[2:00–2:55 | Speaker 2 (TBD — Data Engineer)] Walk left-to-right across the 4 layers: Kaggle raw ingest -> Bronze/Silver/Gold Parquet + MongoDB 7.0 / Atlas -> PySpark SQL & MLlib -> Live Streamlit + Plotly dashboard.")

    # ---------- SLIDE 5: STORAGE & MONGODB ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Stage 1: Partitioned Storage, Star-Schema, and MongoDB", "Pairing columnar Parquet scans with indexed operational document queries", 5)
    add_kpi_tile(s, 0.6, 1.32, 2.84, 1.28, "Raw CSV Log", f"{sc['raw_user_log_csv_mb']:,.1f} MiB", "54.93M rows")
    add_kpi_tile(s, 3.70, 1.32, 2.84, 1.28, "Bronze Parquet", f"{sc['bronze_user_log_parquet_mb']:,.1f} MiB", "7 monthly partitions")
    add_kpi_tile(s, 6.80, 1.32, 2.84, 1.28, "Compression Ratio", f"{sc['compression_ratio_x']}x", f"{sc['space_saving_pct']:.1f}% disk saved")
    add_kpi_tile(s, 9.90, 1.32, 2.83, 1.28, "MongoDB Docs", "266,123", "Across 5 collections")

    add_table(
        s, 0.6, 2.98, 7.35, 3.55,
        ["MongoDB Collection", "Documents", "Primary Indexes / Pattern"],
        [
            ["scored_pairs", f"{mm['split_stats'][2]['pairs']:,}", "UNIQUE(u,m); (gbt DESC); (m, gbt DESC); (seg, gbt DESC)"],
            ["merchant_kpis", f"{rc['distinct_labeled_merchants']:,}", "UNIQUE(merchant_id); embedded monthly_traffic[]"],
            ["user_profiles", f"{rc['distinct_labeled_buyers']:,}", "UNIQUE(user_id); (segment_id)"],
            ["model_metrics", "2", "UNIQUE(metric_key) — curves, ablation, CI"],
            ["pipeline_runs", "3", "Stage 1 / 2A / 2B execution audits"],
        ],
        col_widths=[1.75, 1.15, 4.45],
        font_size=10.0,
        first_col_bold=True,
    )
    add_section_bullets(s, 8.25, 2.98, 4.48, 3.55, "Dimensional Star-Schema", [
        "Fact: pair_features / scored_pairs (1 row per buyer-merchant pair).",
        "dim_buyer -> user_profiles (demographics + persona).",
        "dim_merchant -> merchant_kpis (traffic + Lift).",
        "dim_time -> monthly_funnel (May-Nov 2015).",
        "Parquet optimizes 55M-row scans; MongoDB serves indexed UI lookups.",
    ], title_size=12.5, body_size=10.8, boxed=True)
    add_notes(s, "[2:55–4:00 | Speaker 2 (TBD — Data Engineer)] Contrast queryable NoSQL document design (embedded monthly_traffic[] arrays + compound indexes) against binary blob storage. Highlight 3.84x Snappy compression and star-schema mapping.")

    # ---------- SLIDE 6: DATA CLEANSING ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Stage 2A: Data Quality Audit and Monthly Traffic", "Column-level PySpark validation executed prior to feature generation", 6)
    add_pic_fit(s, figs / "fig2_monthly_traffic_funnel.png", 0.55, 1.32, 8.05, 5.28, border=True)
    add_section_bullets(s, 8.90, 1.32, 3.83, 5.28, "Key Cleansing Actions", [
        "Excluded 46 post-cutoff clicks (12 Nov) to prevent look-ahead leakage.",
        "Kept 91,015 missing brand_id rows; counted distinct known brands only.",
        "Quantified 13.75M exact duplicate rows (25.03%); kept due to no event_id.",
        "Verified 0 invalid action_type codes and 0 nulls in keys/dates.",
        "Cleaned user_info nulls with one-hot encoding and missingness flag (98.7% pair coverage).",
        "November (11 days only) reaches 20.6M events — 2.4x all of October.",
    ], title_size=13, body_size=11.0, boxed=True)
    add_notes(s, "[4:00–5:00 | Speaker 3 (TBD — ETL Engineer)] Explain each audit decision clearly, especially why missing brands and duplicate clicks were retained intentionally and why 12 Nov events had to be dropped.")

    # ---------- SLIDE 7: FEATURE ENGINEERING ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Stage 2A: 36-Feature PySpark SQL ETL", "Gold matrix: 260,864 pairs x 36 features — 0 nulls and 0 NaNs verified", 7)
    add_table(
        s, 0.6, 1.38, 12.13, 3.40,
        ["Feature Family", "Count", "Key Features", "Business / Technical Signal"],
        [
            ["Buyer-Level (u_*)", "9", "u_total_events, u_buys, u_active_days, u_buy_to_event_ratio", "Overall shopper loyalty and conversion intensity"],
            ["Merchant-Level (m_*)", "6", "m_total_events, m_buys, m_favs, m_distinct_buyers, m_buy_to_event_ratio", "Store popularity, wishlist draw, and conversion"],
            ["Pair-Level (um_*)", "14", "um_clicks/carts/buys/favs, um_distinct_items/cats, um_has_prior_touch, um_recency_days", "Relationship depth without 185-day sentinel bias"],
            ["Affinity Ratios", "4", "um_share_of_u_events, um_share_of_u_buys, um_click_share, um_d11_event_share", "Normalizes share of wallet and Double 11 focus"],
            ["Demographics", "3", "age_range_clean (OHE), gender_clean (OHE), has_demographic_info", "Audited and tested via formal ablation study"],
        ],
        col_widths=[2.05, 0.80, 5.20, 4.08],
        font_size=10.4,
        first_col_bold=True,
    )
    add_section_bullets(s, 0.6, 5.15, 5.82, 1.55, "PySpark Join Optimization", [
        "LEFT SEMI JOIN scopes pair and buyer aggregations strictly to labeled keys.",
        "BROADCAST JOIN accelerates enrichment with the 1,993-merchant table.",
    ], title_size=12.5, body_size=11.0, boxed=True)
    add_section_bullets(s, 6.91, 5.15, 5.82, 1.55, "Leakage Prevention", [
        "Strict buyer-disjoint 60/20/20 split (asserted 0 overlapping buyers).",
        "um_has_prior_touch indicator removes linear-model sentinel distortion.",
    ], title_size=12.5, body_size=11.0, boxed=True)
    add_notes(s, "[5:00–6:00 | Speaker 3 (TBD — ETL Engineer)] Emphasize the fix over naive 185-day recency padding and highlight Spark SQL semi-join / broadcast join optimizations on 54.93M rows.")

    # ---------- SLIDE 8: MULTI-MODEL COMPARISON (FIXED TABLE WIDTHS!) ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Stage 2B: Multi-Model Spark MLlib Comparison", "PR-AUC (AP) prioritized over misleading 94.07% majority-class Accuracy", 8)
    add_pic_fit(s, figs / "fig3_pr_roc_curves.png", 0.55, 1.32, 7.20, 5.10, border=True)

    # Clean non-wrapping model labels and explicit wide first column
    short_names = {
        "LogisticRegression": "Logistic Reg.",
        "RandomForestClassifier": "Random Forest",
        "GBTClassifier": "GBT (Champion)",
    }
    m_rows = [
        [short_names.get(m["model"], m["model"]), f"{m['val_ap']:.4f}", f"{m['test_ap']:.4f}", f"{m['test_auc']:.4f}", f"{m['f1']:.4f}"]
        for m in mm["models"]
    ]
    add_table(
        s, 8.00, 1.32, 4.73, 2.30,
        ["Model", "Val AP", "Test AP", "AUC", "F1"],
        m_rows,
        col_widths=[1.57, 0.79, 0.79, 0.79, 0.79],
        font_size=9.8,
        first_col_bold=True,
    )
    add_section_bullets(s, 8.00, 3.92, 4.73, 2.50, "Key Modeling Findings", [
        "GBT (depth=5, iter=80, lr=0.07) beats LR and RF on AP, AUC, F1, and Brier (0.0547).",
        "L2-scaled Logistic Regression beats RF on sparse 6%-imbalanced behavioral ratios.",
        f"Ablation (w/ vs w/o user_info): Test AP {abl['test_ap_delta']:+.5f}, AUC {abl['test_auc_delta']:+.5f} — behavioral history dominates.",
    ], title_size=12.5, body_size=10.8, boxed=True)
    add_notes(s, "[6:00–6:55 | Speaker 4 (TBD — ML Scientist)] Walk through the three Spark MLlib models, explain why 94.07% raw Accuracy fails under 5.93% test prevalence, and summarize the demographic ablation result.")

    # ---------- SLIDE 9: LIFT & ERRORS ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Operational Lift and Within-Store Validation", "Confirming ranking value both platform-wide and inside individual stores", 9)
    add_pic_fit(s, figs / "fig4_confusion_and_lift_deciles.png", 0.6, 1.25, 12.13, 4.05, border=True)
    add_kpi_tile(s, 0.6, 5.52, 2.84, 1.32, "Global Top-10% Lift", f"{boot['lift_point']:.2f}x", f"95% CI: {boot['ci_95_low']:.2f}x - {boot['ci_95_high']:.2f}x")
    add_kpi_tile(s, 3.70, 5.52, 2.84, 1.32, "Top-10% Repeat Rate", f"{boot['selected_repeat_rate_pct']:.2f}%", f"{boot['selected_repeats']:,} / {boot['selected_pairs']:,} pairs")
    add_kpi_tile(s, 6.80, 5.52, 2.84, 1.32, "Repeats Captured", f"{boot['repeats_captured_pct']:.1f}%", "In top 10% capacity")
    add_kpi_tile(s, 9.90, 5.52, 2.83, 1.32, f"Within-Store ({ws['eligible_merchants']} Stores)", f"{ws['within_store_lift_x']:.2f}x", f"{ws['combined_found_repeats']} vs {ws['expected_random_repeats']:.0f} random")
    add_notes(s, "[6:55–7:40 | Speaker 4 (TBD — ML Scientist)] Point out the monotonic decile drop from 13.9% (D1) down to 3.0% (D10), the 1,000x buyer-level bootstrap CI, and the 246-merchant within-store quota proof.")

    # ---------- SLIDE 10: EXPLAINABILITY & K-MEANS ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Feature Importance and K-Means Personas", "Drivers of repeat purchase and four actionable CRM buyer segments", 10)
    add_pic_fit(s, figs / "fig5_feature_importance.png", 0.55, 1.32, 5.82, 5.25, border=True)
    add_pic_fit(s, figs / "fig6_kmeans_segmentation.png", 6.58, 1.32, 6.15, 3.12, border=True)
    seg_rows = [
        [r.segment_name, f"{int(r.test_buyers):,}", f"{r.median_events:.0f}", f"{r.mean_buy_ratio_pct:.1f}%", f"{r.repeat_rate_pct:.2f}%"]
        for r in seg_df.itertuples(index=False)
    ]
    add_table(
        s, 6.58, 4.65, 6.15, 1.92,
        ["Persona", "Buyers", "Med. Ev.", "Buy Ratio", "Repeat"],
        seg_rows,
        col_widths=[1.85, 1.05, 1.00, 1.15, 1.10],
        font_size=9.8,
        first_col_bold=True,
    )
    add_notes(s, "[7:40–8:30 | Speaker 4 (TBD — ML Scientist)] Highlight top predictors (item breadth, store conversion ratio, pair buys). Explain K=2 max silhouette vs K=4 actionable CRM personas.")

    # ---------- SLIDE 11: LIVE CLOUD DASHBOARD & VERIFICATION ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Stage 3: Live MongoDB Atlas Dashboard and Logs", "https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/  (MongoDB Atlas Live)", 11)
    add_pic_fit(s, shots / "dashboard_live_overview.png", 0.55, 1.30, 6.45, 4.55, border=True)
    add_pic_fit(s, shots / "terminal_verification_evidence.png", 7.20, 1.30, 5.53, 4.55, border=True)
    add_section_bullets(s, 0.55, 6.00, 12.18, 0.85, "Six Live Cloud Modules (Global Persona Filter + Live GBT / LR / RF Switcher)", [
        "1. Campaign & ROI Attribution   ·   2. Personas & Demographics   ·   3. Merchant Scatter & Drill-Down   ·   4. Threshold Explorer   ·   5. Timed MongoDB Lookup & What-If   ·   6. Lineage & Inspector",
    ], title_size=11.0, body_size=9.4, boxed=True)
    add_notes(s, "[8:30–11:05 | Speaker 5 (TBD — BI & Cloud Lead)] Show the live MongoDB Atlas dashboard screenshot and terminal execution log side-by-side, then switch to the live browser tab (https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/) for the 2.5-minute interactive walkthrough covering global filters, ROI attribution, timed MongoDB lookup, and Tab 6 Visual Data Lineage & MongoDB Inspector!")

    # ---------- SLIDE 12: BUSINESS RECOMMENDATIONS ----------
    s = prs.slides.add_slide(blank); set_bg(s)
    add_header(s, "Business Recommendations and Rollout Plan", "Turning predictive Lift into safe, measurable retention ROI", 12)
    add_table(
        s, 0.6, 1.35, 12.13, 2.95,
        ["Target Group", "Recommended Action", "Risk / Governance Guardrail"],
        [
            ["Decile D1 (Top 10%, 2.34x Lift)", "Prioritize paid reminder or voucher trial budget", "Deduplicate 263 overlapping multi-store buyers"],
            ["Active Explorers (High Saves)", "Personalized bundle or wishlist expiry nudges", "Cap contact frequency to minimize opt-outs"],
            ["Focused & Power Shoppers", "VIP early access and loyalty perks (not deep discounts)", "Avoid subsidizing organic returning buyers"],
            ["Casual Browsers (D6-D10)", "Zero-cost app feed or email automation only", "Check ROI break-even slider before spending"],
        ],
        col_widths=[3.25, 4.65, 4.23],
        font_size=11.0,
        first_col_bold=True,
    )
    add_section_bullets(s, 0.6, 4.62, 5.82, 2.05, "Limitations and Data Privacy", [
        "Observational logs lack prices, margins, and randomized control groups.",
        "Do not equate predictive Lift directly with guaranteed incremental revenue.",
        "Pseudonymized IDs only — aligned with Malaysia's PDPA 2010.",
    ], title_size=13, body_size=11.2, boxed=True)
    add_section_bullets(s, 6.91, 4.62, 5.82, 2.05, "Phased Rollout Plan", [
        "1. Pilot: Randomized within-store A/B holdout on D1-D2 buyers.",
        "2. Measure: Track incremental repeat rate, net margin, and opt-outs.",
        "3. Scale: Expand deciles only where incremental ROI > break-even.",
    ], title_size=13, body_size=11.2, boxed=True)
    add_notes(s, "[11:05–12:00 | Speaker 5 (TBD — BI & Cloud Lead)] Summarize actionable playbooks, causal limitations, PDPA alignment, and the three-phase rollout plan. Invite questions for Q&A (12:00–15:00) using role-based answers in Presentation_Script_15min.md.")

    out_path = root_dir / "presentation" / "CCS4406_Group_Project_Presentation.pptx"
    prs.save(str(out_path))
    print(f"[slides] Saved clean UPM academic deck -> {out_path} ({len(prs.slides)} slides, {out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
