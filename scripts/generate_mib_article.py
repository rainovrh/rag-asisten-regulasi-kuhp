#!/usr/bin/env python3
"""
Generator Naskah Artikel Jurnal Ilmiah Target Jurnal Media Informatika Budidarma (MIB - SINTA 3).

Menyusun paper/draft/Draft_Artikel_MIB_Rainova.docx berbasis template asli
paper/templates/Template MIB 2023.docx tanpa teks instruksi merah template,
menarik metrik dan tabel secara langsung dari logs/comparison/ dan data/,
mengintegrasikan grafik 300 DPI dari paper/figures/, menyusun persamaan OMML
bawaan Word, serta menjalankan audit otomatis jumlah kata dan kelengkapan syarat MIB.
"""

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = PROJECT_ROOT / "paper" / "templates" / "Template MIB 2023.docx"
FIGURES_DIR = PROJECT_ROOT / "paper" / "figures"
COMPARISON_DIR = PROJECT_ROOT / "logs" / "comparison"
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DOCX = PROJECT_ROOT / "paper" / "draft" / "Draft_Artikel_MIB_Rainova.docx"

FONT_NAME = "Times New Roman"
MATH_FONT = "Cambria Math"
BLACK = RGBColor(0x00, 0x00, 0x00)
USABLE_WIDTH_CM = 16.0  # A4 21.0 - Left 3.0 - Right 2.0

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


# =============================================================================
# UTILITAS XML, TABEL MIB, EQUATION OMML & TIPOGRAFI
# =============================================================================

def clear_template_body(doc: Document) -> None:
    """Menghapus seluruh paragraf dan tabel bawaan template (termasuk teks merah instruksi)."""
    for tbl in list(doc.tables):
        el = tbl._element
        el.getparent().remove(el)
    for p in list(doc.paragraphs):
        el = p._element
        el.getparent().remove(el)


def configure_mib_page_and_footer(doc: Document, first_author_short: str = "Rainova Rahaniawan") -> None:
    """Memastikan margin MIB 2023 terpenuhi dan memperbarui nama penulis pada footer."""
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(3.0)
    sec.left_margin = Cm(3.0)
    sec.bottom_margin = Cm(1.5)
    sec.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = Pt(10)
    normal.font.color.rgb = BLACK
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_NAME)

    # Perbarui placeholder First Author & tahun pada footer bawaan template MIB
    for p in sec.footer.paragraphs:
        for r in p.runs:
            if r.text == "First ":
                r.text = f"{first_author_short}"
            elif r.text == "Author":
                r.text = ""
            elif r.text == "3":
                r.text = "6"


def count_words(text: str) -> int:
    """Menghitung jumlah kata bersih (mengabaikan markup *bold*/*italic* dan spasi berlebih)."""
    clean = re.sub(r"[*_`]", "", text)
    return len(re.findall(r"\S+", clean))


def add_run(
    p: Any,
    text: str,
    size_pt: float = 10.0,
    bold: bool = False,
    italic: bool = False,
    superscript: bool = False,
    color: RGBColor = BLACK,
) -> Any:
    """Menambahkan run teks Times New Roman berformat konsisten."""
    r = p.add_run(text)
    r.font.name = FONT_NAME
    r.font.size = Pt(size_pt)
    r.bold = bold
    r.italic = italic
    r.font.superscript = superscript
    r.font.color.rgb = color
    return r


def add_rich_runs(p: Any, text: str, size_pt: float = 10.0, base_bold: bool = False, base_italic: bool = False) -> None:
    """Mem-parsing penanda **bold**, *italic*, `code`, _{sub}, dan ^{sup} secara rekursif tanpa artefak."""
    token_pattern = re.compile(r"(\*\*(?:(?!\*\*).)+\*\*|\*(?:(?!\*).)+\*|`[^`]+`|_\{[^}]+\}|\^\{[^}]+\})")
    pos = 0
    for m in token_pattern.finditer(text):
        if m.start() > pos:
            add_run(p, text[pos:m.start()], size_pt=size_pt, bold=base_bold, italic=base_italic)
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            add_rich_runs(p, tok[2:-2], size_pt=size_pt, base_bold=True, base_italic=base_italic)
        elif tok.startswith("*") and tok.endswith("*"):
            add_rich_runs(p, tok[1:-1], size_pt=size_pt, base_bold=base_bold, base_italic=True)
        elif tok.startswith("`") and tok.endswith("`"):
            add_run(p, tok[1:-1], size_pt=size_pt, bold=base_bold, italic=base_italic)
        elif tok.startswith("_{") and tok.endswith("}"):
            r = add_run(p, tok[2:-1], size_pt=size_pt, bold=base_bold, italic=base_italic)
            r.font.subscript = True
        elif tok.startswith("^{") and tok.endswith("}"):
            r = add_run(p, tok[2:-1], size_pt=size_pt, bold=base_bold, italic=base_italic)
            r.font.superscript = True
        pos = m.end()
    if pos < len(text):
        add_run(p, text[pos:], size_pt=size_pt, bold=base_bold, italic=base_italic)


def add_body_paragraph(
    doc: Document,
    text: str,
    space_before_pt: float = 0.0,
    space_after_pt: float = 4.0,
    first_line_indent_cm: float = 0.0,
) -> Any:
    """Menambahkan paragraf isi TNR 10 pt spasi tunggal rata kanan-kiri (Justify)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(space_before_pt)
    pf.space_after = Pt(space_after_pt)
    if first_line_indent_cm:
        pf.first_line_indent = Cm(first_line_indent_cm)
    add_rich_runs(p, text, size_pt=10.0)
    return p


def add_letter_list_item(doc: Document, letter: str, text: str) -> Any:
    """Menambahkan daftar huruf kecil a, b, c menjorok 5 mm sesuai aturan MIB."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.left_indent = Cm(0.5)
    pf.first_line_indent = Cm(-0.5)
    pf.space_before = Pt(0)
    pf.space_after = Pt(2)
    add_run(p, f"{letter}.\t", size_pt=10.0)
    add_rich_runs(p, text, size_pt=10.0)
    return p


def add_section_heading(doc: Document, title: str, align_center: bool = True, before_pt: float = 18.0) -> Any:
    """Menambahkan judul bab utama MIB (TNR 13 pt, Bold, UPPERCASE, Before 18 pt, After 6 pt)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align_center else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(before_pt)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    add_run(p, title, size_pt=13.0, bold=True)
    return p


def add_subsection_heading(doc: Document, title: str) -> Any:
    """Menambahkan subjudul MIB (TNR 10 pt, Bold, Left, Before 6 pt, After 6 pt)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(6)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    add_run(p, title, size_pt=10.0, bold=True)
    return p


# =============================================================================
# HELPER EQUATION OMML (WORD EQUATION EDITOR)
# =============================================================================

def _m_tag(local: str) -> str:
    return f"{{{M_NS}}}{local}"


def _w_tag(local: str) -> str:
    return f"{{{W_NS}}}{local}"


def _m_rpr(italic: bool = True, size_half_pt: int = 20) -> etree._Element:
    rpr = etree.Element(_w_tag("rPr"))
    rfonts = etree.SubElement(rpr, _w_tag("rFonts"))
    rfonts.set(_w_tag("ascii"), MATH_FONT)
    rfonts.set(_w_tag("hAnsi"), MATH_FONT)
    rfonts.set(_w_tag("cs"), FONT_NAME)
    if not italic:
        sty = etree.SubElement(rpr, _m_tag("sty"))
        sty.set(_m_tag("val"), "p")
    sz = etree.SubElement(rpr, _w_tag("sz"))
    sz.set(_w_tag("val"), str(size_half_pt))
    szcs = etree.SubElement(rpr, _w_tag("szCs"))
    szcs.set(_w_tag("val"), str(size_half_pt))
    return rpr


def mr(text: str, italic: bool = True) -> etree._Element:
    """Membuat node m:r (math run) kompatibel dengan Word Equation Editor."""
    el = etree.Element(_m_tag("r"))
    if not italic:
        mrpr = etree.SubElement(el, _m_tag("rPr"))
        sty = etree.SubElement(mrpr, _m_tag("sty"))
        sty.set(_m_tag("val"), "p")
    el.append(_m_rpr(italic=italic))
    t = etree.SubElement(el, _m_tag("t"))
    t.text = text
    return el


def mfrac(num_nodes: List[etree._Element], den_nodes: List[etree._Element]) -> etree._Element:
    """Membuat pecahan matematika m:f."""
    f = etree.Element(_m_tag("f"))
    num = etree.SubElement(f, _m_tag("num"))
    for n in num_nodes:
        num.append(n)
    den = etree.SubElement(f, _m_tag("den"))
    for d in den_nodes:
        den.append(d)
    return f


def msub(base_nodes: List[etree._Element], sub_nodes: List[etree._Element]) -> etree._Element:
    """Membuat subskrip matematika m:sSub."""
    el = etree.Element(_m_tag("sSub"))
    e = etree.SubElement(el, _m_tag("e"))
    for b in base_nodes:
        e.append(b)
    sub = etree.SubElement(el, _m_tag("sub"))
    for s in sub_nodes:
        sub.append(s)
    return el


def msup(base_nodes: List[etree._Element], sup_nodes: List[etree._Element]) -> etree._Element:
    """Membuat superskrip matematika m:sSup."""
    el = etree.Element(_m_tag("sSup"))
    e = etree.SubElement(el, _m_tag("e"))
    for b in base_nodes:
        e.append(b)
    sup = etree.SubElement(el, _m_tag("sup"))
    for s in sup_nodes:
        sup.append(s)
    return el


def mnary_sum(sub_nodes: List[etree._Element], sup_nodes: List[etree._Element], body_nodes: List[etree._Element]) -> etree._Element:
    """Membuat operator sigma (summation) dengan batas bawah dan atas."""
    el = etree.Element(_m_tag("nary"))
    pr = etree.SubElement(el, _m_tag("naryPr"))
    chr_el = etree.SubElement(pr, _m_tag("chr"))
    chr_el.set(_m_tag("val"), "\u2211")
    lim_loc = etree.SubElement(pr, _m_tag("limLoc"))
    lim_loc.set(_m_tag("val"), "undOvr")
    sub = etree.SubElement(el, _m_tag("sub"))
    for s in sub_nodes:
        sub.append(s)
    sup = etree.SubElement(el, _m_tag("sup"))
    for sp in sup_nodes:
        sup.append(sp)
    e = etree.SubElement(el, _m_tag("e"))
    for b in body_nodes:
        e.append(b)
    return el


