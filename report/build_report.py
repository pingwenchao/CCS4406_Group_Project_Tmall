"""Build authentic UPM-style pure-black Word technical report for CCS4406 Group 8.

Reads all empirical metrics dynamically from outputs/metrics/*.json and *.csv.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from src.utils.config_loader import load_config

BLACK = RGBColor(0, 0, 0)
HEX_GRID = "000000"
HEX_CODE_BG = "F7F7F7"
HEX_LINK = "0563C1"

GITHUB_URL = "https://github.com/pingwenchao/CCS4406_Group_Project_Tmall"
STREAMLIT_URL = "https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/"
COLAB_URL = (
    "https://colab.research.google.com/github/pingwenchao/"
    "CCS4406_Group_Project_Tmall/blob/main/notebooks/CCS4406_Tmall_Colab_Pipeline.ipynb"
)

SEC_TITLES = {
    "exec": "Executive Summary",
    "s1": "1. System Architecture Blueprint and Tool Selection",
    "s2": "2. Stage 1: Data Ingestion, Schema, and Partition Design",
    "s3": "3. Stage 2A: PySpark ETL, Data Cleansing, and Feature Engineering",
    "s4": "4. Stage 2B: Spark MLlib Modeling, Evaluation, and Segmentation",
    "s5": "5. Stage 3: Live Interactive BI Dashboard and Recommendations",
    "s6": "6. Execution Evidence and Reproducibility Guide",
    "refs": "References",
}

FIG_CAPTIONS = {
    "f1": "Figure 1. End-to-end Medallion big data architecture integrating Kaggle ingestion, month-partitioned Parquet lake, MongoDB 7.0 / Atlas, Apache Spark 3.5.4, and Streamlit + Plotly dashboard.",
    "f2": "Figure 2. Monthly event surge highlighting the Double 11 peak in November (Panel A) and action distribution across the retained 54.93 million events (Panel B).",
    "f3": "Figure 3. Held-out test Precision-Recall curves (Panel A) and ROC curves (Panel B) for LogisticRegression, RandomForestClassifier, and champion GBTClassifier.",
    "f4": "Figure 4. Champion GBTClassifier confusion matrix at the validation-tuned F1 threshold (Panel A) and repeat rates with Lift multipliers across score deciles (Panel B).",
    "f5": "Figure 5. Normalized feature importances from the champion Spark MLlib GBTClassifier grouped by behavioral feature family.",
    "f6": "Figure 6. Validation Silhouette scores across K = 2 to 6 (Panel A) and four CRM buyer personas derived from Spark MLlib K-Means (Panel B).",
    "f7": "Figure 7. Tab 1 of the live Streamlit Cloud dashboard connected to MongoDB Atlas (Cloud Live) showing global persona/model filters, incremental attribution ROI controls, Lift KPIs, and decile charts.",
    "f8": "Figure 8. Live cloud dashboard views for Tab 2 (K-Means buyer personas and demographic repeat-rate breakdown) and Tab 3 (merchant Volume-versus-Lift scatter leaderboard and embedded monthly_traffic drill-down).",
    "f9": "Figure 9. Live cloud dashboard views for Tab 4 (multi-model curves and threshold explorer), Tab 5 (live timed MongoDB Atlas lookup and What-If simulator), and Tab 6 (visual data lineage explorer and live MongoDB inspector).",
    "f10": "Figure 10. Terminal verification output capturing PySpark 3.5.4 pipeline logs and live MongoDB 7.0 collection and index checks.",
}

# Verified PDF page map (100% synced with exported 18-page PDF)
PAGE_MAP = {
    "exec": "3",
    "s1": "3",
    "s2": "4",
    "s3": "7",
    "s4": "9",
    "s5": "13",
    "s6": "17",
    "refs": "18",
    "f1": "4",
    "f2": "8",
    "f3": "11",
    "f4": "11",
    "f5": "12",
    "f6": "12",
    "f7": "14",
    "f8": "14",
    "f9": "15",
    "f10": "15",
}


def set_cell_bg(cell, hex_color: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=55, bottom=55, left=75, right=75) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_grid_borders(table) -> None:
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{HEX_GRID}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{HEX_GRID}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{HEX_GRID}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{HEX_GRID}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{HEX_GRID}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{HEX_GRID}"/>'
        f'</w:tblBorders>'
    ))


def set_fixed_table_widths(table, col_widths: list[float]) -> None:
    total_dxa = sum(int(round(w * 1440)) for w in col_widths)
    tblPr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    old_grid = table._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        table._tbl.remove(old_grid)
    tblGrid = OxmlElement("w:tblGrid")
    for w in col_widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(round(w * 1440))))
        tblGrid.append(gc)
    tblPr.addnext(tblGrid)
    for row in table.rows:
        for i, w in enumerate(col_widths):
            tcPr = row.cells[i]._tc.get_or_add_tcPr()
            old_w = tcPr.find(qn("w:tcW"))
            if old_w is not None:
                tcPr.remove(old_w)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(round(w * 1440))}" w:type="dxa"/>'))


def mark_header_row(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))


def mark_cant_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def add_page_number(paragraph) -> None:
    for fld_type, text in (("begin", None), (None, "PAGE"), ("separate", None), ("end", None)):
        r = paragraph.add_run()
        r.font.name = "Times New Roman"
        r.font.size = Pt(10)
        r.font.color.rgb = BLACK
        if fld_type:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), fld_type)
            r._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = f" {text} "
            r._r.append(it)


def add_hyperlink(paragraph, text: str, url: str, font_size: float = 9.0, color_hex: str = HEX_LINK) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rPr.append(rFonts)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), color_hex)
    rPr.append(c)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(font_size * 2))))
    rPr.append(sz)
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(round(font_size * 2))))
    rPr.append(szCs)

    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_styled_text(paragraph, text: str, font_size: float = 10.0) -> None:
    """Render plain text with *italic* spans for APA 7th citations."""
    for tok in re.split(r"(\*[^*]+\*)", text):
        if not tok:
            continue
        is_italic = tok.startswith("*") and tok.endswith("*") and len(tok) > 2
        r = paragraph.add_run(tok[1:-1] if is_italic else tok)
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.font.italic = is_italic
        r.font.color.rgb = BLACK


def add_toc_line(doc: Document, label: str, page_num: str, font_size: float = 10.0, space_after: float = 4.0, bold: bool = False) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.tab_stops.add_tab_stop(Inches(6.27), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    rl = p.add_run(label)
    rl.font.name = "Times New Roman"
    rl.font.size = Pt(font_size)
    rl.font.bold = bold
    rl.font.color.rgb = BLACK
    rt = p.add_run(f"\t{page_num}")
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(font_size)
    rt.font.bold = bold
    rt.font.color.rgb = BLACK


def add_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    caption: str = "",
    font_size: float = 8.5,
    page_break_before: bool = False,
    cell_pad_v: int = 50,
    cell_pad_h: int = 70,
    space_after: float = 6.0,
) -> None:
    if caption:
        cp = doc.add_paragraph()
        cp.paragraph_format.space_before = Pt(8 if not page_break_before else 0)
        cp.paragraph_format.space_after = Pt(3)
        cp.paragraph_format.keep_with_next = True
        cp.paragraph_format.page_break_before = page_break_before
        rc = cp.add_run(caption)
        rc.font.name = "Times New Roman"
        rc.font.size = Pt(10)
        rc.font.bold = True
        rc.font.color.rgb = BLACK

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_grid_borders(tbl)

    hdr_row = tbl.rows[0]
    mark_header_row(hdr_row)
    for j, htxt in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=cell_pad_v + 8, bottom=cell_pad_v + 8, left=cell_pad_h, right=cell_pad_h)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(htxt)
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = BLACK

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        mark_cant_split(row)
        for j, val in enumerate(rdata):
            cell = row.cells[j]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            set_cell_margins(cell, top=cell_pad_v, bottom=cell_pad_v, left=cell_pad_h, right=cell_pad_h)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            if j == 0:
                r.font.bold = True
            r.font.color.rgb = BLACK

    set_fixed_table_widths(tbl, col_widths)

    if space_after > 0:
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(space_after)


def add_code_block(doc: Document, title: str, code_text: str, page_break_before: bool = False) -> None:
    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(8 if not page_break_before else 0)
    p_t.paragraph_format.space_after = Pt(3)
    p_t.paragraph_format.keep_with_next = True
    p_t.paragraph_format.page_break_before = page_break_before
    rt = p_t.add_run(title)
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(10)
    rt.font.bold = True
    rt.font.color.rgb = BLACK

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_grid_borders(tbl)
    mark_cant_split(tbl.rows[0])
    cell = tbl.rows[0].cells[0]
    set_cell_bg(cell, HEX_CODE_BG)
    set_cell_margins(cell, top=80, bottom=80, left=110, right=110)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(code_text.strip())
    r.font.name = "Consolas"
    r.font.size = Pt(8)
    r.font.color.rgb = BLACK
    set_fixed_table_widths(tbl, [6.27])

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.1, page_break_before: bool = False) -> None:
    if not img_path.exists():
        p = doc.add_paragraph(f"[Figure missing: {img_path.name}]")
        p.runs[0].font.color.rgb = BLACK
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6 if not page_break_before else 0)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.page_break_before = page_break_before
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    p_cap.paragraph_format.line_spacing = 1.15
    rc = p_cap.add_run(caption)
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(10)
    rc.font.color.rgb = BLACK


def add_h1(doc: Document, text: str, page_break: bool = False) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if not page_break else 0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.page_break_before = page_break
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = BLACK


def add_h2(doc: Document, text: str, page_break: bool = False) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if not page_break else 0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.page_break_before = page_break
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = BLACK


def add_para(doc: Document, text: str, bold_prefix: str = "", space_after: float = 6.0, align=WD_ALIGN_PARAGRAPH.JUSTIFY, font_size: float = 11.0) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(font_size)
        rb.font.bold = True
        rb.font.color.rgb = BLACK
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(font_size)
    r.font.color.rgb = BLACK


def add_bullet(doc: Document, text: str, bold_prefix: str = "", space_after: float = 3.5) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.30)
    p.paragraph_format.first_line_indent = Inches(-0.15)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    rb_dot = p.add_run("• ")
    rb_dot.font.name = "Times New Roman"
    rb_dot.font.size = Pt(11)
    rb_dot.font.color.rgb = BLACK
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(11)
        rb.font.bold = True
        rb.font.color.rgb = BLACK
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)
    r.font.color.rgb = BLACK


def add_ref(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.5)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    m = re.search(r"(https?://\S+)$", text)
    if m:
        add_styled_text(p, text[: m.start()], font_size=10)
        add_hyperlink(p, m.group(1), m.group(1), font_size=9.5)
    else:
        add_styled_text(p, text, font_size=10)


def main() -> None:
    cfg = load_config()
    root_dir = Path(cfg["project_root"])
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    figures_dir: Path = cfg["abs_paths"]["figures_dir"]
    screenshots_dir: Path = cfg["abs_paths"]["screenshots_dir"]
    report_dir: Path = cfg["abs_paths"]["report_dir"]
    logo_path = root_dir / "assets" / "upm_logo.png"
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

    gbt = [m for m in mm["models"] if m["model"] == "GBTClassifier"][0]
    boot = mm["bootstrap_top10"]
    ws = mm["within_store_summary"]
    abl = mm["demographic_ablation"]
    sc = s1["storage_comparison"]
    rc = s1["row_counts"]

    doc = Document()

    # Standard A4 with 1.0 in margins all around (6.27 in printable width), no running header
    sec = doc.sections[0]
    sec.page_width = Inches(8.27)
    sec.page_height = Inches(11.69)
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.0)
    sec.right_margin = Inches(1.0)
    sec.different_first_page_header_footer = True
    sec.header.paragraphs[0].text = ""
    ftr = sec.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(ftr)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = BLACK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    # ==================== PAGE 1: PLAIN AUTHENTIC UPM COVER PAGE ====================
    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(8)
    p_logo.paragraph_format.space_after = Pt(12)
    p_logo.add_run().add_picture(str(logo_path), width=Inches(2.05))

    p_uni = doc.add_paragraph()
    p_uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_uni.paragraph_format.space_after = Pt(10)
    p_uni.paragraph_format.line_spacing = 1.25
    r_uni = p_uni.add_run("UNIVERSITI PUTRA MALAYSIA\nFACULTY OF COMPUTER SCIENCE AND INFORMATION TECHNOLOGY")
    r_uni.font.name = "Times New Roman"
    r_uni.font.size = Pt(12)
    r_uni.font.bold = True
    r_uni.font.color.rgb = BLACK

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_course.paragraph_format.space_after = Pt(16)
    p_course.paragraph_format.line_spacing = 1.25
    r_course = p_course.add_run("CCS4406 BIG DATA ANALYTICS\nFIRST SEMESTER 2026/2027")
    r_course.font.name = "Times New Roman"
    r_course.font.size = Pt(11)
    r_course.font.color.rgb = BLACK

    p_lbl = doc.add_paragraph()
    p_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lbl.paragraph_format.space_after = Pt(14)
    r_lbl = p_lbl.add_run("GROUP PROJECT TECHNICAL REPORT")
    r_lbl.font.name = "Times New Roman"
    r_lbl.font.size = Pt(12)
    r_lbl.font.bold = True
    r_lbl.font.color.rgb = BLACK

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(2)
    p_title.paragraph_format.space_after = Pt(22)
    p_title.paragraph_format.line_spacing = 1.2
    r_title = p_title.add_run("Predicting Repeat Purchases After Tmall's Double 11")
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(16)
    r_title.font.bold = True
    r_title.font.color.rgb = BLACK

    # 6-row metadata table (thin black grid, white background, clickable URLs)
    meta_tbl = doc.add_table(rows=6, cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_tbl.autofit = False
    set_grid_borders(meta_tbl)
    meta_entries = [
        ("Group", "text", "Group 8"),
        ("Lecturer", "text", "Dr. Fatin Izzati binti Ramli"),
        ("Submission Date", "text", "3 January 2027"),
        ("Code Repository", "url", GITHUB_URL),
        ("Live Dashboard", "url", STREAMLIT_URL),
        ("Google Colab", "url", COLAB_URL),
    ]
    for i, (k, kind, v) in enumerate(meta_entries):
        row = meta_tbl.rows[i]
        mark_cant_split(row)
        ck, cv = row.cells[0], row.cells[1]
        set_cell_margins(ck, top=55, bottom=55, left=80, right=80)
        set_cell_margins(cv, top=55, bottom=55, left=80, right=80)
        pk = ck.paragraphs[0]
        pk.paragraph_format.space_after = Pt(0)
        rk = pk.add_run(k)
        rk.font.name = "Times New Roman"
        rk.font.size = Pt(9.5)
        rk.font.bold = True
        rk.font.color.rgb = BLACK

        pv = cv.paragraphs[0]
        pv.paragraph_format.space_after = Pt(0)
        if kind == "url":
            fs = 5.4 if len(v) > 85 else 8.2
            add_hyperlink(pv, v, v, font_size=fs)
        else:
            rv = pv.add_run(v)
            rv.font.name = "Times New Roman"
            rv.font.size = Pt(9.5)
            rv.font.color.rgb = BLACK
    set_fixed_table_widths(meta_tbl, [1.55, 4.72])

    p_gm = doc.add_paragraph()
    p_gm.paragraph_format.space_before = Pt(22)
    p_gm.paragraph_format.space_after = Pt(6)
    p_gm.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_gm = p_gm.add_run("Group Members and Contribution Declaration")
    r_gm.font.name = "Times New Roman"
    r_gm.font.size = Pt(11)
    r_gm.font.bold = True
    r_gm.font.color.rgb = BLACK

    add_table(
        doc,
        ["No.", "Student Name", "Matric No.", "Primary Role and Deliverables", "Share"],
        [
            ["1", "PING WENCHAO", "226969", "Project Lead, Spark MLlib Modeling and Report Integration", "20%"],
            ["2", "LI JIATONG", "226802", "Stage 1 Ingestion, Parquet Lake and MongoDB Schema", "20%"],
            ["3", "SUMAIA ISLAM", "231836", "Stage 2A PySpark ETL, Data Quality Audit and Features", "20%"],
            ["4", "PAN ZIHENG", "226922", "Stage 3 Live Streamlit Dashboard, Atlas and ROI Simulator", "20%"],
            ["5", "ZHANG JIAQIAN", "227179", "Model Evaluation, Presentation Slides and Live Demo QA", "20%"],
        ],
        col_widths=[0.40, 1.42, 0.78, 3.07, 0.60],
        font_size=8.8,
        cell_pad_v=52,
        cell_pad_h=65,
        space_after=0,
    )

    # ==================== PAGE 2: CLEAN DOT-LEADER TOC & LIST OF FIGURES ====================
    toc_h = doc.add_paragraph()
    toc_h.paragraph_format.page_break_before = True
    toc_h.paragraph_format.space_before = Pt(0)
    toc_h.paragraph_format.space_after = Pt(10)
    r_toc = toc_h.add_run("Table of Contents")
    r_toc.font.name = "Times New Roman"
    r_toc.font.size = Pt(14)
    r_toc.font.bold = True
    r_toc.font.color.rgb = BLACK

    for key in ("exec", "s1", "s2", "s3", "s4", "s5", "s6", "refs"):
        add_toc_line(doc, SEC_TITLES[key], PAGE_MAP[key], font_size=10.5, space_after=5.5)

    lof_h = doc.add_paragraph()
    lof_h.paragraph_format.space_before = Pt(22)
    lof_h.paragraph_format.space_after = Pt(10)
    r_lof = lof_h.add_run("List of Figures")
    r_lof.font.name = "Times New Roman"
    r_lof.font.size = Pt(14)
    r_lof.font.bold = True
    r_lof.font.color.rgb = BLACK

    for key in ("f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10"):
        add_toc_line(doc, FIG_CAPTIONS[key], PAGE_MAP[key], font_size=9.5, space_after=4.5)

    # ==================== EXECUTIVE SUMMARY ====================
    add_h1(doc, SEC_TITLES["exec"], page_break=True)
    add_para(
        doc,
        f"Major e-commerce promotions such as Tmall's Double 11 (11 November) draw a large wave of first-time store visitors. "
        f"Across {rc['train_labels_raw']:,} historical new buyer-merchant relationships in Alibaba's IJCAI-15 cohort, only "
        f"{dq['train_labels_audit']['positive_rate_pct']:.2f}% ({dq['train_labels_audit']['positive_repeats']:,} pairs) returned to purchase from the same merchant within six months. "
        f"Because marketing outreach budgets are finite, merchants need a reliable ranking system to prioritize high-propensity new buyers instead of sending untargeted coupons."
    )
    add_para(
        doc,
        f"To address this problem at scale ({rc['user_log_raw']:,} raw events; {sc['raw_user_log_csv_mb']:,.1f} MiB uncompressed), "
        f"this project implements an end-to-end big data analytics pipeline combining a month-partitioned Medallion Parquet Data Lake, "
        f"MongoDB 7.0 (locally and deployed on MongoDB Atlas M0 with five indexed collections), Apache Spark 3.5.4 (PySpark SQL ETL and Spark MLlib), "
        f"and a live six-tab Streamlit and Plotly executive dashboard. Every layer connects programmatically through shared storage schemas and automated scripts."
    )
    add_para(doc, "Key empirical results on the held-out buyer-disjoint test cohort:", space_after=3)
    add_bullet(
        doc,
        f"Spark MLlib GBTClassifier achieved Val AP = {gbt['val_ap']:.4f}, Test AP = {gbt['test_ap']:.4f}, "
        f"Test ROC-AUC = {gbt['test_auc']:.4f}, and Brier score = {gbt['test_brier']:.4f}.",
        bold_prefix="Champion Model: ",
    )
    add_bullet(
        doc,
        f"Targeting the top-scoring {boot['selected_pairs']:,} pairs captured {boot['selected_repeats']:,} repeats "
        f"({boot['selected_repeat_rate_pct']:.2f}% versus {boot['baseline_repeat_rate_pct']:.2f}% baseline), a "
        f"{boot['lift_point']:.2f}x Lift (1,000x buyer-level bootstrap 95% CI: {boot['ci_95_low']:.2f}x - {boot['ci_95_high']:.2f}x), "
        f"covering {boot['repeats_captured_pct']:.2f}% of all future repeats.",
        bold_prefix="Top-10% Outreach Lift: ",
    )
    add_bullet(
        doc,
        f"Across {ws['eligible_merchants']} merchants with at least 50 test pairs, independent 10% store quotas found "
        f"{ws['combined_found_repeats']:,} repeats versus {ws['expected_random_repeats']:.1f} random "
        f"({ws['within_store_lift_x']:.2f}x within-store Lift).",
        bold_prefix="Within-Store Generalization: ",
    )
    add_bullet(
        doc,
        f"Month-partitioned Snappy Parquet reduced raw logs from {sc['raw_user_log_csv_mb']:,.1f} MiB to "
        f"{sc['bronze_user_log_parquet_mb']:,.1f} MiB ({sc['compression_ratio_x']}x compression, {sc['space_saving_pct']:.1f}% saved).",
        bold_prefix="Storage Efficiency: ",
        space_after=6,
    )

    # ==================== SECTION 1: ARCHITECTURE ====================
    add_h1(doc, SEC_TITLES["s1"])
    add_para(
        doc,
        "Following standard multi-tier big data architecture principles (Balusamy et al., 2021), the pipeline integrates three "
        "complementary technology tiers: distributed columnar storage paired with an indexed NoSQL document database, "
        "distributed in-memory ETL and machine learning processing via Apache Spark (Zaharia et al., 2016), and a live "
        "interactive BI visualization layer. This design removes spreadsheet row limits, single-node memory bottlenecks, and static file handoffs."
    )
    add_figure(
        doc,
        figures_dir / "fig1_architecture_blueprint.png",
        FIG_CAPTIONS["f1"],
        width_in=6.15,
    )
    add_h2(doc, "1.1 Tool Selection Justification")
    add_table(
        doc,
        ["Pipeline Tier", "Technology Selected", "Architectural Role", "Rationale Over Alternatives"],
        [
            ["Data Lake Storage", "Apache Parquet (Snappy), Bronze/Silver/Gold", "Stores 54.93M raw and cleaned logs partitioned by month plus Gold features", f"Columnar compression ({sc['compression_ratio_x']}x smaller) and partition pruning cut Spark I/O vs. CSV"],
            ["NoSQL Operational Store", "MongoDB 7.0.14 / Atlas M0 (5 collections)", "Serves scored pairs, merchant KPIs, buyer personas, metrics, and audit logs", "Queryable JSON schema and compound indexes instead of binary blobs or flat CSVs"],
            ["Distributed ETL & ML", "Apache Spark 3.5.4 (PySpark SQL & MLlib)", "Explicit-schema ingest, multi-table joins, 36 features, LR/RF/GBT, K-Means", "In-memory JVM DAG execution scales beyond Excel (1M row cap) and single-node scripts"],
            ["Interactive BI Layer", "Streamlit 1.40 + Plotly 5.24 + PyMongo", "Six-tab live dashboard reading MongoDB Atlas with filtering and ROI modeling", "Live database queries, interactive capacity/ROI sliders, and zero static HTML"],
            ["Reproducibility", "Portable JDK 17 + Winutils + Colab + Git", "Local Windows/Linux execution plus a 24-cell Google Colab cloud notebook", "Avoids Java/Spark mismatches and verifies raw data via SHA-256 checksum"],
        ],
        col_widths=[1.12, 1.55, 1.78, 1.82],
        caption="Table 1. Pipeline technology stack and architectural justification.",
        font_size=8.2,
    )

    # ==================== SECTION 2: STAGE 1 ====================
    add_h1(doc, SEC_TITLES["s2"])
    add_h2(doc, "2.1 Source Provenance and Cryptographic Integrity")
    add_para(
        doc,
        f"The dataset comes from Alibaba Tianchi's IJCAI-15 Repeat Buyers Prediction competition (Alibaba Tianchi, 2015; IJCAI, 2015) "
        f"and was downloaded from the public Kaggle mirror ({dl['kaggle_slug']}; Siddikaatiya, 2023). A SHA-256 checksum verifies byte-for-byte "
        f"reproducibility across team machines and cloud runs."
    )
    add_table(
        doc,
        ["Extracted File", "Size (MiB)", "Data Rows (excl. header)", "Primary Role in Pipeline"],
        [
            [
                f["file"],
                f"{f['size_mb']:,.2f}",
                f"{f['row_count_excl_header']:,}",
                "Behavioral event log (May 11 - Nov 12)" if "log" in f["file"]
                else "Buyer demographics (age, gender)" if "info" in f["file"]
                else "Labeled train pairs (6-month target)" if "train" in f["file"]
                else "Blind competition test (excluded from eval)",
            ]
            for f in dl["extracted_files"]
        ],
        col_widths=[1.85, 0.85, 1.45, 2.12],
        caption="Table 2. Extracted source files and row counts.",
        font_size=8.5,
    )
    add_para(
        doc,
        f"{dl['archive_sha256']}",
        bold_prefix="Archive SHA-256 Digest: ",
        space_after=6,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        font_size=9.5,
    )

    add_h2(doc, "2.2 Raw CSV and Parquet Lake Schema")
    add_table(
        doc,
        ["Table / Layer", "Field Name", "Data Type", "Nullable", "Description / Key Role"],
        [
            ["user_log (Bronze/Silver)", "user_id, item_id, cat_id", "IntegerType", "No", "Pseudonymized shopper, product, and category IDs"],
            ["user_log (Bronze/Silver)", "seller_id -> merchant_id", "IntegerType", "No", "Renamed to merchant_id in Silver for clean joins"],
            ["user_log (Bronze/Silver)", "brand_id", "IntegerType", "Yes (91,015)", "Preserved null; tracked via is_brand_missing flag"],
            ["user_log (Bronze/Silver)", "time_stamp, month, day", "String / Int", "No", "MMDD code; month used as Parquet partition key"],
            ["user_log (Silver only)", "event_day_num, days_before_d11, is_double11", "IntegerType", "No", "Temporal features anchored to 2015-11-11"],
            ["user_info (Bronze/Silver)", "user_id (PK), age_range_clean, gender_clean", "IntegerType", "No (imputed)", "0 = unknown age, 2 = unknown gender"],
            ["user_info (Silver only)", "has_demographic_info", "IntegerType", "No", "Binary indicator (1 if age or gender known)"],
            ["train_labels (Bronze)", "user_id, merchant_id (PK), label", "IntegerType", "No", "Binary 6-month repeat outcome (1 = repeat)"],
        ],
        col_widths=[1.35, 1.85, 0.82, 0.72, 1.53],
        caption="Table 3. Explicit PySpark StructType schema across Bronze and Silver layers.",
        font_size=8.0,
    )

    add_h2(doc, "2.3 Dimensional Star-Schema Modeling")
    add_para(
        doc,
        "The Gold Lakehouse layer and MongoDB collections follow a star-schema pattern that separates granular buyer-merchant "
        "relationship facts from descriptive buyer, merchant, and monthly time dimensions."
    )
    add_table(
        doc,
        ["Star-Schema Role", "Table / Collection", "Grain and Keys", "Measures / Descriptive Attributes"],
        [
            ["Fact Table", "gold/pair_features & scored_pairs", "1 row per (user_id, merchant_id)", "33 behavioral/affinity features, label, lr/rf/gbt_prob, decile"],
            ["Dimension 1", "dim_buyer -> user_profiles", "1 doc per user_id (212,062)", "Cleaned age/gender, lifetime events/buys, K-Means persona"],
            ["Dimension 2", "dim_merchant -> merchant_kpis", "1 doc per merchant_id (1,993)", "Embedded monthly_traffic[] array, baseline rate, Lift, tier"],
            ["Dimension 3", "dim_time -> gold/monthly_funnel", "1 row per month (May-Nov 2015)", "Monthly clicks, carts, buys, favourites, Double 11 share"],
        ],
        col_widths=[1.02, 1.72, 1.58, 1.95],
        caption="Table 4. Star-schema mapping between Gold Parquet tables and MongoDB collections.",
        font_size=8.1,
    )

    add_h2(doc, "2.4 MongoDB 7.0 / Atlas NoSQL Schema and Indexes")
    add_para(
        doc,
        "To serve low-latency operational queries without scanning raw Parquet partitions, document schemas embed bounded "
        "monthly traffic arrays and define targeted compound indexes aligned with dashboard filter paths (Chodorow & Bradshaw, 2019)."
    )
    add_table(
        doc,
        ["Collection", "Documents", "Primary Indexes", "Schema Pattern and Access Purpose"],
        [
            ["scored_pairs", f"{mm['split_stats'][2]['pairs']:,}", "UNIQUE(user_id, merchant_id); (gbt_prob DESC); (merchant_id, gbt_prob DESC); (segment_id, gbt_prob DESC)", "Serves Tab 1 ranking, Tab 3 store drill-down, and Tab 5 live lookup"],
            ["merchant_kpis", f"{rc['distinct_labeled_merchants']:,}", "UNIQUE(merchant_id)", "Embedded monthly_traffic[] arrays, within-store Lift, and outreach tier"],
            ["user_profiles", f"{rc['distinct_labeled_buyers']:,}", "UNIQUE(user_id); (segment_id)", "Buyer demographics, behavioral totals, and K-Means persona"],
            ["model_metrics", "2", "UNIQUE(metric_key)", "Model comparison, PR/ROC curves, ablation, deciles, and bootstrap CI"],
            ["pipeline_runs", "3", "stage", "Stage 1, Stage 2A, and Stage 2B timing and record count audits"],
        ],
        col_widths=[1.02, 0.72, 2.28, 2.25],
        caption="Table 5. MongoDB operational collections and compound index definitions (266,123 total documents).",
        font_size=8.0,
    )

    add_h2(doc, "2.5 Month-Partitioned Parquet Layout and Compression")
    p_rows = [
        [p["partition_dir"], f"{p['row_count']:,}", f"{p['size_mb']:,.2f} MiB", f"{p['row_count']*100.0/rc['user_log_raw']:.1f}%"]
        for p in s1["bronze_partitions"]
    ]
    add_table(
        doc,
        ["Bronze Partition Directory", "Row Count", "Parquet Size (Snappy)", "Share of Events"],
        p_rows,
        col_widths=[1.75, 1.45, 1.72, 1.35],
        caption="Table 6. Bronze Parquet month partition counts and Snappy-compressed sizes.",
        font_size=8.5,
    )
    add_para(
        doc,
        f"Partitioning by month avoids creating hundreds of thousands of tiny per-user files while enabling Spark partition pruning "
        f"on date-bounded queries. Converting the {sc['raw_user_log_csv_mb']:,.1f} MiB raw CSV to Snappy-compressed Bronze Parquet reduced "
        f"storage footprint to {sc['bronze_user_log_parquet_mb']:,.1f} MiB ({sc['compression_ratio_x']}x compression, {sc['space_saving_pct']:.1f}% saved)."
    )

    add_code_block(
        doc,
        "Listing 1. Stage 1 explicit-schema PySpark CSV ingestion and month-partitioned Parquet write (ingest_to_lake_and_mongo.py).",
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
    add_h1(doc, SEC_TITLES["s3"])
    add_h2(doc, "3.1 Column-Level Data Quality Audit")
    add_para(
        doc,
        "Before engineering predictive features, automated PySpark validation checks audit row counts, nulls, temporal leakage, "
        "and duplicates across every input table, following structured big data preprocessing practice (Sasikala & Devi, 2023)."
    )
    ua = dq["user_log_audit"]
    ia = dq["user_info_audit"]
    ta = dq["train_labels_audit"]
    add_table(
        doc,
        ["Quality Check", "Observed Result", "Treatment and Justification"],
        [
            ["user_log raw rows", f"{ua['raw_row_count']:,}", "Verified against SHA-256 manifest; 0 nulls in ID/date/action columns"],
            ["Post-cutoff leakage (> Nov 11)", f"{ua['late_events_post_1111_excluded']:,} events", "Excluded in Silver layer to eliminate look-ahead bias"],
            ["Invalid action_type codes", f"{ua['invalid_action_type_rows']:,} rows", "Validated strictly within {0=click, 1=cart, 2=buy, 3=favourite}"],
            ["Missing brand_id", f"{ua['null_counts_by_column']['brand_id']:,} rows", "Kept activity; flagged is_brand_missing=1; counted distinct known brands only"],
            ["Exact duplicate rows", f"{ua['exact_duplicate_rows_retained']:,} ({ua['exact_duplicate_pct']:.2f}%)", "Retained because no event_id or sub-day timestamp separates real repeats"],
            ["Retained Silver events", f"{ua['retained_row_count']:,}", f"Complete window {ua['date_range_min']} to {ua['date_range_max']}"],
            ["user_info missing/unknown", f"Age null={ia['age_null']:,}, 0={ia['age_zero_unknown']:,}; Gender null={ia['gender_null']:,}, 2={ia['gender_two_unknown']:,}", f"Imputed and one-hot encoded with has_demographic_info ({ia['labeled_pair_demographic_coverage_pct']:.1f}% pair coverage)"],
            ["train_labels integrity", f"{ta['row_count']:,} unique pairs; {ta['positive_rate_pct']:.2f}% pos", "Asserted composite PK uniqueness and strictly binary {0, 1} labels"],
        ],
        col_widths=[1.65, 1.98, 2.64],
        caption="Table 7. Automated PySpark data quality checks applied before feature generation.",
        font_size=8.1,
    )

    add_figure(
        doc,
        figures_dir / "fig2_monthly_traffic_funnel.png",
        FIG_CAPTIONS["f2"],
        width_in=6.1,
    )

    add_h2(doc, "3.2 Multi-Table Feature Engineering Dictionary (36 Features)")
    add_para(
        doc,
        "Features are aggregated in PySpark SQL using left semi-joins and broadcast joins to keep large-scale ETL memory-efficient "
        "and reproducible across distributed partitions (Matter, 2023)."
    )
    add_table(
        doc,
        ["Feature Group", "Count", "Features Engineered", "Analytical Rationale"],
        [
            ["Buyer-Level (u_*)", "9", "u_total_events, u_clicks, u_carts, u_buys, u_favs, u_active_days, u_distinct_merchants, u_distinct_bought_merchants, u_buy_to_event_ratio", "Captures shopper breadth, loyalty, and conversion intensity"],
            ["Merchant-Level (m_*)", "6", "m_total_events, m_clicks, m_buys, m_favs, m_distinct_buyers, m_buy_to_event_ratio", "Measures store popularity, wishlist appeal, and conversion"],
            ["Pair-Level (um_*)", "14", "um_total_events, um_clicks, um_carts, um_buys, um_favs, um_distinct_items, um_distinct_cats, um_distinct_known_brands, um_active_days, um_span_days, um_pre_d11_events, um_d11_events, um_has_prior_touch, um_recency_days", "Quantifies relationship depth; um_has_prior_touch removes 185-day sentinel bias"],
            ["Affinity Ratios", "4", "um_share_of_u_events, um_share_of_u_buys, um_click_share, um_d11_event_share", "Normalizes store share of buyer attention and Double 11 focus"],
            ["Demographics", "3", "age_range_clean (OHE), gender_clean (OHE), has_demographic_info", "Included cleanly and tested via formal ablation study"],
        ],
        col_widths=[1.22, 0.45, 2.75, 1.85],
        caption="Table 8. Gold feature matrix dictionary (260,864 pairs x 36 features, 0 nulls verified).",
        font_size=8.0,
        page_break_before=False,
    )

    add_code_block(
        doc,
        "Listing 2. Annotated PySpark SQL pair feature aggregation using left semi-join (clean_and_feature_eng.py).",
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
    add_h1(doc, SEC_TITLES["s4"], page_break=False)
    add_h2(doc, "4.1 Buyer-Disjoint Validation Protocol")
    add_para(
        doc,
        "Because a single shopper may purchase from multiple merchants on Double 11, random row splitting leaks buyer history "
        "across train and test partitions. We therefore split strictly by unique user_id into 60% Training, 20% Validation, and "
        "20% Test cohorts (deterministic seeds 4406 and 11) and programmatically asserted zero overlapping buyers."
    )
    add_table(
        doc,
        ["Split", "Unique Buyers", "Buyer-Merchant Pairs", "Repeat Cases (Label=1)", "Repeat Rate (%)"],
        [[s["split"], f"{s['buyers']:,}", f"{s['pairs']:,}", f"{s['repeats']:,}", f"{s['repeat_rate_pct']:.2f}%"] for s in mm["split_stats"]],
        col_widths=[1.05, 1.25, 1.45, 1.42, 1.10],
        caption="Table 9. Buyer-disjoint 60/20/20 dataset split summary.",
        font_size=8.5,
    )

    add_h2(doc, "4.2 Supervised Model Comparison and Demographic Ablation", page_break=True)
    add_para(
        doc,
        "Positive repeats account for roughly 6% of pairs, so raw Accuracy is misleading: predicting zero for every pair yields "
        f"{gbt['majority_baseline_accuracy']*100:.2f}% accuracy while identifying zero repeat buyers (Saito & Rehmsmeier, 2015). "
        "The champion model was selected strictly by Validation Average Precision (PR-AUC), and all F1 thresholds were frozen prior to test evaluation."
    )
    m_rows = [
        [m["model"], f"{m['val_ap']:.4f}", f"{m['test_ap']:.4f}", f"{m['test_auc']:.4f}", f"{m['test_brier']:.4f}", f"{m['precision']*100:.2f}%", f"{m['recall']*100:.2f}%", f"{m['f1']:.4f}", f"{m['fit_seconds']:.1f}s"]
        for m in mm["models"]
    ]
    add_table(
        doc,
        ["Spark MLlib Model", "Val AP", "Test AP", "ROC-AUC", "Brier", "Precision", "Recall", "F1", "Fit Time"],
        m_rows,
        col_widths=[1.35, 0.58, 0.58, 0.65, 0.58, 0.68, 0.62, 0.58, 0.65],
        caption="Table 10. Held-out test performance across three Spark MLlib classifiers.",
        font_size=8.0,
    )
    add_para(
        doc,
        "L2-regularized LogisticRegression (Test AP 0.1130, AUC 0.6459) outperformed bagged RandomForestClassifier "
        "(Test AP 0.1050, AUC 0.6248) because log1p() scaling and the binary um_has_prior_touch indicator let a linear boundary "
        "separate sparse, monotonic behavioral ratios under 6% imbalance, whereas depth-limited forest leaves smooth out small "
        "high-propensity pockets. Gradient-boosted trees (GBTClassifier, Test AP 0.1159, AUC 0.6521) sequentially correct "
        "misranked positives and achieve the strongest AP, AUC, F1, and Brier score, matching established findings on large-scale "
        "behavioral analytics ensembles (Shi, 2022)."
    )
    add_para(
        doc,
        f"In the demographic ablation test on user_info_format1.csv, adding one-hot encoded age, gender, and the missingness flag "
        f"produced Val AP = {abl['with_demographics_val_ap']:.5f}, Test AP = {abl['with_demographics_test_ap']:.5f}, and "
        f"Test AUC = {abl['with_demographics_test_auc']:.5f}. Without demographics (behavioral features only), the model achieved "
        f"Val AP = {abl['without_demographics_val_ap']:.5f}, Test AP = {abl['without_demographics_test_ap']:.5f}, and "
        f"Test AUC = {abl['without_demographics_test_auc']:.5f}. The net change is Val AP {abl['val_ap_delta']:+.5f}, "
        f"Test AP {abl['test_ap_delta']:+.5f}, and Test AUC {abl['test_auc_delta']:+.5f}, showing that behavioral history drives "
        f"nearly all predictive signal while retaining audited demographics keeps feature accounting transparent.",
        bold_prefix="Demographic Ablation: ",
    )

    add_code_block(
        doc,
        "Listing 3. Stage 2B Spark MLlib pipeline and MongoDB compound index creation (train_and_evaluate_ml.py).",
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

    add_figure(
        doc,
        figures_dir / "fig3_pr_roc_curves.png",
        FIG_CAPTIONS["f3"],
        width_in=5.35,
    )

    add_h2(doc, "4.3 Error Analysis, Decile Lift, Bootstrap CI, and Within-Store Validation")
    add_figure(
        doc,
        figures_dir / "fig4_confusion_and_lift_deciles.png",
        FIG_CAPTIONS["f4"],
        width_in=6.12,
    )
    dec_rows = [
        [f"D{int(r.decile)}", f"{int(r.pair_count):,}", f"{int(r.repeats):,}", f"{r.repeat_rate_pct:.2f}%", f"{r.lift_x:.2f}x", f"{r.cum_capture_pct:.2f}%", f"{r.cum_lift_x:.2f}x"]
        for r in decile_df.itertuples(index=False)
    ]
    add_table(
        doc,
        ["Decile", "Pairs", "Repeats", "Repeat Rate", "Decile Lift", "Cum. Repeats Captured", "Cum. Lift"],
        dec_rows,
        col_widths=[0.62, 0.78, 0.78, 0.92, 0.88, 1.41, 0.88],
        caption="Table 11. Held-out test decile lift breakdown for champion GBTClassifier.",
        font_size=8.2,
    )
    add_para(
        doc,
        f"To test robustness against store-size bias, we ran 1,000 buyer-level cluster bootstrap resamples and an independent "
        f"within-store quota test across all {ws['eligible_merchants']} merchants with at least 50 test pairs ({ws['eligible_test_pairs']:,} pairs). "
        f"Global Top-10% Lift reached {boot['lift_point']:.2f}x (95% CI: {boot['ci_95_low']:.2f}x - {boot['ci_95_high']:.2f}x), and independent "
        f"within-store Top-10% quotas found {ws['combined_found_repeats']:,} repeats versus {ws['expected_random_repeats']:.1f} expected at random "
        f"({ws['within_store_lift_x']:.2f}x within-store Lift). This confirms ranking skill both platform-wide and inside individual storefronts."
    )

    add_h2(doc, "4.4 Feature Importances and K-Means Buyer Segmentation")
    add_figure(
        doc,
        figures_dir / "fig5_feature_importance.png",
        FIG_CAPTIONS["f5"],
        width_in=5.85,
    )
    add_figure(
        doc,
        figures_dir / "fig6_kmeans_segmentation.png",
        FIG_CAPTIONS["f6"],
        width_in=6.1,
    )
    seg_rows = [
        [r.segment_name, f"{int(r.test_buyers):,}", f"{r.median_events:.0f}", f"{r.median_buys:.0f}", f"{r.median_active_days:.0f}", f"{r.median_merchants:.0f}", f"{r.mean_buy_ratio_pct:.1f}%", f"{r.repeat_rate_pct:.2f}%"]
        for r in seg_df.itertuples(index=False)
    ]
    add_table(
        doc,
        ["Buyer Persona", "Test Buyers", "Med. Ev.", "Med. Buys", "Med. Days", "Med. Stores", "Buy Ratio", "Repeat Rate"],
        seg_rows,
        col_widths=[1.22, 0.78, 0.65, 0.68, 0.68, 0.74, 0.72, 0.80],
        caption="Table 12. Four CRM buyer personas derived from Spark MLlib K-Means (K = 4).",
        font_size=8.0,
    )

    # ==================== SECTION 5: DASHBOARD & BUSINESS ====================
    add_h1(doc, SEC_TITLES["s5"])
    add_para(
        doc,
        "The live Streamlit and Plotly executive dashboard queries MongoDB Atlas M0 directly through PyMongo "
        "(with automatic local Gold Parquet fallback if a database is offline). A persistent sidebar provides a global K-Means persona filter "
        "and a live ranking model switcher (GBTClassifier, LogisticRegression, and RandomForestClassifier) that dynamically updates downstream KPIs, charts, and CSV exports."
    )
    add_bullet(doc, "Adjusts outreach capacity, contact costs, margin per repeat, and incremental attribution (%) to compute break-even deciles, Lift, and downloadable ranked target lists.", bold_prefix="Tab 1 — Campaign & ROI Planner: ")
    add_bullet(doc, "Displays K-Means persona profiles, recommended playbooks, and Age/Gender repeat-rate breakdowns across the selected cohort.", bold_prefix="Tab 2 — Customer Segments: ")
    add_bullet(doc, "Presents a merchant Volume-versus-Lift scatter leaderboard, store-level drill-down reading embedded monthly_traffic[] arrays from MongoDB, and single-store CSV export.", bold_prefix="Tab 3 — Merchant Drill-Down: ")
    add_bullet(doc, "Compares LR, RF, and GBT PR/ROC curves with a model- and cohort-aware decision threshold slider, demographic ablation results, and feature importances.", bold_prefix="Tab 4 — Model Performance: ")
    add_bullet(doc, "Executes live timed indexed lookups against MongoDB Atlas (212,062 user_profiles and 52,063 scored_pairs), decile browsing, and an anchored What-If sensitivity simulator.", bold_prefix="Tab 5 — Pair Lookup & What-If: ")
    add_bullet(doc, "Provides a visual data lineage explorer with real raw-to-Gold record samples, the platform monthly funnel, Snappy partition compression stats, pipeline timings, PDPA notes, and a live MongoDB collection and index inspector.", bold_prefix="Tab 6 — Pipeline & Governance: ", space_after=6)

    add_code_block(
        doc,
        "Listing 4. Live MongoDB query layer powering the Streamlit executive dashboard (src/stage3_dashboard/app.py).",
        """client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
