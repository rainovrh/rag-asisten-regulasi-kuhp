#!/usr/bin/env python3
"""
Generator Surat Pernyataan Validasi Pakar (Ground Truth Validation).

Membaca identitas tugas akhir dan dataset Golden Dataset + Uji Tambahan Milestone 2
secara read-only dari repositori, lalu menghasilkan dokumen formal siap tanda tangan
dalam format Microsoft Word (.docx) dan PDF (.pdf).
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GOLDEN_CSV = PROJECT_ROOT / "data" / "datasets" / "golden_dataset_rag_hukum_indonesia_rev3.csv"
DEFAULT_MILESTONE2_JSON = PROJECT_ROOT / "data" / "uji_tambahan_milestone2.json"
DEFAULT_THESIS_DOCX = PROJECT_ROOT / "docs" / "152023007_File_Skripsi_Rainova_Rahaniawan_rev2.docx"
DEFAULT_OUTPUT_DOCX = PROJECT_ROOT / "docs" / "Surat_Pernyataan_Validasi_Ground_Truth_Kristianus_Jimy_Pratama.docx"

FONT_FAMILY = "Times New Roman"


def extract_thesis_metadata(thesis_docx_path: Path) -> Dict[str, str]:
    """Ekstrak judul, nama mahasiswa, NIM, prodi, fakultas, dan institusi dari naskah di repositori."""
    meta = {
        "judul": "Peningkatan Keandalan Jawaban RAG Regulasi Indonesia Melalui Hybrid Retrieval dan Semantic Chunking",
        "nama_mahasiswa": "Rainova Rahaniawan",
        "nim": "152023007",
        "prodi_institusi": "Program Studi Informatika, Fakultas Teknologi Industri, Institut Teknologi Nasional (Itenas) Bandung",
    }
    if not thesis_docx_path.exists():
        return meta

    doc = Document(str(thesis_docx_path))
    paras = [p.text.strip() for p in doc.paragraphs[:25] if p.text.strip()]
    if paras:
        raw_title = paras[0]
        # Konversi judul kapital menjadi Title Case formal dengan kata hubung tetap huruf kecil
        lowercase_conjunctions = {"dan", "di", "ke", "dari", "yang", "atau", "pada", "dalam", "untuk", "dengan"}
        words = raw_title.split()
        normalized_words = []
        for idx_w, w in enumerate(words):
            upper_w = w.upper()
            lower_w = w.lower()
            if upper_w in {"RAG", "KUHP", "UU", "LLM"}:
                normalized_words.append(upper_w)
            elif idx_w > 0 and lower_w in lowercase_conjunctions:
                normalized_words.append(lower_w)
            else:
                normalized_words.append(w.capitalize())
        meta["judul"] = " ".join(normalized_words)

    for idx, line in enumerate(paras):
        if line.lower().startswith("oleh") and idx + 2 < len(paras):
            meta["nama_mahasiswa"] = paras[idx + 1]
            meta["nim"] = paras[idx + 2]
            break

    prodi = next((x for x in paras if "PROGRAM STUDI" in x.upper()), None)
    fakultas = next((x for x in paras if "FAKULTAS" in x.upper()), None)
    univ = next((x for x in paras if "INSTITUT" in x.upper() or "UNIVERSITAS" in x.upper()), None)
    kota = next((x for x in paras if x.upper() == "BANDUNG"), None)

    parts = [p.title() for p in [prodi, fakultas] if p]
    if univ:
        univ_str = univ.title()
        if "Nasional" in univ_str and "Itenas" not in univ_str:
            univ_str += " (Itenas)"
        if kota:
            univ_str += f" {kota.title()}"
        parts.append(univ_str)
    if parts:
        meta["prodi_institusi"] = ", ".join(parts)

    return meta


def load_golden_dataset(csv_path: Path) -> List[Dict[str, str]]:
    """Memuat seluruh kueri Golden Dataset dari file CSV secara read-only."""
    with open(csv_path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_milestone2_dataset(json_path: Path) -> List[Dict[str, str]]:
    """Memuat skenario uji tambahan Milestone 2 (Skenario A + Skenario B) jika tersedia."""
    if not json_path.exists():
        return []
    with open(json_path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    rows: List[Dict[str, str]] = []
    for group in raw.get("scenario_a_multi_query", []):
        pasal_label = group.get("pasal_label", "")
        pasal_id = group.get("pasal_id", "")
        for q_item in group.get("queries", []):
            rows.append(
                {
                    "id": q_item.get("query_id", ""),
                    "kategori": f"Skenario A — Multi-Kueri ({q_item.get('variant_type', '')})",
                    "query": q_item.get("query", ""),
                    "target": f"{pasal_label}\n[{pasal_id}]",
                    "status": "Valid",
                }
            )

    for case in raw.get("scenario_b_misconceptions", []):
        target_lbl = case.get("target_label", "")
        target_ids = ", ".join(case.get("target_pasal", []))
        trap_lbl = case.get("trap_label", "")
        rows.append(
            {
                "id": case.get("case_id", ""),
                "kategori": "Skenario B — Kasus Salah Kaprah",
                "query": case.get("query", ""),
                "target": f"{target_lbl}\n[{target_ids}]\n(Miskonsepsi/Trap: {trap_lbl})",
                "status": "Valid",
            }
        )
    return rows


def enforce_fixed_column_widths(table: Any, col_widths_cm: List[float]) -> None:
    """Memaksa LibreOffice dan MS Word mematuhi lebar kolom eksak melalui tblLayout fixed, tblGrid, dan tcW."""
    col_dxa = [int(round(w * 566.929)) for w in col_widths_cm]
    total_dxa = sum(col_dxa)

    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))

    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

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


def set_cell_margins(cell: Any, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    """Mengatur padding internal sel tabel dalam satuan dxa (1/20 pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_shading(cell: Any, fill_hex: str) -> None:
    """Mengatur warna latar belakang sel tabel."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table: Any, color: str = "4B5563", sz: str = "4") -> None:
    """Mengatur garis tepi tipis formal untuk tabel lampiran."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def remove_table_borders(table: Any) -> None:
    """Menghilangkan seluruh garis tabel untuk blok identitas dan tanda tangan."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def set_row_repeat_header(row: Any) -> None:
    """Menandai baris header tabel agar otomatis berulang pada setiap pergantian halaman."""
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def set_row_cant_split(row: Any) -> None:
    """Mencegah baris tabel terpotong di tengah halaman."""
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def add_bottom_border_to_paragraph(paragraph: Any, color: str = "1E293B", sz: str = "12") -> None:
    """Menambahkan garis pemisah horizontal formal di bawah judul surat."""
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="double" w:sz="{sz}" w:space="6" w:color="{color}"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)


def add_page_number_footer(section: Any) -> None:
    """Menambahkan footer nomor halaman formal (Halaman X dari Y)."""
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    def _add_txt(txt: str) -> None:
        r = p.add_run(txt)
        r.font.name = FONT_FAMILY
        r.font.size = Pt(9)
        r.font.italic = True
        r.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)

    def _add_field(field_name: str) -> None:
        r = p.add_run()
        r.font.name = FONT_FAMILY
        r.font.size = Pt(9)
        r.font.italic = True
        r.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)
        fld_begin = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
        instr = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), field_name))
        fld_sep = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
        fld_end = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
        r._r.append(fld_begin)
        r._r.append(instr)
        r._r.append(fld_sep)
        r._r.append(fld_end)

    _add_txt("Validasi Pakar Ground Truth RAG KUHP (UU No. 1/2023)  |  Halaman ")
    _add_field("PAGE")
    _add_txt(" dari ")
    _add_field("NUMPAGES")


def add_formatted_run(
    paragraph: Any,
    text: str,
    size_pt: float = 11.0,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    color_rgb: Optional[RGBColor] = None,
) -> Any:
    """Menambahkan run teks dengan tipografi Times New Roman konsisten."""
    run = paragraph.add_run(text)
    run.font.name = FONT_FAMILY
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.underline = underline
    if color_rgb is not None:
        run.font.color.rgb = color_rgb
    return run


def add_key_value_table(doc: Document, items: List[Dict[str, Any]]) -> None:
    """Membangun tabel identitas tanpa garis (rata kiri) yang presisi dan rapi."""
    table = doc.add_table(rows=len(items), cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    remove_table_borders(table)

    col_widths_cm = [4.5, 0.4, 11.1]
    enforce_fixed_column_widths(table, col_widths_cm)
    for row_idx, item in enumerate(items):
        row = table.rows[row_idx]
        set_row_cant_split(row)
        for col_idx in range(3):
            set_cell_margins(row.cells[col_idx], top=24, bottom=24, left=35, right=35)

        p_label = row.cells[0].paragraphs[0]
        p_label.paragraph_format.space_before = Pt(0)
        p_label.paragraph_format.space_after = Pt(1)
        p_label.paragraph_format.line_spacing = 1.12
        add_formatted_run(p_label, item["label"], size_pt=11.0)

        p_colon = row.cells[1].paragraphs[0]
        p_colon.paragraph_format.space_before = Pt(0)
        p_colon.paragraph_format.space_after = Pt(1)
        p_colon.paragraph_format.line_spacing = 1.12
        add_formatted_run(p_colon, ":", size_pt=11.0)

        p_val = row.cells[2].paragraphs[0]
        p_val.paragraph_format.space_before = Pt(0)
        p_val.paragraph_format.space_after = Pt(1)
        p_val.paragraph_format.line_spacing = 1.12
        for seg in item["segments"]:
            add_formatted_run(
                p_val,
                seg["text"],
                size_pt=11.0,
                bold=seg.get("bold", False),
                italic=seg.get("italic", False),
                color_rgb=seg.get("color"),
            )


def add_statement_point(doc: Document, number_str: str, parts: List[Dict[str, Any]]) -> None:
    """Menambahkan poin pernyataan bernomor dengan hanging indent rapi."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(0.65)
    p.paragraph_format.first_line_indent = Cm(-0.65)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15

    add_formatted_run(p, f"{number_str}\t", size_pt=11.0, bold=False)
    for seg in parts:
        add_formatted_run(
            p,
            seg["text"],
            size_pt=11.0,
            bold=seg.get("bold", False),
            italic=seg.get("italic", False),
        )


def build_appendix_table(
    doc: Document,
    headers: List[str],
    col_widths_cm: List[float],
    rows_data: List[List[str]],
    center_cols: Optional[set] = None,
) -> None:
    """Membangun tabel lampiran profesional dengan header berulang dan perlindungan anti-terpotong."""
    center_cols = center_cols or set()
    table = doc.add_table(rows=1 + len(rows_data), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, color="64748B", sz="4")
    enforce_fixed_column_widths(table, col_widths_cm)

    # Header baris 0
    hdr_row = table.rows[0]
    set_row_repeat_header(hdr_row)
    set_row_cant_split(hdr_row)
    for col_idx, title in enumerate(headers):
        cell = hdr_row.cells[col_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=85, bottom=85, left=85, right=85)
        set_cell_shading(cell, "1E3A5F")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.08
        add_formatted_run(p, title, size_pt=9.5, bold=True, color_rgb=RGBColor(0xFF, 0xFF, 0xFF))

    # Baris data
    for r_idx, row_vals in enumerate(rows_data):
        row = table.rows[r_idx + 1]
        set_row_cant_split(row)
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for col_idx, val in enumerate(row_vals):
            cell = row.cells[col_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
            set_cell_shading(cell, bg)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            is_status = col_idx == len(headers) - 1
            add_formatted_run(
                p,
                val,
                size_pt=9.0,
                bold=is_status,
                color_rgb=RGBColor(0x06, 0x5F, 0x46) if is_status else RGBColor(0x11, 0x18, 0x27),
            )


def generate_validation_docx(
    output_docx: Path,
    thesis_meta: Dict[str, str],
    golden_rows: List[Dict[str, str]],
    milestone2_rows: List[Dict[str, str]],
    validator_gelar: Optional[str] = None,
) -> None:
    """Menyusun dokumen Surat Pernyataan Validasi Pakar lengkap (.docx)."""
    doc = Document()

    # Konfigurasi halaman A4 & margin standar 2,5 cm (atas/bawah 2,1 cm agar Halaman 1 utuh satu halaman)
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.1)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    # Gaya default Normal
    normal_style = doc.styles["Normal"]
    normal_style.font.name = FONT_FAMILY
    normal_style.font.size = Pt(11)
    normal_style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_FAMILY)

    add_page_number_footer(section)

    # =========================================================================
    # HALAMAN 1: SURAT PERNYATAAN VALIDASI PAKAR
    # =========================================================================
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(2)
    p_title.paragraph_format.line_spacing = 1.15
    add_formatted_run(p_title, "SURAT PERNYATAAN VALIDASI PAKAR (EXPERT VALIDATION)", size_pt=13.0, bold=True)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(14)
    p_sub.paragraph_format.line_spacing = 1.15
    add_formatted_run(p_sub, "VALIDASI DATASET GROUND TRUTH PENELITIAN TUGAS AKHIR", size_pt=11.0, bold=True)
    add_bottom_border_to_paragraph(p_sub, color="1E3A5F", sz="8")

    p_open = doc.add_paragraph()
    p_open.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_open.paragraph_format.space_before = Pt(2)
    p_open.paragraph_format.space_after = Pt(5)
    add_formatted_run(p_open, "Yang bertanda tangan di bawah ini:", size_pt=11.0)

    muted = RGBColor(0x6B, 0x72, 0x80)
    name_segments: List[Dict[str, Any]] = [{"text": "Kristianus Jimy Pratama", "bold": True}]
    if validator_gelar:
        name_segments.append({"text": f", {validator_gelar}", "bold": True})
    else:
        name_segments.append({"text": ", [isi gelar akademik, mis. S.H.]", "italic": True, "color": muted})

    validator_items = [
        {"label": "Nama Lengkap", "segments": name_segments},
        {
            "label": "Latar Belakang Pendidikan",
            "segments": [{"text": "Sarjana Hukum, Universitas Gadjah Mada (UGM)"}],
        },
        {
            "label": "Instansi / Unit Kerja",
            "segments": [
                {"text": "Bagian Hukum (Legal), PT Bank Mandiri (Persero) Tbk., Jakarta"},
                {"text": " [dapat disesuaikan]", "italic": True, "color": muted},
            ],
        },
        {
            "label": "Peran dalam Penelitian",
            "segments": [
                {"text": "Validator Ahli Hukum ("},
                {"text": "Domain Expert Validator", "italic": True},
                {"text": ")"},
            ],
        },
    ]
    add_key_value_table(doc, validator_items)

    p_trans = doc.add_paragraph()
    p_trans.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_trans.paragraph_format.space_before = Pt(8)
    p_trans.paragraph_format.space_after = Pt(5)
    p_trans.paragraph_format.line_spacing = 1.15
    add_formatted_run(p_trans, "Dengan ini menyatakan bahwa saya telah melakukan penelaahan, verifikasi, dan validasi secara objektif terhadap dataset ", size_pt=11.0)
    add_formatted_run(p_trans, "Ground Truth", size_pt=11.0, italic=True)
    add_formatted_run(p_trans, " (", size_pt=11.0)
    add_formatted_run(p_trans, "Golden Dataset", size_pt=11.0, italic=True)
    add_formatted_run(p_trans, ") yang digunakan dalam penelitian Tugas Akhir mahasiswa:", size_pt=11.0)

    researcher_items = [
        {"label": "Nama Mahasiswa", "segments": [{"text": thesis_meta["nama_mahasiswa"], "bold": True}]},
        {"label": "NIM", "segments": [{"text": thesis_meta["nim"]}]},
        {"label": "Program Studi / Institusi", "segments": [{"text": thesis_meta["prodi_institusi"]}]},
        {
            "label": "Judul Penelitian",
            "segments": [{"text": f'"{thesis_meta["judul"]}"', "italic": True}],
        },
    ]
    add_key_value_table(doc, researcher_items)

    p_stmt_intro = doc.add_paragraph()
    p_stmt_intro.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_stmt_intro.paragraph_format.space_before = Pt(8)
    p_stmt_intro.paragraph_format.space_after = Pt(4)
    add_formatted_run(p_stmt_intro, "Adapun butir-butir pernyataan validasi adalah sebagai berikut:", size_pt=11.0)

    n_golden = len(golden_rows)
    n_m2 = len(milestone2_rows)

    point1_parts: List[Dict[str, Any]] = [
        {"text": "Objek yang divalidasi terdiri atas "},
        {"text": f"{n_golden} kueri pertanyaan hukum beserta pemetaan pasal target (", "bold": True},
        {"text": "ground truth", "bold": True, "italic": True},
        {"text": ")", "bold": True},
        {"text": " yang mengacu pada "},
        {"text": "Undang-Undang Republik Indonesia Nomor 1 Tahun 2023 tentang Kitab Undang-Undang Hukum Pidana (KUHP)", "bold": True},
    ]
    if n_m2 > 0:
        point1_parts.extend(
            [
                {"text": ", serta dilengkapi dengan "},
                {"text": f"{n_m2} skenario uji tambahan", "bold": True},
                {"text": " (21 variasi multi-kueri pada 7 pasal representatif dan 5 kasus uji miskonsepsi hukum) sebagaimana tercantum pada Lampiran A dan Lampiran B"},
            ]
        )
    else:
        point1_parts.append({"text": " sebagaimana tercantum pada Lampiran surat ini"})
    point1_parts.append({"text": "."})

    add_statement_point(doc, "1.", point1_parts)
    add_statement_point(
        doc,
        "2.",
        [
            {
                "text": "Penelaahan dilakukan berdasarkan kesesuaian substansi hukum, ketepatan rujukan nomor pasal dan ayat, serta relevansi konteks pertanyaan terhadap ketentuan normatif dalam UU No. 1 Tahun 2023."
            }
        ],
    )
    add_statement_point(
        doc,
        "3.",
        [
            {"text": "Berdasarkan hasil verifikasi tersebut, daftar kueri dan pemetaan pasal target sebagaimana tercantum pada "},
            {"text": "Lampiran", "bold": True},
            {"text": " surat ini dinyatakan "},
            {"text": "valid dan layak", "bold": True},
            {"text": " digunakan sebagai acuan pengujian ("},
            {"text": "ground truth", "italic": True},
            {"text": ") pada evaluasi sistem "},
            {"text": "Retrieval-Augmented Generation", "italic": True},
            {"text": " (RAG) dalam penelitian Tugas Akhir dimaksud."},
        ],
    )
    add_statement_point(
        doc,
        "4.",
        [
            {"text": "Pernyataan ini diberikan semata-mata untuk kepentingan akademik penelitian Tugas Akhir dan tidak merupakan nasihat hukum resmi ("},
            {"text": "legal opinion", "italic": True},
            {"text": ") maupun mewakili sikap resmi institusi tempat validator bekerja."},
        ],
    )

    p_close = doc.add_paragraph()
    p_close.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_close.paragraph_format.space_before = Pt(8)
    p_close.paragraph_format.space_after = Pt(14)
    p_close.paragraph_format.line_spacing = 1.15
    add_formatted_run(
        p_close,
        "Demikian surat pernyataan ini dibuat dengan sebenarnya untuk dapat dipergunakan sebagaimana mestinya.",
        size_pt=11.0,
    )

    # Blok Tanda Tangan (posisi kanan menggunakan tabel 2 kolom tak bergaris)
    sig_table = doc.add_table(rows=1, cols=2)
    sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig_table.autofit = False
    remove_table_borders(sig_table)
    enforce_fixed_column_widths(sig_table, [9.2, 6.8])
    sig_row = sig_table.rows[0]
    set_row_cant_split(sig_row)

    p_sig = sig_row.cells[1].paragraphs[0]
    p_sig.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_sig.paragraph_format.space_before = Pt(0)
    p_sig.paragraph_format.space_after = Pt(2)
    p_sig.paragraph_format.line_spacing = 1.15
    add_formatted_run(p_sig, "Jakarta, ..... Desember 2026\n", size_pt=11.0)
    add_formatted_run(p_sig, "Validator Ahli Hukum,\n\n\n\n", size_pt=11.0)
    sig_name = f"Kristianus Jimy Pratama, {validator_gelar}" if validator_gelar else "Kristianus Jimy Pratama"
    add_formatted_run(p_sig, sig_name, size_pt=11.0, bold=True, underline=True)

    # =========================================================================
    # HALAMAN 2 DST.: LAMPIRAN A (GOLDEN DATASET 50 KUERI)
    # =========================================================================
    doc.add_page_break()

    p_app_a = doc.add_paragraph()
    p_app_a.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_app_a.paragraph_format.space_before = Pt(0)
    p_app_a.paragraph_format.space_after = Pt(3)
    add_formatted_run(
        p_app_a,
        "LAMPIRAN A: DAFTAR KUERI GOLDEN DATASET DAN PEMETAAN PASAL TARGET (UU NO. 1 TAHUN 2023)",
        size_pt=11.5,
        bold=True,
    )

    p_app_a_sub = doc.add_paragraph()
    p_app_a_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_app_a_sub.paragraph_format.space_before = Pt(0)
    p_app_a_sub.paragraph_format.space_after = Pt(8)
    add_formatted_run(
        p_app_a_sub,
        f"Sumber Dataset: {DEFAULT_GOLDEN_CSV.name}  |  Total Kueri Divalidasi: {n_golden} Kueri",
        size_pt=9.5,
        italic=True,
        color_rgb=RGBColor(0x4B, 0x55, 0x63),
    )

    golden_table_rows: List[List[str]] = []
    for idx, r in enumerate(golden_rows, start=1):
        ctype = r.get("context_type", "").strip().title() or "Umum"
        query_txt = r.get("Query", "").strip()
        pasal_ctx = r.get("Konteks Pasal", "").strip()
        target_cid = r.get("Target Chunk ID", "").strip()
        target_display = f"{pasal_ctx}\n[{target_cid}]" if target_cid else pasal_ctx
        golden_table_rows.append([str(idx), ctype, query_txt, target_display, "Valid"])

    build_appendix_table(
        doc,
        headers=["No", "Kategori / Cakupan", "Kueri Pertanyaan Hukum", "Pasal Target (Ground Truth)", "Status Validasi"],
        col_widths_cm=[1.0, 2.3, 6.8, 4.1, 1.8],
        rows_data=golden_table_rows,
        center_cols={0, 1, 4},
    )

    # =========================================================================
    # LAMPIRAN B (OPSIONAL MILESTONE 2: 26 SKENARIO UJI TAMBAHAN)
    # =========================================================================
    if milestone2_rows:
        doc.add_page_break()

        p_app_b = doc.add_paragraph()
        p_app_b.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_app_b.paragraph_format.space_before = Pt(0)
        p_app_b.paragraph_format.space_after = Pt(3)
        add_formatted_run(
            p_app_b,
            "LAMPIRAN B: DAFTAR SKENARIO UJI TAMBAHAN (MULTI-KUERI & KASUS SALAH KAPRAH)",
            size_pt=11.5,
            bold=True,
        )

        p_app_b_sub = doc.add_paragraph()
        p_app_b_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_app_b_sub.paragraph_format.space_before = Pt(0)
        p_app_b_sub.paragraph_format.space_after = Pt(8)
        add_formatted_run(
            p_app_b_sub,
            f"Sumber Dataset: {DEFAULT_MILESTONE2_JSON.name}  |  Total Uji Tambahan: {n_m2} Skenario (21 Multi-Kueri + 5 Kasus Salah Kaprah)",
            size_pt=9.5,
            italic=True,
            color_rgb=RGBColor(0x4B, 0x55, 0x63),
        )

        m2_table_rows = [
            [str(idx), r["kategori"], r["query"], r["target"], r["status"]]
            for idx, r in enumerate(milestone2_rows, start=1)
        ]
        build_appendix_table(
            doc,
            headers=["No", "Kategori / Skenario", "Kueri Pertanyaan Hukum", "Pasal Target (Ground Truth)", "Status Validasi"],
            col_widths_cm=[1.0, 2.7, 6.4, 4.1, 1.8],
            rows_data=m2_table_rows,
            center_cols={0, 4},
        )

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))
    print(f"[OK] Dokumen Word (.docx) berhasil dibuat: {output_docx}")


