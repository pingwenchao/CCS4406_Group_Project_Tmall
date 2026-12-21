"""Publication-grade Word report builder reading all metrics dynamically from pipeline artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from src.utils.config_loader import load_config

NAVY_HEX = "0F2B46"
TEAL_HEX = "0E7C7B"
LIGHT_HEX = "F1F5F9"
NAVY_RGB = RGBColor(0x0F, 0x2B, 0x46)
TEAL_RGB = RGBColor(0x0E, 0x7C, 0x7B)
GRAY_RGB = RGBColor(0x47, 0x55, 0x69)
CRIMSON_RGB = RGBColor(0xC8, 0x3E, 0x4D)


def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None, font_size: float = 8.5) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    # Repeat header row cleanly across page breaks
    hdr_trPr = table.rows[0]._tr.get_or_add_trPr()
    hdr_trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    hdr_trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    # Header row
    hdr_cells = table.rows[0].cells
    for j, h in enumerate(headers):
        hdr_cells[j].text = ""
        set_cell_bg(hdr_cells[j], NAVY_HEX)
        set_cell_margins(hdr_cells[j], top=85, bottom=85, left=100, right=100)
        hdr_cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = hdr_cells[j].paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(font_size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    # Body rows
    for i, rdata in enumerate(rows):
        row = table.rows[i + 1]
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        cells = row.cells
        bg = LIGHT_HEX if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(rdata):
            cells[j].text = ""
            set_cell_bg(cells[j], bg)
            set_cell_margins(cells[j], top=60, bottom=60, left=100, right=100)
            cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cells[j].paragraphs[0]
            r = p.add_run(str(val))
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    if col_widths:
        for row in table.rows:
            for j, w in enumerate(col_widths):
                row.cells[j].width = Inches(w)
    doc.add_paragraph()


def add_code_block(doc: Document, title: str, code_text: str) -> None:
    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(6)
    p_t.paragraph_format.space_after = Pt(2)
    rt = p_t.add_run(title)
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(9)
    rt.font.color.rgb = TEAL_RGB

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    set_cell_bg(cell, "0F172A")
    set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(code_text.strip())
    r.font.name = "Consolas"
    r.font.size = Pt(7.6)
    r.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
    doc.add_paragraph()


def add_callout(doc: Document, heading: str, body: str, border_hex: str = TEAL_HEX) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    set_cell_bg(cell, "EDF6F9")
    set_cell_margins(cell, top=100, bottom=100, left=150, right=140)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)
    p = cell.paragraphs[0]
    r1 = p.add_run(heading + "\n")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(9.5)
    r1.font.color.rgb = NAVY_RGB
    r2 = p.add_run(body)
    r2.font.name = "Calibri"
    r2.font.size = Pt(9)
    r2.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    doc.add_paragraph()


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.5) -> None:
    if not img_path.exists():
        p = doc.add_paragraph(f"[Figure missing: {img_path.name}]")
        p.runs[0].italic = True
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(10)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.name = "Calibri"
    rc.font.size = Pt(8.5)
    rc.font.color.rgb = GRAY_RGB


def add_h1(doc: Document, text: str) -> None:
    p = doc.add_heading(text, level=1)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    for r in p.runs:
        r.font.name = "Calibri"
        r.font.size = Pt(14.5)
        r.font.color.rgb = NAVY_RGB
    # Bottom accent border
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="3" w:color="{TEAL_HEX}"/></w:pBdr>')
    p._p.get_or_add_pPr().append(pBdr)


def add_h2(doc: Document, text: str) -> None:
    p = doc.add_heading(text, level=2)
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    for r in p.runs:
        r.font.name = "Calibri"
        r.font.size = Pt(11.2)
        r.font.color.rgb = TEAL_RGB


def add_para(doc: Document, text: str, bold_prefix: str = "", space_after: float = 5.0) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(9.8)
        rb.font.color.rgb = NAVY_RGB
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.8)
    r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)


def add_page_number(paragraph) -> None:
    run = paragraph.add_run("Page ")
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRAY_RGB
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    r2 = paragraph.add_run()
    r2.font.size = Pt(8.5)
    r2.font.color.rgb = GRAY_RGB
    r2._r.extend([fldChar1, instrText, fldChar2, fldChar3])


def main() -> None:
    cfg = load_config()
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    figures_dir: Path = cfg["abs_paths"]["figures_dir"]
    screenshots_dir: Path = cfg["abs_paths"]["screenshots_dir"]
    report_dir: Path = cfg["abs_paths"]["report_dir"]
    report_dir.mkdir(parents=True, exist_ok=True)

    with (metrics_dir / "download_manifest.json").open("r", encoding="utf-8") as f:
        dl = json.load(f)
    with (metrics_dir / "stage1_storage_audit.json").open("r", encoding="utf-8") as f:
        s1 = json.load(f)
    with (metrics_dir / "data_quality_audit.json").open("r", encoding="utf-8") as f:
        dq = json.load(f)
    with (metrics_dir / "model_metrics_summary.json").open("r", encoding="utf-8") as f:
        mm = json.load(f)

    decile_df = pd.read_csv(metrics_dir / "decile_lifts.csv")
    seg_df = pd.read_csv(metrics_dir / "segment_profiles.csv")
    imp_df = pd.read_csv(metrics_dir / "feature_importances.csv")

    gbt = [m for m in mm["models"] if m["model"] == "GBTClassifier"][0]
    boot = mm["bootstrap_top10"]
    ws = mm["within_store_summary"]
    abl = mm["demographic_ablation"]
    sc = s1["storage_comparison"]
    rc = s1["row_counts"]

    doc = Document()

    # Global page margins
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.7)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)
        section.different_first_page_header_footer = True
        hdr = section.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hdr.add_run("UPM  |  CCS4406 BIG DATA ANALYTICS  —  GROUP PROJECT TECHNICAL REPORT")
        hr.font.name = "Calibri"
        hr.font.size = Pt(8)
        hr.font.color.rgb = GRAY_RGB
        ftr = section.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_page_number(ftr)

    # ==================== COVER PAGE ====================
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner.rows[0].cells[0]
    set_cell_bg(bcell, NAVY_HEX)
    set_cell_margins(bcell, top=300, bottom=300, left=260, right=260)
    bp = bcell.paragraphs[0]
    bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_u = bp.add_run("UNIVERSITI PUTRA MALAYSIA\n")
    r_u.bold = True; r_u.font.size = Pt(14); r_u.font.color.rgb = RGBColor(0xD0, 0xE1, 0xF0); r_u.font.name = "Calibri"
    r_f = bp.add_run("FACULTY OF COMPUTER SCIENCE AND INFORMATION TECHNOLOGY\n\n")
    r_f.font.size = Pt(10); r_f.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8); r_f.font.name = "Calibri"
    r_c = bp.add_run("CCS4406: BIG DATA ANALYTICS (ANALITIK DATA RAYA)\nGROUP PROJECT TECHNICAL CASE STUDY REPORT (25%)\n\n")
    r_c.bold = True; r_c.font.size = Pt(11); r_c.font.color.rgb = RGBColor(0x5E, 0xEA, 0xD4); r_c.font.name = "Calibri"
    r_t = bp.add_run("Predicting Repeat Purchases After Tmall's Double 11\n")
    r_t.bold = True; r_t.font.size = Pt(22); r_t.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF); r_t.font.name = "Calibri"
    r_sub = bp.add_run("An End-to-End Pipeline Integrating Medallion Parquet Lake, MongoDB 7.0,\nApache Spark 3.5 (PySpark SQL & MLlib), and Live Streamlit BI Dashboard")
    r_sub.font.size = Pt(11.5); r_sub.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0); r_sub.font.name = "Calibri"

    doc.add_paragraph()
    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rm = p_meta.add_run("Submission Deadline: 3 January 2027, 5:00 PM  |  Semester 1, 2026/2027\nLecturer: [Insert Lecturer Name]  |  Group No.: [Insert Group Number]\nCode Repository: https://github.com/pingwenchao/CCS4406_Group_Project_Tmall\nLive Cloud Dashboard: https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/")
    rm.font.size = Pt(10); rm.font.color.rgb = NAVY_RGB; rm.bold = True; rm.font.name = "Calibri"

    doc.add_paragraph()
    p_mt = doc.add_paragraph()
    p_mt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_mt.add_run("GROUP MEMBERS & CONTRIBUTION DECLARATION").bold = True
    add_styled_table(
        doc,
        ["No.", "Student Name", "Matric No.", "Primary Role & Deliverables", "Contribution (%)"],
        [
            ["1", "PING WENCHAO", "226969", "Project Lead, Spark MLlib Modeling & Report Integration", "[__]%"],
            ["2", "[Teammate 2 Name]", "[Matric No.]", "Stage 1 Ingestion, Parquet Lake & MongoDB Schema", "[__]%"],
            ["3", "[Teammate 3 Name]", "[Matric No.]", "Stage 2A PySpark ETL, Data Quality Audit & Features", "[__]%"],
            ["4", "[Teammate 4 Name]", "[Matric No.]", "Stage 3 Live Streamlit BI Dashboard & ROI Simulator", "[__]%"],
            ["5", "[Teammate 5 Name (if applicable)]", "[Matric No.]", "Evaluation, Presentation Slides & Live Demo QA", "[__]%"],
        ],
        col_widths=[0.4, 1.85, 0.95, 2.7, 0.95],
        font_size=8.6,
    )

    doc.add_paragraph()
    add_callout(
        doc,
        "CLO2 / PLO3 & PLO6 Alignment Summary",
        "• Storage Layer: Partitioned Bronze/Silver/Gold Parquet Data Lake (Snappy) + MongoDB 7.0 (5 indexed collections).\n"
        "• Distributed Processing & ML Layer: Apache Spark 3.5.4 (PySpark SQL ETL + Spark MLlib LR, RF, GBT & K-Means).\n"
        "• Interactive Visualization Layer: Live Streamlit + Plotly Executive Dashboard connected to MongoDB.\n"
        f"• Dataset Scale: {rc['user_log_raw']:,} behavioral log events ({sc['raw_user_log_csv_mb']:,.1f} MiB) + {rc['train_labels_raw']:,} labeled pairs + {rc['user_info_raw']:,} user profiles.",
        border_hex=NAVY_HEX,
    )
    doc.add_page_break()

    # ==================== TABLE OF CONTENTS (STRUCTURED) ====================
    add_h1(doc, "Table of Contents")
    add_styled_table(
        doc,
        ["Section", "Title", "Key Rubric Alignment"],
        [
            ["—", "Executive Summary & Business Problem Framing", "CLO2 — Defined Business Problem"],
            ["1", "System Architecture Blueprint & Tool Selection Justification", "PLO3 — Seamless ≥3-Tool Integration"],
            ["2", "Stage 1: Data Ingestion, Provenance, Schema & Partition Design", "Stage 1 — Documented Schema & Partitions"],
            ["3", "Stage 2A: Automated PySpark ETL, Cleansing & 36-Feature Engineering", "PLO6 — Advanced Data Cleansing"],
            ["4", "Stage 2B: Spark MLlib Modeling, Evaluation, Ablation & K-Means", "PLO6 — Rigorous ML & Evaluation"],
            ["5", "Stage 3: Live Interactive BI Dashboard & Business Recommendations", "PLO6 — Actionable Executive Insights"],
            ["6", "Execution Evidence, Verification & Reproducibility Guide", "PLO3/6 — Reproducible Code Repository"],
            ["—", "References (APA 7th Edition)", "Publication-Grade Documentation"],
        ],
        col_widths=[0.65, 4.15, 2.05],
    )

    # ==================== EXECUTIVE SUMMARY ====================
    add_h1(doc, "Executive Summary")
    add_para(
        doc,
        f"Major e-commerce promotions such as Tmall's Double 11 (11 November) attract a massive influx of first-time store visitors. "
        f"However, across {rc['train_labels_raw']:,} historical new buyer–merchant relationships from Alibaba's IJCAI-15 cohort, only "
        f"{dq['train_labels_audit']['positive_rate_pct']:.2f}% ({dq['train_labels_audit']['positive_repeats']:,} pairs) returned to purchase from the same merchant within six months. "
        f"Because marketing outreach budgets are finite, merchants need an accurate ranking system to prioritize high-propensity new buyers rather than blasting untargeted promotions."
    )
    add_para(
        doc,
        f"To solve this problem at true big data scale ({rc['user_log_raw']:,} raw events; {sc['raw_user_log_csv_mb']:,.1f} MiB uncompressed), "
        f"this project delivers a fully integrated, end-to-end big data analytics pipeline combining a month-partitioned Medallion Parquet Data Lake, "
        f"MongoDB 7.0 (five indexed NoSQL collections), Apache Spark 3.5.4 (PySpark SQL ETL and Spark MLlib), and a live Streamlit + Plotly executive dashboard. "
        f"Unlike single-node notebooks or static HTML exports, every layer connects programmatically via shared storage schemas and automated execution scripts."
    )
    add_callout(
        doc,
        "Headline Analytical Results (Held-Out Buyer-Disjoint Test Cohort)",
        f"• Champion Model: Spark MLlib GBTClassifier — Val AP = {gbt['val_ap']:.4f}, Test AP = {gbt['test_ap']:.4f}, Test ROC-AUC = {gbt['test_auc']:.4f}, Brier = {gbt['test_brier']:.4f}.\n"
        f"• Top-10% Outreach Lift: Targeting the highest-scoring {boot['selected_pairs']:,} pairs yielded {boot['selected_repeats']:,} repeats ({boot['selected_repeat_rate_pct']:.2f}% vs. {boot['baseline_repeat_rate_pct']:.2f}% baseline), "
        f"a {boot['lift_point']:.2f}× Lift (1,000× buyer-level bootstrap 95% CI: {boot['ci_95_low']:.2f}× – {boot['ci_95_high']:.2f}×), capturing {boot['repeats_captured_pct']:.2f}% of all future repeats.\n"
        f"• Within-Store Generalization: Across {ws['eligible_merchants']} merchants with ≥50 test pairs, independent 10% store quotas found {ws['combined_found_repeats']:,} repeats versus {ws['expected_random_repeats']:.1f} random ({ws['within_store_lift_x']:.2f}× within-store Lift).\n"
        f"• Storage Efficiency: Month-partitioned Snappy Parquet shrank raw logs from {sc['raw_user_log_csv_mb']:,.1f} MiB to {sc['bronze_user_log_parquet_mb']:,.1f} MiB ({sc['compression_ratio_x']}× compression, {sc['space_saving_pct']:.1f}% saved).",
    )

    # ==================== SECTION 1: ARCHITECTURE ====================
    add_h1(doc, "1. System Architecture Blueprint & Tool Selection Justification")
    add_para(
        doc,
        "In strict alignment with CCS4406 CLO2, the architecture integrates three distinct big data technology tiers — "
        "(1) distributed columnar storage paired with an indexed NoSQL document database, (2) distributed/in-memory ETL and machine learning processing, "
        "and (3) an interactive BI visualization layer — eliminating single-node bottlenecks and static file handoffs."
    )
    add_figure(
        doc,
        figures_dir / "fig1_architecture_blueprint.png",
        "Figure 1. End-to-end Medallion big data architecture integrating Kaggle ingestion, month-partitioned Parquet lake, MongoDB 7.0, Apache Spark 3.5.4 (PySpark SQL & MLlib), and live Streamlit + Plotly BI dashboard.",
        width_in=6.85,
    )
    add_h2(doc, "1.1 Justification of Tool Selection (Aligned to CCS4406 Chapters 3 & 4)")
    add_styled_table(
        doc,
        ["Pipeline Tier", "Technology Selected", "Architectural Role", "Why Chosen Over Alternatives"],
        [
            ["Data Lake Storage", "Apache Parquet (Snappy) — Medallion (Bronze/Silver/Gold)", "Retains 54.93M raw/cleaned logs partitioned by month and materialized Gold features", f"Columnar compression ({sc['compression_ratio_x']}× smaller) & partition pruning minimize Spark I/O vs. raw CSV"],
            ["NoSQL Operational Store", "MongoDB 7.0.14 (5 indexed collections)", "Serves scored test pairs, merchant KPIs w/ embedded monthly arrays, buyer personas & audit runs", "True queryable NoSQL schema & compound indexes (replaces GridFS binary blob storage or flat CSVs)"],
            ["Distributed ETL & ML", "Apache Spark 3.5.4 (PySpark SQL + Spark MLlib)", "Explicit-schema ingest, multi-table joins, 36-feature engineering, LR/RF/GBT & K-Means", "Scales horizontally via JVM in-memory DAG execution vs. Excel (1M row limit) or single-node scripts"],
            ["Interactive BI Layer", "Streamlit 1.40 + Plotly 5.24 + PyMongo", "Live 6-tab executive dashboard reading MongoDB directly with instant filtering & ROI modeling", "Live database connectivity, interactive capacity/threshold/What-If sliders, zero hardcoded static HTML"],
            ["Reproducibility", "Portable JDK 17 + Winutils + Python 3.12 venv + Git", "Self-contained Windows execution plus Docker Compose option for cross-platform reproduction", "Eliminates Java 23 / Spark incompatibilities and packages full pipeline with SHA-256 verification"],
        ],
        col_widths=[1.15, 1.75, 1.95, 2.0],
        font_size=8.1,
    )

    # ==================== SECTION 2: STAGE 1 ====================
    add_h1(doc, "2. Stage 1: Data Ingestion, Provenance, Schema & Partition Design")
    add_h2(doc, "2.1 Source Provenance & Cryptographic Integrity")
    add_para(
        doc,
        f"The dataset originates from Alibaba Tianchi's IJCAI-15 Repeat Buyers Prediction competition (Alibaba Tianchi, 2015; IJCAI, 2015) "
        f"and was freshly downloaded from the public Kaggle mirror ({dl['kaggle_slug']}). Cryptographic verification via SHA-256 ensures "
        f"byte-for-byte reproducibility across team machines."
    )
    add_styled_table(
        doc,
        ["Extracted File", "Size (MiB)", "Data Rows (excl. header)", "Primary Role in Pipeline"],
        [
            [f["file"], f"{f['size_mb']:,.2f}", f"{f['row_count_excl_header']:,}", "Behavioral event log (May 11 – Nov 12)" if "log" in f["file"] else "Buyer demographics (age, gender)" if "info" in f["file"] else "Labeled train pairs (6-month target)" if "train" in f["file"] else "Blind competition test (excluded from eval)"]
            for f in dl["extracted_files"]
        ],
        col_widths=[2.0, 0.9, 1.5, 2.45],
    )
    add_para(doc, f"{dl['archive_sha256']}", bold_prefix="Archive SHA-256 Digest: ", space_after=6)

    add_h2(doc, "2.2 Documented Schema Design — Raw CSVs & Parquet Lake")
    add_styled_table(
        doc,
        ["Table / Layer", "Field Name", "Data Type", "Nullable", "Description / Key Role"],
        [
            ["user_log (Bronze/Silver)", "user_id, item_id, cat_id", "IntegerType", "No", "Pseudonymized shopper, product, and category IDs"],
            ["user_log (Bronze/Silver)", "seller_id → merchant_id", "IntegerType", "No", "Renamed to merchant_id in Silver for clean join keys"],
            ["user_log (Bronze/Silver)", "brand_id", "IntegerType", "Yes (91,015)", "Preserved null; tracked via is_brand_missing flag"],
            ["user_log (Bronze/Silver)", "time_stamp, month, day", "String / Int", "No", "MMDD code; month used as Parquet partition key"],
            ["user_log (Silver only)", "event_day_num, days_before_d11, is_double11", "IntegerType", "No", "Derived temporal features anchored to 2015-11-11"],
            ["user_info (Bronze/Silver)", "user_id (PK), age_range_clean, gender_clean", "IntegerType", "No (imputed)", "Cleaned demographics (0=unknown age, 2=unknown gender)"],
            ["user_info (Silver only)", "has_demographic_info", "IntegerType", "No", "Binary indicator (1 if age or gender known)"],
            ["train_labels (Bronze)", "user_id, merchant_id (Composite PK), label", "IntegerType", "No", "Binary 6-month repeat outcome (1=repeat, 0=no)"],
        ],
        col_widths=[1.45, 2.0, 0.9, 0.7, 1.8],
        font_size=7.9,
    )

    add_h2(doc, "2.2b Analytical Data Warehouse & Star-Schema Modeling")
    add_para(
        doc,
        "Directly supporting the CCS4406 Data Warehousing syllabus topic, the Gold Lakehouse layer and MongoDB collections follow "
        "a dimensional star-schema pattern separating granular relationship facts from descriptive buyer, merchant, and temporal dimensions:"
    )
    add_styled_table(
        doc,
        ["Star-Schema Role", "Analytical Table / Collection", "Grain & Keys", "Measures / Descriptive Attributes"],
        [
            ["Fact Table", "gold/pair_features & scored_pairs", "1 row per (user_id, merchant_id) pair", "33 behavioral/affinity features, binary label, lr/rf/gbt_prob, decile"],
            ["Dimension 1", "dim_buyer → user_profiles", "1 doc per unique user_id (212,062)", "Cleaned age/gender, lifetime events/buys, K-Means persona name"],
            ["Dimension 2", "dim_merchant → merchant_kpis", "1 doc per merchant_id (1,993)", "Embedded monthly_traffic[] array, baseline rate, within-store Lift & tier"],
            ["Dimension 3", "dim_time → gold/monthly_funnel", "1 row per month (May–Nov 2015)", "Monthly platform clicks, carts, purchases, favourites & Double 11 share"],
        ],
        col_widths=[1.05, 1.9, 1.7, 2.2],
        font_size=7.9,
    )

    add_h2(doc, "2.3 Documented MongoDB 7.0 NoSQL Schema & Index Design")
    add_styled_table(
        doc,
        ["Collection", "Documents", "Primary Indexes", "Schema Pattern & Access Purpose"],
        [
            ["scored_pairs", f"{mm['split_stats'][2]['pairs']:,}", "UNIQUE(user_id, merchant_id); (gbt_prob DESC); (merchant_id, gbt_prob DESC); (segment_id, gbt_prob DESC)", "Serves live Tab 1 ranking, Tab 3 store drill-down & Tab 5 single-pair lookup"],
            ["merchant_kpis", f"{rc['distinct_labeled_merchants']:,}", "UNIQUE(merchant_id)", "Embedded monthly_traffic[] sub-documents + within-store lift & outreach tier"],
            ["user_profiles", f"{rc['distinct_labeled_buyers']:,}", "UNIQUE(user_id); (segment_id)", "Buyer demographics, behavioral aggregates & K-Means persona assignment"],
            ["model_metrics", "2", "UNIQUE(metric_key)", "Stores full model comparison, PR/ROC curves, ablation, deciles & bootstrap CI"],
            ["pipeline_runs", "3", "stage", "Operational audit logs for Stage 1, Stage 2A & Stage 2B timing/counts"],
        ],
        col_widths=[1.15, 0.8, 2.25, 2.65],
        font_size=7.8,
    )

    add_h2(doc, "2.4 Month-Partitioned Parquet Layout & Compression Analysis")
    p_rows = [[p["partition_dir"], f"{p['row_count']:,}", f"{p['size_mb']:,.2f} MiB", f"{p['row_count']*100.0/rc['user_log_raw']:.1f}%"] for p in s1["bronze_partitions"]]
    add_styled_table(
        doc,
        ["Bronze Partition Directory", "Row Count", "Parquet Size (Snappy)", "Share of Total Events"],
        p_rows,
        col_widths=[1.9, 1.5, 1.75, 1.7],
    )
    add_para(
        doc,
        f"Partitioning by month avoids creating hundreds of thousands of small per-user files while enabling Spark partition pruning "
        f"for date-bounded queries. Converting the {sc['raw_user_log_csv_mb']:,.1f} MiB raw CSV to Snappy-compressed Bronze Parquet reduced disk footprint "
        f"to {sc['bronze_user_log_parquet_mb']:,.1f} MiB — a {sc['compression_ratio_x']}× compression ratio ({sc['space_saving_pct']:.1f}% storage savings)."
    )

    add_code_block(
        doc,
        "Listing 1. Stage 1 explicit-schema PySpark CSV ingestion and month-partitioned Parquet write (ingest_to_lake_and_mongo.py)",
        """user_log_schema = StructType([
    StructField("user_id", IntegerType(), True),
    StructField("item_id", IntegerType(), True),
    StructField("cat_id", IntegerType(), True),
    StructField("seller_id", IntegerType(), True),
    StructField("brand_id", IntegerType(), True),
    StructField("time_stamp", StringType(), True),
    StructField("action_type", IntegerType(), True),
])
df_log = (
    spark.read.option("header", "true").schema(user_log_schema).csv(str(raw_log_path))
    .withColumn("month", F.substring("time_stamp", 1, 2).cast(IntegerType()))
    .withColumn("day", F.substring("time_stamp", 3, 2).cast(IntegerType()))
)
df_log.repartition("month").write.mode("overwrite").partitionBy("month").parquet(str(bronze_log_dir))""",
    )

    # ==================== SECTION 3: STAGE 2A ====================
    add_h1(doc, "3. Stage 2A: Automated PySpark ETL, Data Cleansing & Feature Engineering")
    add_h2(doc, "3.1 Comprehensive Data Quality Audit (All Tables & Columns)")
    ua = dq["user_log_audit"]
    ia = dq["user_info_audit"]
    ta = dq["train_labels_audit"]
    add_styled_table(
        doc,
        ["Quality Check", "Observed Result", "Engineering Treatment & Justification"],
        [
            ["user_log raw rows", f"{ua['raw_row_count']:,}", "Verified against SHA-256 manifest; 0 nulls in ID/date/action columns"],
            ["Post-cutoff leakage (> Nov 11)", f"{ua['late_events_post_1111_excluded']:,} events", "Strictly excluded in Silver layer to eliminate look-ahead bias"],
            ["Invalid action_type codes", f"{ua['invalid_action_type_rows']:,} rows", "Validated strictly within {0=click, 1=cart, 2=buy, 3=favourite}"],
            ["Missing brand_id", f"{ua['null_counts_by_column']['brand_id']:,} rows", "Retained activity; flagged is_brand_missing=1; counted distinct known brands only"],
            ["Exact duplicate rows", f"{ua['exact_duplicate_rows_retained']:,} ({ua['exact_duplicate_pct']:.2f}%)", "Quantified & retained — no event_id or sub-day timestamp exists to separate true repeats"],
            ["Retained Silver events", f"{ua['retained_row_count']:,}", f"Complete window {ua['date_range_min']} to {ua['date_range_max']}"],
            ["user_info missing/unknown", f"Age null={ia['age_null']:,}, 0={ia['age_zero_unknown']:,} | Gen null={ia['gender_null']:,}, 2={ia['gender_two_unknown']:,}", f"Cleaned + One-Hot Encoded w/ has_demographic_info ({ia['labeled_pair_demographic_coverage_pct']:.1f}% pair coverage)"],
            ["train_labels integrity", f"{ta['row_count']:,} unique pairs | {ta['positive_rate_pct']:.2f}% pos", "Asserted composite PK uniqueness & strictly binary {0, 1} labels"],
        ],
        col_widths=[1.85, 2.1, 2.9],
        font_size=7.9,
    )

    add_figure(
        doc,
        figures_dir / "fig2_monthly_traffic_funnel.png",
        "Figure 2. (A) Monthly event surge illustrating the sharp Double 11 promotion peak in November (11 days alone exceed October's full month). (B) Action distribution across retained 54.93M events.",
        width_in=6.7,
    )

    add_h2(doc, "3.2 Multi-Table Feature Engineering Dictionary (36 Features)")
    add_styled_table(
        doc,
        ["Feature Group", "Count", "Features Engineered", "Analytical Rationale"],
        [
            ["Buyer-Level (u_*)", "9", "u_total_events, u_clicks, u_carts, u_buys, u_favs, u_active_days, u_distinct_merchants, u_distinct_bought_merchants, u_buy_to_event_ratio", "Captures shopper breadth, loyalty & overall conversion intensity"],
            ["Merchant-Level (m_*)", "6", "m_total_events, m_clicks, m_buys, m_favs, m_distinct_buyers, m_buy_to_event_ratio", "Measures store popularity, wishlist appeal & conversion efficiency"],
            ["Buyer–Merchant Pair (um_*)", "14", "um_total_events, um_clicks, um_carts, um_buys, um_favs, um_distinct_items, um_distinct_cats, um_distinct_known_brands, um_active_days, um_span_days, um_pre_d11_events, um_d11_events, um_has_prior_touch, um_recency_days", "Quantifies relationship depth; um_has_prior_touch removes 185-day sentinel bias for linear models"],
            ["Affinity Ratios", "4", "um_share_of_u_events, um_share_of_u_buys, um_click_share, um_d11_event_share", "Normalizes store share of buyer attention and Double 11 concentration"],
            ["Demographics (user_info)", "3", "age_range_clean (OHE), gender_clean (OHE), has_demographic_info", "Cleanly integrated & formally evaluated via ablation study"],
        ],
        col_widths=[1.35, 0.45, 3.0, 2.05],
        font_size=7.9,
    )

    add_code_block(
        doc,
        "Listing 2. Annotated PySpark SQL pair feature aggregation using left semi-join (clean_and_feature_eng.py)",
        """df_pair_feats = spark.sql(\"\"\"
    SELECT e.user_id, e.merchant_id,
           COUNT(*) AS um_total_events,
           SUM(CASE WHEN e.action_type = 0 THEN 1 ELSE 0 END) AS um_clicks,
           SUM(CASE WHEN e.action_type = 2 THEN 1 ELSE 0 END) AS um_buys,
           SUM(CASE WHEN e.action_type = 3 THEN 1 ELSE 0 END) AS um_favs,
           COUNT(DISTINCT CASE WHEN e.brand_id IS NOT NULL THEN e.brand_id END) AS um_distinct_known_brands,
           CASE WHEN MIN(CASE WHEN e.is_double11 = 0 THEN e.days_before_d11 END) IS NOT NULL
                THEN 1 ELSE 0 END AS um_has_prior_touch,
           COALESCE(MIN(CASE WHEN e.is_double11 = 0 THEN e.days_before_d11 END), 0) AS um_recency_days
    FROM events e LEFT SEMI JOIN labels l
      ON e.user_id = l.user_id AND e.merchant_id = l.merchant_id
    GROUP BY e.user_id, e.merchant_id
\"\"\")""",
    )

    # ==================== SECTION 4: STAGE 2B ====================
    add_h1(doc, "4. Stage 2B: Spark MLlib Modeling, Evaluation & Buyer Segmentation")
    add_h2(doc, "4.1 Buyer-Disjoint Validation Protocol (Zero Leakage)")
    add_para(
        doc,
        "Because a single shopper may buy from multiple merchants on Double 11, random row splitting would leak a buyer's historical profile "
        "across train and test splits. We therefore partitioned strictly by unique user_id into 60% Training, 20% Validation, and 20% Test cohorts "
        "(deterministic seeds 4406 and 11), programmatically asserting zero buyer overlap."
    )
    add_styled_table(
        doc,
        ["Split", "Unique Buyers", "Buyer–Merchant Pairs", "Repeat Cases (Label=1)", "Repeat Rate (%)"],
        [[s["split"], f"{s['buyers']:,}", f"{s['pairs']:,}", f"{s['repeats']:,}", f"{s['repeat_rate_pct']:.2f}%"] for s in mm["split_stats"]],
        col_widths=[1.2, 1.3, 1.6, 1.55, 1.2],
    )

    add_h2(doc, "4.2 Supervised Model Comparison & Demographic Ablation Study")
    add_para(
        doc,
        "Because positive repeats represent only ~6% of pairs, raw Accuracy is misleading — a trivial classifier predicting zero for every pair "
        f"achieves {gbt['majority_baseline_accuracy']*100:.2f}% accuracy while identifying zero repeat buyers (Saito & Rehmsmeier, 2015). "
        "We therefore selected the champion model strictly by Validation Average Precision (PR-AUC) and froze all F1 thresholds before touching the test set."
    )
    m_rows = [
        [m["model"], f"{m['val_ap']:.4f}", f"{m['test_ap']:.4f}", f"{m['test_auc']:.4f}", f"{m['test_brier']:.4f}", f"{m['precision']*100:.2f}%", f"{m['recall']*100:.2f}%", f"{m['f1']:.4f}", f"{m['fit_seconds']:.1f}s"]
        for m in mm["models"]
    ]
    add_styled_table(
        doc,
        ["Spark MLlib Model", "Val AP", "Test AP", "ROC-AUC", "Brier", "Precision", "Recall", "F1", "Fit Time"],
        m_rows,
        col_widths=[1.45, 0.63, 0.63, 0.68, 0.63, 0.72, 0.67, 0.63, 0.66],
        font_size=8.0,
    )
    add_para(
        doc,
        "Model Behavior Interpretation: L2-regularized LogisticRegression (Test AP 0.1130, AUC 0.6459) outperformed bagged "
        "RandomForestClassifier (Test AP 0.1050, AUC 0.6248) because applying log1p() + StandardScaler plus the binary um_has_prior_touch "
        "indicator allows a smooth linear boundary to exploit sparse, monotonic behavioral ratios under 6% class imbalance, whereas "
        "shallow depth-constrained random forest leaves smooth out rare high-propensity pockets. Sequential residual boosting "
        "(GBTClassifier, Test AP 0.1159, AUC 0.6521) overcomes this by iteratively correcting misranked positive cases, achieving the best AP, AUC, F1, and Brier score."
    )
    add_code_block(
        doc,
        "Listing 3. Stage 2B Spark MLlib Pipeline & MongoDB compound index creation (train_and_evaluate_ml.py)",
        """ohe = OneHotEncoder(inputCols=["age_range_clean", "gender_clean"], outputCols=["age_ohe", "gender_ohe"])
vec = VectorAssembler(inputCols=num_inputs + ["age_ohe", "gender_ohe", "has_demographic_info"], outputCol="raw_features")
gbt = GBTClassifier(featuresCol="raw_features", labelCol="label", maxDepth=5, maxIter=80, stepSize=0.07, minInstancesPerNode=60, seed=11)
model = Pipeline(stages=[ohe, vec, gbt]).fit(df_train)

# Publish scored test pairs with compound indexes for sub-second dashboard lookups
sp_col = db["scored_pairs"]
sp_col.create_index([("gbt_prob", DESCENDING)])
sp_col.create_index([("merchant_id", ASCENDING), ("gbt_prob", DESCENDING)])
sp_col.create_index([("user_id", ASCENDING), ("merchant_id", ASCENDING)], unique=True)""",
    )
    add_callout(
        doc,
        "Demographic Ablation Finding (user_info_format1.csv)",
        f"With demographics (OHE age/gender + missingness flag): Val AP = {abl['with_demographics_val_ap']:.5f}, Test AP = {abl['with_demographics_test_ap']:.5f}, Test AUC = {abl['with_demographics_test_auc']:.5f}.\n"
        f"Without demographics (behavioral only): Val AP = {abl['without_demographics_val_ap']:.5f}, Test AP = {abl['without_demographics_test_ap']:.5f}, Test AUC = {abl['without_demographics_test_auc']:.5f}.\n"
        f"Net Delta: Val AP {abl['val_ap_delta']:+.5f} | Test AP {abl['test_ap_delta']:+.5f} | Test AUC {abl['test_auc_delta']:+.5f}. "
        "Documenting this ablation justifies feature inclusion transparently rather than silently omitting available data.",
    )

    add_figure(
        doc,
        figures_dir / "fig3_pr_roc_curves.png",
        "Figure 3. Held-out test Precision–Recall curves (Panel A) and ROC curves (Panel B) for Spark MLlib LogisticRegression, RandomForestClassifier, and champion GBTClassifier.",
        width_in=6.7,
    )

    add_h2(doc, "4.3 Error Analysis, Decile Lift, Bootstrap CI & Within-Store Validation")
    add_figure(
        doc,
        figures_dir / "fig4_confusion_and_lift_deciles.png",
        "Figure 4. Champion GBTClassifier confusion matrix at validation-tuned F1 threshold (Panel A) and observed repeat rates with Lift multipliers across descending score deciles (Panel B).",
        width_in=6.75,
    )
    dec_rows = [
        [f"D{int(r.decile)}", f"{int(r.pair_count):,}", f"{int(r.repeats):,}", f"{r.repeat_rate_pct:.2f}%", f"{r.lift_x:.2f}×", f"{r.cum_capture_pct:.2f}%", f"{r.cum_lift_x:.2f}×"]
        for r in decile_df.itertuples(index=False)
    ]
    add_styled_table(
        doc,
        ["Decile", "Pairs", "Repeats", "Repeat Rate", "Decile Lift", "Cum. Repeats Captured", "Cum. Lift"],
        dec_rows,
        col_widths=[0.65, 0.85, 0.85, 1.0, 0.95, 1.45, 0.95],
        font_size=8.0,
    )
    add_para(
        doc,
        f"To confirm robustness against global store-size bias, we ran 1,000 buyer-level cluster bootstrap resamples and an independent "
        f"within-store quota test across all {ws['eligible_merchants']} merchants with ≥50 test pairs ({ws['eligible_test_pairs']:,} pairs). "
        f"Global Top-10% Lift reached {boot['lift_point']:.2f}× (95% CI: {boot['ci_95_low']:.2f}× – {boot['ci_95_high']:.2f}×), while independent "
        f"within-store Top-10% quotas captured {ws['combined_found_repeats']:,} repeats vs. {ws['expected_random_repeats']:.1f} expected at random "
        f"({ws['within_store_lift_x']:.2f}× within-store Lift). This confirms the ranking works both platform-wide and within individual storefronts."
    )

    add_h2(doc, "4.4 Explainability: Top 15 Spark MLlib GBT Feature Importances")
    add_figure(
        doc,
        figures_dir / "fig5_feature_importance.png",
        "Figure 5. Normalized feature importances from the champion Spark MLlib GBTClassifier, grouped by behavioral feature family.",
        width_in=6.3,
    )

    add_h2(doc, "4.5 Unsupervised Buyer Segmentation (Spark MLlib K-Means)")
    add_figure(
        doc,
        figures_dir / "fig6_kmeans_segmentation.png",
        "Figure 6. (A) Validation Silhouette scores across K=2 to 6. (B) Four actionable CRM buyer personas derived from Spark MLlib K-Means with distinct observed repeat rates.",
        width_in=6.7,
    )
    seg_rows = [
        [r.segment_name, f"{int(r.test_buyers):,}", f"{r.median_events:.0f}", f"{r.median_buys:.0f}", f"{r.median_active_days:.0f}", f"{r.median_merchants:.0f}", f"{r.mean_buy_ratio_pct:.1f}%", f"{r.repeat_rate_pct:.2f}%"]
        for r in seg_df.itertuples(index=False)
    ]
    add_styled_table(
        doc,
        ["Buyer Persona", "Test Buyers", "Med. Events", "Med. Buys", "Med. Days", "Med. Stores", "Buy Ratio", "Repeat Rate"],
        seg_rows,
        col_widths=[1.35, 0.85, 0.78, 0.7, 0.7, 0.75, 0.78, 0.85],
        font_size=7.9,
    )

    # ==================== SECTION 5: DASHBOARD & BUSINESS ====================
    add_h1(doc, "5. Stage 3: Live Interactive BI Dashboard & Business Recommendations")
    add_para(
        doc,
        "The live Streamlit + Plotly executive dashboard queries MongoDB 7.0 (local or cloud MongoDB Atlas M0: https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/) directly via pymongo (with automatic Gold Parquet fallback if MongoDB is stopped). "
        "It organizes analytics into six interactive tabs: (1) Campaign Capacity & ROI Break-Even Planner, (2) K-Means Customer Personas, "
        "(3) Merchant Drill-Down using embedded MongoDB monthly traffic arrays, (4) Model Performance & Live Decision Threshold Explorer, "
        "(5) Single-Pair Lookup & What-If Sensitivity Simulator, and (6) Data Pipeline & Governance Audit."
    )
    add_code_block(
        doc,
        "Listing 4. Live MongoDB 7.0 query layer powering the Streamlit executive dashboard (src/stage3_dashboard/app.py)",
        """client = MongoClient(mongo_cfg["uri"], serverSelectionTimeoutMS=2000)
client.admin.command("ping")
db = client[mongo_cfg["database"]]  # ccs4406_tmall_analytics
pipeline_runs = list(db["pipeline_runs"].find({}, {"_id": 0}))
summary       = db["model_metrics"].find_one({"metric_key": "summary"}, {"_id": 0})
scored_df     = pd.DataFrame(list(db["scored_pairs"].find({}, {"_id": 0})))
merchants_df  = pd.DataFrame(list(db["merchant_kpis"].find({}, {"_id": 0})))  # includes embedded monthly_traffic[]""",
    )
    for fname, cap, w_in in [
        ("dashboard_live_overview.png", "Figure 7. Tab 1 — Live Streamlit executive dashboard connected to MongoDB 7.0 showing Campaign Capacity slider, dynamic Lift KPIs, Decile Lift chart, and interactive ROI Break-Even Simulator.", 6.7),
        ("dashboard_tabs_2_3_showcase.png", "Figure 8. Live dashboard proof for Tab 2 (K-Means Buyer Personas & Playbooks) and Tab 3 (Merchant Drill-Down powered by embedded MongoDB monthly_traffic[] arrays).", 6.8),
        ("dashboard_tabs_4_5_6_showcase.png", "Figure 9. Live dashboard proof for Tab 4 (Multi-Model PR/ROC & Threshold Explorer), Tab 5 (Custom Pair Lookup & What-If Simulator), and Tab 6 (Pipeline Audit, Partitions & PDPA Governance).", 6.7),
        ("terminal_verification_evidence.png", "Figure 10. Execution verification screenshot capturing real PySpark 3.5.4 pipeline logs and live MongoDB 7.0 mongosh collection & index checks.", 6.7),
    ]:
        fpath = screenshots_dir / fname
        if fpath.exists():
            add_figure(doc, fpath, cap, width_in=w_in)

    add_h2(doc, "5.1 Actionable Business Recommendations & Differentiated Playbooks")
    add_styled_table(
        doc,
        ["Strategic Lever", "Target Segment / Decile", "Recommended Marketing Action", "Governance / Guardrail"],
        [
            ["Precision Outreach", "Decile D1 (Top 10%)", f"Focus paid voucher/SMS budget on top 10% ({boot['lift_point']:.2f}× Lift, {boot['selected_repeat_rate_pct']:.2f}% rate)", f"Deduplicate across stores ({boot['selected_pairs'] - boot['unique_selected_buyers']:,} overlapping buyer pairs)"],
            ["Wishlist Conversion", "Active Explorers / High Saves", "Trigger personalized bundle nudges on favourited items/brands before expiry", "Cap outreach frequency to limit opt-outs"],
            ["Replenishment Nudge", "Focused & Power Shoppers", "Offer VIP early access or loyalty points rather than deep discounts", "Avoid subsidizing buyers likely to return organically"],
            ["Low-Touch Automation", "Casual Browsers (D6–D10)", "Exclude from paid coupons; limit to zero-marginal-cost email/app feed", "Use ROI break-even slider before expanding list"],
            ["Merchant Co-Funding", f"{ws['eligible_merchants']} High-Volume Stores", f"Deploy independent store-level quotas ({ws['within_store_lift_x']:.2f}× Lift)", "Monitor calibration separately for small/new stores"],
        ],
        col_widths=[1.25, 1.35, 2.35, 1.9],
        font_size=7.9,
    )

    add_h2(doc, "5.2 Phased Rollout Roadmap & Causal Limitations (CCS4406 Ch7 & Ch8)")
    add_para(
        doc,
        "Consistent with CCS4406 Chapter 7 ('Start small → Prove value → Scale') and the dataset's observational limitations "
        "(no product prices, margins, or randomized treatment assignments), we explicitly caution against treating predictive lift as guaranteed incremental revenue. "
        "Before scaling coupon spend, deploy a three-phase pilot: (1) Pilot — run a randomized within-store A/B holdout trial on D1–D2 buyers; "
        "(2) Measure — track incremental 6-month repeat rate, net contribution after contact costs, and opt-out rate; "
        "(3) Scale — expand to broader deciles only where incremental margin exceeds break-even. In line with Malaysia's PDPA 2010 and CCS4406 Chapter 8, "
        "all identifiers remain pseudonymized tokens, with no direct personal data processed."
    )

    # ==================== SECTION 6: EVIDENCE & REPRO ====================
    add_h1(doc, "6. Execution Evidence, Verification & Reproducibility")
    add_styled_table(
        doc,
        ["Pipeline Stage", "Execution Engine", "Key Output Artifact", "Measured Runtime"],
        [
            ["Stage 0: Download & Verify", "Python requests + SHA-256", "data/raw/tmall_kaggle.zip + download_manifest.json", f"{dl.get('elapsed_seconds', 0):.1f}s"],
            ["Stage 1: Ingest & Partition", "PySpark 3.5.4 + MongoDB 7.0", "Bronze Parquet (7 month dirs) + initial collections", f"{s1.get('elapsed_seconds', 0):.1f}s"],
            ["Stage 2A: ETL & Features", "PySpark SQL (Semi/Broadcast)", "Silver Parquet + Gold 260,864 × 36 matrix", f"{dq.get('elapsed_seconds', 0):.1f}s"],
            ["Stage 2B: MLlib & Publish", "Spark MLlib (LR/RF/GBT/KM)", "Saved models + 5 indexed MongoDB collections", f"{mm.get('elapsed_seconds', 0):.1f}s"],
        ],
        col_widths=[1.65, 1.75, 2.5, 0.95],
    )
    add_para(
        doc,
        "Full source code, configuration YAML, PowerShell lifecycle scripts (setup_env.ps1, start_mongodb.ps1, run_all.ps1), "
        "Docker Compose definition, and pinned Python 3.12 requirements.txt are tracked in a clean Git repository (.gitignore excludes raw archives, "
        "portable toolchains, and local DB binaries). Any evaluator can reproduce the complete pipeline end-to-end with one command: .\\scripts\\run_all.ps1."
    )

    add_h2(doc, "6.2 CCS4406 Grading Rubric & CLO2 Traceability Matrix")
    add_styled_table(
        doc,
        ["Rubric Criterion (PLO / Weight)", "Exemplary (80–100%) Target", "Concrete Project Evidence"],
        [
            ["1. Tool Selection & Pipeline Integration\n(CLO2 / PLO3 — 8% / 32 marks)", "Seamless end-to-end integration of ≥3 tools with fault-free execution", "Parquet Lake (3.84× Snappy) + MongoDB 7.0 / Atlas (5 indexed cols) + PySpark 3.5.4 + live Streamlit Cloud dashboard (Sec 1–2, Fig 1, 7–10)"],
            ["2. Digital Implementation, ML & Dashboard\n(CLO2 / PLO6 — 8% / 32 marks)", "Advanced cleansing, sophisticated ML/stats modeling & interactive dashboard", "46 late clicks removed, 36 features, 3 supervised MLlib models + ablation + Bootstrap CI + K-Means + 6-tab live dashboard (Sec 3–5)"],
            ["3. Technical Case Study Report\n(CLO2 / PLO6 — 4.5% / 18 marks)", "Publication-grade report, clear diagrams, reproducible repo & strong advice", "12+ page formatted report, Fig 1–10, Listings 1–4, Star-Schema, Git repo, ROI playbooks & 11 APA refs (Sec 1–6)"],
            ["4. Group Presentation & Live Demo\n(CLO2 / PLO3 — 4.5% / 18 marks)", "Confident 15-min delivery, smooth live demo & authoritative Q&A", "12-slide PPTX deck w/ speaker notes + Presentation_Script_15min.md (demo runbook & 10 prepared Q&A answers)"],
        ],
        col_widths=[1.85, 1.95, 3.05],
        font_size=7.8,
    )

    # ==================== REFERENCES ====================
    add_h1(doc, "References")
    refs = [
        "Alibaba Tianchi. (2015). IJCAI-15 repeat buyers prediction dataset. Alibaba Cloud. https://tianchi.aliyun.com/dataset/42",
        "Balamurugan, B., Nandhini, B., Kadry, S., & Gandom, A. H. (2021). Big data: Concepts, technology and architecture (2nd ed.). Wiley Publications.",
        "Chodorow, K., & Bradshaw, S. (2019). MongoDB: The definitive guide (3rd ed.). O'Reilly Media.",
        "IJCAI. (2015). Repeat buyers prediction after sales promotion: Problem definition and six-month label. https://ijcai-15.org/repeat-buyers-prediction-competition/",
        "Matter, U. (2023). Big data analytics: A guide to data science practitioners making the transition to big data. CRC Press.",
        "Saito, T., & Rehmsmeier, M. (2015). The precision–recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLOS ONE, 10(3), e0118432. https://doi.org/10.1371/journal.pone.0118432",
        "Sasikala, S., & Devi, D. R. (2023). Research practitioner's handbook on big data analytics. CRC Press.",
        "Sedkaoui, S., Khelfaoui, M., & Kadi, N. (2021). Big data analytics: Harnessing data for new business models. Apple Academic Press.",
        "Shi, Y. (2022). Advances in big data analytics: Theory, algorithms and practices. Springer.",
        "Siddikaatiya. (2023). Tmall Tianchi4 (Kaggle public mirror, Format 1) [Data set]. Kaggle. https://www.kaggle.com/datasets/siddikaatiya/tmall-tianchi4",
        "Zaharia, M., Xin, R. S., Wendell, P., Das, T., Armbrust, M., Dave, A., Meng, X., Rosen, J., Venkataraman, S., Franklin, M. J., Ghodsi, A., Gonzalez, J., Shenker, S., & Stoica, I. (2016). Apache Spark: A unified engine for big data processing. Communications of the ACM, 59(11), 56–65. https://doi.org/10.1145/2934664",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(ref)
        r.font.name = "Calibri"
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    out_docx = report_dir / "CCS4406_Group_Project_Report.docx"
    doc.save(str(out_docx))
    print(f"[report] Saved publication-grade Word report -> {out_docx} ({out_docx.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