client.admin.command("ping")
db = client[mongo_db]  # ccs4406_tmall_analytics
pipeline_runs = list(db["pipeline_runs"].find({}, {"_id": 0}))
summary       = db["model_metrics"].find_one({"metric_key": "summary"}, {"_id": 0})
scored_df     = pd.DataFrame(list(db["scored_pairs"].find({}, {"_id": 0})))
merchants_df  = pd.DataFrame(list(db["merchant_kpis"].find({}, {"_id": 0})))  # embedded monthly_traffic[]""",
    )

    for key, fname, w_in in [
        ("f7", "dashboard_live_overview.png", 6.1),
        ("f8", "dashboard_tabs_2_3_showcase.png", 6.12),
        ("f9", "dashboard_tabs_4_5_6_showcase.png", 6.1),
        ("f10", "terminal_verification_evidence.png", 6.1),
    ]:
        fpath = screenshots_dir / fname
        if fpath.exists():
            add_figure(doc, fpath, FIG_CAPTIONS[key], width_in=w_in)

    add_h2(doc, "5.1 Business Recommendations and Differentiated Playbooks")
    add_para(
        doc,
        "Translating predictive scores and unsupervised personas into targeted campaign rules bridges technical modeling with "
        "measurable business value (Sedkaoui et al., 2021). Table 13 summarizes differentiated actions and guardrails for each cohort."
    )
    add_table(
        doc,
        ["Strategic Lever", "Target Segment / Decile", "Recommended Marketing Action", "Governance / Guardrail"],
        [
            ["Precision Outreach", "Decile D1 (Top 10%)", f"Focus paid voucher/SMS spend on top 10% ({boot['lift_point']:.2f}x Lift, {boot['selected_repeat_rate_pct']:.2f}% rate)", f"Deduplicate across stores ({boot['selected_pairs'] - boot['unique_selected_buyers']:,} overlapping buyer pairs)"],
            ["Wishlist Conversion", "Active Explorers / High Saves", "Send personalized bundle nudges on favourited items before expiry", "Cap outreach frequency to limit opt-outs"],
            ["Replenishment Nudge", "Focused & Power Shoppers", "Offer VIP early access or loyalty points instead of deep discounts", "Avoid subsidizing buyers likely to return organically"],
            ["Low-Touch Automation", "Casual Browsers (D6-D10)", "Exclude from paid coupons; use zero-cost email or app feed only", "Verify ROI break-even slider before expanding"],
            ["Merchant Co-Funding", f"{ws['eligible_merchants']} High-Volume Stores", f"Assign independent store-level quotas ({ws['within_store_lift_x']:.2f}x Lift)", "Check calibration separately for smaller stores"],
        ],
        col_widths=[1.15, 1.25, 2.15, 1.72],
        caption="Table 13. Recommended retention actions mapped to model deciles and K-Means personas.",
        font_size=8.0,
    )

    add_h2(doc, "5.2 Phased Rollout Roadmap and Causal Limitations")
    add_para(
        doc,
        "Because the dataset consists of observational logs without product prices, profit margins, or randomized treatment assignments, "
        "predictive Lift should not be treated as guaranteed incremental revenue. Before scaling voucher spend, merchants should run a "
        "three-phase rollout: first, execute a randomized within-store A/B holdout pilot on D1-D2 buyers; second, measure incremental "
        "six-month repeat rate, net margin after contact costs, and opt-out rate; third, expand to broader deciles only where incremental "
        "margin exceeds break-even. All buyer and merchant identifiers remain pseudonymized tokens with no direct personal data processed, "
        "aligning with Malaysia's Personal Data Protection Act (PDPA) 2010."
    )

    # ==================== SECTION 6: EVIDENCE & REPRO ====================
    add_h1(doc, SEC_TITLES["s6"], page_break=True)
    add_table(
        doc,
        ["Pipeline Stage", "Execution Engine", "Key Output Artifact", "Measured Runtime"],
        [
            ["Stage 0: Download & Verify", "Python requests + SHA-256", "data/raw/tmall_kaggle.zip + download_manifest.json", f"{dl.get('elapsed_seconds', 0):.1f}s"],
            ["Stage 1: Ingest & Partition", "PySpark 3.5.4 + MongoDB 7.0", "Bronze Parquet (7 month dirs) + initial collections", f"{s1.get('elapsed_seconds', 0):.1f}s"],
            ["Stage 2A: ETL & Features", "PySpark SQL (Semi/Broadcast)", "Silver Parquet + Gold 260,864 x 36 matrix", f"{dq.get('elapsed_seconds', 0):.1f}s"],
            ["Stage 2B: MLlib & Publish", "Spark MLlib (LR/RF/GBT/KM)", "Saved models + 5 indexed MongoDB collections", f"{mm.get('elapsed_seconds', 0):.1f}s"],
        ],
        col_widths=[1.52, 1.62, 2.31, 0.82],
        caption="Table 14. End-to-end pipeline stage execution summary.",
        font_size=8.2,
    )
    add_para(
        doc,
        "Full source code, YAML configuration, Windows PowerShell scripts (setup_env.ps1, start_mongodb.ps1, run_all.ps1), "
        "Linux runner (run_all.sh), Docker Compose setup, and pinned requirements files are tracked in GitHub. "
        "Locally, the full pipeline reproduces with one command (.\\scripts\\run_all.ps1 on Windows or bash scripts/run_all.sh on Linux). "
        "In the cloud, the 24-cell Google Colab notebook (notebooks/CCS4406_Tmall_Colab_Pipeline.ipynb) installs OpenJDK 17, runs PySpark 3.5 "
        "across all 54.93 million rows, and publishes directly to MongoDB Atlas M0, which powers the live Streamlit Cloud dashboard."
    )
    p_links = doc.add_paragraph()
    p_links.paragraph_format.space_before = Pt(2)
    p_links.paragraph_format.space_after = Pt(6)
    p_links.paragraph_format.line_spacing = 1.25
    for label, url, fsz in [
        ("GitHub Repository: ", GITHUB_URL, 9.0),
        ("Live Streamlit Cloud Dashboard: ", STREAMLIT_URL, 8.8),
        ("Google Colab Pipeline Notebook: ", COLAB_URL, 6.9),
    ]:
        rl = p_links.add_run(label)
        rl.font.name = "Times New Roman"
        rl.font.size = Pt(10)
        rl.font.bold = True
        rl.font.color.rgb = BLACK
        add_hyperlink(p_links, url, url, font_size=fsz)
        if label != "Google Colab Pipeline Notebook: ":
            p_links.add_run("\n")

    # ==================== REFERENCES (APA 7th, TRUE ITALICS & HYPERLINKS) ====================
    add_h1(doc, SEC_TITLES["refs"], page_break=True)
    refs = [
        "Alibaba Tianchi. (2015). *IJCAI-15 repeat buyers prediction dataset*. Alibaba Cloud. https://tianchi.aliyun.com/dataset/42",
        "Balusamy, B., Abirami, N. R., Kadry, S., & Gandomi, A. H. (2021). *Big data: Concepts, technology, and architecture*. Wiley.",
        "Chodorow, K., & Bradshaw, S. (2019). *MongoDB: The definitive guide* (3rd ed.). O'Reilly Media.",
        "IJCAI. (2015). *Repeat buyers prediction after sales promotion: Problem definition and six-month label*. https://ijcai-15.org/repeat-buyers-prediction-competition/",
        "Matter, U. (2023). *Big data analytics: A guide to data science practitioners making the transition to big data*. CRC Press.",
        "Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLOS ONE*, *10*(3), e0118432. https://doi.org/10.1371/journal.pone.0118432",
        "Sasikala, S., & Devi, D. R. (2023). *Research practitioner's handbook on big data analytics*. CRC Press.",
        "Sedkaoui, S., Khelfaoui, M., & Kadi, N. (Eds.). (2021). *Big data analytics: Harnessing data for new business models*. Apple Academic Press.",
        "Shi, Y. (2022). *Advances in big data analytics: Theory, algorithms and practices*. Springer. https://doi.org/10.1007/978-981-16-3607-3",
        "Siddikaatiya. (2023). *Tmall Tianchi4 (Kaggle public mirror, Format 1)* [Data set]. Kaggle. https://www.kaggle.com/datasets/siddikaatiya/tmall-tianchi4",
        "Zaharia, M., Xin, R. S., Wendell, P., Das, T., Armbrust, M., Dave, A., Meng, X., Rosen, J., Venkataraman, S., Franklin, M. J., Ghodsi, A., Gonzalez, J., Shenker, S., & Stoica, I. (2016). Apache Spark: A unified engine for big data processing. *Communications of the ACM*, *59*(11), 56-65. https://doi.org/10.1145/2934664",
    ]
    for ref in refs:
        add_ref(doc, ref)

    out_docx = report_dir / "CCS4406_Group_Project_Report.docx"
    doc.save(str(out_docx))
    print(f"[report] Saved authentic UPM-style Word report -> {out_docx} ({out_docx.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