def add_omml_equation(doc: Document, omath_children: List[etree._Element], eq_num: str) -> Any:
    """Menyisipkan persamaan native Word OMML terpusat dengan nomor (eq_num) rata kanan."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(5)
    pf.space_after = Pt(5)
    pf.tab_stops.add_tab_stop(Cm(USABLE_WIDTH_CM / 2.0), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(Cm(USABLE_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)

    r_tab1 = p.add_run("\t")
    r_tab1.font.name = FONT_NAME
    r_tab1.font.size = Pt(10)

    omath = etree.Element(_m_tag("oMath"))
    for ch in omath_children:
        omath.append(ch)
    p._p.append(omath)

    r_tab2 = p.add_run(f"\t({eq_num})")
    r_tab2.font.name = FONT_NAME
    r_tab2.font.size = Pt(10)
    return p


# =============================================================================
# HELPER TABEL & GAMBAR GAYA MIB 2023 (TANPA GARIS VERTIKAL)
# =============================================================================

def enforce_fixed_widths(table: Any, widths_cm: List[float]) -> None:
    """Menetapkan lebar kolom OOXML eksak pada tblW, tblLayout fixed, tblGrid, dan tcW."""
    col_dxa = [int(round(w * 566.929)) for w in widths_cm]
    total_dxa = sum(col_dxa)
    tblPr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout", "w:tblBorders"):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    # Gaya tabel MIB: garis horizontal atas & bawah tabel, TANPA garis vertikal maupun insideH
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            f'  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f"</w:tblBorders>"
        )
    )
    tblGrid = table._tbl.tblGrid
    for old in list(tblGrid):
        tblGrid.remove(old)
    for w_dxa in col_dxa:
        tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{w_dxa}"/>'))
    for row in table.rows:
        for idx, w_dxa in enumerate(col_dxa):
            tcPr = row.cells[idx]._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{w_dxa}" w:type="dxa"/>'))


def style_mib_table(
    doc: Document,
    caption_num: int,
    caption_title: str,
    headers: List[str],
    widths_cm: List[float],
    rows_data: List[List[str]],
    center_cols: Optional[set] = None,
    bold_rows: Optional[set] = None,
    font_size_pt: float = 8.5,
    caption_label: str = "Tabel",
) -> None:
    """Membuat judul tabel rata tengah dan tabel tanpa garis vertikal sesuai Template MIB."""
    center_cols = center_cols or set()
    bold_rows = bold_rows or set()

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p_cap.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(6)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    add_run(p_cap, f"{caption_label} {caption_num}. ", size_pt=9.5, bold=True)
    add_rich_runs(p_cap, caption_title, size_pt=9.5)

    table = doc.add_table(rows=1 + len(rows_data), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    enforce_fixed_widths(table, widths_cm)

    # Baris Header
    hdr_row = table.rows[0]
    hdr_trPr = hdr_row._tr.get_or_add_trPr()
    hdr_trPr.append(OxmlElement("w:tblHeader"))
    hdr_trPr.append(OxmlElement("w:cantSplit"))
    for c_idx, h_txt in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                f'  <w:left w:val="none"/><w:right w:val="none"/>'
                f"</w:tcBorders>"
            )
        )
        tcMar = parse_xml(
            f'<w:tcMar {nsdecls("w")}><w:top w:w="55" w:type="dxa"/><w:bottom w:w="55" w:type="dxa"/>'
            f'<w:left w:w="65" w:type="dxa"/><w:right w:w="65" w:type="dxa"/></w:tcMar>'
        )
        tcPr.append(tcMar)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_rich_runs(p, h_txt, size_pt=font_size_pt, base_bold=True)

    # Baris Data
    last_idx = len(rows_data) - 1
    for r_idx, row_vals in enumerate(rows_data):
        row = table.rows[r_idx + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        is_bold_row = r_idx in bold_rows
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            tcPr = cell._tc.get_or_add_tcPr()
            bot_bdr = '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>' if r_idx == last_idx else '<w:bottom w:val="none"/>'
            tcPr.append(
                parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    f'  <w:top w:val="none"/>{bot_bdr}'
                    f'  <w:left w:val="none"/><w:right w:val="none"/>'
                    f"</w:tcBorders>"
                )
            )
            tcMar = parse_xml(
                f'<w:tcMar {nsdecls("w")}><w:top w:w="40" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/>'
                f'<w:left w:w="65" w:type="dxa"/><w:right w:w="65" w:type="dxa"/></w:tcMar>'
            )
            tcPr.append(tcMar)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_rich_runs(p, str(val), size_pt=font_size_pt, base_bold=is_bold_row)

    # Spasi kecil sesudah tabel
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(4)
    p_sp.paragraph_format.line_spacing = 1.0


def add_algorithm_block(
    doc: Document,
    alg_num: int,
    alg_title: str,
    input_desc: str,
    output_desc: str,
    steps: List[str],
    caption_label: str = "Algoritma",
    in_label: str = "Input",
    out_label: str = "Output",
) -> None:
    """Menyisipkan blok pseudocode akademis bernomor baris bergaris horizontal standar IEEE/MIB."""
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p_cap.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(4)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    add_run(p_cap, f"{caption_label} {alg_num}. ", size_pt=9.0, bold=True)
    add_rich_runs(p_cap, alg_title, size_pt=9.0, base_bold=True)

    n_rows = 2 + len(steps)
    table = doc.add_table(rows=n_rows, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    enforce_fixed_widths(table, [1.25, 14.75])

    def _set_cell(cell: Any, top_sz: int, bot_sz: int, align: Any, txt: str, bold: bool = False, keep_next: bool = False) -> None:
        cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        tcPr = cell._tc.get_or_add_tcPr()
        top_xml = f'<w:top w:val="single" w:sz="{top_sz}" w:space="0" w:color="000000"/>' if top_sz else '<w:top w:val="none"/>'
        bot_xml = f'<w:bottom w:val="single" w:sz="{bot_sz}" w:space="0" w:color="000000"/>' if bot_sz else '<w:bottom w:val="none"/>'
        tcPr.append(parse_xml(f'<w:tcBorders {nsdecls("w")}>{top_xml}{bot_xml}<w:left w:val="none"/><w:right w:val="none"/></w:tcBorders>'))
        tcPr.append(
            parse_xml(
                f'<w:tcMar {nsdecls("w")}><w:top w:w="22" w:type="dxa"/><w:bottom w:w="22" w:type="dxa"/>'
                f'<w:left w:w="45" w:type="dxa"/><w:right w:w="45" w:type="dxa"/></w:tcMar>'
            )
        )
        p = cell.paragraphs[0]
        p.alignment = align
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if keep_next:
            p.paragraph_format.keep_with_next = True
        add_rich_runs(p, txt, size_pt=8.2, base_bold=bold)

    # Baris Input & Output (keep_with_next menjaga algoritma tetap utuh satu halaman)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    _set_cell(table.rows[0].cells[0], 8, 0, WD_ALIGN_PARAGRAPH.LEFT, f"**{in_label}:**", keep_next=True)
    _set_cell(table.rows[0].cells[1], 8, 0, WD_ALIGN_PARAGRAPH.LEFT, input_desc, keep_next=True)
    table.rows[1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    _set_cell(table.rows[1].cells[0], 0, 4, WD_ALIGN_PARAGRAPH.LEFT, f"**{out_label}:**", keep_next=True)
    _set_cell(table.rows[1].cells[1], 0, 4, WD_ALIGN_PARAGRAPH.LEFT, output_desc, keep_next=True)

    for idx, stmt in enumerate(steps, start=1):
        row = table.rows[1 + idx]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        bot_sz = 8 if idx == len(steps) else 0
        kn = idx < len(steps)
        _set_cell(row.cells[0], 0, bot_sz, WD_ALIGN_PARAGRAPH.RIGHT, f"{idx}:", keep_next=kn)
        _set_cell(row.cells[1], 0, bot_sz, WD_ALIGN_PARAGRAPH.LEFT, stmt, keep_next=kn)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(3)
    p_sp.paragraph_format.line_spacing = 1.0


def add_mib_figure(
    doc: Document,
    fig_path: Path,
    fig_num: int,
    caption_title: str,
    width_cm: float = 15.2,
    caption_label: str = "Gambar",
) -> None:
    """Menyisipkan gambar beresolusi tinggi rata tengah dengan keterangan berurutan MIB."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.line_spacing = 1.0
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(fig_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.line_spacing = 1.0
    add_run(p_cap, f"{caption_label} {fig_num}. ", size_pt=9.5, bold=True)
    add_rich_runs(p_cap, caption_title, size_pt=9.5)


# =============================================================================
# PEMUATAN DATA EKSPERIMEN AKTUAL DARI REPOSITORI (READ-ONLY)
# =============================================================================

def load_all_metrics() -> Dict[str, Any]:
    """Memuat metrik aktual dari CSV & JSON repositori agar angka 100% terverifikasi."""
    df_full = list(csv.DictReader(open(COMPARISON_DIR / "milestone2_full_comparison.csv", encoding="utf-8")))
    df_thr = list(csv.DictReader(open(COMPARISON_DIR / "milestone2_threshold_analysis.csv", encoding="utf-8")))
    df_add = list(csv.DictReader(open(COMPARISON_DIR / "milestone2_additional_tests.csv", encoding="utf-8")))
    df_gen = list(csv.DictReader(open(COMPARISON_DIR / "evaluasi_lengkap_skripsi_bab4.csv", encoding="utf-8")))
    df_abl = list(csv.DictReader(open(COMPARISON_DIR / "ringkasan_studi_ablasi_bab4.csv", encoding="utf-8")))

    with open(DATA_DIR / "processed" / "kuhp_corpus_complete.json", encoding="utf-8") as f:
        corpus_meta = json.load(f).get("metadata", {})
    with open(DATA_DIR / "processed" / "kuhp_chunks_hierarchical.json", encoding="utf-8") as f:
        hier_chunks = json.load(f)

    n_gen = len(df_gen)
    ar_mean = sum(float(r["RAGAS_Answer_Relevance"]) for r in df_gen) / n_gen * 100.0
    faith_vals = sorted(float(r["RAGAS_Faithfulness"]) for r in df_gen)
    faith_mean = sum(faith_vals) / n_gen * 100.0
    faith_med = ((faith_vals[24] + faith_vals[25]) / 2.0) * 100.0
    ca_mean = sum(float(r["Citation_Accuracy"]) for r in df_gen) / n_gen * 100.0
    strict_cnt = sum(1 for r in df_gen if r["Grounding_Status"] == "STRICTLY_GROUNDED")
    warn_cnt = n_gen - strict_cnt

    return {
        "full_comparison": df_full,
        "threshold": df_thr,
        "additional_tests": df_add,
        "ablation": df_abl,
        "corpus_meta": corpus_meta,
        "n_hier_chunks": len(hier_chunks),
        "gen": {
            "n": n_gen,
            "ar_mean": ar_mean,
            "faith_mean": faith_mean,
            "faith_med": faith_med,
            "ca_mean": ca_mean,
            "strict_cnt": strict_cnt,
            "warn_cnt": warn_cnt,
        },
    }


def fmt_comma(val_str: str) -> str:
    """Mengonversi pemisah desimal titik menjadi koma gaya penulisan ilmiah Indonesia."""
    return val_str.replace(".", ",")


# =============================================================================
# KONTEN MANUSKRIP & DAFTAR REFERENSI (IEEE, 25 SUMBER TERVERIFIKASI)
# =============================================================================

REFERENCES_IEEE = [
    'Republik Indonesia, *Undang-Undang Republik Indonesia Nomor 1 Tahun 2023 tentang Kitab Undang-Undang Hukum Pidana*, Lembaran Negara Republik Indonesia Tahun 2023 Nomor 1, Jakarta: Kementerian Sekretariat Negara RI, 2023.',
    'M. Hindi, L. Mohammed, O. Maaz, and A. Alwarafy, "Enhancing the precision and interpretability of retrieval-augmented generation (RAG) in legal technology: A survey," *IEEE Access*, vol. 13, 2025. [PERLU VERIFIKASI MENDELEY: lengkapi halaman dan DOI]',
    'P. Lewis, E. Perez, A. Piktus, F. Petroni, V. Karpukhin, N. Goyal, et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 33, pp. 9459–9474, 2020.',
    'C. Niu, Y. Wu, J. Zhu, S. Xu, K. Shum, R. Zhong, et al., "RAGTruth: A hallucination corpus for developing trustworthy retrieval-augmented language models," in *Proc. 62nd Annual Meeting of the Association for Computational Linguistics (ACL)*, pp. 10862–10878, 2024.',
    'P. Béchard and O. M. Ayala, "Reducing hallucination in structured outputs via retrieval-augmented generation," *arXiv preprint arXiv:2404.08189*, 2024.',
    'W. Zhang and J. Zhang, "Hallucination mitigation for retrieval-augmented large language models: A review," *Mathematics*, vol. 13, no. 5, art. 856, 2025.',
    'S. Wu, J. Tang, B. Yang, A. Wang, K. Jia, J. Yu, et al., "Not all languages are equal: Insights into multilingual retrieval-augmented generation," *arXiv preprint arXiv:2410.21970*, 2024.',
    'H. Tohir, N. Merlina, and M. Haris, "Utilizing retrieval-augmented generation in large language models to enhance Indonesian language NLP," *JITK (Jurnal Ilmu Pengetahuan dan Teknologi Komputer)*, vol. 10, no. 2, 2024. [PERLU VERIFIKASI MENDELEY: lengkapi halaman dan DOI]',
    'S. Ajay Mukund and K. S. Easwarakumar, "Optimizing legal text summarization through dynamic retrieval-augmented generation and domain-specific adaptation," *Symmetry*, vol. 17, no. 5, art. 633, 2025.',
    'N. Pipitone and G. H. Alami, "LegalBench-RAG: A benchmark for retrieval-augmented generation in the legal domain," *arXiv preprint arXiv:2408.10343*, 2024.',
    'N. Wiratunga, R. Abeyratne, L. Jayawardena, K. Martin, S. Massie, et al., "CBR-RAG: Case-based reasoning for retrieval augmented generation in LLMs for legal question answering," in *International Conference on Case-Based Reasoning (ICCBR)*, pp. 445–460, 2024.',
    'A. Chouhan and M. Gertz, "LexDrafter: Terminology drafting for legislative documents using retrieval augmented generation," *arXiv preprint arXiv:2403.16295*, 2024.',
    'A. Kshirsagar, "Enhancing RAG performance through chunking and text splitting techniques," *International Journal of Scientific Research in Computer Science, Engineering and Information Technology*, vol. 10, no. 5, pp. 151–158, 2024.',
    'J. Zhao, Z. Ji, Y. Feng, et al., "Meta-chunking: Learning text segmentation and semantic completion via logical perception," *arXiv preprint*, 2024. [PERLU VERIFIKASI MENDELEY: lengkapi ID arXiv]',
    'Z. Zhong, X. Zhang, H. Liu, X. Cui, and Z. Qin, "Mix-of-Granularity: Optimize the chunking granularity for retrieval-augmented generation," in *Proc. 31st International Conference on Computational Linguistics (COLING)*, pp. 5756–5774, 2025.',
    'H. Brådland, A. Gupta, et al., "A new HOPE: Domain-agnostic automatic evaluation of text chunking," in *Proc. 48th International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR \'25)*, pp. 1–10, 2025.',
    'C. S. Mala, G. Gezici, and F. Giannotti, "Hybrid retrieval for hallucination mitigation in large language models: A comparative analysis," *arXiv preprint*, 2025. [PERLU VERIFIKASI MENDELEY: lengkapi ID arXiv]',
    'K. Sawarkar, A. Mangal, and S. R. Solanki, "Blended RAG: Improving RAG accuracy with semantic search and hybrid query-based retrievers," in *2024 IEEE 7th International Conference on Multimedia Information Processing and Retrieval (MIPR)*, pp. 155–161, 2024.',
    'N. D. Nguyen, A. Härmä, R. Celebi, and V. Gottardo, "A hybrid retrieval approach for advancing retrieval-augmented generation systems," in *Proc. 7th International Conference on Natural Language and Speech Processing (ICNLSP)*, pp. 397–409, 2024.',
    'S. Kiran, "Hybrid retrieval-augmented generation (RAG) systems with embedding vector databases," *International Journal of Scientific Research in Computer Science, Engineering and Information Technology*, vol. 11, no. 2, pp. 2694–2702, 2025.',
    'S. Robertson and H. Zaragoza, "The probabilistic relevance framework: BM25 and beyond," *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009, doi: 10.1561/1500000019.',
    'B. Wilie, K. Vincentio, G. I. Winata, S. Cahyawijaya, X. Li, Z. Y. Lim, et al., "IndoNLU: Benchmark and resources for evaluating Indonesian natural language understanding," in *Proc. 1st Conf. AACL-IJCNLP*, pp. 843–857, 2020, doi: 10.18653/v1/2020.aacl-main.85.',
    'G. V. Cormack, C. L. A. Clarke, and S. Büttcher, "Reciprocal rank fusion outperforms Condorcet and individual rank learning methods," in *Proc. 32nd International ACM SIGIR Conference (SIGIR \'09)*, pp. 758–759, 2009, doi: 10.1145/1571941.1572114.',
    'S. Yan, J. Gu, Y. Zhu, and X. Qiu, "Corrective retrieval augmented generation," *arXiv preprint arXiv:2401.15884*, 2024.',
    'S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, "RAGAs: Automated evaluation of retrieval augmented generation," in *Proc. 18th Conference of the European Chapter of the ACL (EACL \'24)*, pp. 150–158, 2024.',
]


def build_article(output_docx: Path) -> Dict[str, Any]:
    """Menyusun keseluruhan naskah ilmiah ke dalam file DOCX berbasis Template MIB 2023."""
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Template MIB tidak ditemukan: {TEMPLATE_PATH}")

    metrics = load_all_metrics()
    doc = Document(str(TEMPLATE_PATH))
    clear_template_body(doc)
    configure_mib_page_and_footer(doc, first_author_short="Rainova Rahaniawan")

    word_counts: Dict[str, int] = {}
    section_texts: Dict[str, List[str]] = {
        "abstrak_id": [],
        "abstract_en": [],
        "pendahuluan": [],
        "metodologi": [],
        "hasil": [],
        "kesimpulan": [],
    }
    cited_numbers: List[int] = []

    def track(sec_key: str, txt: str) -> str:
        section_texts[sec_key].append(txt)
        for num_str in re.findall(r"\[(\d+)\]", txt):
            cited_numbers.append(int(num_str))
        return txt

    # =========================================================================
    # HEADER MANUSKRIP: JUDUL, PENULIS, AFILIASI, ABSTRAK, ABSTRACT
    # =========================================================================
    title_text = "Optimasi Retrieval-Augmented Generation Regulasi KUHP Menggunakan Hierarchical Semantic Chunking dan Weighted RRF"
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.0
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(12)
    add_run(p_title, title_text, size_pt=15.0, bold=True)
    word_counts["judul"] = count_words(title_text)

    # Penulis
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.line_spacing = 1.0
    p_auth.paragraph_format.space_before = Pt(0)
    p_auth.paragraph_format.space_after = Pt(6)
    add_run(p_auth, "Rainova Rahaniawan", size_pt=10.0, bold=True)
    add_run(p_auth, "1,*", size_pt=10.0, bold=True, superscript=True)
    add_run(p_auth, ", Jasman Pardede", size_pt=10.0, bold=True)
    add_run(p_auth, "2", size_pt=10.0, bold=True, superscript=True)

    # Afiliasi & Email
    for line in [
        ("1", " Fakultas Teknologi Industri, Program Studi Informatika, Institut Teknologi Nasional, Bandung, Indonesia"),
        ("2", " Fakultas Teknologi Industri, Program Studi Informatika, Institut Teknologi Nasional, Bandung, Indonesia"),
    ]:
        p_af = doc.add_paragraph()
        p_af.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_af.paragraph_format.line_spacing = 1.0
        p_af.paragraph_format.space_before = Pt(0)
        p_af.paragraph_format.space_after = Pt(0)
        add_run(p_af, line[0], size_pt=9.0, superscript=True)
        add_run(p_af, line[1], size_pt=9.0)

    p_em = doc.add_paragraph()
    p_em.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_em.paragraph_format.line_spacing = 1.0
    p_em.paragraph_format.space_before = Pt(0)
    p_em.paragraph_format.space_after = Pt(0)
    add_run(p_em, "Email: ", size_pt=9.0)
    add_run(p_em, "1,*", size_pt=9.0, superscript=True)
    add_run(p_em, "rainova.rahaniawan@mhs.itenas.ac.id, ", size_pt=9.0)
    add_run(p_em, "2", size_pt=9.0, superscript=True)
    add_run(p_em, "jasman@itenas.ac.id", size_pt=9.0)

    p_corr = doc.add_paragraph()
    p_corr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_corr.paragraph_format.line_spacing = 1.0
    p_corr.paragraph_format.space_before = Pt(0)
    p_corr.paragraph_format.space_after = Pt(6)
    add_run(p_corr, "Email Penulis Korespondensi: rainova.rahaniawan@mhs.itenas.ac.id", size_pt=9.0)

    # Abstrak Indonesia (target 170-230 kata, tanpa sitasi)
    abstrak_body = (
        "Pemanfaatan *Large Language Models* (*LLM*) pada domain hukum pidana menghadapi tantangan serius berupa halusinasi "
        "sitasi serta keterputusan konteks normatif akibat strategi pemotongan teks berukuran tetap (*fixed-size chunking*) yang "
        "kerap memutus kesatuan ayat dan penjelasan pasal. Pemberlakuan Undang-Undang Nomor 1 Tahun 2023 tentang Kitab "
        "Undang-Undang Hukum Pidana (KUHP) menuntut sistem tanya jawab regulasi yang presisi, bebas dari rujukan KUHP lama, serta "
        "mampu mempertanggungjawabkan dasar hukum secara verbatim. Penelitian ini bertujuan mengoptimalkan arsitektur "
        "*Retrieval-Augmented Generation* (*RAG*) melalui kombinasi pembersihan spasial dua lapis, segmentasi semantik hierarkis "
        "berformat Tri-Blok, fusi peringkat *Weighted Reciprocal Rank Fusion* (*Weighted RRF*) berbobot leksikal-semantik dengan "
        "*Lexical Primacy Guardrail*, serta *Strict Grounding Guardrail* pasca-generasi. Pengujian komparatif pada 50 kueri "
        "*Golden Dataset* buku kesatu menunjukkan bahwa *Hierarchical Semantic Chunking* menghasilkan 643 *chunk* utuh tanpa "
        "pemotongan ayat, melampaui seluruh variasi *fixed-size* (128–500 token). Konfigurasi usulan mencapai kinerja retrieval "
        "tertinggi dengan Hit@1 sebesar 60,00%, Hit@3 sebesar 80,00%, Hit@5 sebesar 88,00%, dan *Mean Reciprocal Rank* (*MRR*) "
        "sebesar 0,7057 pada latensi rata-rata 43,14 ms. Pada evaluasi generasi *LLM*, sistem memperoleh *Answer Relevance* "
        "sebesar 94,80%, *Faithfulness* rata-rata 83,10% (median 85,00%), serta *Citation Accuracy* sebesar 93,57% dengan tingkat "
        "kepatuhan *strict grounding* 80,00%, sementara uji tambahan 26 skenario dan audit pakar hukum memvalidasi ketahanan sistem."
    )
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.line_spacing = 1.0
    p_abs.paragraph_format.space_before = Pt(6)
    p_abs.paragraph_format.space_after = Pt(0)
    add_run(p_abs, "Abstrak−", size_pt=9.0, bold=True)
    add_rich_runs(p_abs, track("abstrak_id", abstrak_body), size_pt=9.0)

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.line_spacing = 1.0
    p_kw.paragraph_format.space_before = Pt(6)
    p_kw.paragraph_format.space_after = Pt(6)
    add_run(p_kw, "Kata Kunci: ", size_pt=9.0, bold=True)
    add_run(p_kw, "Chunking Semantik Hierarkis; Guardrail Sitasi; Hybrid Retrieval; KUHP; Retrieval-Augmented Generation; Weighted RRF", size_pt=9.0)

    # Abstract English (target 170-230 words, without citations)
    abstract_body = (
        "Applying *Large Language Models* (*LLMs*) to Indonesian criminal law poses severe reliability risks, including fabricated "
        "statutory citations and fragmented legal context caused by fixed-size chunking that arbitrarily splits articles and "
        "official elucidations. Following the enactment of Law Number 1 of 2023 on the Indonesian Criminal Code (KUHP), an "
        "automated legal question-answering system must ground every statement in authentic statutory provisions without relying "
        "on obsolete colonial codes. This study optimizes a *Retrieval-Augmented Generation* (*RAG*) architecture by integrating "
        "two-tier spatial and regex cleaning, adaptive *Hierarchical Semantic Chunking* in a Tri-Block schema validated via Pydantic, "
        "*Weighted Reciprocal Rank Fusion* (*Weighted RRF*) combining Okapi BM25 and IndoBERT-FAISS with a *Lexical Primacy "
        "Guardrail*, and a post-generation regex citation audit. Empirical evaluation across 50 queries from an expert-validated "
        "Golden Dataset demonstrates that Tri-Block chunking produces 643 intact chunks with zero verse truncation, consistently "
        "outperforming all fixed-size baselines (128 to 500 tokens). The proposed pipeline achieves optimal retrieval performance of "
        "60.00% Hit@1, 80.00% Hit@3, 88.00% Hit@5, and 0.7057 *Mean Reciprocal Rank* (*MRR*) with an average retrieval latency "
        "of 43.14 ms. Generation evaluation yields 94.80% *Answer Relevance*, 83.10% mean *Faithfulness* (85.00% median), and "
        "93.57% *Citation Accuracy* across 50 evaluated queries, corroborated by 26 additional robustness tests and legal expert validation."
    )
    p_abs_en = doc.add_paragraph()
    p_abs_en.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs_en.paragraph_format.line_spacing = 1.0
    p_abs_en.paragraph_format.space_before = Pt(2)
    p_abs_en.paragraph_format.space_after = Pt(0)
    add_run(p_abs_en, "Abstract−", size_pt=9.0, bold=True)
    add_rich_runs(p_abs_en, track("abstract_en", abstract_body), size_pt=9.0)

    p_kw_en = doc.add_paragraph()
    p_kw_en.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw_en.paragraph_format.line_spacing = 1.0
    p_kw_en.paragraph_format.space_before = Pt(6)
    p_kw_en.paragraph_format.space_after = Pt(6)
    add_run(p_kw_en, "Keywords: ", size_pt=9.0, bold=True)
    add_run(p_kw_en, "Citation Guardrail; Hierarchical Semantic Chunking; Hybrid Retrieval; Indonesian Criminal Code; Retrieval-Augmented Generation; Weighted RRF", size_pt=9.0)

    # =========================================================================
    # 1. PENDAHULUAN (TARGET 800-950 KATA, MIN 700)
    # =========================================================================
    add_section_heading(doc, "1. PENDAHULUAN")

    intro_paragraphs = [
        (
            "Pengesahan Undang-Undang Republik Indonesia Nomor 1 Tahun 2023 tentang Kitab Undang-Undang Hukum Pidana (KUHP) "
            "membawa pembaruan menyeluruh terhadap sistem hukum pidana nasional dengan menggantikan kodifikasi kolonial melalui "
            "624 pasal yang tersebar ke dalam Buku Kesatu (Aturan Umum) dan Buku Kedua (Tindak Pidana) [1]. Struktur perundang-undangan "
            "Indonesia tersebut tersusun atas hierarki yuridis yang ketat mulai dari Buku, Bab, Bagian, Paragraf, Pasal, hingga Ayat, "
            "dan kerap dilengkapi bagian Penjelasan Autentik pembentuk undang-undang yang berisi penafsiran resmi terhadap istilah maupun "
            "pengecualian delik [1]. Bagi masyarakat umum, mahasiswa hukum, maupun praktisi, menelusuri keterkaitan antar-pasal—seperti "
            "memisahkan unsur tindak pidana pokok dengan alasan pembenar atau pemaaf—membutuhkan ketelitian tinggi karena kesalahan "
            "merujuk satu ayat saja dapat berakibat pada interpretasi hukum yang keliru [2]."
        ),
        (
            "Kemajuan *Large Language Models* (*LLM*) membuka peluang pengembangan asisten konsultasi hukum berbasis kecerdasan buatan, "
            "namun *LLM* konvensional mengandalkan memori parametrik statis yang rentan mengalami halusinasi faktual dan sitasi fiktif [2], [3]. "
            "Ketika dihadapkan pada regulasi nasional baru seperti KUHP UU No. 1 Tahun 2023, *LLM* murni sering mencampuradukkan penomoran "
            "pasal KUHP lama (*Wetboek van Strafrecht*) dengan ketentuan baru atau melontarkan nomor pasal rekaan yang terdengar meyakinkan "
            "tanpa rujukan sah [4], [5]. Sebagai mekanisme mitigasi halusinasi, arsitektur *Retrieval-Augmented Generation* (*RAG*) "
            "diperkenalkan untuk menyuntikkan potongan dokumen eksternal yang relevan sebagai landasan *grounding* sebelum komponen generator "
            "menyusun jawaban [3], [6]. Namun, penerapan *RAG* pada korpus legislasi berbahasa Indonesia tetap menyisakan tantangan berat karena "
            "Bahasa Indonesia tergolong bahasa *low-resource* pada model pralatih multibahasa serta sarat terminologi yuridis normatif [7], [8]."
        ),
        (
            "Berbagai penelitian lima tahun terakhir (2021–2026) telah berupaya meningkatkan akurasi dan keandalan *RAG*, khususnya pada "
            "dokumen hukum dan korpus terstruktur. Di domain hukum, Hindi dkk. [2] menyurvei teknik peningkatan presisi dan interpretabilitas "
            "*RAG* guna menekan jawaban fiktif melalui transparansi sitasi, sedangkan Ajay Mukund dan Easwarakumar [9] mengusulkan *dynamic RAG* "
            "berbasis adaptasi domain untuk peringkasan teks hukum. Pipitone dan Alami [10] merilis tolok ukur *LegalBench-RAG* dan membuktikan "
            "bahwa kinerja *RAG* hukum sangat sensitif terhadap presisi ekstraksi klausa, sementara Wiratunga dkk. [11] memadukan *case-based "
            "reasoning* (*CBR-RAG*) untuk penalaran tanya jawab kasus hukum serta Chouhan dan Gertz [12] memanfaatkan *RAG* untuk penyusunan "
            "terminologi naskah legislatif (*LexDrafter*). Akan tetapi, mayoritas studi hukum tersebut dibangun pada korpus *common law* "
            "berbahasa Inggris sehingga tidak menangani struktur dokumen salinan JDIH pemerintah Indonesia yang penuh artefak *optical character "
            "recognition* (*OCR*), cap surat keputusan, dan pemisahan batang tubuh dari penjelasan resmi."
        ),
        (
            "Dari perspektif pemrosesan dokumen (*chunking*), penelitian Kshirsagar [13] mengevaluasi dampak ukuran potongan terhadap recall, "
            "sementara Zhao dkk. [14] mengembangkan *Meta-Chunking* berbasis persepsi logika *perplexity* untuk menjaga koherensi semantik kalimat. "
            "Lebih lanjut, Zhong dkk. [15] merumuskan *Mix-of-Granularity* untuk menyesuaikan ukuran *chunk* secara dinamis sesuai kompleksitas "
            "kueri, dan Brådland dkk. [16] memperkenalkan metrik evaluasi otomatis segmentasi teks (*HOPE*). Meski demikian, metode segmentasi "
            "konvensional maupun berbasis *perplexity* tersebut belum mempertahankan keterikatan tripartit antara metadata hierarki pasal, bunyi "
            "normatif pasal, dan Penjelasan Autentik undang-undang secara bersamaan. Pada korpus KUHP, pendekatan *fixed-size chunking* berisiko "
            "memutus ayat pengecualian di tengah kalimat atau memisahkan norma pokok dari penjelasan doktrinernya, sehingga *retriever* hanya "
            "menarik separuh aturan hukum yang berpotensi menyesatkan kesimpulan *LLM* [10], [16]."
        ),
        (
            "Dari aspek pencarian informasi (*retrieval*), integrasi pencarian leksikal (*sparse*) dan vektor semantik (*dense*) telah banyak "
            "dikaji. Mala dkk. [17] membandingkan fusi hibrida BM25 dan pencarian semantik menggunakan *Reciprocal Rank Fusion* (*RRF*) untuk "
            "mitigasi halusinasi, sementara Sawarkar dkk. [18] mengajukan *Blended RAG*, Nguyen dkk. [19] merancang pendekatan hibrida terpadu, "
            "dan Kiran [20] memadukan basis data vektor embedding dalam sistem *RAG* hibrida. Namun, studi-studi tersebut umumnya menggunakan bobot "
            "*RRF* simetris (1:1) dengan asumsi bahwa cabang semantik memiliki ketajaman setara dengan pencocokan kata kunci. Analisis celah "
            "penelitian (*gap analysis*) menunjukkan bahwa pada korpus regulasi berbahasa Indonesia ketika model *embedding* umum seperti IndoBERT "
            "belum di-*fine-tune* khusus untuk pencarian pasal hukum, pembobotan semantik yang terlalu besar justru membawa derau peringkat dan "
            "menenggelamkan pasal sasaran yang sebenarnya ditemukan akurat oleh pencocokan kata kunci statutori."
        ),
        (
            "Berdasarkan celah penelitian tersebut, artikel ini menghadirkan kontribusi kebaruan berupa rancang bangun dan evaluasi empiris "
            "terpadu sistem *RAG* khusus regulasi KUHP Baru (UU No. 1 Tahun 2023) yang memadukan empat mekanisme komplementer. Pertama, "
            "pembersihan teks spasial dua lapis berbasis koordinat *bounding box* dan *state machine* sekuensial untuk mencapai nol kebocoran "
            "*header/footer* pada seluruh 624 pasal. Kedua, *Hierarchical Semantic Chunking* berformat Tri-Blok adaptif bervalidasi skema Pydantic v2 "
            "yang menyatukan konteks hierarki regulasi, bunyi asli pasal, dan Penjelasan Autentik tanpa memotong batas ayat. Ketiga, kalibrasi "
            "*Weighted RRF* asimetris yang dikawal *Lexical Primacy Guardrail* serta dianalisis sensitivitas ambang batas (*threshold*) kandidatnya. "
            "Keempat, *Strict Grounding Guardrail* berbasis audit regex pasca-generasi yang memverifikasi seluruh sitasi sebelum keluaran ditampilkan. "
            "Penelitian ini bertujuan membuktikan peningkatan terukur pada akurasi *retrieval* (`Hit@K` dan `MRR`), keandalan generasi (*RAGAS*), "
            "akurasi sitasi, serta ketahanan terhadap variasi kueri awam dan kasus salah kaprah hukum sehari-hari."
        ),
    ]
    for para in intro_paragraphs:
        add_body_paragraph(doc, track("pendahuluan", para))

    # =========================================================================
    # 2. METODOLOGI PENELITIAN (MIN 500 KATA)
    # =========================================================================
    add_section_heading(doc, "2. METODOLOGI PENELITIAN")

    add_subsection_heading(doc, "2.1 Tahapan Penelitian")
    m21_p0 = (
        "Alur rekayasa dan pengujian sistem disusun dalam arsitektur tiga blok pemrosesan yang saling terhubung sebagaimana ditunjukkan pada "
        "Gambar 1. Secara konseptual, arsitektur ini bersifat *reusable* bagi regulasi Indonesia lain melalui penyesuaian koordinat tata letak "
        "dan pola struktur pasal, sedangkan seluruh pembangunan basis pengetahuan dan evaluasi empiris pada studi ini difokuskan pada korpus "
        "KUHP Baru (UU No. 1 Tahun 2023)."
    )
    add_body_paragraph(doc, track("metodologi", m21_p0))

    add_mib_figure(
        doc,
        FIGURES_DIR / "fig1_architecture_id.png",
        1,
        "Arsitektur Tiga Blok Sistem *RAG* Regulasi KUHP (UU No. 1 Tahun 2023) dengan *HYBRID RETRIEVAL*, *Weighted RRF*, dan *Strict Grounding Guardrail*",
        width_cm=15.6,
    )

    add_letter_list_item(
        doc,
        "a",
        track(
            "metodologi",
            "**Blok I (Pra-pemrosesan dan Indeksasi):** Dimulai dari kotak *Korpus PDF KUHP (UU No. 1/2023)* (345 halaman resmi JDIH memuat 624 "
            "pasal beserta penjelasan [1]), teks masuk ke kotak *Two-Tier Spatial & Regex Cleaner* untuk menyaring kop surat, watermark terkorupsi, "
            "nomor halaman, stempel administratif, dan *catchword* pojok berdasarkan batas koordinat geometris sebelum penelusuran *state machine* "
            "monotonik `Pasal 1–624` memperbaiki pemenggalan kata dan memetakan seluruh uraian Penjelasan Autentik. Keluaran bersih diteruskan ke "
            "kotak *Hierarchical Semantic Chunker* beraturan adaptif ambang 500 kata: pasal standar dipertahankan utuh, sedangkan pasal panjang "
            "dipecah tepat pada batas awal ayat sambil mewariskan hierarki lengkap (Buku, Bab, Bagian, Paragraf) ke format *Tri-Blok* bervalidasi "
            "ketat Pydantic v2. Aliran data lalu bercabang ke dua kotak paralel, yaitu *Indeks Sparse BM25* (pembobotan leksikal tanpa *stemming* "
            "pada *k*_{1} = 1,5 dan *b* = 0,75 agar kata negasi tetap terjaga [21]) dan *Indeks Dense IndoBERT-FAISS* (vektor 768 dimensi hasil "
            "*mean pooling* dan normalisasi *L*_{2} model `indobert-base-p1` [22]), yang disimpan terpisah pada penyimpanan indeks leksikal BM25 dan "
            "penyimpanan indeks vektor FAISS di dalam kotak *Penyimpanan Indeks Ganda Persisten*.",
        ),
    )
    add_letter_list_item(
        doc,
        "b",
        track(
            "metodologi",
            "**Blok II (Hybrid Retrieval dan Fusi Rank):** Dimulai dari kotak *Masukan Kueri Hukum Pengguna* guna validasi panjang dan sanitasi "
            "input, kueri diteruskan ke kotak *Normalisasi Kueri* (< 0,03 ms) untuk *case folding* dengan mempertahankan kata negasi serta indikator "
            "nomor pasal. Kueri bersih memasuki bingkai **HYBRID RETRIEVAL** yang menjalankan dua kotak paralel tanpa saling silang: *Sparse Search "
            "(BM25 Top-30)* yang terhubung langsung dari indeks BM25 persisten dan *Dense Search (FAISS Top-30)* yang terhubung langsung dari indeks "
            "vektor FAISS persisten. Kedua daftar peringkat diteruskan ke kotak *Weighted RRF + Primacy Guardrail* guna menghitung skor fusi berbobot "
            "asimetris sekaligus menjaga kandidat unggul leksikal, menghasilkan kotak keluaran *Top-5 Konteks Regulasi Tri-Blok*.",
        ),
    )
    add_letter_list_item(
        doc,
        "c",
        track(
            "metodologi",
            "**Blok III (Generasi dan Evaluasi):** Kelima konteks *Tri-Blok* dikirim ke kotak *LLM Engine + Perakitan Prompt Internal* (Groq Cloud "
            "API model `qwen/qwen3.8-27b`, suhu 0,1, batas 1.024 token) yang merakit instruksi *strict zero-shot* secara internal agar jawaban "
            "dilarang mengutip pasal luar konteks. Keluaran model diaudit oleh kotak *Strict Grounding Guardrail* berbasis pencocokan sitasi regex "
            "pasca-generasi, lalu disajikan lewat kotak *Pemformat 3 Pilar & Antarmuka UI* (Kesimpulan Hukum, Dasar Hukum & Penalaran, dan Bunyi "
            "Pasal Asli) beserta lencana status. Akhirnya, kotak *Evaluasi Empiris & Validasi Pakar Hukum* merangkum pengujian 50 kueri *Golden "
            "Dataset* (*RAGAS* [25]), 26 skenario uji tambahan, 28 pengujian regresi unit, dan pengesahan pakar hukum.",
        ),
    )

    add_subsection_heading(doc, "2.2 Formulasi Matematis dan Algoritma Formal")
    m22_p1 = (
        "Pada cabang *sparse*, relevansi dokumen *chunk* *D* terhadap kueri *Q* dihitung menggunakan fungsi pembobotan probabilistik Okapi "
        "BM25 [21] pada Persamaan (1):"
    )
    add_body_paragraph(doc, track("metodologi", m22_p1))

    # Persamaan (1): Okapi BM25
    add_omml_equation(
        doc,
        [
            mr("Score", italic=False),
            mr("(D,Q) = "),
            mnary_sum(
                [mr("i=1")],
                [mr("n")],
                [
                    mr("IDF", italic=False),
                    mr("("),
                    msub([mr("q")], [mr("i")]),
                    mr(") \u00b7 "),
                    mfrac(
                        [mr("f("), msub([mr("q")], [mr("i")]), mr(",D)\u00b7("), msub([mr("k")], [mr("1", italic=False)]), mr("+1)")],
                        [
                            mr("f("),
                            msub([mr("q")], [mr("i")]),
                            mr(",D)+"),
                            msub([mr("k")], [mr("1", italic=False)]),
                            mr("\u00b7(1-b+b\u00b7"),
                            mfrac([mr("|D|")], [mr("avgdl", italic=False)]),
                            mr(")"),
                        ],
                    ),
                ],
            ),
        ],
        "1",
    )
    add_body_paragraph(
        doc,
        track(
            "metodologi",
            "di mana Score(*D*, *Q*) adalah skor relevansi leksikal dokumen *D* terhadap kueri *Q*, *D* adalah *chunk* regulasi kandidat, *Q* adalah "
            "kueri masukan pengguna, *q*_{i} adalah istilah ke-*i* pada *Q*, *n* adalah jumlah total token unik kueri, IDF(*q*_{i}) adalah *inverse "
            "document frequency* istilah *q*_{i} pada seluruh korpus, *f*(*q*_{i}, *D*) adalah frekuensi kemunculan *q*_{i} di dalam *D*, |*D*| adalah "
            "panjang token *D*, `avgdl` adalah rata-rata panjang dokumen terindeks (126,22 token), serta *k*_{1} = 1,5 dan *b* = 0,75 masing-masing "
            "adalah parameter saturasi frekuensi dan normalisasi panjang dokumen.",
        ),
        space_after_pt=2.5,
    )

    m22_p2 = (
        "Pada cabang *dense*, struktur `FAISS IndexFlatL2` mengembalikan jarak Euclidean kuadrat *d*_{L2}^{2}, sehingga derajat kemiripan "
        "semantik dihitung menggunakan Persamaan (2) [22]:"
    )
    add_body_paragraph(doc, track("metodologi", m22_p2))

    # Persamaan (2): Cosine Similarity dari d_L2^2
    add_omml_equation(
        doc,
        [
            mr("cos", italic=False),
            mr("(\u03b8) = 1 - "),
            mfrac([msup([msub([mr("d")], [mr("L2", italic=False)])], [mr("2", italic=False)])], [mr("2", italic=False)]),
        ],
        "2",
    )
    add_body_paragraph(
        doc,
        track(
            "metodologi",
            "di mana \u03b8 adalah sudut geometris antara vektor kueri **q** dan vektor dokumen **d** di dalam ruang embedding berdimensi 768. "
            "Penurunan matematis Persamaan (2) berangkat dari normalisasi *L*_{2} satuan terhadap kedua vektor (||**q**||_{2} = ||**d**||_{2} = 1), "
            "sehingga jarak Euclidean kuadrat *d*_{L2}^{2} memenuhi identitas *d*_{L2}^{2} = ||**q** \u2212 **d**||_{2}^{2} = ||**q**||_{2}^{2} + "
            "||**d**||_{2}^{2} \u2212 2||**q**||_{2}||**d**||_{2} cos(\u03b8) = 2 \u2212 2 cos(\u03b8); oleh sebab itu cos(\u03b8) diperoleh "
            "langsung secara analitik dari *d*_{L2}^{2} tanpa perlu menghitung sudut \u03b8 secara eksplisit.",
        ),
        space_after_pt=2.5,
    )

    m22_p3 = (
        "Peringkat Top-30 dari kedua cabang digabungkan memakai *Weighted Reciprocal Rank Fusion* [23] pada Persamaan (3) beserta syarat "
        "aktivasi *Lexical Primacy Guardrail* [24] pada Persamaan (4):"
    )
    add_body_paragraph(doc, track("metodologi", m22_p3))

    # Persamaan (3): Weighted RRF
    add_omml_equation(
        doc,
        [
            msub([mr("S")], [mr("WRRF", italic=False)]),
            mr("(d) = "),
            mfrac([msub([mr("w")], [mr("BM25", italic=False)])], [mr("k + "), msub([mr("r")], [mr("BM25", italic=False)]), mr("(d)")]),
            mr("\u00b7"),
            msub([mr("I")], [mr("BM25", italic=False)]),
            mr("(d) + "),
            mfrac([msub([mr("w")], [mr("Dense", italic=False)])], [mr("k + "), msub([mr("r")], [mr("Dense", italic=False)]), mr("(d)")]),
            mr("\u00b7"),
            msub([mr("I")], [mr("Dense", italic=False)]),
            mr("(d)"),
        ],
        "3",
    )
    add_body_paragraph(
        doc,
        track(
            "metodologi",
            "di mana *S*_{WRRF}(*d*) adalah skor fusi peringkat akhir dokumen kandidat *d*, *d* adalah dokumen *chunk* kandidat dalam himpunan "
            "gabungan Top-30, *w*_{BM25} = 2,0 adalah bobot cabang *sparse*, *w*_{Dense} = 0,3 adalah bobot cabang *dense*, *k* = 60 adalah konstanta "
            "peredam penalti posisi, *r*_{BM25}(*d*) dan *r*_{Dense}(*d*) adalah posisi peringkat dokumen *d* (1 s.d. 30) pada masing-masing cabang, "
            "serta *I*_{BM25}(*d*) dan *I*_{Dense}(*d*) adalah fungsi indikator keanggotaan Top-30 (bernilai 1 apabila *d* muncul di Top-30 cabang "
            "terkait dan 0 apabila tidak muncul).",
        ),
        space_after_pt=2.5,
    )

    # Persamaan (4): Lexical Primacy Guardrail
    add_omml_equation(
        doc,
        [
            msub([mr("s")], [mr("BM25", italic=False)]),
            mr("("),
            msub([mr("d")], [mr("1", italic=False)]),
            mr(") \u2265 12,0   \u2227   "),
            mfrac(
                [msub([mr("s")], [mr("BM25", italic=False)]), mr("("), msub([mr("d")], [mr("1", italic=False)]), mr(")")],
                [msub([mr("s")], [mr("BM25", italic=False)]), mr("("), msub([mr("d")], [mr("2", italic=False)]), mr(")")],
            ),
            mr(" \u2265 1,05"),
        ],
        "4",
    )
    add_body_paragraph(
        doc,
        track(
            "metodologi",
            "di mana *d*_{1} dan *d*_{2} berturut-turut adalah dokumen kandidat peringkat pertama dan kedua pada daftar BM25, *s*_{BM25}(*d*_{1}) "
            "dan *s*_{BM25}(*d*_{2}) adalah skor relevansi mentah Okapi BM25 keduanya, 12,0 adalah ambang batas skor dominasi leksikal minimum, "
            "1,05 adalah rasio keunggulan skor minimum antara *d*_{1} dan *d*_{2}, dan \u2227 menyatakan operator konjungsi logika. Ketika syarat "
            "Persamaan (4) terpenuhi, posisi puncak *d*_{1} dipertahankan di Rank 1 agar sinyal semantik tidak menggeser kecocokan leksikal kuat.",
        ),
        space_after_pt=2.5,
    )

    m22_p4 = (
        "Kualitas pemeringkatan dievaluasi menggunakan *Hit Rate@K* pada Persamaan (5) dan *Mean Reciprocal Rank* (*MRR*) pada Persamaan (6), sedangkan "
        "kepatuhan sitasi modul *Strict Grounding Guardrail* diukur via *Citation Accuracy* (*CA*) pada Persamaan (7) [25]:"
    )
    add_body_paragraph(doc, track("metodologi", m22_p4))

    # Persamaan (5): Hit Rate@K
    add_omml_equation(
        doc,
        [
            mr("Hit@K = ", italic=False),
            mfrac([mr("1", italic=False)], [mr("N")]),
            mnary_sum([mr("i=1")], [mr("N")], [msub([mr("h")], [mr("i")]), mr("(K)")]),
        ],
        "5",
    )
    add_body_paragraph(
        doc,
        track(
            "metodologi",
            "di mana *Hit@K* adalah laju keberhasilan penemuan pada *K* kandidat teratas, *N* adalah jumlah total kueri pengujian (*N* = 50 pada *Golden "
            "Dataset*), *i* adalah indeks kueri uji (1 s.d. *N*), *K* adalah batas jumlah kandidat teratas (*K* \u2208 {1, 3, 5}), dan *h*_{i}(*K*) "
            "merupakan fungsi indikator biner bernilai 1 apabila pasal target berada di dalam *K* kandidat teratas untuk kueri ke-*i* serta 0 apabila "
            "sebaliknya.",
        ),
        space_after_pt=2.5,
    )

    # Persamaan (6): MRR terpisah
    add_omml_equation(
        doc,
        [
            mr("MRR = ", italic=False),
            mfrac([mr("1", italic=False)], [mr("N")]),
            mnary_sum([mr("i=1")], [mr("N")], [mfrac([mr("1", italic=False)], [msub([mr("rank", italic=False)], [mr("i")])])]),
        ],
        "6",
    )
    add_body_paragraph(
        doc,
        track(
            "metodologi",
            "di mana MRR adalah nilai rata-rata peringkat timbal balik seluruh kueri, *N* adalah jumlah total kueri pengujian (*N* = 50 pada *Golden "
            "Dataset*), *i* adalah indeks kueri uji (1 s.d. *N*), dan rank_{i} adalah posisi peringkat pertama kemunculan pasal target yang relevan "
            "pada kueri ke-*i* (1/rank_{i} = 0 bila target tidak ditemukan).",
        ),
        space_after_pt=2.5,
    )

    # Persamaan (7): Citation Accuracy terpisah
    add_omml_equation(
        doc,
        [
            mr("CA = ", italic=False),
            mfrac([mr("|V|")], [mr("|V| + |H|")]),
        ],
        "7",
    )
    add_body_paragraph(
        doc,
        track(
            "metodologi",
            "di mana CA adalah rasio ketepatan sitasi jawaban, |*V*| adalah jumlah rujukan pasal sah di dalam jawaban yang terverifikasi berasal "
            "dari lima konteks regulasi teratas, dan |*H*| adalah jumlah rujukan pasal tidak berdasar di luar konteks yang tertangkap oleh modul "
            "audit. Mekanisme eksekusi pra-pemrosesan hingga pembangkitan indeks dirumuskan pada Algoritma 1, sedangkan alur pencarian hibrida, fusi "
            "peringkat, dan audit sitasi dirumuskan pada Algoritma 2.",
        ),
        space_after_pt=3.0,
    )

    # Algoritma 1 Formal
    add_algorithm_block(
        doc,
        1,
        "Pembersihan Spasial Dua Lapis dan Segmentasi *Hierarchical Semantic Tri-Blok*",
        "Dokumen PDF resmi JDIH KUHP (345 halaman, 624 pasal); ambang panjang pemecahan 500 kata.",
        "Himpunan 643 *chunk* *Tri-Blok* tervalidasi; indeks persisten BM25 dan FAISS *IndexFlatL2*.",
        [
            "**for** setiap halaman *p* = 1 s.d. 345 pada korpus PDF **do** saring blok teks pada zona *header*, nomor halaman, cap administratif, dan *catchword* pojok kanan bawah.",
            "Rekam teks bersih batang tubuh serta Penjelasan Pasal menggunakan *state machine* penomoran monotonik *Pasal* 1 \u2192 624 dan sambung pemenggalan kata lintas baris.",
            "Petakan seluruh 624 Penjelasan ke pasal terkait; abaikan entri normatif singkat tanpa substansi (*Cukup jelas*) guna efisiensi ruang vektor.",
            "**for** setiap unit pasal *a* dengan konteks hierarki *H* (*Buku, Bab, Bagian, Paragraf*) **do**",
            "    **if** jumlah kata batang tubuh(*a*) \u2264 500 **then** pertahankan *a* utuh sebagai 1 *chunk* pasal beserta Penjelasan Autentiknya.",
            "    **else** pecah *a* tepat pada batas awal nomor *Ayat* menjadi beberapa sub-*chunk* ayat yang mewarisi penuh *H* (mis. *Pasal 622* \u2192 19 sub-*chunk*).",
            "Susun masing-masing unit ke dalam template tiga blok (*Konteks Regulasi*, *Bunyi Pasal Asli*, dan *Penjelasan Autentik bila tersedia*).",
            "Validasi integritas tipe data serta kelengkapan atribut metadata seluruh *chunk* memakai kontrak skema Pydantic v2.",
            "Bangun indeks *sparse* Okapi BM25 (*k*_{1}=1,5; *b*=0,75) tanpa *stemming* \u2192 simpan ke basis indeks leksikal.",
            "Hitung vektor *mean-pooled* `indobert-base-p1` berdimensi 768, terapkan normalisasi *L*_{2} satuan, lalu simpan ke indeks FAISS `IndexFlatL2`.",
        ],
        caption_label="Algoritma",
    )

    # Algoritma 2 Formal
    add_algorithm_block(
        doc,
        2,
        "*Hybrid Retrieval* Berbasis *Weighted RRF*, *Lexical Primacy Guardrail*, dan Audit Sitasi",
        "Kueri pengguna *Q*; indeks BM25 & FAISS; *k*_{cand}=30; *w*_{BM25}=2,0; *w*_{Dense}=0,3; *k*=60.",
        "Jawaban hukum 3 pilar terstruktur beserta skor ketepatan sitasi (*CA*) dan status verifikasi.",
        [
            "Validasi kueri masukan *Q* dan terapkan normalisasi ringan (< 0,03 ms) seraya mempertahankan kata negasi dan operator hukum.",
            "Jalankan pencarian paralel pada cabang *sparse* dan *dense* untuk menarik masing-masing *Top-30* kandidat regulasi beserta skor peringkatnya.",
            "Konversi jarak Euclidean kuadrat *d*_{L2}^{2} dari FAISS menjadi derajat kesamaan kosinus cos(\u03b8) menggunakan Persamaan (2).",
            "**for** setiap kandidat unik *d* pada gabungan *Top-30* kedua cabang **do** hitung skor fusi *S*_{WRRF}(*d*) sesuai Persamaan (3).",
            "Urutkan seluruh kandidat secara menurun berdasarkan skor *S*_{WRRF}(*d*) dan periksa kriteria dominasi leksikal Persamaan (4) pada kandidat #1 dan #2 BM25.",
            "**if** syarat *s*_{BM25}(*d*_{1}) \u2265 12,0 dan rasio *s*_{BM25}(*d*_{1}) / *s*_{BM25}(*d*_{2}) \u2265 1,05 terpenuhi **then** kunci posisi puncak untuk *d*_{1} di Rank 1.",
            "Ambil *Top-5* konteks *Tri-Blok* terbaik dan rakit pesan *prompt* zero-shot secara internal di dalam mesin *LLM* (`qwen/qwen3.8-27b`, suhu 0,1).",
            "Ekstrak seluruh nomor pasal pada jawaban mentah *LLM* memakai pola regex untuk memisahkan sitasi sah (*V*) dan sitasi luar konteks (*H*).",
            "Hitung skor *CA* melalui Persamaan (7); bila |*H*| > 0 sisipkan spanduk peringatan ketidakterikatan sitasi sebelum menyajikan 3 pilar jawaban.",
        ],
        caption_label="Algoritma",
    )

    # =========================================================================
    # 3. HASIL DAN PEMBAHASAN (URUT MENGIKUTI BLOK I -> BLOK II -> BLOK III)
    # =========================================================================
    add_section_heading(doc, "3. HASIL DAN PEMBAHASAN")

    # 3.1 Hasil Pra-pemrosesan dan Hierarchical Semantic Chunking (Blok I - Bagian 1)
    add_subsection_heading(doc, "3.1 Hasil Pra-pemrosesan Korpus dan Hierarchical Semantic Chunking")
    h31_p1 = (
        "Eksekusi pembersihan spasial dua lapis terhadap berkas PDF JDIH KUHP (345 halaman, 24.793.845 *bytes*) berhasil mengekstraksi secara "
        "utuh seluruh 624 pasal batang tubuh tanpa ada satu pun ketentuan yang terlewat. Pada lapisan spasial, artefak tata letak berupa kop "
        "salinan terkorupsi hasil pemindaian OCR, karakter sisa pemindaian (*residual*), nomor halaman fisik di bagian atas, stempel surat "
        "keputusan administratif, serta *catchword* lema peralihan di pojok kanan bawah halaman disaring di tingkat koordinat geometris sebelum "
        "penggabungan baris teks, sehingga mencapai tingkat kebocoran *header/footer* sebesar 0,00%. Pada lapisan sekuensial kedua, mesin status "
        "monotonik `Pasal 1` hingga `Pasal 624` mencegah rujukan silang di dalam bunyi ayat (misalnya penyebutan *Pasal 1* di dalam *Pasal 2*) "
        "memicu pemecahan palsu, menyambung pemenggalan kata lintas baris, menormalkan tanda kurung ayat terkorupsi akibat pindaian, serta "
        "memasangkan seluruh 624 bagian Penjelasan—yang terdiri atas 292 uraian penjelasan substantif pembentuk undang-undang dan 332 entri "
        "normatif singkat (*Cukup jelas*) yang disaring keluar guna menjaga kepadatan informasi vektor. Ringkasan transformasi dari teks mentah "
        "menuju unit *Tri-Blok* disajikan pada Tabel 1."
    )
    add_body_paragraph(doc, track("hasil", h31_p1))

    t1_rows = [
        [
            "Halaman 3 PDF (`Pasal 2`)",
            "Teks mentah memuat kop surat dan tanda OCR terkorupsi, nomor halaman tengah, *catchword* bawah, serta stempel administratif.",
            "Ekstraksi bersih seluruh 3 ayat *Pasal 2* beserta Penjelasan Ayat (1)–(3); tingkat kebocoran *header/footer* sebesar 0,00%.",
        ],
        [
            "Pasal Pendek (`Pasal 605`)",
            "Panjang batang tubuh 159 token (di bawah ambang 500 kata) tanpa uraian Penjelasan Autentik terpisah.",
            "Dipertahankan utuh sebagai 1 *chunk* (`Pasal 605`, 159 token) dengan blok konteks regulasi dan bunyi pasal asli.",
        ],
        [
            "Pasal Panjang (`Pasal 622`)",
            "Batang tubuh 2.669 kata (melampaui batas 500 token), berisi 19 rincian ayat ketentuan peralihan UU pidana khusus.",
            "Dipecah adaptif tepat pada awal batas ayat menjadi **19 sub-chunk** mewarisi penuh hierarki Bab XXXVII; pemotongan ayat 0,00%.",
        ],
        [
            "Keseluruhan Korpus (*Tri-Blok*)",
            "1 Konsiderans + 624 Pasal Batang Tubuh + 292 Penjelasan Substantif pembentuk UU.",
            "**643 chunk** (rerata 128,11 token; min 26; maks 1.344 token); **643/643 (100%) lolos validasi skema Pydantic v2**.",
        ],
    ]
    style_mib_table(
        doc,
        1,
        "Ringkasan Transformasi Pra-pemrosesan Spasial dan *Hierarchical Semantic Chunking* (*Tri-Blok*)",
        ["Objek / Sampel Korpus", "Kondisi Input dan Tantangan Struktural", "Hasil Eksekusi Sistem"],
        [3.5, 5.7, 6.8],
        t1_rows,
        bold_rows={3},
    )

    h31_p2 = (
        "Berbeda dari segmentasi *fixed-size* 500 token (*overlap* 50 token) yang hanya menghasilkan 606 potongan anonim tanpa ikatan struktural "
        "dengan hierarki bab maupun penjelasan autentiknya, *Hierarchical Semantic Chunking* membentuk **643 unit Tri-Blok** (1 Konsiderans, "
        "623 pasal utuh, dan 19 sub-unit ayat pada `Pasal 622`). Untuk pasal panjang berdurasi komposit seperti `Pasal 622` (2.669 kata), "
        "pemecahan hanya dipicu pada batas awal nomor ayat seraya mewariskan *breadcrumb* lengkap Bab XXXVII serta membiarkan Ayat (1) "
        "(1.344 token berisi daftar pencabutan huruf `a` s.d. `cc`) tetap utuh agar tidak ada satu pun klausa hukum terbelah (*tingkat pemotongan "
        "ayat 0,00%*). Pengikatan selektif terhadap 292 penjelasan substantif tersebut menjaga rerata panjang *chunk* tetap proporsional pada "
        "128,11 token (rentang 26–1.344 token), dan seluruh 643 objek lolos 100% verifikasi skema Pydantic v2 tanpa pengecualian."
    )
    add_body_paragraph(doc, track("hasil", h31_p2))

    # 3.2 Hasil Ekstraksi Fitur dan Pembangunan Indeks Ganda (Blok I - Bagian 2) [SUBBAB BARU]
    add_subsection_heading(doc, "3.2 Hasil Ekstraksi Fitur dan Pembangunan Indeks Ganda (BM25, IndoBERT, dan FAISS)")
    h32_feat_p1 = (
        "Seluruh 643 unit *Tri-Blok* yang telah tervalidasi kemudian diproses melalui ekstraksi fitur ganda pada Blok I menuju indeks *sparse* "
        "dan *dense*. Pada cabang leksikal, tokenisasi hukum tanpa *stemming* terhadap sampel `Pasal 252` memetakan teks normatif dan tajuk konteksnya "
        "menjadi **163 token** (seperti `konteks`, `regulasi`, `ketertiban`, `umum`, `pasal`, `252`, `kekuatan`, `gaib`, `penyakit`) sembari menjaga "
        "kata majemuk bertanda hubung dan nomor ayat. Pengindeksan BM25 di atas seluruh 643 *chunk* mencatat rata-rata panjang dokumen terindeks "
        "(*avgdl*) sebesar **126,22 token** dan selesai dibangun dalam **0,11 detik** menghasilkan berkas persisten **1,98 MB** (1.982,19 KB). "
        "Bobot IDF aktual di dalam indeks menunjukkan daya pembeda tinggi terhadap istilah pidana spesifik—seperti `gaib` (IDF = **6,0599**), "
        "`penyakit` (**4,3143**), dan `makar` (**4,0073**)—seraya tetap memelihara kata hukum dasar (`pidana` = **1,3278**) dan operator negasi "
        "(`tidak` = **0,1275**), sedangkan kata populer non-statutori seperti `santet` memperoleh IDF **0,0000** karena absen dari naskah UU."
    )
    add_body_paragraph(doc, track("hasil", h32_feat_p1))

    h32_feat_p2 = (
        "Secara paralel pada cabang semantik, model pralatih `indobert-base-p1` memproyeksikan teks lengkap *Tri-Blok* `Pasal 252` (panjang 224 "
        "token *WordPiece*, jauh di bawah batas kapasitas 512 token; waktu inferensi 183,4 ms pada CPU) melalui *mean pooling* lapisan akhir "
        "dan normalisasi *L*_{2} menuju vektor bertipe `float32` berdimensi **768** dengan norma satuan terverifikasi tepat **1,0000** (0 nilai "
        "NaN maupun tak-hingga). Sepuluh komponen dimensi pertama aktual pada vektor `Pasal 252` tercatat sebagai `[-0,019735; 0,093464; "
        "0,020099; 0,037177; 0,054637; -0,050362; -0,053191; 0,042881; 0,003275; 0,013447]`. Untuk pasal luar biasa panjang seperti Ayat (1) "
        "`Pasal 622` (1.921 token *WordPiece*), pemotongan batas 512 token *WordPiece* membuat sebagian rincian akhir terlepas dari representasi "
        "vektor tunggal sehingga memperkuat urgensi cabang leksikal BM25 yang mengindeks 100% token tanpa batas panjang. Keenam ratus empat puluh "
        "tiga vektor tersebut disimpan di struktur `FAISS IndexFlatL2` (**1,88 MB**, waktu pembangunan CPU 571,36 detik untuk *batch size* 32) dan "
        "terhubung melalui pemetaan tiga lapis ID FAISS ke UUID penyimpanan hingga metadata pasal seperti diperlihatkan pada Tabel 2."
    )
    add_body_paragraph(doc, track("hasil", h32_feat_p2))

    t2_feat_rows = [
        ["`0`", "Unit Konsiderans", "Konsiderans", "1,0000", "Bagian Konsiderans pembuka KUHP (28 token BM25; 100% valid)."],
        ["`1`", "Unit Pasal 1", "Pasal 1 [(1), (2)]", "1,0000", "Asas legalitas & larangan analogi + Penjelasan Ayat (1)–(2)."],
        ["`2`", "Unit Pasal 2", "Pasal 2 [(1)–(3)]", "1,0000", "Hukum yang hidup dalam masyarakat + Penjelasan Ayat (1)–(3)."],
        ["`252`", "Unit Pasal 252", "Pasal 252 [(1), (2)]", "1,0000", "163 token BM25 (`gaib` IDF 6,0599); vektor 768-d norm `1,0000`."],
        ["`642`", "Unit Pasal 624", "Pasal 624 [(1)]", "1,0000", "Ketentuan Penutup (pemberlakuan 3 tahun pasca-pengundangan)."],
    ]
    style_mib_table(
        doc,
        2,
        "Pemetaan Tiga Lapis Indeks Vektor FAISS (*IndexFlatL2*) Menuju Metadata dan Fitur *Tri-Blok*",
        ["FAISS ID", "Identitas Chunk", "Pasal & Ayat", "Norma L2", "Ringkasan Fitur Terindeks"],
        [1.5, 3.0, 2.9, 1.6, 7.0],
        t2_feat_rows,
        center_cols={0, 3},
        font_size_pt=8.0,
    )

    # 3.3 Eksperimen Retrieval: Chunking, Tunggal vs Hibrida, Kalibrasi, Threshold, Stress Tests (Blok II)
    add_subsection_heading(
        doc,
        "3.3 Hasil Eksperimen Retrieval: Sensitivitas Chunk, Metode Tunggal vs. Hibrida, Kalibrasi RRF, Threshold, dan Uji Ketahanan",
    )
    h33_p1 = (
        "Pengujian *retrieval* dievaluasi atas 50 kueri *Golden Dataset* Buku Kesatu (`Pasal 1–53`) melintasi 20 kombinasi: empat ukuran *fixed-size* "
        "(128, 256, 384, 500 token) versus *Hierarchical Semantic (Tri-Blok)* pada keempat skema (*Sparse BM25 Murni*, *Dense IndoBERT Murni*, "
        "*Hybrid RRF Standar* *w*=1,0:1,0, dan *Weighted RRF Terkalibrasi* *w*=2,0:0,3; *k*=60 dengan *Lexical Primacy Guardrail*). Matriks hasil "
        "lengkap dirangkum pada Tabel 3 dan divisualisasikan pada Gambar 2 dan Gambar 3."
    )
    add_body_paragraph(doc, track("hasil", h33_p1))

    # Tabel 3: Matriks 20 Kombinasi
    t3_mat_rows = []
    for r in metrics["full_comparison"]:
        m_disp = (
            r["Metode Retrieval"]
            .replace("w=1.0:1.0, k=60", "*w*=1,0:1,0; *k*=60")
            .replace("w=2.0:0.3, k=60", "*w*=2,0:0,3; *k*=60")
        )
        t3_mat_rows.append(
            [
                r["Ukuran/Metode Chunk"],
                r["Jumlah Chunk"],
                m_disp,
                fmt_comma(r["Hit@1"]),
                fmt_comma(r["Hit@3"]),
                fmt_comma(r["Hit@5"]),
                fmt_comma(r["MRR"]),
                fmt_comma(r["Latensi (ms)"]),
            ]
        )
    style_mib_table(
        doc,
        3,
        "Matriks Perbandingan Kinerja *Retrieval* 20 Kombinasi Ukuran *Chunk* dan Metode pada 50 Kueri *Golden Dataset*",
        ["Skema / Ukuran Chunk", "Chunk", "Metode Retrieval", "Hit@1", "Hit@3", "Hit@5", "MRR", "Latensi (ms)"],
        [3.65, 1.15, 4.65, 1.25, 1.25, 1.25, 1.35, 1.50],
        t3_mat_rows,
        center_cols={1, 3, 4, 5, 6, 7},
        bold_rows={len(t3_mat_rows) - 1},
        font_size_pt=7.7,
    )

    add_mib_figure(
        doc,
        FIGURES_DIR / "fig2_komparasi_ablasi_retrieval.png",
        2,
        "Perbandingan Kinerja Empat Metode *Retrieval* pada *Hierarchical Tri-Blok* dan Nilai *MRR* terhadap *Fixed-Size* 500 Token",
        width_cm=15.0,
    )
    add_mib_figure(
        doc,
        FIGURES_DIR / "fig3_sensitivitas_chunk_dan_rrf.png",
        3,
        "Kurva Sensitivitas Ukuran *Fixed-Size Chunking* (128–500 Token vs. *Tri-Blok*) dan Kalibrasi Rasio Bobot *Weighted RRF* (*k* = 60)",
        width_cm=15.0,
    )

    h33_p2 = (
        "Empat temuan empiris krusial terungkap dari Tabel 3 serta Gambar 2 dan Gambar 3 menurut metrik Persamaan (5) dan Persamaan (6). Pertama, kombinasi *Tri-Blok* dengan **Weighted RRF "
        "Terkalibrasi** mencatatkan performa puncak di seluruh matriks evaluasi (`Hit@1 = 60,00%`, `Hit@3 = 80,00%`, `Hit@5 = 88,00%`, dan "
        "`MRR = 0,7057` pada latensi 43,14 ms; selaras dengan log ablasi Skenario D pada 55,94 ms sebelum kondisi *warm cache*). Kedua, pada "
        "Gambar 3(a), variasi ukuran *fixed-size chunking* mulai dari 128 token (865 *chunk*), 256 token (623 *chunk*), 384 token (611 *chunk*), "
        "hingga 500 token (606 *chunk*) tertahan pada *ceiling effect* maksimal `Hit@5 = 78,00%` (`MRR = 0,6273`), membuktikan bahwa lonjakan "
        "+10,00% `Hit@5` bersumber langsung dari pemertahanan batas ayat dan keutuhan Penjelasan Autentik. Ketiga, metode *Dense Murni* hanya "
        "meraih `Hit@5 = 34,00%` pada indeks *Tri-Blok* (di bawah *Fixed-500* `44,00%`) akibat anisotropi ruang vektor IndoBERT yang belum "
        "melalui *contrastive fine-tuning* hukum ditambah dilusi *mean pooling* oleh tajuk seragam *Tri-Blok*; akibatnya, pembobotan seimbang "
        "*Hybrid 1:1* tanpa *guardrail* menjatuhkan akurasi BM25 dari `82,00%` ke `66,00%`. Keempat, sapuan bobot *k* = 60 pada Gambar 3(b) "
        "memperlihatkan bahwa rasio *1,00:0,00* hingga *0,65:0,35* bertahan di `Hit@5 = 82,00%` (`MRR = 0,6733–0,6833`), rasio seimbang/dominan "
        "*dense* (*0,50:0,50* s.d. *0,30:0,70*) merosot bertahap dari `80,00%` ke `76,00%` sebelum runtuh ke `34,00%` pada *0,00:1,00*, sedangkan "
        "penyetelan asimetris `2,0:0,3` (*k* = 60) memadukan stabilitas leksikal dan penyelamatan semantik. Tanpa *Lexical Primacy Guardrail*, "
        "`Weighted RRF` sudah mengamankan `Hit@5 = 88,00%` tetapi `Hit@1` tertahan di `36,00%` (`MRR = 0,5587`), sebelum *guardrail* memulihkan "
        "presisi puncak menjadi `Hit@1 = 60,00%` dan `MRR = 0,7057`."
    )
    add_body_paragraph(doc, track("hasil", h33_p2))

    h33_p3 = (
        "Audit kualitatif pada 50 kueri *Golden Dataset* memperlihatkan bahwa BM25 mengungguli *Dense* di 27 kueri saat kosakata hukum eksak "
        "dominan (misalnya ID 2 terkait larangan *analogi* pada `Pasal 1 ayat (2)`), sedangkan *Dense Murni* menembus *Top-5* pada 3 kueri saat "
        "BM25 gagal total (`ID 1`, `ID 12`, dan `ID 13`), yang ketiganya sukses diselamatkan oleh *Weighted RRF* ke dalam *Top-3*. Lebih jauh, "
        "pada `ID 10` (`Pasal 8 ayat (1)`) dan `ID 13` (`Pasal 11`), kedua metode tunggal gagal menguasai peringkat pertama namun kolaborasi "
        "peringkat mempromosikan target tepat ke **Rank 1**. Mekanisme matematis penyelamatan tersebut diuraikan rinci pada **Kueri ID 1** "
        "(*\"Apakah seseorang bisa dipidana atas perbuatan yang belum diatur undang-undang?\"*, target `Pasal 1`) di Tabel 4: rasio BM25 "
        "Rank 1 (`Pasal 187` = 14,5833) terhadap Rank 2 (`Pasal 2` = 14,4892) adalah `1,0065` (< 1,05), sehingga *guardrail* tidak "
        "mengunci posisi puncak. Dukungan Rank 1 cabang *Dense* (`cos = 0,628814`, komponen `+0,004918`) mengangkat `Pasal 1` dari Rank 9 BM25 "
        "(komponen `0,028986`) menjadi skor akhir **0,033904 (Rank 3)**."
    )
    add_body_paragraph(doc, track("hasil", h33_p3))

    t4_trace_rows = [
        ["1", "Pasal 2", "Tidak", "2 (14,4892)", "6 (0,6167)", "2,0 / 62 = 0,032258", "0,3 / 66 = 0,004545", "**0,036804**"],
        ["2", "Pasal 125", "Tidak", "3 (13,2570)", "11 (0,6088)", "2,0 / 63 = 0,031746", "0,3 / 71 = 0,004225", "**0,035971**"],
        ["3", "**Pasal 1**", "**Ya**", "9 (11,3803)", "1 (0,6288)", "2,0 / 69 = 0,028986", "0,3 / 61 = 0,004918", "**0,033904**"],
        ["4", "Pasal 187", "Tidak", "1 (14,5833)", ">30 (-)", "2,0 / 61 = 0,032787", "0,000000", "**0,032787**"],
        ["5", "Pasal 417", "Tidak", "4 (13,0125)", ">30 (-)", "2,0 / 64 = 0,031250", "0,000000", "**0,031250**"],
    ]
    style_mib_table(
        doc,
        4,
        "Perhitungan Matematis *Step-by-Step Weighted RRF* (*w*=2,0:0,3; *k*=60) pada Kueri ID 1 *Golden Dataset*",
        ["Rank", "Identitas Chunk", "Target", "*r*_{BM25} (Skor)", "*r*_{Dense} (Cos)", "Komp. BM25", "Komp. Dense", "Skor WRRF"],
        [0.9, 2.5, 1.1, 2.1, 2.0, 2.5, 2.5, 2.4],
        t4_trace_rows,
        center_cols={0, 2, 7},
        bold_rows={2},
        font_size_pt=7.8,
    )

    h33_p4 = (
        "Simulasi pemotongan kandidat berbasis ambang batas (*threshold*) pada 500 kandidat *Top-10* (Tabel 5 dan Gambar 4(a)) menyingkap sifat "
        "kompresi matematis konstanta *k* = 60: rentang skor *Weighted RRF* terkonsentrasi di pita sangat sempit (`0,028571` s.d. `0,037705`, "
        "median `P`_{50} = `0,031746`), meskipun rerata skor pasal target (`0,034799`) konsisten melampaui kandidat bukan target (`0,031867`). "
        "Penetapan rasio relatif \u2264 70% terhadap skor Top-1 tidak memangkas *noise* sama sekali (0,00%) sebab kontribusi minimal peringkat ke-10 "
        "masih mencapai 75,78% dari batas atas teoretis (`2,0/61 + 0,3/61`), sedangkan ambang persentil tinggi (`P`_{75} = `0,033651` atau "
        "`P`_{90} = `0,036159`) menekan *Recall* hingga `50,00%–38,00%` dan memicu 10%–28% kueri kehilangan seluruh konteks (`0-Konteks`). Dengan "
        "demikian, batas **Top-5 baku** merupakan titik keseimbangan paling optimal karena memangkas **54,63%** *noise*, menggandakan *Precision* ke "
        "`17,60%`, mempertahankan **Recall 88,00%**, dan menjamin nol kegagalan *empty retrieval*; apabila filter dinamis diperlukan pada layanan "
        "produksi, rasio relatif konservatif \u2265 85% Top-1 (*Recall* 90,00%, pemangkasan *noise* 41,41%) lebih aman untuk menjaga pasal pengecualian."
    )
    add_body_paragraph(doc, track("hasil", h33_p4))

    t5_thr_rows = []
    for r in metrics["threshold"]:
        cfg = r["Konfigurasi_Threshold"]
        if cfg == "Rasio >= 50% Skor Top-1 (Skor Sistem Aktual)":
            continue
        t5_thr_rows.append(
            [
                cfg.replace("Skor Sistem Aktual", "Top-1 Sistem").replace(">=", "\u2265"),
                fmt_comma(r["Nilai_Ambang"]),
                fmt_comma(r["Rata2_Kandidat_Lolos"]),
                fmt_comma(r["Noise_Dibuang (%)"]),
                fmt_comma(r["Precision_Lolos (%)"]),
                fmt_comma(r["Recall_Hit_Rate (%)"]),
                fmt_comma(r["F1_Harmonik (%)"]),
                r["Query_Tanpa_Konteks"],
            ]
        )
    style_mib_table(
        doc,
        5,
        "Simulasi *Trade-Off* Ambang Batas Skor *Weighted RRF* pada Kandidat *Top-10* (50 Kueri)",
        ["Konfigurasi Threshold", "Ambang", "Rerata Lolos", "Noise Dibuang", "Precision", "Recall", "F1", "0-Konteks"],
        [5.3, 1.5, 1.5, 1.7, 1.5, 1.4, 1.4, 1.7],
        t5_thr_rows,
        center_cols={1, 2, 3, 4, 5, 6, 7},
        bold_rows={1},
        font_size_pt=7.7,
    )

    h33_p5 = (
        "Pengujian ketahanan di luar Buku Kesatu dilaksanakan melintasi 26 skenario Buku Kedua (Tabel 6 dan Tabel 7). Pada **Skenario A** "
        "(7 pasal representatif \u00d7 3 gaya bahasa: normatif, awam, dan studi kasus = 21 kueri), seluruh kueri bergaya **normatif (7/7 = 100%)** "
        "ditemukan di *Top-3* oleh BM25 maupun *Weighted RRF*. Secara agregat pada *Hit@3*, *Weighted RRF* unggul **57,14%** (12/21) di atas "
        "BM25 (`52,38%`) dan *Dense* (`19,05%`), sedangkan pada *Hit@5* BM25 mencapai `76,19%` (16/21) dibanding *Weighted RRF* `66,67%` (14/21). "
        "Kolaborasi hibrida berhasil mempromosikan `Pasal 622 Ayat (4)` normatif dari Rank 3 ke Rank 1 serta mengunci 3/3 *Hit@3* dan *Hit@5* pada "
        "`Pasal 492` (Penipuan), sementara cabang *Dense* unggul 3/3 pada `Pasal 459` (menangkap kasus racun tanpa kata kunci statutori di Rank 2); "
        "sebaliknya, *slang* awam ekstrem seperti *\"dukun santet\"* (`Pasal 252`) masih meleset di ketiga metode. Pada **Skenario B** (5 kasus "
        "salah kaprah sehari-hari di Tabel 7), BM25 dan *Weighted RRF* sukses mengunci **Rank 1 di 4 dari 5 kasus (80,00%)**—yakni delik aduan "
        "kohabitasi (`Pasal 412`), kritik kepentingan umum (`Pasal 218`), pencurian ringan di bawah Rp500.000 (`Pasal 478`), dan penggelapan "
        "barang titipan (`Pasal 486`)—berkat kata pemilah di blok Penjelasan Autentik, jauh melampaui *Dense Murni* (`40,00%`). Namun, pada "
        "kasus pembelaan diri terhadap pelaku begal (*noodweer*, target `Pasal 34` dan `Pasal 43`), seluruh metode gagal menempatkan target di "
        "*Top-5* karena kata *\"membela diri\"*, *\"malam hari\"*, dan *\"membunuh\"* menarik pasal jebakan (`Pasal 434`, `Pasal 477`, dan "
        "`Pasal 458` di Rank 3) sementara pasal pembenar bertetangga (`Pasal 33` dan `Pasal 42`) berada di Rank 4–5."
    )
    add_body_paragraph(doc, track("hasil", h33_p5))

    sa_groups: Dict[str, Dict[str, Any]] = {}
    for row in metrics["additional_tests"]:
        if "Skenario A" not in row["Skenario"]:
            continue
        p_lbl = row["Target_Pasal"]
        grp = sa_groups.setdefault(p_lbl, {"n": 0, "b3": 0, "b5": 0, "d3": 0, "d5": 0, "w3": 0, "w5": 0})
        grp["n"] += 1
        grp["b3"] += 1 if row["BM25_Hit@3"] == "True" else 0
        grp["b5"] += 1 if row["BM25_Hit@5"] == "True" else 0
        grp["d3"] += 1 if row["Dense_Hit@3"] == "True" else 0
        grp["d5"] += 1 if row["Dense_Hit@5"] == "True" else 0
        grp["w3"] += 1 if row["Weighted_RRF_Hit@3"] == "True" else 0
        grp["w5"] += 1 if row["Weighted_RRF_Hit@5"] == "True" else 0

    t6_notes = {
        "Pasal 459": "Dense unggul 3/3 (kasus racun Rank 2); BM25 & WRRF 2/3.",
        "Pasal 622 Ayat (4)": "Normatif dipromosikan WRRF ke **Rank 1**; awam tergeser ayat lain.",
        "Pasal 252": "Normatif & kasus teluh Rank 1; slang *dukun santet* gagal di seluruh cabang.",
        "Pasal 476": "Normatif Rank 1; kueri listrik awam tergeser suara *dense* ke luar Top-5 WRRF.",
        "Pasal 466": "Hanya normatif sukses; awam/kasus tertarik ke pasal luka fisik lain (`Pasal 337/155`).",
        "Pasal 492": "**WRRF sempurna 3/3 Hit@3 & Hit@5**, menaikkan kasus bank palsu ke Rank 2.",
        "Pasal 605": "Normatif & awam sukses; studi kasus proyek tertarik ke pemalsuan surat (`Pasal 347`).",
    }
    t6_rows = [
        [p_lbl, f"{g['b3']}/{g['n']} | {g['b5']}/{g['n']}", f"{g['d3']}/{g['n']} | {g['d5']}/{g['n']}", f"{g['w3']}/{g['n']} | {g['w5']}/{g['n']}", t6_notes.get(p_lbl, "-")]
        for p_lbl, g in sa_groups.items()
    ]
    style_mib_table(
        doc,
        6,
        "Hasil Uji Ketahanan Multi-Kueri per Pasal Terpilih Skenario A (7 Pasal \u00d7 3 Ragam Bahasa = 21 Kueri)",
        ["Pasal Target", "BM25 (H@3|H@5)", "Dense (H@3|H@5)", "WRRF (H@3|H@5)", "Analisis Perilaku"],
        [2.6, 2.2, 2.2, 2.2, 6.8],
        t6_rows,
        center_cols={1, 2, 3},
        font_size_pt=7.8,
    )

    t7_rows = []
    for row in metrics["additional_tests"]:
        if "Skenario B" not in row["Skenario"]:
            continue
        short_name = {
            "B_01_NOODWEER_BEGAL": "Pembelaan Terpaksa vs. Begal",
            "B_02_DELIK_ADUAN_KOHABITASI": "Kohabitasi (Delik Aduan RT)",
            "B_03_KRITIK_VS_PENGHINAAN": "Kritik Kebijakan vs. Penghinaan",
            "B_04_PENCURIAN_RINGAN": "Pencurian Ringan \u2264 Rp500 rb",
            "B_05_PENGGELAPAN_VS_PENCURIAN": "Barang Titipan (Penggelapan)",
        }.get(row["ID_Uji"], row["ID_Uji"])
        trap_short = {
            "B_01_NOODWEER_BEGAL": "`Pasal 458 / 466`",
            "B_02_DELIK_ADUAN_KOHABITASI": "Delik Umum / Aduan Warga",
            "B_03_KRITIK_VS_PENGHINAAN": "`Pasal 217 / 256`",
            "B_04_PENCURIAN_RINGAN": "`Pasal 476 / 477`",
            "B_05_PENGGELAPAN_VS_PENCURIAN": "`Pasal 476`",
        }[row["ID_Uji"]]
        tgt_short = {
            "B_01_NOODWEER_BEGAL": "`Pasal 34 / 43`",
            "B_02_DELIK_ADUAN_KOHABITASI": "`Pasal 412 / 24`",
            "B_03_KRITIK_VS_PENGHINAAN": "`Pasal 218 / 240`",
            "B_04_PENCURIAN_RINGAN": "`Pasal 478`",
            "B_05_PENGGELAPAN_VS_PENCURIAN": "`Pasal 486`",
        }[row["ID_Uji"]]
        def _clean_top3(s: str) -> str:
            return ", ".join(part.split(" (")[0].replace("kuhp_pasal_", "Pasal ") for part in s.split(" | "))
        t7_rows.append(
            [
                short_name,
                trap_short,
                tgt_short,
                f"{_clean_top3(row['BM25_Top3'])} (**{row['BM25_Rank']}**)",
                f"{_clean_top3(row['Dense_Top3'])} (**{row['Dense_Rank']}**)",
                f"{_clean_top3(row['Weighted_RRF_Top3'])} (**{row['Weighted_RRF_Rank']}**)",
            ]
        )
    style_mib_table(
        doc,
        7,
        "Hasil Uji Kasus Salah Kaprah Hukum Skenario B (5 Kasus Miskonsepsi Sehari-hari)",
        ["Kasus Uji", "Trap Miskonsepsi", "Target Benar", "Top-3 BM25 (Rank)", "Top-3 Dense (Rank)", "Top-3 WRRF (Rank)"],
        [2.7, 2.1, 1.9, 3.1, 3.1, 3.1],
        t7_rows,
        center_cols=set(),
        font_size_pt=7.4,
    )

    # 3.4 Evaluasi Generasi (RAGAS), Audit Guardrail Sitasi, dan Validasi Pakar (Blok III)
    add_subsection_heading(doc, "3.4 Hasil Evaluasi Generasi (RAGAS), Audit Guardrail Sitasi, dan Validasi Pakar")
    h34_p1 = (
        "Pada Blok III, evaluasi generasi ujung-ke-ujung terhadap 50 kueri *Golden Dataset* menggunakan hakim otomatis berbasis *LLM* (`qwen/qwen3.8-27b`, "
        "suhu 0,0) pasca pemulihan tiga kueri terdampak batas laju API (`ID 34`, `38`, dan `39`) dirangkum pada Gambar 4(b) dan Tabel 8. Sistem "
        "mencatat **RAGAS Answer Relevance 94,80%** (median 95,00%; 20/50 bernilai sempurna 1,00 dan seluruh 50/50 kueri \u2265 0,80), membuktikan "
        "bahwa jawaban berfokus penuh pada pertanyaan hukum pengguna. Sementara itu, **RAGAS Faithfulness** memperoleh rerata **83,10%** "
        "(median **85,00%**; 40/50 kueri \u2265 0,85 termasuk 8 kueri bernilai 1,00); pemeriksaan galat membuktikan bahwa selisih 1,90 poin antara rerata "
        "dan median bersumber tepat dari 10 kueri yang mendapat penalti saat model mengutip pasal tambahan di luar konteks *Top-5* atau ketika pasal "
        "target luput ditarik *retriever*."
    )
    add_body_paragraph(doc, track("hasil", h34_p1))

    add_mib_figure(
        doc,
        FIGURES_DIR / "fig4_threshold_dan_generasi.png",
        4,
        "Analisis *Trade-Off Threshold* Skor *Weighted RRF* (*Top-10*) dan Profil Kinerja Generasi *RAGAS* serta *Guardrail* Sitasi (*N* = 50)",
        width_cm=15.0,
    )

    t8_rows = [
        ["**RAGAS Answer Relevance** (50 kueri)", f"**{metrics['gen']['ar_mean']:.2f}%** (0,9480)".replace(".", ","), "95,00% (0,95)", "20 kueri bernilai 1,00; seluruh 50/50 kueri \u2265 0,80"],
        ["**RAGAS Faithfulness** (50 kueri)", f"**{metrics['gen']['faith_mean']:.2f}%** (0,8310)".replace(".", ","), "85,00% (0,85)", "40/50 kueri \u2265 0,85; 10/50 penalti rujukan luar konteks"],
        ["**Guardrail Citation Accuracy**", f"**{metrics['gen']['ca_mean']:.2f}%** (0,9357)".replace(".", ","), "100,00% (1,00)", "40/50 *strictly grounded*; 10/50 *ungrounded citation warning* (100%)"],
        ["Latensi Generasi *LLM* (Groq API)", "1,77 detik (bebas *retry*)", "\u2014", "Batch mentah 179,35 dtk karena jeda *backoff* HTTP 429 beruntun"],
        ["Verifikasi Fungsional & Regresi", "**28 / 28 LULUS (100%)**", "\u2014", "Seluruh lima lapisan inti alur kerja terverifikasi bebas regresi"],
        ["Validasi *Ground Truth* Pakar Hukum", "**50 + 26 Skenario Valid**", "\u2014", "Kristianus Jimy Pratama, S.H., M.H. (S.H. Unsri, M.H. UGM; Legal Bank Mandiri)"],
    ]
    style_mib_table(
        doc,
        8,
        "Rekapitulasi Kinerja Generasi *RAGAS*, Audit *Guardrail* Sitasi, Verifikasi Fungsional, dan Validasi Pakar Hukum",
        ["Indikator Evaluasi", "Nilai Rata-Rata / Capaian", "Median", "Keterangan Distribusi Empiris"],
        [4.5, 3.2, 2.1, 6.2],
        t8_rows,
        center_cols={1, 2},
        font_size_pt=8.0,
    )

    h34_p2 = (
        "Pada lapisan verifikasi sitasi (Persamaan (7)), modul **Strict Grounding Guardrail** membukukan rata-rata *Citation Accuracy* **93,57%**: "
        "sebanyak **40 dari 50 kueri (80,00%)** terverifikasi berstatus *strictly grounded* tanpa rujukan di luar lima konteks teratas, sementara **10 "
        "dari 50 kueri (20,00%)** (`ID 6`, `18`, `21`, `23`, `24`, `28`, `44`, `45`, `46`, dan `48`) memicu spanduk *ungrounded citation warning* secara "
        "otomatis. Sebagai ilustrasi pada ID 48 mengenai tujuan pemidanaan—ketika `Pasal 51` luput ditarik ke *Top-5*—model mengutip `Pasal 3` dan `Pasal 75` "
        "(2 sitasi sah) bersamaan dengan tiga rujukan luar konteks (`Pasal 51`, `Pasal 54`, dan `Pasal 70`), memicu *guardrail* mencatat skor *CA* 40,00% "
        "dengan tingkat deteksi **100%** baik pada seluruh 10 kasus log aktual maupun uji jebakan sitasi fiktif (`Pasal 999`). Secara implementatif, "
        "prototipe antarmuka web interaktif menyajikan keluaran pemformat respons terstruktur ke dalam tiga pilar tetap—kesimpulan hukum, dasar hukum beserta "
        "penalaran, serta kutipan bunyi pasal asli lengkap dengan Penjelasan Autentik dan panel inspeksi sumber peringkat #1 hingga #5. Pengujian regresi "
        "otomatis mengonfirmasi kelulusan 100% di seluruh lima lapisan inti alur kerja tanpa kegagalan fungsional, sementara validasi ahli hukum oleh "
        "**Kristianus Jimy Pratama, S.H., M.H.** (Sarjana Hukum Universitas Sriwijaya & Magister Hukum Universitas Gadjah Mada; Legal & Regulatory PT Bank "
        "Mandiri) mengesahkan seluruh 76 skenario uji sebagai tolok ukur evaluasi sistem."
    )
    add_body_paragraph(doc, track("hasil", h34_p2))

    # =========================================================================
    # 4. KESIMPULAN (MIN 200 KATA - WAJIB PARAGRAF, TANPA BULLET)
    # =========================================================================
    add_section_heading(doc, "4. KESIMPULAN")

    concl_p1 = (
        "Penelitian ini telah berhasil mengoptimalkan keandalan sistem *Retrieval-Augmented Generation* (*RAG*) pada korpus KUHP Baru (Undang-Undang "
        "Nomor 1 Tahun 2023) dengan menggabungkan pembersihan spasial dua lapis, segmentasi semantik hierarkis berformat Tri-Blok, indeksasi ganda "
        "BM25 dan IndoBERT-FAISS *IndexFlatL2*, fusi peringkat *Weighted Reciprocal Rank Fusion* (*Weighted RRF*) disertai *Lexical Primacy "
        "Guardrail*, serta audit sitasi *Strict Grounding Guardrail*. Pembersihan teks mengekstraksi tuntas seluruh 624 pasal dari 345 halaman PDF "
        "JDIH dengan 0,00% kebocoran *header/footer*, sementara *Hierarchical Semantic Chunking* membentuk 643 *chunk* tervalidasi penuh oleh "
        "Pydantic v2 tanpa memotong satu pun batas ayat. Ekstraksi fitur menghasilkan indeks BM25 tanpa *stemming* (0,11 detik; bobot IDF langka "
        "seperti `gaib = 6,0599` terjaga) dan vektor 768 dimensi bernorma *L*_{2} = 1,0000 pada FAISS. Pada pengujian komparatif 50 kueri *Golden "
        "Dataset*, skema Tri-Blok bersama *Weighted RRF* terkalibrasi (*w*_{BM25} = 2,0; *w*_{Dense} = 0,3; *k* = 60) mencapai puncak kinerja "
        "`Hit@1 = 60,00%`, `Hit@3 = 80,00%`, `Hit@5 = 88,00%`, dan `MRR = 0,7057` pada latensi 43,14 ms, mengungguli seluruh variasi *fixed-size* "
        "(tertahan pada *ceiling* `Hit@5 = 78,00%`), *Dense Murni* (`34,00%`), maupun *Hybrid RRF Standar* 1:1 (`66,00%`). Simulasi *threshold* "
        "membuktikan bahwa batas Top-5 merupakan titik optimal yang menyaring 54,63% *noise* tanpa kasus *empty retrieval*, sementara evaluasi generasi "
        "mencapai *Answer Relevance* 94,80%, *Faithfulness* rata-rata 83,10% (median 85,00%), *Citation Accuracy* 93,57% dengan deteksi sitasi "
        "luar konteks 100%, kelulusan 28/28 unit test, dan pengesahan 76 skenario uji oleh pakar hukum."
    )
    add_body_paragraph(doc, track("kesimpulan", concl_p1))

    concl_p2 = (
        "Meskipun menunjukkan ketahanan pada kueri normatif (100% di Skenario A) dan 4/5 kasus salah kaprah hukum di Skenario B, penelitian ini "
        "memiliki keterbatasan ruang lingkup berupa pemfokusan basis pengetahuan pada satu undang-undang tunggal (KUHP Baru) serta kegagalan "
        "*retrieval* ketika ungkapan awam sangat jauh dari terminologi statutori, sebagaimana terjadi pada kasus pembelaan terpaksa (*noodweer*) "
        "terhadap pelaku begal (`Pasal 34` dan `Pasal 43`) maupun jargon *santet* (`Pasal 252`). Pengembangan lanjutan disarankan untuk mengintegrasikan "
        "modul perluasan istilah hukum (*legal query expansion*), melakukan *contrastive fine-tuning* model *embedding* hukum Indonesia atau *cross-encoder "
        "reranker*, serta memperluas cakupan lintas regulasi (*cross-regulation RAG*) seperti KUHAP, UU ITE, dan UU Tipikor guna mendukung sistem "
        "bantuan hukum nasional yang semakin komprehensif."
    )
    add_body_paragraph(doc, track("kesimpulan", concl_p2))

    # =========================================================================
    # UCAPAN TERIMAKASIH & REFERENCES (TNR 9 PT, IEEE)
    # =========================================================================
    add_section_heading(doc, "UCAPAN TERIMAKASIH")
    add_body_paragraph(
        doc,
        "Penulis menyampaikan terima kasih kepada Program Studi Informatika, Fakultas Teknologi Industri, Institut Teknologi Nasional (Itenas) Bandung "
        "atas dukungan fasilitas penelitian Tugas Akhir, serta kepada Bapak **Kristianus Jimy Pratama, S.H., M.H.** (Sarjana Hukum Universitas Sriwijaya "
        "dan Magister Hukum Universitas Gadjah Mada; Legal & Regulatory PT Bank Mandiri) selaku validator ahli hukum yang telah menelaah dan "
        "memvalidasi keabsahan dataset *ground truth* KUHP serta 26 skenario uji tambahan pada penelitian ini.",
    )

    add_section_heading(doc, "REFERENCES", align_center=False, before_pt=6.0)
    for idx, ref in enumerate(REFERENCES_IEEE, start=1):
        p_ref = doc.add_paragraph()
        p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p_ref.paragraph_format
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.65)
        pf.first_line_indent = Cm(-0.65)
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        add_run(p_ref, f"[{idx}]\t", size_pt=9.0)
        add_rich_runs(p_ref, ref, size_pt=9.0)

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))

    # Hitung kata otomatis per bagian
    for key, texts in section_texts.items():
        word_counts[key] = sum(count_words(t) for t in texts)
    word_counts["total_body"] = (
        word_counts["pendahuluan"] + word_counts["metodologi"] + word_counts["hasil"] + word_counts["kesimpulan"]
    )
    word_counts["total_references"] = len(REFERENCES_IEEE)
    unique_cited = sorted(set(cited_numbers))
    missing_from_text = [i for i in range(1, len(REFERENCES_IEEE) + 1) if i not in unique_cited]
    out_of_range = [i for i in unique_cited if i < 1 or i > len(REFERENCES_IEEE)]

    # Audit kebocoran markup & flag kode mentah di seluruh paragraf & sel tabel dokumen
    all_rendered_texts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                all_rendered_texts.append(cell.text)
    markup_leaks = [
        t[:80]
        for t in all_rendered_texts
        if ("`" in t or " *" in t or "* " in t or "**" in t or ("*," in t and "1,*" not in t))
    ]
    raw_flag_pat = re.compile(
        r"is_complete|missing_articles|has_penjelasan|header_footer_noise_rate|extra\s*=|FRESIDEN|l2l Hukum|"
        r"bm25_index\.pkl|faiss_index_kuhp|kuhp_pasal_|kuhp_konsiderans|A_459|B_01_NOODWEER|"
        r"STRICTLY_GROUNDED|WARNING_UNGROUNDED|RagasGroqJudge|LegalResponseFormatter|app\.py|scripts/|2,285",
        re.I,
    )
    raw_flag_leaks = [t[:80] for t in all_rendered_texts if raw_flag_pat.search(t)]

    return {
        "output_docx": str(output_docx),
        "title_text": title_text,
        "word_counts": word_counts,
        "unique_cited_count": len(unique_cited),
        "missing_from_text": missing_from_text,
        "out_of_range_citations": out_of_range,
        "markup_leaks": markup_leaks,
        "raw_flag_leaks": raw_flag_leaks,
    }


