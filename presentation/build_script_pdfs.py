"""Convert Markdown presentation scripts into clean, pure-black printable Word DOCX files for PDF export."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT_TEMP = ROOT / "outputs" / "logs"
OUT_TEMP.mkdir(parents=True, exist_ok=True)

BLACK = RGBColor(0, 0, 0)
HEX_GRID = "000000"
HEX_BOX_BG = "F6F6F6"
HEX_CODE_BG = "F3F3F3"
HEX_LINK = "0563C1"


def set_run_fonts(run, ascii_font: str = "Times New Roman", east_asia_font: str = "Microsoft YaHei", size_pt: float = 10.0, bold: bool = False, italic: bool = False) -> None:
    run.font.name = ascii_font
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = BLACK
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia_font)
    rFonts.set(qn("w:cs"), ascii_font)


def set_cell_bg(cell, hex_color: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=55, bottom=55, left=80, right=80) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_grid_borders(table, color: str = HEX_GRID, sz: str = "4") -> None:
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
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


def add_page_number(paragraph) -> None:
    for fld_type, text in (("begin", None), (None, "PAGE"), ("separate", None), ("end", None)):
        r = paragraph.add_run()
        set_run_fonts(r, size_pt=9.5)
        if fld_type:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), fld_type)
            r._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = f" {text} "
            r._r.append(it)


def add_hyperlink(paragraph, text: str, url: str, font_size: float = 8.5) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    rPr.append(rFonts)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), HEX_LINK)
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


INLINE_PAT = re.compile(r"(\[[^\]]+\]\(https?://[^)]+\)|\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*|https?://[^\s)>]+)")


def add_inline_md(paragraph, text: str, size_pt: float = 10.0, base_bold: bool = False, base_italic: bool = False) -> None:
    pos = 0
    for m in INLINE_PAT.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos : m.start()])
            set_run_fonts(r, size_pt=size_pt, bold=base_bold, italic=base_italic)
        tok = m.group(0)
        if tok.startswith("[") and "](" in tok and tok.endswith(")"):
            label, url = tok[1:-1].split("](", 1)
            add_hyperlink(paragraph, label, url, font_size=max(size_pt - 0.5, 7.5))
        elif tok.startswith("http://") or tok.startswith("https://"):
            add_hyperlink(paragraph, tok, tok, font_size=min(size_pt - 0.5, 8.2))
        elif tok.startswith("**") and tok.endswith("**"):
            inner = tok[2:-2]
            add_inline_md(paragraph, inner, size_pt=size_pt, base_bold=True, base_italic=base_italic)
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            set_run_fonts(r, ascii_font="Consolas", size_pt=max(size_pt - 0.8, 7.8), bold=base_bold, italic=False)
        elif tok.startswith("*") and tok.endswith("*"):
            add_inline_md(paragraph, tok[1:-1], size_pt=size_pt, base_bold=base_bold, base_italic=True)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        set_run_fonts(r, size_pt=size_pt, bold=base_bold, italic=base_italic)


def parse_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    def split_row(ln: str) -> list[str]:
        s = ln.strip().strip("|")
        return [c.strip() for c in s.split("|")]
    headers = split_row(lines[0])
    rows = []
    for ln in lines[2:]:
        if ln.strip().startswith("|"):
            r = split_row(ln)
            while len(r) < len(headers):
                r.append("")
            rows.append(r[: len(headers)])
    return headers, rows


def infer_col_widths(n_cols: int, total_w: float = 6.57) -> list[float]:
    if n_cols == 6:
        return [0.42, 0.90, 1.48, 0.95, 2.07, 0.75]
    if n_cols == 4:
        return [0.62, 1.25, 2.40, 2.30]
    if n_cols == 3:
        return [1.05, 2.52, 3.00]
    return [round(total_w / n_cols, 3)] * n_cols


def build_docx_from_md(md_path: Path, out_docx: Path, is_english_only: bool = False) -> None:
    md_text = md_path.read_text(encoding="utf-8")
    lines = md_text.splitlines()

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.27)
    sec.page_height = Inches(11.69)
    sec.top_margin = Inches(0.80)
    sec.bottom_margin = Inches(0.80)
    sec.left_margin = Inches(0.85)
    sec.right_margin = Inches(0.85)
    sec.different_first_page_header_footer = False
    sec.header.paragraphs[0].text = ""
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(fp)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10)
    normal.font.color.rgb = BLACK

    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if not stripped:
            i += 1
            continue

        # Horizontal rule -> light spacer (no heavy decorative line)
        if stripped == "---":
            sp = doc.add_paragraph()
            sp.paragraph_format.space_before = Pt(0)
            sp.paragraph_format.space_after = Pt(4)
            i += 1
            continue

        # Code block
        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # closing ```
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            set_grid_borders(tbl, color="888888", sz="4")
            tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            cell = tbl.rows[0].cells[0]
            set_cell_bg(cell, HEX_CODE_BG)
            set_cell_margins(cell, top=60, bottom=60, left=90, right=90)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.10
            r = p.add_run("\n".join(code_lines))
            set_run_fonts(r, ascii_font="Consolas", size_pt=8.0)
            set_fixed_table_widths(tbl, [6.57])
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(3)
            continue

        # Table
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            tlines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tlines.append(lines[i])
                i += 1
            headers, rows = parse_table(tlines)
            widths = infer_col_widths(len(headers))
            tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            set_grid_borders(tbl, color=HEX_GRID, sz="4")
            hdr_trPr = tbl.rows[0]._tr.get_or_add_trPr()
            hdr_trPr.append(OxmlElement("w:tblHeader"))
            hdr_trPr.append(OxmlElement("w:cantSplit"))
            for j, h in enumerate(headers):
                c = tbl.rows[0].cells[j]
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_margins(c, top=48, bottom=48, left=60, right=60)
                p = c.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.10
                add_inline_md(p, h, size_pt=8.5, base_bold=True)
            for ri, rdata in enumerate(rows):
                row = tbl.rows[ri + 1]
                row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
                for j, val in enumerate(rdata):
                    c = row.cells[j]
                    c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                    set_cell_margins(c, top=42, bottom=42, left=60, right=60)
                    p = c.paragraphs[0]
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.line_spacing = 1.12
                    add_inline_md(p, val, size_pt=8.2)
            set_fixed_table_widths(tbl, widths)
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(4)
            continue

        # Blockquote -> clean bordered verbatim script box
        if stripped.startswith(">"):
            qlines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                qlines.append(lines[i].strip()[1:].lstrip())
                i += 1
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            set_grid_borders(tbl, color="AAAAAA", sz="4")
            tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            cell = tbl.rows[0].cells[0]
            set_cell_bg(cell, HEX_BOX_BG)
            set_cell_margins(cell, top=60, bottom=60, left=105, right=100)
            for q_idx, qln in enumerate(qlines):
                p = cell.paragraphs[0] if q_idx == 0 else cell.add_paragraph()
                p.paragraph_format.space_after = Pt(2 if q_idx < len(qlines) - 1 else 0)
                p.paragraph_format.line_spacing = 1.18
                add_inline_md(p, qln, size_pt=9.6)
            set_fixed_table_widths(tbl, [6.57])
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(3)
            continue

        # Headings
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            add_inline_md(p, stripped[2:], size_pt=15, base_bold=True)
            i += 1
            continue
        if stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(11)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_inline_md(p, stripped[3:], size_pt=12.5, base_bold=True)
            i += 1
            continue
        if stripped.startswith("### "):
            is_part = stripped.startswith("### PART ")
            p = doc.add_paragraph()
            p.paragraph_format.page_break_before = is_part
            p.paragraph_format.space_before = Pt(0 if is_part else 9)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            add_inline_md(p, stripped[4:], size_pt=11.5, base_bold=True)
            i += 1
            continue
        if stripped.startswith("#### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_inline_md(p, stripped[5:], size_pt=10.5, base_bold=True)
            i += 1
            continue

        # Bullet / numbered list
        m_num = re.match(r"^(\d+)\.\s+(.*)$", raw.lstrip())
        if stripped.startswith("- ") or stripped.startswith("* "):
            indent_lvl = (len(raw) - len(raw.lstrip())) // 2
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.28 + 0.18 * indent_lvl)
            p.paragraph_format.first_line_indent = Inches(-0.14)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.15
            rb = p.add_run("• ")
            set_run_fonts(rb, size_pt=9.6)
            add_inline_md(p, stripped[2:], size_pt=9.6)
            i += 1
            continue
        if m_num:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.26)
            p.paragraph_format.first_line_indent = Inches(-0.20)
            p.paragraph_format.space_after = Pt(3.0)
            p.paragraph_format.line_spacing = 1.15
            rn = p.add_run(f"{m_num.group(1)}. ")
            set_run_fonts(rn, size_pt=9.6, bold=True)
            add_inline_md(p, m_num.group(2), size_pt=9.6)
            i += 1
            continue

        # Plain paragraph (keep bold metadata lines tight)
        p = doc.add_paragraph()
        is_meta = stripped.startswith("**") and ":" in stripped[:30]
        p.paragraph_format.space_after = Pt(2.0 if is_meta else 4.0)
        p.paragraph_format.line_spacing = 1.15
        if stripped in ("**English Verbatim:**", "**中文对照：**"):
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(3.0)
        add_inline_md(p, stripped, size_pt=9.8)
        i += 1

    doc.save(str(out_docx))
    print(f"[script-docx] Saved {out_docx.name} ({out_docx.stat().st_size:,} bytes) | EN-only={is_english_only}")


if __name__ == "__main__":
    build_docx_from_md(
        ROOT / "presentation" / "Presentation_Script_15min_EN.md",
        OUT_TEMP / "Presentation_Script_15min_EN_temp.docx",
        is_english_only=True,
    )
    build_docx_from_md(
        ROOT / "presentation" / "Presentation_Script_15min.md",
        OUT_TEMP / "Presentation_Script_15min_temp.docx",
        is_english_only=False,
    )