def convert_docx_to_pdf(docx_path: Path, pdf_path: Path) -> bool:
    """Mengonversi dokumen .docx menjadi .pdf identik menggunakan LibreOffice headless."""
    soffice_bin = shutil.which("libreoffice") or shutil.which("soffice")
    if not soffice_bin:
        print("[WARN] LibreOffice / soffice tidak ditemukan di sistem. PDF tidak dapat dikonversi otomatis.")
        return False

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        soffice_bin,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(pdf_path.parent),
        str(docx_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        print(f"[ERROR] Konversi LibreOffice gagal (exit {res.returncode}): {res.stderr}")
        return False

    generated_pdf = pdf_path.parent / f"{docx_path.stem}.pdf"
    if generated_pdf.exists() and generated_pdf != pdf_path:
        generated_pdf.replace(pdf_path)

    if pdf_path.exists():
        print(f"[OK] Dokumen PDF (.pdf) berhasil dibuat: {pdf_path}")
        return True
    print("[ERROR] File PDF hasil konversi tidak ditemukan.")
    return False


def parse_args() -> argparse.Namespace:
    """Mem-parsing argumen baris perintah untuk generator surat validasi."""
    parser = argparse.ArgumentParser(
        description="Generator resmi Surat Pernyataan Validasi Pakar (DOCX & PDF)."
    )
    parser.add_argument(
        "--include-milestone2",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Sertakan Lampiran B skenario uji tambahan Milestone 2 jika berkas tersedia (default: aktif).",
    )
    parser.add_argument(
        "--validator-gelar",
        type=str,
        default=None,
        help="Opsional gelar akademik validator (mis. 'S.H., M.H.'). Jika kosong, menyisipkan placeholder yang mudah diedit di Word.",
    )
    parser.add_argument(
        "--output-docx",
        type=Path,
        default=DEFAULT_OUTPUT_DOCX,
        help="Path keluaran file Word (.docx).",
    )
    return parser.parse_args()


def main() -> None:
    """Fungsi utama eksekusi generator dokumen validasi pakar."""
    os.chdir(str(PROJECT_ROOT))
    args = parse_args()

    thesis_meta = extract_thesis_metadata(DEFAULT_THESIS_DOCX)
    golden_rows = load_golden_dataset(DEFAULT_GOLDEN_CSV)
    milestone2_rows = load_milestone2_dataset(DEFAULT_MILESTONE2_JSON) if args.include_milestone2 else []

    print("=== METADATA TEREKSTRAK DARI REPOSITORI ===")
    for k, v in thesis_meta.items():
        print(f"  {k}: {v}")
    print(f"  Jumlah Kueri Golden Dataset (Lampiran A): {len(golden_rows)}")
    print(f"  Jumlah Uji Tambahan Milestone 2 (Lampiran B): {len(milestone2_rows)}")

    output_docx = args.output_docx.resolve()
    output_pdf = output_docx.with_suffix(".pdf")

    generate_validation_docx(
        output_docx=output_docx,
        thesis_meta=thesis_meta,
        golden_rows=golden_rows,
        milestone2_rows=milestone2_rows,
        validator_gelar=args.validator_gelar,
    )
    convert_docx_to_pdf(output_docx, output_pdf)


if __name__ == "__main__":
    main()