def convert_to_pdf_and_count_pages(docx_path: Path) -> Optional[int]:
    """Mengonversi DOCX ke PDF di /tmp untuk memverifikasi jumlah halaman aktual tanpa mengotori folder draft."""
    soffice = shutil.which("libreoffice") or shutil.which("soffice")
    if not soffice:
        return None
    tmp_dir = Path("/tmp/mib_audit")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(tmp_dir), str(docx_path)],
        capture_output=True,
        check=False,
    )
    pdf_path = tmp_dir / f"{docx_path.stem}.pdf"
    if not pdf_path.exists():
        return None
    import pymupdf
    pdf_doc = pymupdf.open(str(pdf_path))
    n_pages = len(pdf_doc)
    pdf_doc.close()
    return n_pages


def main() -> None:
    """Titik masuk penyusunan artikel MIB dan cetak laporan audit otomatis."""
    os.chdir(str(PROJECT_ROOT))
    report = build_article(OUTPUT_DOCX)
    n_pages = convert_to_pdf_and_count_pages(OUTPUT_DOCX)
    wc = report["word_counts"]

    checks = [
        ("Judul", wc["judul"], "<= 14 kata", wc["judul"] <= 14 and "perancangan" not in report["title_text"].lower()),
        ("Abstrak (ID)", wc["abstrak_id"], "170-230 kata", 170 <= wc["abstrak_id"] <= 230),
        ("Abstract (EN)", wc["abstract_en"], "170-230 kata", 170 <= wc["abstract_en"] <= 230),
        ("1. PENDAHULUAN", wc["pendahuluan"], "min. 700 kata", wc["pendahuluan"] >= 700),
        ("2. METODOLOGI", wc["metodologi"], "min. 500 kata", wc["metodologi"] >= 500),
        ("3. HASIL & PEMBAHASAN", wc["hasil"], "min. 1.800 kata", wc["hasil"] >= 1800),
        ("4. KESIMPULAN", wc["kesimpulan"], "min. 200 kata", wc["kesimpulan"] >= 200),
        ("Referensi IEEE", wc["total_references"], "min. 20 ref", wc["total_references"] >= 20 and not report["missing_from_text"]),
    ]

    print("=" * 78)
    print("LAPORAN AUDIT OTOMATIS KELAYAKAN NASKAH JURNAL MIB (SINTA 3)")
    print("=" * 78)
    print(f"File Output : {report['output_docx']}")
    print(f"Judul ({wc['judul']} kata): {report['title_text']}")
    print("-" * 78)
    all_ok = True
    for name, val, req, ok in checks:
        status = "LOLOS" if ok else "GAGAL"
        if not ok:
            all_ok = False
        print(f"  {name:24s} : {val:5d} | Syarat: {req:15s} | [{status}]")
    print("-" * 78)
    print(f"  Total Kata Isi (Bab 1-4) : {wc['total_body']} kata")
    print(f"  Sitasi Unik Terpakai     : {report['unique_cited_count']} / {wc['total_references']} (Hilang: {report['missing_from_text']})")
    print(f"  Kebocoran Markup Mentah  : {len(report['markup_leaks'])} {report['markup_leaks'][:2] if report['markup_leaks'] else ''}")
    print(f"  Flag Kode Mentah (Rev.3) : {len(report['raw_flag_leaks'])} {report['raw_flag_leaks'][:2] if report['raw_flag_leaks'] else ''}")
    if report["markup_leaks"] or report["raw_flag_leaks"]:
        all_ok = False
    if n_pages is not None:
        pg_ok = 10 <= n_pages <= 13
        if not pg_ok:
            all_ok = False
        print(f"  Estimasi Halaman (PDF)   : {n_pages} halaman (Target: 11-13 halaman, maks 13) [{'LOLOS' if pg_ok else 'PERLU PENYESUAIAN'}]")
    print("=" * 78)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
