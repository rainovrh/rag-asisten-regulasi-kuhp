#!/usr/bin/env python3
"""
Script Polishing Final Buku Tugas Akhir (Buku TA) Skripsi Itenas
Input  : docs/152023007_Buku_TA_Rainova_Rahaniawan_FINAL.docx (READ-ONLY)
Backup : docs/152023007_Buku_TA_Rainova_Rahaniawan_FINAL_backup.docx
Output : docs/152023007_Buku_TA_Rainova_Rahaniawan_FINAL_POLISHED.docx
Report : docs/CHANGELOG_POLISH_BUKU_TA.md

Menyelaraskan seluruh 6 perbaikan wajib (gambar 300 DPI + narasi 1-to-1 Blok I-III,
sinkronisasi kontradiksi internal Bab III-IV, kelengkapan simbol rumus & kronologi 3.4.5,
pembersihan flag kode & teks OCR korup di Tabel/Bab V, sisipan Tabel 4.6 ekstraksi
fitur ganda di 4.3.2 + renumbering Tabel 4.6..4.18, dan audit OpenXML non-destruktif).
"""

import copy
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_buku_ta_docx import (  # noqa: E402
    BLACK,
    FONT_NAME,
    add_rich_runs_ta,
    clone_paragraph_after,
    count_author_year_citations,
    count_csl_tags,
    find_para,
    find_table_by_header,
    has_mendeley_or_citation_xml,
    has_protected_sectpr,
    insert_body_para_after,
    insert_list_para_after,
    insert_ta_table_after,
    renumber_chapter_items,
    replace_plain_paragraph_text,
    snapshot_daftar_pustaka,
)

INPUT_DOCX = PROJECT_ROOT / "docs" / "152023007_Buku_TA_Rainova_Rahaniawan_FINAL.docx"
BACKUP_DOCX = PROJECT_ROOT / "docs" / "152023007_Buku_TA_Rainova_Rahaniawan_FINAL_backup.docx"
OUTPUT_DOCX = PROJECT_ROOT / "docs" / "152023007_Buku_TA_Rainova_Rahaniawan_FINAL_POLISHED.docx"
CHANGELOG_MD = PROJECT_ROOT / "docs" / "CHANGELOG_POLISH_BUKU_TA.md"
FIGURES_DIR = PROJECT_ROOT / "paper" / "figures"

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
V_NS = "urn:schemas-microsoft-com:vml"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"


# =============================================================================
# UTILITAS XML AMAN UNTUK GAMBAR, TABEL BERCEL GABUNGAN, LIST, & OMML
# =============================================================================

def replace_embedded_image_preserve_layout(
    doc: Document,
    p_el: Any,
    img_path: Path,
    target_width_cm: float,
) -> Tuple[float, float]:
    """Mengganti biner gambar pada Choice & Fallback sembari menjaga rasio aspek eksak."""
    img_bytes = img_path.read_bytes()
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    target_height_cm = target_width_cm * (h_px / w_px)
    cx_emu = int(round(target_width_cm * 360000.0))
    cy_emu = int(round(target_height_cm * 360000.0))
    w_pt = target_width_cm * 28.3464567
    h_pt = target_height_cm * 28.3464567

    updated_rids = set()
    for blip in p_el.findall(f".//{{{A_NS}}}blip"):
        rid = blip.get(f"{{{R_NS}}}embed")
        if rid and rid in doc.part.related_parts:
            doc.part.related_parts[rid]._blob = img_bytes
            updated_rids.add(rid)

    for vimg in p_el.findall(f".//{{{V_NS}}}imagedata"):
        rid = vimg.get(f"{{{R_NS}}}id")
        if rid and rid in doc.part.related_parts and rid not in updated_rids:
            doc.part.related_parts[rid]._blob = img_bytes
            updated_rids.add(rid)

    for ext in p_el.findall(f".//{{{WP_NS}}}extent"):
        ext.set("cx", str(cx_emu))
        ext.set("cy", str(cy_emu))
    for ext in p_el.findall(f".//{{{A_NS}}}ext"):
        ext.set("cx", str(cx_emu))
        ext.set("cy", str(cy_emu))
    for shape in p_el.findall(f".//{{{V_NS}}}shape"):
        style_old = shape.get("style") or ""
        # Perbarui properti width:...pt;height:...pt secara aman
        new_style = re.sub(r"width\s*:\s*[^;]+", f"width:{w_pt:.2f}pt", style_old)
        new_style = re.sub(r"height\s*:\s*[^;]+", f"height:{h_pt:.2f}pt", new_style)
        if "width:" not in new_style:
            new_style = f"width:{w_pt:.2f}pt;height:{h_pt:.2f}pt;{new_style}"
        shape.set("style", new_style)

    assert updated_rids, f"Tidak ditemukan part gambar pada elemen: {p_el.xml[:120]}"
    return round(target_width_cm, 2), round(target_height_cm, 2)


def replace_cell_paragraphs(
    cell: Any,
    paragraphs_spec: List[Dict[str, Any]],
    default_size_pt: float = 11.0,
) -> None:
    """Mengisi ulang teks sel tabel eksisting sembari mempertahankan w:tcPr & gaya paragraf pertama."""
    tc = cell._tc
    orig_ps = list(cell.paragraphs)
    tmpl_pPr = copy.deepcopy(orig_ps[0]._p.pPr) if orig_ps and orig_ps[0]._p.pPr is not None else None
    tmpl_rPr = None
    if orig_ps and orig_ps[0].runs:
        rPr0 = orig_ps[0].runs[0]._element.find(qn("w:rPr"))
        if rPr0 is not None:
            tmpl_rPr = copy.deepcopy(rPr0)

    # Baca ukuran font bawaan jika tersedia pada run template
    base_sz = default_size_pt
    if tmpl_rPr is not None:
        sz_el = tmpl_rPr.find(qn("w:sz"))
        if sz_el is not None and sz_el.get(qn("w:val")):
            base_sz = int(sz_el.get(qn("w:val"))) / 2.0

    for p in orig_ps:
        tc.remove(p._p)

    for spec in paragraphs_spec:
        new_p = OxmlElement("w:p")
        if tmpl_pPr is not None:
            new_p.append(copy.deepcopy(tmpl_pPr))
        tc.append(new_p)
        from docx.text.paragraph import Paragraph
        p_obj = Paragraph(new_p, cell)
        if "align" in spec and spec["align"] is not None:
            p_obj.alignment = spec["align"]
        if "left_indent_cm" in spec:
            p_obj.paragraph_format.left_indent = Cm(spec["left_indent_cm"])
        sz_use = spec.get("size_pt", base_sz)
        add_rich_runs_ta(
            p_obj,
            spec["text"],
            size_pt=sz_use,
            base_bold=spec.get("bold", False),
            base_italic=spec.get("italic", False),
            font_name=FONT_NAME,
            color=BLACK,
        )


def make_legend_bullets_after(
    doc: Document,
    anchor_el: Any,
    title_tmpl: Any,
    bullet_tmpl: Any,
    items: List[str],
) -> Any:
    """Menyisipkan blok 'Keterangan:' + item berpoin meniru gaya keterangan rumus Bab III."""
    _, cur_el = insert_body_para_after(
        doc,
        anchor_el,
        "Keterangan:",
        title_tmpl,
        first_line_indent=False,
        space_after_pt=0.0,
    )
    for item_txt in items:
        p = clone_paragraph_after(doc, cur_el, bullet_tmpl)
        add_rich_runs_ta(p, item_txt, size_pt=12.0)
        cur_el = p._element
    return cur_el


def replace_oMath_delimiters_solid(tc_el: Any) -> None:
    """Mengganti delimiter <m:d> pada sim(q, q_i) dengan tanda kurung teks <m:r> solid hitam."""
    ns_m = {"m": M_NS}
    for d_el in list(tc_el.findall(".//m:d", ns_m)):
        beg = d_el.find("./m:dPr/m:begChr", ns_m)
        end = d_el.find("./m:dPr/m:endChr", ns_m)
        beg_val = beg.get(f"{{{M_NS}}}val") if beg is not None else "("
        end_val = end.get(f"{{{M_NS}}}val") if end is not None else ")"
        if beg_val == "(" and end_val == ")":
            parent = d_el.getparent()
            idx = list(parent).index(d_el)
            e_el = d_el.find("./m:e", ns_m)
            if e_el is None:
                continue
            r_open = etree_make_mr("(")
            r_close = etree_make_mr(")")
            parent.remove(d_el)
            parent.insert(idx, r_open)
            cur = idx + 1
            for child in list(e_el):
                parent.insert(cur, child)
                cur += 1
            parent.insert(cur, r_close)


def etree_make_mr(txt: str) -> Any:
    from lxml import etree
    mr_el = etree.Element(f"{{{M_NS}}}r")
    rpr = etree.SubElement(mr_el, f"{{{M_NS}}}rPr")
    lit = etree.SubElement(rpr, f"{{{M_NS}}}lit")
    lit.set(f"{{{M_NS}}}val", "on")
    nor = etree.SubElement(rpr, f"{{{M_NS}}}nor")
    nor.set(f"{{{M_NS}}}val", "on")
    mt = etree.SubElement(mr_el, f"{{{M_NS}}}t")
    mt.text = txt
    return mr_el


def normalize_omml_pasal1_digit(p_el: Any) -> None:
    """Memastikan digit '1' pada kuhp_pasal_1 dalam OMML memakai <m:t> bertipe literal angka eksak."""
    for mt in p_el.findall(f".//{{{M_NS}}}t"):
        if mt.text and "kuhp_pasal_I" in mt.text:
            mt.text = mt.text.replace("kuhp_pasal_I", "kuhp_pasal_1")


def replace_plain_paragraph_text_preserve_sectpr(p: Any, new_text: str, size_pt: float = 12.0) -> None:
    """Mengganti run teks pada paragraf biasa sembari tetap mempertahankan pPr dan <w:sectPr>."""
    p_el = p._element
    assert not has_mendeley_or_citation_xml(p_el), f"Proteksi Mendeley terpicu pada: {p.text[:60]}"
    assert not p_el.findall(f".//{qn('w:fldChar')}"), f"Paragraf mengandung fldChar: {p.text[:60]}"
    for child in list(p_el):
        if child.tag != qn("w:pPr"):
            p_el.remove(child)
    add_rich_runs_ta(p, new_text, size_pt=size_pt)


# =============================================================================
# PIPELINE UTAMA POLISHING BUKU TA
# =============================================================================

def apply_polishing(doc: Document) -> List[Dict[str, str]]:
    """Menerapkan seluruh 6 perbaikan wajib secara non-destruktif terhadap Buku TA."""
    changelog: List[Dict[str, str]] = []

    # Template paragraf representatif dari Bab III untuk menjaga konsistensi style 100%
    p_normal_bab3 = find_para(doc, starts_with="Sebagaimana diperlihatkan pada Gambar 3.1", after_idx=350)
    p_list_lvl1_bab3 = find_para(doc, starts_with="Pipeline Indeksasi Data", after_idx=360)
    p_list_blok1_item = find_para(doc, starts_with="Two-Tier Spatial & Regex Cleaner:", after_idx=365)
    p_list_blok2_item = find_para(doc, starts_with="Query Normalization & Pencarian Paralel", after_idx=370)
    p_list_blok3_item = find_para(doc, starts_with="Evaluasi Retrieval & Uji Sensitivitas", after_idx=375)
    p_ket_title = find_para(doc, starts_with="Keterangan:", after_idx=475)
    p_ket_bullet = find_para(doc, contains="adalah dokumen (atau chunk hukum)", after_idx=475)
    p_cap_template = find_para(doc, starts_with="Tabel 4.", after_idx=620)
    p_bab4_normal = find_para(doc, starts_with="Seperti yang ditunjukkan pada Gambar 4.6", after_idx=635)

    # -------------------------------------------------------------------------
    # PERBAIKAN 2A: Cek Typo Pembuka Bab III & Judul BAB III Latin Standar
    # -------------------------------------------------------------------------
    p_bab3_hdr = doc.paragraphs[320]
    p_bab3_open = doc.paragraphs[321]
    assert p_bab3_hdr.text.startswith("BAB III"), f"Unexpected BAB III header: {p_bab3_hdr.text!r}"
    assert all(ord(c) < 128 for c in p_bab3_hdr.text if c.isalnum()), "BAB III header non-ASCII!"
    if "perancangan gan arsitektur" in p_bab3_open.text.lower():
        new_t = re.sub(r"perancangan\s+gan\s+arsitektur", "perancangan arsitektur", p_bab3_open.text, flags=re.I)
        replace_plain_paragraph_text(p_bab3_open, new_t)
        changelog.append({"item": "Typo pembuka Bab III", "detail": "Memperbaiki 'perancangan gan arsitektur' -> 'perancangan arsitektur'."})
    else:
        changelog.append({"item": "Judul BAB III & pembuka", "detail": "Terverifikasi sudah menggunakan huruf Latin standar 'BAB III' dan frasa bersih 'perancangan arsitektur'."})

    # -------------------------------------------------------------------------
    # PERBAIKAN 1: Ganti Gambar 3.1 & Grafik Bab IV (4.12, 4.13, 4.15) 300 DPI
    # -------------------------------------------------------------------------
    img_targets = [
        ("Gambar 3.1 (Arsitektur 3 Blok)", find_para(doc, starts_with="Gambar 3. 1 Arsitektur", after_idx=355), FIGURES_DIR / "fig1_architecture_id.png", 19.6),
        ("Gambar 4.12 (Ablasi Tri-Blok & MRR)", find_para(doc, starts_with="Gambar 4. 12 Perbandingan Kinerja", after_idx=705), FIGURES_DIR / "fig2_komparasi_ablasi_retrieval.png", 14.0),
        ("Gambar 4.13 (Sensitivitas Chunk & RRF)", find_para(doc, starts_with="Gambar 4. 13 Kurva Sensitivitas", after_idx=705), FIGURES_DIR / "fig3_sensitivitas_chunk_dan_rrf.png", 14.0),
        ("Gambar 4.15 (Threshold & RAGAS)", find_para(doc, starts_with="Gambar 4. 15 Analisis Trade-Off", after_idx=730), FIGURES_DIR / "fig4_threshold_dan_generasi.png", 14.0),
    ]
    for label, p_cap, img_path, w_cm in img_targets:
        assert p_cap is not None, f"Caption tidak ditemukan: {label}"
        p_img_el = p_cap._p.getprevious()
        assert p_img_el is not None and p_img_el.findall(f".//{{{A_NS}}}blip"), f"Paragraf gambar sebelum {label} tidak memuat blip!"
        w_out, h_out = replace_embedded_image_preserve_layout(doc, p_img_el, img_path, w_cm)
        changelog.append({"item": label, "detail": f"Diganti dengan `{img_path.name}` (300 DPI) ukuran presisi {w_out} x {h_out} cm."})

    # Perbarui narasi Subbab 3.3.1 (P0362 & P0367..P0381) 1-to-1 per blok & per kotak
    p_331_intro = find_para(doc, starts_with="Arsitektur sistem Retrieval-Augmented Generation (RAG) asisten regulasi KUHP Baru", after_idx=358)
    replace_plain_paragraph_text_preserve_sectpr(
        p_331_intro,
        "Arsitektur sistem *Retrieval-Augmented Generation* (*RAG*) asisten regulasi KUHP Baru (UU No. 1 Tahun 2023) yang diimplementasikan "
        "disajikan secara komprehensif pada Gambar 3.1. Diagram terbaru ini terorganisasi menjadi tiga blok utama yang saling berurutan tanpa "
        "persilangan alur panah: **Blok I (Pra-pemrosesan & Indeksasi)** yang memisahkan penyimpanan persisten Indeks Sparse BM25 "
        "(`bm25_index.pkl`) dan Indeks Dense IndoBERT-FAISS (`faiss_index_kuhp`), **Blok II (Hybrid Retrieval & Fusi Rank)** yang "
        "menonjolkan bingkai eksplisit **HYBRID RETRIEVAL** serta *Weighted RRF + Primacy Guardrail*, dan **Blok III (Generasi & Evaluasi)** "
        "yang mengintegrasikan perakitan *prompt* internal di dalam *LLM Engine* (`qwen/qwen3.8-27b`, *T* = 0,1), *Strict Grounding Guardrail*, "
        "pemformat 3 pilar UI, serta evaluasi empiris dan validasi pakar.",
    )

    p_g31_after = find_para(doc, starts_with="Sebagaimana diperlihatkan pada Gambar 3.1, arsitektur sistem", after_idx=363)
    replace_plain_paragraph_text(
        p_g31_after,
        "Sebagaimana diperlihatkan pada Gambar 3.1, seluruh aliran kerja sistem disusun secara sekuensial **1-to-1 per blok dan per kotak** "
        "dari fase indeksasi luring hingga inferensi, pengendalian sitasi, serta evaluasi empiris:",
    )

    # Susun ulang blok list P0368..P0381 cleanly without breaking downstream paragraph references
    body = doc.element.body
    p368 = find_para(doc, starts_with="Pipeline Indeksasi Data", after_idx=363)
    p382 = find_para(doc, starts_with="3.3.2 Perancangan Use Case Diagram", after_idx=365)
    # Hapus semua paragraf antara p368 (inklusif) s.d. tepat sebelum p382, lalu sisipkan versi 1-to-1 terstruktur
    idx_start = list(body).index(p368._p)
    idx_end = list(body).index(p382._p)
    # Snapshot templates sebelum menghapus
    tmpl_h = copy.deepcopy(p_list_lvl1_bab3)
    tmpl_n = copy.deepcopy(p_normal_bab3)
    tmpl_b1 = copy.deepcopy(p_list_blok1_item)
    tmpl_b2 = copy.deepcopy(p_list_blok2_item)
    tmpl_b3 = copy.deepcopy(p_list_blok3_item)

    to_remove = list(body)[idx_start:idx_end]
    for el in to_remove:
        assert not has_mendeley_or_citation_xml(el), "Proteksi Mendeley terpicu saat merapikan 3.3.1!"
        assert not has_protected_sectpr(el), "Proteksi sectPr terpicu saat merapikan 3.3.1!"
        body.remove(el)

    cur_el = p_g31_after._p
    # --- BLOK I ---
    _, cur_el = insert_list_para_after(doc, cur_el, "Blok I: Pra-pemrosesan dan Indeksasi Luring", tmpl_h)
    _, cur_el = insert_body_para_after(
        doc,
        cur_el,
        "Blok I mengonversi naskah regulasi mentah menjadi dua struktur indeks persisten yang terpisah melalui empat lapisan pemrosesan berurutan pada Gambar 3.1:",
        tmpl_n,
        first_line_indent=True,
    )
    blok1_items = [
        "**Kotak 1 — Korpus PDF KUHP (UU No. 1/2023):** Masukan awal berupa naskah resmi PDF JDIH berjumlah 345 halaman yang memuat 1 Konsiderans, 624 pasal batang tubuh, dan naskah Penjelasan Autentik pembentuk undang-undang.",
        "**Kotak 2 — *Two-Tier Spatial & Regex Cleaner*:** Lapisan pertama menyaring blok pengotor (*header*, nomor halaman fisik, stempel SK, dan *catchword*) berbasis koordinat *bounding-box*, sedangkan lapisan kedua menjalankan *Sequential State Machine* Pasal 1–624 sehingga tingkat kebocoran *noise* mencapai 0,0%.",
        "**Kotak 3 — *Hierarchical Semantic Chunker*:** Korpus bersih disegmentasi berdasarkan batas hierarki Buku, Bab, Bagian, Paragraf, Pasal, dan Ayat (*Dynamic Ayat-Level Slicing* pada ambang > 500 kata) menjadi format *Tri-Blok* tervalidasi ketat skema Pydantic v2 (100%) sebanyak 643 *chunk* utuh.",
        "**Kotak 4–6 — Cabang Ganda (*Indeks Sparse BM25* & *Indeks Dense IndoBERT-FAISS*) menuju *Penyimpanan Indeks Ganda Persisten*:** Aliran data bercabang paralel menuju (a) **Indeks Sparse BM25** (643 dokumen terindeks dengan *k*_{1} = 1,5 dan *b* = 0,75 tanpa *stemming*) yang disimpan di slot kiri `bm25_index.pkl` (1,98 MB), serta (b) **Indeks Dense IndoBERT-FAISS** (vektor 768 dimensi `indobert-base-p1` ternormalisasi *L*_{2} pada `IndexFlatL2`) yang disimpan terpisah di slot kanan `faiss_index_kuhp` (1,88 MB).",
    ]
    for it in blok1_items:
        _, cur_el = insert_list_para_after(doc, cur_el, it, tmpl_b1)

    # --- BLOK II ---
    _, cur_el = insert_list_para_after(doc, cur_el, "Blok II: Hybrid Retrieval dan Fusi Rank", tmpl_h)
    _, cur_el = insert_body_para_after(
        doc,
        cur_el,
        "Blok II memproses kueri hukum pengguna secara waktu nyata melalui empat tahapan terstruktur hingga menghasilkan konteks regulasi terpilih:",
        tmpl_n,
        first_line_indent=True,
    )
    blok2_items = [
        "**Kotak 1 — Masukan Kueri Hukum Pengguna:** Menerima pertanyaan teks dari pengguna dan menjalankan validasi panjang masukan serta sanitasi keamanan pola berbahaya agar aplikasi bebas galat pada masukan kosong maupun berlebih.",
        "**Kotak 2 — Normalisasi Kueri (< 0,03 ms):** Melakukan penyeragaman huruf (*case folding*), penjabaran singkatan regulasi baku (seperti `uu` dan `kuhp`), serta retensi ketat istilah kunci hukum dan partikel negasi.",
        "**Kotak 3 — Bingkai *HYBRID RETRIEVAL* (*Sparse Search BM25 Top-30* & *Dense Search FAISS Top-30*):** Kueri bersih dialirkan paralel tanpa persilangan panah menuju pencari leksikal Okapi BM25 (~1,34 ms dari `bm25_index.pkl`) dan pencari semantik kosinus FAISS (~41,48 ms dari `faiss_index_kuhp`) untuk menarik masing-masing 30 kandidat teratas.",
        "**Kotak 4–5 — *Weighted RRF + Primacy Guardrail* dan *Top-5 Konteks Regulasi Tri-Blok*:** Kedua peringkat *Top-30* digabungkan memakai fusi berbobot asimetris (*w*_{BM25} = 2,0; *w*_{Dense} = 0,3; *k* = 60) dan dikawal aturan dominasi leksikal (*s*_{1} \u2265 12,0 dan rasio \u2265 1,05), menyaring lima konteks *Tri-Blok* terbaik (`Hit@5 = 88,00%`, `MRR = 0,7057`).",
    ]
    for it in blok2_items:
        _, cur_el = insert_list_para_after(doc, cur_el, it, tmpl_b2)

    # --- BLOK III ---
    _, cur_el = insert_list_para_after(doc, cur_el, "Blok III: Generasi, Guardrail, dan Evaluasi", tmpl_h)
    _, cur_el = insert_body_para_after(
        doc,
        cur_el,
        "Blok III merealisasikan pembangkitan jawaban hukum yang terkendali, audit kepatuhan sitasi, penyajian antarmuka, dan evaluasi empiris menyeluruh:",
        tmpl_n,
        first_line_indent=True,
    )
    blok3_items = [
        "**Kotak 1 — *LLM Engine + Perakitan Prompt Internal*:** Top-5 konteks *Tri-Blok* disuntikkan secara internal bersama instruksi *strict zero-shot contexts* di dalam mesin Groq API (`qwen/qwen3.8-27b`, *T* = 0,1) tanpa kotak *Augmented Prompt* eksternal terpisah.",
        "**Kotak 2 — *Strict Grounding Guardrail*:** Mengaudit keluaran mentah model pasca-generasi menggunakan pencocokan ekspresi reguler untuk mendeteksi pasal di luar konteks *Top-5* (`Citation Accuracy = 93,57%`, tingkat deteksi anomali 100%).",
        "**Kotak 3 — Pemformat 3 Pilar & Antarmuka UI:** Mengemas jawaban tervalidasi ke dalam tiga bagian tetap (*Kesimpulan*, *Dasar Hukum*, dan *Bunyi Pasal Asli*) pada aplikasi Streamlit disertai lencana status *grounding*.",
        "**Kotak 4 — Evaluasi Empiris & Validasi Pakar Hukum:** Merangkum pengukuran 50 kueri *Golden Dataset* dan 26 skenario uji tambahan Milestone 2, evaluasi *RAGAS* (*Answer Relevance* 94,80%, *Faithfulness* 83,10%), validasi pakar hukum (**Kristianus Jimy Pratama, S.H., M.H.**), serta uji regresi 28/28 unit test.",
    ]
    for it in blok3_items:
        _, cur_el = insert_list_para_after(doc, cur_el, it, tmpl_b3)

    changelog.append({"item": "Narasi Subbab 3.3.1 (Gambar 3.1)", "detail": "Disusun ulang menjadi 1-to-1 per blok (Blok I, Blok II, Blok III) mengikuti persis urutan kotak pada `fig1_architecture_id.png`."})

    # -------------------------------------------------------------------------
    # PERBAIKAN 2B & 4A: Kontradiksi Internal & Pembersihan OCR/Flag di Tabel 3.1, 3.2, 3.3, 3.8, 3.14
    # -------------------------------------------------------------------------
    # Tabel 3.1 (T06): Two-Tier Spatial Cleaner + narasi P0337
    t31 = find_table_by_header(doc, "Input", "Teks asli hasil ekstraksi PDF")
    assert t31 is not None, "Tabel 3.1 tidak ditemukan!"
    replace_cell_paragraphs(t31.rows[0].cells[1], [{"text": "Berkas PDF resmi JDIH (345 halaman, 624 pasal beserta naskah Penjelasan)"}])
    replace_cell_paragraphs(t31.rows[1].cells[1], [{"text": "Korpus bersih 624 Pasal utuh bebas artefak tata letak & 624 entri Penjelasan terpetakan"}])
    replace_cell_paragraphs(
        t31.rows[2].cells[1],
        [
            {"text": "PROCEDURE TwoTierSpatialCleaning(dokumen_pdf):", "bold": False},
            {"text": "  // Tier 1: Penyaringan Koordinat Spasial Bounding-Box PyMuPDF", "italic": True},
            {"text": "  FOR setiap halaman p IN [1..345] DO:"},
            {"text": "    Buang blok zona atas (y1 \u2264 190 pt Hal. 1; y1 \u2264 226,5 pt Hal. 2–345)"},
            {"text": "    Buang blok stempel SK (y0 \u2265 895 pt) & catchword kanan bawah (x0 \u2265 380 \u2227 y0 \u2265 810)"},
            {"text": "    Urutkan blok tersisa secara geometris berdasarkan (round(y0 / 5) \u00d7 5, x0)"},
            {"text": "  // Tier 2: State Machine Sekuensial Monotonik & Sanitasi Regex", "italic": True},
            {"text": "  Lacak pergantian pasal secara monotonik 1 \u2192 624 (cegah rujukan silang intra-kalimat)"},
            {"text": "  Sambung pemenggalan kata ber-hyphen & normalisasi kurung ayat OCR terkorupsi"},
            {"text": "  Petakan 624 Penjelasan ke pasal terkait (292 substantif; 332 Cukup jelas diabaikan)"},
            {"text": "  RETURN pasal_bersih[1..624], peta_penjelasan[1..624]"},
            {"text": "ENDPROCEDURE"},
        ],
    )
    p_337 = find_para(doc, starts_with="Proses document cleaning, sebuah tahap pra-pemrosesan teks", after_idx=330)
    replace_plain_paragraph_text(
        p_337,
        "Proses *document cleaning* pada fase pra-pemrosesan dirumuskan oleh *pseudocode* *Two-Tier Spatial Cleaner* pada Tabel 3.1. Pada "
        "lapisan pertama (Tier 1), sistem membaca koordinat *bounding-box* tiap blok teks langsung dari PyMuPDF untuk menyaring zona *header*, "
        "nomor halaman fisik, stempel surat keputusan, dan *catchword* pojok kanan bawah sebelum penggabungan teks dilakukan, lalu mengurutkan "
        "urutan baca secara geometris. Pada lapisan kedua (Tier 2), mesin status (*Sequential State Machine*) melacak nomor pasal secara "
        "monotonik dari Pasal 1 hingga Pasal 624 agar penyebutan pasal di tengah ayat tidak memicu pemecahan palsu, menyambung kata "
        "terpenggal tanda hubung lintas baris, menormalkan tanda kurung ayat akibat pindaian OCR, dan memasangkan seluruh 624 uraian Penjelasan.",
    )
    changelog.append({"item": "Tabel 3.1 & Narasi Subbab 3.2.2", "detail": "Pseudocode diperbarui dari pola lama `Halaman \\d+` menjadi *Two-Tier Spatial Cleaner* (Tier 1 *bounding-box* + Tier 2 *State Machine* Pasal 1–624) selaras teks Subbab 3.2.2 & Tabel 3.3."})

    # Tabel 3.2 (T07) + narasi P0340: bersihkan OCR korup & flag kode mentah
    t32 = find_table_by_header(doc, "Kondisi Input Mentah PDF", "articles")
    assert t32 is not None, "Tabel 3.2 tidak ditemukan!"
    replace_cell_paragraphs(t32.rows[0].cells[0], [{"text": "Kondisi Input Mentah PDF (Halaman 3)", "bold": True, "align": WD_ALIGN_PARAGRAPH.CENTER}])
    replace_cell_paragraphs(t32.rows[0].cells[1], [{"text": "Hasil Ekstraksi & Pembersihan Sistem", "bold": True, "align": WD_ALIGN_PARAGRAPH.CENTER}])
    replace_cell_paragraphs(
        t32.rows[1].cells[0],
        [
            {"text": "Artefak zona atas: blok karakter terkorupsi, *watermark* hasil pindaian OCR, dan nomor halaman fisik '-3-'."},
            {"text": "Batang tubuh terpenggal baris: 'Pasal 2 (1) Ketentuan sebagaimana dimaksud dalam Pasal 1 ayat (1)...' serta kurung ayat (2) yang rusak akibat pindaian OCR."},
            {"text": "Catchword pojok kanan bawah '(5) Dalam . . .' (*x*_{0} = 445,0; *y*_{0} = 838,7) dan stempel 'SK No 161003 A' (*y*_{0} = 901,1 \u2265 895,0)."},
        ],
    )
    replace_cell_paragraphs(
        t32.rows[1].cells[1],
        [
            {"text": "**Identitas:** Pasal 2 (ekstraksi utuh seluruh 3 ayat)."},
            {"text": "**Teks Bersih:** '(1) Ketentuan sebagaimana dimaksud dalam Pasal 1 ayat (1) tidak mengurangi berlakunya hukum yang hidup dalam masyarakat... (2) Hukum yang hidup dalam masyarakat sebagaimana dimaksud pada ayat (1)... (3) Ketentuan mengenai tata cara...'"},
            {"text": "**Penjelasan Terpeta:** Penjelasan Ayat (1)–(3) terikat utuh pada basis pengetahuan; tingkat kebocoran *header/footer* sebesar 0,0%."},
        ],
    )
    p_340 = find_para(doc, starts_with="Pada contoh nyata Halaman 3 (Pasal 2) di Tabel 3.2", after_idx=335)
    replace_plain_paragraph_text(
        p_340,
        "Pada contoh nyata Halaman 3 (Pasal 2) di Tabel 3.2, seluruh blok non-substantif (blok teks terkorupsi dan *watermark* pindaian OCR, "
        "nomor halaman '-3-', *catchword* '(5) Dalam . . .', serta stempel 'SK No 161003 A') dieliminasi 100% pada tingkat koordinat tanpa "
        "menyentuh satu kata pun dari norma hukum maupun penjelasan autentiknya. Rangkuman mekanisme penanganan setiap jenis artefak PDF JDIH "
        "pada modul *Two-Tier Spatial Cleaner* dirinci pada Tabel 3.3.",
    )

    # Tabel 3.3 (T08): bersihkan 'FRESIDEN REPUBUK' & flag fungsi kode mentah
    t33 = find_table_by_header(doc, "Jenis Artefak / Noise", "Contoh Nyata pada PDF KUHP")
    assert t33 is not None, "Tabel 3.3 tidak ditemukan!"
    t33_updates = [
        (1, 1, "Teks `SALINAN`, kop surat terkorupsi hasil pindaian OCR, dan *watermark* rusak"),
        (1, 2, "Penyaringan zona atas spasial (*y*_{1} \u2264 190 / 226,5 pt)"),
        (2, 2, "Penyaringan zona atas spasial sebelum penggabungan teks"),
        (3, 2, "Penyaringan zona bawah spasial pada margin dasar kertas (*y*_{0} \u2265 895,0 pt)"),
        (4, 2, "Penyaringan zona pojok kanan bawah (*x*_{0} \u2265 380 \u2227 *y*_{0} \u2265 810 pt)"),
        (5, 2, "Pola regex penyambung kata bertanda hubung lintas baris"),
        (6, 1, "Tanda kurung ayat terkorupsi pindaian OCR, variasi ejaan kepala pasal, dan angka mirip huruf"),
        (6, 2, "Pola normalisasi kurung ayat & pelacakan nomor pasal monotonik 1–624"),
    ]
    for r_i, c_i, new_txt in t33_updates:
        replace_cell_paragraphs(t33.rows[r_i].cells[c_i], [{"text": new_txt}])
    changelog.append({"item": "Tabel 3.2 & Tabel 3.3 (Pembersihan OCR/Flag)", "detail": "Mengganti `FRESIDEN REPUBUK`, fragmen OCR korup, `header_footer_noise_rate = 0,0%`, dan nama fungsi/konstanta kode mentah menjadi deskripsi akademis standar."})

    # Tabel 3.8 (T13): Use Case UC-02 sinkron Groq qwen3.8-27b + perakitan prompt internal
    t38 = None
    for tbl in doc.tables:
        if len(tbl.rows) == 12 and len(tbl.columns) == 3 and "UC-02" in tbl.rows[1].cells[1].text:
            t38 = tbl
            break
    assert t38 is not None, "Tabel 3.8 (UC-02) tidak ditemukan!"
    replace_cell_paragraphs(
        t38.rows[4].cells[1],  # gridSpan=2 merged cell
        [{
            "text": "Sistem menerima kueri pengguna terkait kasus hukum, memilih pipa penarikan (*Retrieval Pipeline*) yang diuji (pencarian hibrida BM25 + Dense + *Weighted RRF* atau pencarian tunggal), menarik lima pasal teratas (*Top-5* konteks *Tri-Blok*), merakit instruksi *strict zero-shot* secara internal di dalam modul *LLM Engine* (Groq Cloud API `qwen/qwen3.8-27b`, *T* = 0,1), serta menjalankan audit *Strict Grounding Guardrail* sebelum menampilkan jawaban terverifikasi."
        }],
    )
    replace_cell_paragraphs(
        t38.rows[10].cells[2],
        [
            {"text": "1. Menerima dan memvalidasi kueri masukan pengguna (< 0,04 ms)."},
            {"text": "2. Jika memilih *Hybrid*, jalankan pencarian leksikal (BM25 *Top-30*) dan semantik (FAISS *Top-30*) secara paralel, kemudian gabungkan urutannya menggunakan rumus *Weighted Reciprocal Rank Fusion* (*Weighted RRF*) disertai *Lexical Primacy Guardrail*. Jika *Single*, jalankan satu cabang pencari saja."},
            {"text": "3. Mengambil lima potongan pasal hukum teratas (*Top-5* konteks *Tri-Blok*) sebagai dokumen rujukan."},
            {"text": "4. Merakit instruksi *strict zero-shot grounding* secara internal di dalam modul *LLM Engine* tanpa memisahkannya sebagai kotak proses eksternal."},
            {"text": "5. Mengeksekusi inferensi generatif melalui layanan Groq Cloud API (`qwen/qwen3.8-27b`, *T* = 0,1) dan mengaudit seluruh sitasi pasal dengan modul *Strict Grounding Guardrail*."},
            {"text": "6. Menampilkan jawaban berformat tiga pilar beserta rujukan pasal asli dan lencana status kepatuhan ke antarmuka Streamlit."},
        ],
    )
    # Selaraskan P0774 & P0776 di Bab IV agar tidak berkontradiksi dengan Tabel 3.8
    p_774 = find_para(doc, starts_with="Selanjutnya, pengujian fungsionalitas berbasis skenario interaksi aktor", after_idx=760)
    replace_plain_paragraph_text(
        p_774,
        "Selanjutnya, pengujian fungsionalitas berbasis skenario interaksi aktor dilakukan untuk memverifikasi kesesuaian implementasi terhadap "
        "seluruh rancangan *Use Case* pada Bab III (UC-01, UC-02, dan UC-03). Selaras dengan rancangan pada Tabel 3.8, eksekusi inferensi LLM "
        "pada UC-02 dijalankan secara langsung melalui layanan awan Groq Cloud API (`qwen/qwen3.8-27b`, *T* = 0,1) dengan perakitan *prompt* "
        "internal bertumpu pada instruksi *strict zero-shot grounding* serta audit kepatuhan sitasi pasca-generasi. Rincian skenario dan hasil "
        "pengujian fungsionalitas *Use Case* tersebut disajikan pada Tabel 4.16.",
    )
    p_776 = find_para(doc, starts_with="Hasil pada Tabel 4.16 membuktikan bahwa seluruh alur kerja fungsional", after_idx=765)
    replace_plain_paragraph_text(
        p_776,
        "Hasil pada Tabel 4.16 membuktikan bahwa seluruh alur kerja fungsional (*flow of events*) dari tiga *Use Case* utama beserta cabang "
        "*include* dan *extend*-nya berjalan selaras 100% dengan spesifikasi perancangan pada Bab III. Eksekusi langsung Groq Cloud API "
        "(`qwen/qwen3.8-27b`) pada skenario inferensi UC-02 menghasilkan respons berlatensi rendah sekaligus menjaga konsistensi narasi hukum "
        "tiga pilar beserta pengawasan *Strict Grounding Guardrail*.",
    )
    changelog.append({"item": "Tabel 3.8 (UC-02) & Subbab 4.8 (UC-02)", "detail": "Disinkronkan dari `Llama-3 8B (Kuantisasi 4-bit)` & `Augmented Prompt` terpisah ke Groq Cloud API (`qwen/qwen3.8-27b`, *T* = 0,1) dengan perakitan *prompt* internal serta penyesuaian narasi Bab IV."})

    # Tabel 3.14 (T21): ubah top_k=10 -> top_k=30
    t314 = find_table_by_header(doc, "Input", "bm25_index")
    assert t314 is not None, "Tabel 3.14 tidak ditemukan!"
    replace_cell_paragraphs(
        t314.rows[2].cells[1],
        [
            {"text": "PROCEDURE ParallelSearch(query, vector_db, bm25_index):"},
            {"text": "  // 1. Proses pencarian semantik paralel (Dense Retrieval, candidate_k = 30)", "italic": True},
            {"text": "  query_vector \u2190 EmbeddingModel(query)"},
            {"text": "  dense_results \u2190 vector_db.SimilaritySearch(query_vector, top_k=30)"},
            {"text": "  // 2. Proses pencarian leksikal paralel (BM25 Okapi, candidate_k = 30)", "italic": True},
            {"text": "  bm25_results \u2190 bm25_index.KeywordSearch(query, top_k=30)"},
            {"text": "  // 3. Kembalikan kedua daftar kandidat Top-30 untuk fusi Weighted RRF", "italic": True},
            {"text": "  RETURN dense_results, bm25_results"},
            {"text": "ENDPROCEDURE"},
        ],
    )
    changelog.append({"item": "Tabel 3.14 (Pseudocode Pencarian Paralel)", "detail": "Memperbarui `top_k=10` menjadi `top_k=30` agar sinkron dengan parameter `candidate_k = 30` pada teks Subbab 3.4.3."})

    # -------------------------------------------------------------------------
    # PERBAIKAN 3: Lengkapi Simbol Rumus (3.2), (3.5), (3.6) + Kronologi 3.4.5 + (3.13)-(3.16)
    # -------------------------------------------------------------------------
    # 3A. Keterangan Persamaan (3.2) setelah Tabel T18
    t_eq32 = doc.tables[18]
    assert "3." in "".join(t_eq32.rows[0].cells[1]._tc.itertext()) and "cos" in "".join(t_eq32.rows[0].cells[0]._tc.itertext()), "T18 bukan Eq (3.2)!"
    make_legend_bullets_after(
        doc,
        t_eq32._tbl,
        p_ket_title,
        p_ket_bullet,
        [
            "cos(*\u03b8*) menyatakan nilai kemiripan kosinus (*Cosine Similarity*) antara vektor kueri dan vektor dokumen *chunk* pada rentang [-1, 1].",
            "*\u03b8* merupakan sudut geometris di antara vektor kueri **q** dan vektor dokumen **v** dalam ruang semantik berdimensi 768. Karena kedua vektor telah dinormalisasi satuan *L*_{2} (||**q**||_{2} = ||**v**||_{2} = 1), hukum kosinus menghasilkan identitas *d*_{L2}^{2} = ||**q** - **v**||_{2}^{2} = ||**q**||_{2}^{2} + ||**v**||_{2}^{2} - 2||**q**||_{2}||**v**||_{2} cos(*\u03b8*) = 2 - 2 cos(*\u03b8*), sehingga cos(*\u03b8*) = 1 - *d*_{L2}^{2}/2 dapat dihitung analitik tanpa menghitung sudut *\u03b8* secara eksplisit.",
            "*d*_{L2}^{2} adalah jarak Euclidean kuadrat (*squared L2 distance*) yang dikembalikan secara langsung oleh struktur indeks FAISS `IndexFlatL2`.",
        ],
    )

    # 3B. Keterangan Persamaan (3.5) setelah Tabel T25
    t_eq35 = doc.tables[25]
    assert "12,0" in "".join(t_eq35.rows[0].cells[0]._tc.itertext()), "T25 bukan Eq (3.5)!"
    make_legend_bullets_after(
        doc,
        t_eq35._tbl,
        p_ket_title,
        p_ket_bullet,
        [
            "*d*_{1} dan *d*_{2} berturut-turut adalah dokumen kandidat regulasi yang menempati peringkat pertama dan peringkat kedua pada daftar hasil pencarian leksikal BM25.",
            "*s*_{BM25}(*d*_{1}) dan *s*_{BM25}(*d*_{2}) menyatakan skor relevansi mentah Okapi BM25 bagi masing-masing kandidat peringkat pertama dan kedua.",
            "12,0 merupakan ambang batas minimum skor absolut dominasi leksikal, sedangkan 1,05 adalah rasio keunggulan dominasi leksikal minimum antara kandidat peringkat pertama terhadap peringkat kedua.",
            "\u2227 merupakan operator konjungsi logika yang mensyaratkan kedua ketimpangan terpenuhi serentak agar *d*_{1} dikunci pada Rank 1 guna mencegah pergeseran oleh sinyal semantik.",
        ],
    )

    # 3C. Keterangan Persamaan (3.6) setelah Tabel T27
    t_eq36 = doc.tables[27]
    assert "CA" in "".join(t_eq36.rows[0].cells[0]._tc.itertext()), "T27 bukan Eq (3.6)!"
    make_legend_bullets_after(
        doc,
        t_eq36._tbl,
        p_ket_title,
        p_ket_bullet,
        [
            "*CA* menyatakan rasio ketepatan sitasi pasca-generasi (*Citation Accuracy*) pada modul *Strict Grounding Guardrail*.",
            "|*V*| adalah jumlah rujukan nomor pasal sah yang dikutip pada teks jawaban AI dan terverifikasi berada di dalam himpunan lima konteks regulasi teratas (*Top-5*).",
            "|*H*| adalah jumlah rujukan nomor pasal tidak berdasar atau di luar konteks *Top-5* (halusinasi sitasi) yang tertangkap oleh pencocokan regex deterministik.",
        ],
    )
    changelog.append({"item": "Definisi Simbol Persamaan (3.2), (3.5), & (3.6)", "detail": "Menambahkan blok `Keterangan:` lengkap untuk cos(*\u03b8*), sudut *\u03b8* dan penurunannya, *d*_{L2}^{2}, *d*_{1}, *d*_{2}, *s*_{BM25}, 12,0, 1,05, \u2227, *CA*, |*V*|, dan |*H*|."})

    # 3D. Rapikan Kronologi Subbab 3.4.5 Perhitungan Nyata 1 (Eq 3.7..3.10)
    p_499 = find_para(doc, starts_with="Pada Kueri ID 1", after_idx=495)
    p_500 = find_para(doc, starts_with="Komponen BM25", after_idx=495)
    p_501 = find_para(doc, starts_with="Komponen Dense", after_idx=495)
    p_502 = find_para(doc, starts_with="Penjumlahan skor Weighted RRF", after_idx=495)
    p_505 = find_para(doc, starts_with="Total kontribusi bobot leksikal", after_idx=495)
    p_510 = find_para(doc, starts_with="Nilai Cosine Similarity cabang Dense", after_idx=495)
    p_513 = find_para(doc, starts_with="Rekapitulasi menyeluruh proses pemeringkatan", after_idx=495)

    # Identifikasi paragraf persamaan & nomor secara dinamis dari posisi p_499..p_513
    p_eq37_math = p_502._p.getnext()
    p_eq37_num = p_eq37_math.getnext()
    p_eq38_math = p_505._p.getnext()
    p_eq38_num = p_eq38_math.getnext()
    p_eq39_math = p_eq38_num.getnext()
    p_eq39_num = p_eq39_math.getnext()
    p_eq40_math = p_510._p.getnext()
    p_eq40_num = p_eq40_math.getnext()

    assert "Primacy" in "".join(p_eq37_math.itertext()), "Gagal melokasikan Eq 3.7"
    assert "0,742373" in "".join(p_eq38_math.itertext()), "Gagal melokasikan Eq 3.8"
    assert "WRRF" in "".join(p_eq39_math.itertext()), "Gagal melokasikan Eq 3.9"
    assert "BM25-only" in "".join(p_eq40_math.itertext()) or "187" in "".join(p_eq40_math.itertext()), "Gagal melokasikan Eq 3.10"
    normalize_omml_pasal1_digit(p_eq39_math)

    # Susun ulang urutan XML anak-anak tepat setelah p_499:
    # Step 1: p_499 (cek Primacy) -> p_eq37_math -> p_eq37_num
    replace_plain_paragraph_text(
        p_499,
        "Pada **Kueri ID 1** (*\"Apakah seseorang bisa dipidana atas perbuatan yang belum diatur undang-undang?\"*, target sejati Pasal 1 / unit "
        "`kuhp_pasal_1`), langkah pertama adalah memeriksa syarat aktivasi *Lexical Primacy Guardrail* dengan membandingkan skor mentah "
        "BM25 Rank 1 (`kuhp_pasal_187` = 14,5833) terhadap Rank 2 (`kuhp_pasal_2` = 14,4892) menggunakan Persamaan (3.7):",
    )
    p_499._p.addnext(p_eq37_math)
    p_eq37_math.addnext(p_eq37_num)

    # Step 2: p_502 (konversi Cosine) -> p_eq38_math -> p_eq38_num
    replace_plain_paragraph_text(
        p_502,
        "Karena rasio dominasi bernilai 1,0065 (< 1,05), *guardrail* tidak mengunci peringkat pertama sehingga sinyal semantik cabang "
        "*Dense* IndoBERT-FAISS tetap diperhitungkan. Pada jalur *Dense*, jarak kuadrat Euclidean untuk `kuhp_pasal_1` (*Dense* Rank 1) "
        "tercatat *d*_{L2}^{2} = 0,742373 dan dikonversi ke *Cosine Similarity* melalui Persamaan (3.8):",
    )
    p_eq37_num.addnext(p_eq38_math)  # placeholder order before inserting p_502 between p_eq37_num and p_eq38_math
    p_eq37_num.addnext(p_502._p)
    p_502._p.addnext(p_eq38_math)
    p_eq38_math.addnext(p_eq38_num)

    # Step 3: p_500 & p_501 (rincian komponen) + pengantar baru sebelum p_eq39_math -> p_eq39_num
    p_eq38_num.addnext(p_500._p)
    p_500._p.addnext(p_501._p)
    _, p_intro_39_el = insert_body_para_after(
        doc,
        p_501._p,
        "Penjumlahan total skor fusi *Weighted RRF* untuk unit target `kuhp_pasal_1` dihitung secara analitik melalui Persamaan (3.9):",
        p_502,
        first_line_indent=True,
    )
    p_intro_39_el.addnext(p_eq39_math)
    p_eq39_math.addnext(p_eq39_num)

    # Step 4: p_510 (pengantar pembanding Pasal 187!) -> p_eq40_math -> p_eq40_num
    replace_plain_paragraph_text(
        p_510,
        "Sebagai pembanding langsung, kandidat peringkat #1 BM25 tunggal (`kuhp_pasal_187`) tidak menembus daftar *Top-30* cabang *Dense* "
        "sehingga hanya memperoleh komponen leksikal seperti ditunjukkan pada Persamaan (3.10):",
    )
    p_eq39_num.addnext(p_510._p)
    p_510._p.addnext(p_eq40_math)
    p_eq40_math.addnext(p_eq40_num)

    # Step 5: p_505 (kesimpulan lonjakan peringkat) -> p_513 (rujuk Tabel 3.18)
    replace_plain_paragraph_text(
        p_505,
        "Total kontribusi bobot leksikal dan semantik `kuhp_pasal_1` (0,028986 + 0,004918 = **0,033904**) melampaui skor puncak BM25 "
        "tunggal `kuhp_pasal_187` (0,032787), sehingga `kuhp_pasal_1` naik dari peringkat ke-9 menuju **peringkat ke-3 (*Top-3*)**.",
    )
    p_eq40_num.addnext(p_505._p)
    p_505._p.addnext(p_513._p)
    changelog.append({"item": "Urutan Kronologis Subbab 3.4.5 (Persamaan 3.7–3.10)", "detail": "Menyusun berurutan Rasio Primacy (3.7) -> Cosine *Pasal 1* (3.8) -> komponen & *Weighted RRF* `kuhp_pasal_1` (3.9) -> pembanding BM25 murni `kuhp_pasal_187` (3.10) dengan pengantar yang akurat."})

    # 3E. Pastikan simbol Persamaan (3.13)–(3.16) dan keterangannya tajam
    t_eq316 = doc.tables[33]
    replace_oMath_delimiters_solid(t_eq316.rows[0].cells[0]._tc)
    p_551 = find_para(doc, starts_with="Dalam perhitungan ini,", contains="cosine similarity", after_idx=545)
    # Tambahkan teks "(q, q_i)" secara bersih pada run setelah OMML 'sim' tanpa merusak OMML lain
    if p_551 is not None:
        m_o = p_551._p.findall(f".//{{{M_NS}}}oMath")
        for m in m_o:
            if "".join(m.itertext()).strip() == "sim":
                m.append(etree_make_mr("("))
                m.append(etree_make_mr("q, "))
                from lxml import etree
                sub = etree.SubElement(m, f"{{{M_NS}}}sSub")
                etree.SubElement(sub, f"{{{M_NS}}}sSubPr")
                e_el = etree.SubElement(sub, f"{{{M_NS}}}e")
                r_q = etree.SubElement(e_el, f"{{{M_NS}}}r")
                t_q = etree.SubElement(r_q, f"{{{M_NS}}}t")
                t_q.text = "q"
                s_el = etree.SubElement(sub, f"{{{M_NS}}}sub")
                r_i = etree.SubElement(s_el, f"{{{M_NS}}}r")
                t_i = etree.SubElement(r_i, f"{{{M_NS}}}t")
                t_i.text = "i"
                m.append(etree_make_mr(")"))
    changelog.append({"item": "Ketajaman Simbol Persamaan (3.13)–(3.16)", "detail": "Mengganti delimiter `<m:d>` pada `sim(q, q_i)` di Persamaan (3.16) dengan tanda kurung teks OMML hitam solid serta melengkapi simbol `sim(q, q_i)` pada keterangan di bawahnya."})

    # -------------------------------------------------------------------------
    # PERBAIKAN 4B: Bersihkan Tabel 4.4 dan Narasi Bab V (Subbab 5.1 & 5.2)
    # -------------------------------------------------------------------------
    t44 = find_table_by_header(doc, "Objek / Sampel Korpus", "Kondisi Input")
    assert t44 is not None, "Tabel 4.4 tidak ditemukan!"
    replace_cell_paragraphs(
        t44.rows[1].cells[1],
        [{"text": "Memuat blok teks dan *watermark* terkorupsi hasil pindaian OCR, nomor halaman '-3-', kurung ayat rusak hasil pindaian OCR, *catchword* '(5) Dalam...', dan stempel SK No 161003 A."}],
    )
    replace_cell_paragraphs(
        t44.rows[1].cells[2],
        [{"text": "Ekstraksi bersih seluruh 3 ayat (Pasal 2) serta Penjelasan Ayat (1)–(3) terpetakan ke basis pengetahuan; tingkat kebocoran *header/footer* sebesar 0,0%."}],
    )
    replace_cell_paragraphs(
        t44.rows[2].cells[1],
        [{"text": "Batang tubuh 159 token (\u2264 500 kata) tanpa penjelasan substantif terpisah."}],
    )
    replace_cell_paragraphs(
        t44.rows[2].cells[2],
        [{"text": "Dipertahankan utuh sebagai 1 *chunk* (Pasal 605, 159 token) dengan 2 blok ([KONTEKS REGULASI] & [BUNYI PASAL ASLI])."}],
    )
    replace_cell_paragraphs(
        t44.rows[4].cells[1],
        [{"text": "1 Konsiderans + 624 Pasal Batang Tubuh + 292 Penjelasan Substantif (332 entri normatif *Cukup jelas* diabaikan)."}],
    )
    changelog.append({"item": "Tabel 4.4 (Pembersihan Flag & OCR)", "detail": "Menghapus fragmen OCR `'J', watermark OCR`, `'l2l'`, `header_footer_noise_rate = 0,0%`, `has_penjelasan = false`, `kuhp_pasal_605`, serta `bernilai null`."})

    # Bab V (Subbab 5.1 & 5.2)
    p_803 = find_para(doc, starts_with="Pengaruh Hybrid Retrieval, Weighted RRF", after_idx=795)
    replace_plain_paragraph_text(
        p_803,
        "**Pengaruh *Hybrid Retrieval*, *Weighted RRF*, dan Ambang Batas terhadap Kualitas Penarikan (Menjawab Rumusan Masalah 1):** "
        "Implementasi *Hybrid Retrieval* yang menggabungkan BM25 Okapi dan *Dense Retrieval* `indobert-base-p1` pada indeks FAISS `IndexFlatL2` "
        "ternormalisasi *L*_{2} (ekuivalen *Cosine Similarity*) terbukti mampu menyelamatkan kueri parafrasa saat BM25 meleset (seperti ID 1, "
        "12, 13 serta kasus uji studi racun Pasal 459). Hasil komparasi 20 skenario menunjukkan pembobotan simetris 1:1 merosot hingga 66,00% "
        "akibat *noise* vektor pralatih, sedangkan kalibrasi *Weighted RRF* (*w*_{BM25} = 2,00; *w*_{Dense} = 0,30; *k* = 60) bersama *Lexical "
        "Primacy Guardrail* mencapai *Hit@1* = 60,00%, *Hit@3* = 80,00%, *Hit@5* = 88,00%, dan *MRR* = 0,7057 pada latensi 43,14–55,94 ms. "
        "Simulasi ambang batas membuktikan pemotongan baku *Top-5* adalah titik paling optimal (memangkas 54,63% *noise* dengan 0 kueri kosong).",
    )
    p_805 = find_para(doc, starts_with="Peningkatan Keandalan, Ketahanan Kasus", after_idx=795)
    replace_plain_paragraph_text(
        p_805,
        "**Peningkatan Keandalan, Ketahanan Kasus, dan Verifiabilitas Praktisi (Menjawab Rumusan Masalah 3):** Integrasi Skenario D dan Groq "
        "Cloud API (`qwen/qwen3.8-27b`, *T* = 0,1, perakitan *prompt* internal, latensi bersih 1,77–1,79 detik) menghasilkan *Answer Relevance* "
        "94,80% (median 95,00%), *Citation Accuracy* 93,57% (40/50 *strictly grounded*; 10/50 rujukan luar konteks terdeteksi 100%), serta "
        "*Faithfulness* rata-rata 83,10% (median 85,00%, 40/50 kueri \u2265 85%). Pada uji tambahan 26 skenario, sistem mencapai 100% (7/7) kueri "
        "normatif dan 80,00% (4/5) Rank 1 pada kasus miskonsepsi hukum, dilengkapi kelulusan 28/28 unit test dan pengesahan pakar hukum "
        "(Kristianus Jimy Pratama, S.H., M.H.).",
    )
    p_807 = find_para(doc, starts_with="Meskipun seluruh indikator utama matriks skripsi", after_idx=795)
    replace_plain_paragraph_text(
        p_807,
        "Meskipun seluruh indikator utama matriks skripsi telah terpenuhi, penelitian ini memiliki batasan ruang lingkup berupa pemfokusan "
        "basis pengetahuan pada korpus tunggal UU No. 1 Tahun 2023, penggunaan bobot pralatih umum `indobert-base-p1`, serta kegagalan "
        "*retrieval* ketika ungkapan awam sangat jauh dari terminologi hukum baku—khususnya pada **Kasus B1 pembelaan terpaksa terhadap pelaku "
        "begal** (*noodweer*, target Pasal 34 dan Pasal 43 gagal masuk *Top-5* di ketiga metode dan terjebak pasal pembunuhan Pasal 458) maupun "
        "**kueri awam \"dukun santet\" (target Pasal 252)**. Atas keterbatasan tersebut, direkomendasikan pengembangan lanjutan:",
    )
    p_814 = find_para(doc, starts_with="Integrasi Cross-Encoder Reranker", after_idx=800)
    replace_plain_paragraph_text(
        p_814,
        "**Integrasi *Cross-Encoder Reranker* dan Mekanisme *Self-Correction* Berbasis *Guardrail*:** Untuk meminimalkan 10 kasus peringatan "
        "sitasi luar konteks (*ungrounded citation warning*) sekaligus mendorong rata-rata *Faithfulness* melampaui 85,00%, penelitian "
        "berikutnya disarankan menambahkan komponen *Cross-Encoder Reranker* pasca-fusi *Weighted RRF* serta mekanisme koreksi mandiri "
        "(*Corrective RAG* / *self-reflection loop*). Apabila *Strict Grounding Guardrail* mendeteksi sitasi di luar konteks, sistem dapat "
        "secara otomatis menarik pasal pelengkap yang dirujuk ke dalam jendela konteks atau memicu regenerasi jawaban agar bebas dari kebocoran "
        "memori parametrik LLM. Di samping itu, validasi rubrik penilaian *Faithfulness* bersama pakar hukum pidana disarankan untuk "
        "menyelaraskan evaluasi otomatis dengan kaidah penalaran deduktif hukum.",
    )
    changelog.append({"item": "Bab V (Subbab 5.1 & 5.2)", "detail": "Mengubah `A_459_3`, `B_01_NOODWEER_BEGAL`, `A_252_2`, `STRICTLY_GROUNDED`, dan `WARNING_UNGROUNDED_CITATIONS` menjadi penamaan akademis formal."})

    # -------------------------------------------------------------------------
    # PERBAIKAN 5: Sisipkan Tabel Ekstraksi Fitur Ganda di Akhir Subbab 4.3.2 & Renumber Bab IV
    # -------------------------------------------------------------------------
    p_end_432 = find_para(doc, starts_with="Seperti yang ditunjukkan pada Gambar 4.6", after_idx=630)
    assert p_end_432 is not None, "Paragraf penutup Subbab 4.3.2 tidak ditemukan!"
    _, bridge_el = insert_body_para_after(
        doc,
        p_end_432._p,
        "Rangkuman hasil nyata ekstraksi fitur ganda pada tahap pengindeksan—mencakup pembobotan token leksikal BM25, vektorisasi 768 "
        "dimensi model IndoBERT beserta norma satuannya, pemetaan keterlacakan tiga lapis di dalam FAISS `IndexFlatL2`, serta efek pemotongan "
        "batas 512 token *WordPiece* pada ayat ekstrem—disajikan secara konkret pada {REFTBL:FEAT_SUMMARY}.",
        p_bab4_normal,
        first_line_indent=True,
    )
    tbl_feat, _ = insert_ta_table_after(
        doc,
        bridge_el,
        seq_name="Tabel_4.",
        prefix="Tabel 4. ",
        placeholder_num="NEWTBL_FEAT_SUMMARY",
        caption_title="Hasil Nyata Ekstraksi Fitur Ganda (BM25, IndoBERT 768-d, dan Keterlacakan FAISS `IndexFlatL2`)",
        headers=["Tahap Ekstraksi Fitur", "Sampel / Cakupan", "Parameter & Metrik Terukur", "Bukti Output Nyata Sistem"],
        widths_cm=[2.8, 2.7, 3.0, 5.5],
        rows_data=[
            [
                "1. *Sparse Indexing* (BM25 Okapi)",
                "643 *chunk* *Tri-Blok*; sampel Pasal 252",
                "*k*_{1} = 1,5; *b* = 0,75; rerata *avgdl* = 126,22 token; build **0,11 dtk**; **1,98 MB**",
                "Pasal 252 menghasilkan **163 token** hukum tanpa *stemming*; bobot IDF aktual: *gaib* = **6,0599**, *penyakit* = **4,3143**, *makar* = **4,0073**, *pidana* = **1,3278**, negasi *tidak* = **0,1275** (*santet* = 0,0).",
            ],
            [
                "2. *Dense Embedding* (IndoBERT)",
                "`indobert-base-p1`; sampel Pasal 252 (224 *WordPiece*)",
                "Maks. 512 token; *batch* 32; 183,4 ms; **768-d** `float32`; ||**v**||_{2} = **1,0000** (0 NaN/Inf)",
                "10 dimensi awal aktual: `[-0,019735; 0,093464; 0,020099; 0,037177; 0,054637; -0,050362; -0,053191; 0,042881; 0,003275; 0,013447]`.",
            ],
            [
                "3. Pemetaan FAISS `IndexFlatL2`",
                "643 vektor (*ntotal* = 643; **1,88 MB**; CPU 571,36 dtk)",
                "Keterlacakan 3 lapis: `FAISS ID` \u2192 `UUID` \u2192 *Tri-Blok*; ekuivalen kosinus",
                "ID `0` \u2192 Konsiderans; ID `1` \u2192 Pasal 1 (1)–(2); ID `2` \u2192 Pasal 2 (1)–(3); ID `252` \u2192 Pasal 252 (1)–(2); ID `642` \u2192 Pasal 624 (1) (seluruh norma *L*_{2} = 1,0000).",
            ],
            [
                "4. Batas Konteks Semantik",
                "Pasal 622 Ayat (1) (1.921 token *WordPiece*)",
                "Pemotongan batas 512 token BERT vs. 100% token BM25",
                "Token ke-513 s.d. 1.921 pada daftar pencabutan huruf *a*–*cc* terpotong pada cabang *dense*, sehingga cabang BM25 krusial menjaga cakupan penuh.",
            ],
        ],
        center_cols=set(),
        font_size_pt=8.2,
        caption_template=p_cap_template,
    )
    # Sinkronkan style ID asli dokumen (Caption='1429', Table Grid='1671', fixed width 14,0 cm)
    cap_style_id = next((s.style_id for s in doc.styles if s.name == "Caption"), "1429")
    tbl_style_id = next((s.style_id for s in doc.styles if s.name == "Table Grid"), "1671")
    new_cap_el = tbl_feat._tbl.getprevious()
    if new_cap_el is not None and new_cap_el.pPr is not None:
        ps = new_cap_el.pPr.find(qn("w:pStyle"))
        if ps is not None:
            ps.set(qn("w:val"), cap_style_id)
    tblPr_new = tbl_feat._tbl.tblPr
    ts_new = tblPr_new.find(qn("w:tblStyle"))
    if ts_new is not None:
        ts_new.set(qn("w:val"), tbl_style_id)
    for tag in ("w:tblW", "w:tblLayout"):
        old_el = tblPr_new.find(qn(tag))
        if old_el is not None:
            tblPr_new.remove(old_el)
    tblPr_new.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="7938" w:type="dxa"/>'))
    tblPr_new.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    changelog.append({"item": "Tabel Baru Subbab 4.3.2 (Tabel 4.6)", "detail": "Menyisipkan `Tabel 4.6` berisi bukti konkret ekstraksi fitur ganda (BM25 Pasal 252 163 token + IDF, vektor 768-d IndoBERT bernorma *L*_{2} = 1,0000, keterlacakan 3 lapis FAISS ID 0..642, dan batas 512 token *WordPiece* Pasal 622 Ayat (1))."})

    # Eksekusi renumbering berdasarkan Heading 1 style_id dinamis (mengubah Tabel 4.6..4.17 lama -> 4.7..4.18)
    renumber_chapter_by_style_name(doc, "BAB III", "BAB IV", chap_num=3, changelog=changelog)
    renumber_chapter_by_style_name(doc, "BAB IV", "BAB V", chap_num=4, changelog=changelog)
    return changelog


def renumber_chapter_by_style_name(
    doc: Document,
    chapter_start_prefix: str,
    chapter_end_prefix: str,
    chap_num: int,
    changelog: List[Dict[str, str]],
) -> None:
    """Versi aman renumber_chapter_items berbasis lookup style_id 'Heading 1' dinamis."""
    heading1_id = next((s.style_id for s in doc.styles if s.name == "Heading 1"), "1377")
    body = doc.element.body
    p_by_el = {p._element: p for p in doc.paragraphs}
    t_by_el = {t._element: t for t in doc.tables}

    in_chap = False
    chap_children: List[Any] = []
    for child in body:
        if child.tag == qn("w:p"):
            txt = p_by_el[child].text.strip()
            pStyle = child.find(f"./{qn('w:pPr')}/{qn('w:pStyle')}")
            style_val = pStyle.get(qn("w:val")) if pStyle is not None else ""
            if style_val == heading1_id and txt.startswith(chapter_start_prefix) and not child.findall(f".//{qn('w:instrText')}"):
                in_chap = True
            elif in_chap and style_val == heading1_id and txt.startswith(chapter_end_prefix):
                break
        if in_chap:
            chap_children.append(child)

    def _update_seq_field_value(el_root: Any, seq_substr: str, new_val: str) -> Optional[str]:
        runs = el_root.findall(f".//{qn('w:r')}")
        found_seq = False
        in_val = False
        first_old_parts: List[str] = []
        captured_first = False
        updated_this_field = False
        for r in runs:
            instr = r.find(qn("w:instrText"))
            if instr is not None and seq_substr in (instr.text or ""):
                found_seq = True
            for fc in r.findall(qn("w:fldChar")):
                ft = fc.get(qn("w:fldCharType"))
                if found_seq and ft == "separate":
                    in_val = True
                    updated_this_field = False
                elif found_seq and ft == "end":
                    in_val = False
                    found_seq = False
                    if first_old_parts:
                        captured_first = True
            if in_val:
                t_el = r.find(qn("w:t"))
                if t_el is not None:
                    raw_txt = t_el.text or ""
                    trail_p = ")" if raw_txt.endswith(")") else ""
                    if not captured_first:
                        first_old_parts.append(raw_txt.rstrip(")"))
                    if not updated_this_field:
                        t_el.text = f"{new_val}{trail_p}"
                        updated_this_field = True
                    else:
                        t_el.text = trail_p
        return "".join(first_old_parts).strip() if first_old_parts else None

    tbl_counter = 0
    img_counter = 0
    eq_counter = 0
    tbl_old_to_new: Dict[str, int] = {}
    img_old_to_new: Dict[str, int] = {}
    eq_old_to_new: Dict[str, int] = {}
    tbl_tag_to_new: Dict[str, int] = {}
    img_tag_to_new: Dict[str, int] = {}
    eq_tag_to_new: Dict[str, int] = {}

    seq_tbl = f"SEQ Tabel_{chap_num}."
    seq_img = f"SEQ Gambar_{chap_num}."
    seq_eq = f"SEQ {chap_num}."

    for child in chap_children:
        if child.tag == qn("w:p"):
            xml_s = child.xml
            if seq_tbl in xml_s:
                tbl_counter += 1
                old_v = _update_seq_field_value(child, seq_tbl, str(tbl_counter))
                if old_v:
                    if old_v.startswith("NEWTBL_"):
                        tbl_tag_to_new[old_v] = tbl_counter
                    elif old_v.isdigit():
                        tbl_old_to_new[old_v] = tbl_counter
            if seq_img in xml_s:
                img_counter += 1
                old_v = _update_seq_field_value(child, seq_img, str(img_counter))
                if old_v:
                    if old_v.startswith("NEWIMG_"):
                        img_tag_to_new[old_v] = img_counter
                    elif old_v.isdigit():
                        img_old_to_new[old_v] = img_counter
            if seq_eq in xml_s and seq_tbl not in xml_s and seq_img not in xml_s:
                eq_counter += 1
                old_v = _update_seq_field_value(child, seq_eq, str(eq_counter))
                if old_v:
                    if old_v.startswith("NEWEQ_"):
                        eq_tag_to_new[old_v] = eq_counter
                    elif old_v.isdigit():
                        eq_old_to_new[old_v] = eq_counter
        elif child.tag == qn("w:tbl"):
            tbl = t_by_el[child]
            if len(tbl.rows) == 1 and len(tbl.columns) == 2:
                c1_tc = tbl.rows[0].cells[1]._tc
                if seq_eq in c1_tc.xml:
                    eq_counter += 1
                    old_v = _update_seq_field_value(c1_tc, seq_eq, str(eq_counter))
                    if old_v:
                        if old_v.startswith("NEWEQ_"):
                            eq_tag_to_new[old_v] = eq_counter
                        elif old_v.isdigit():
                            eq_old_to_new[old_v] = eq_counter

    pat = re.compile(
        rf"(?:\{{(?:REFTBL|REFIMG|REFEQ):[A-Z0-9_]+\}}"
        rf"|(?:Tabel|Gambar)\s+{chap_num}\.\s*\d+"
        rf"|(?:Rumus|Persamaan)\s*\(?{chap_num}\.\s*\d+\)?)"
    )

    def _repl(m: re.Match) -> str:
        s = m.group(0)
        if s.startswith("{REFTBL:"):
            key = "NEWTBL_" + s[8:-1]
            return f"Tabel {chap_num}.{tbl_tag_to_new[key]}" if key in tbl_tag_to_new else s
        if s.startswith("{REFIMG:"):
            key = "NEWIMG_" + s[8:-1]
            return f"Gambar {chap_num}.{img_tag_to_new[key]}" if key in img_tag_to_new else s
        if s.startswith("{REFEQ:"):
            key = "NEWEQ_" + s[7:-1]
            return f"Persamaan ({chap_num}.{eq_tag_to_new[key]})" if key in eq_tag_to_new else s
        m_t = re.match(rf"^Tabel\s+{chap_num}\.\s*(\d+)$", s)
        if m_t and m_t.group(1) in tbl_old_to_new:
            return f"Tabel {chap_num}.{tbl_old_to_new[m_t.group(1)]}"
        m_g = re.match(rf"^Gambar\s+{chap_num}\.\s*(\d+)$", s)
        if m_g and m_g.group(1) in img_old_to_new:
            return f"Gambar {chap_num}.{img_old_to_new[m_g.group(1)]}"
        m_e = re.match(rf"^(Rumus|Persamaan)\s*(\(?){chap_num}\.\s*(\d+)(\)?)$", s)
        if m_e and m_e.group(3) in eq_old_to_new:
            lbl, op, num_s, cl = m_e.groups()
            return f"{lbl} {op}{chap_num}.{eq_old_to_new[num_s]}{cl}"
        return s

    def _rewrite_refs(p: Any) -> None:
        is_mendeley = has_mendeley_or_citation_xml(p._element)
        txt = p.text
        if not pat.search(txt):
            return
        new_full = pat.sub(_repl, txt)
        if new_full == txt:
            return
        if is_mendeley:
            changelog.append({"lokasi": f"Bab {chap_num} (Paragraf ber-XML Mendeley)", "lama": txt, "saran_baru": new_full})
            return

        spans: List[List[Any]] = []
        cur_span: List[Any] = []
        in_field = False
        for ch in list(p._element):
            if ch.tag != qn("w:r"):
                if cur_span:
                    spans.append(cur_span)
                    cur_span = []
                continue
            has_fc = ch.findall(qn("w:fldChar"))
            if has_fc:
                for fc in has_fc:
                    ft = fc.get(qn("w:fldCharType"))
                    if ft == "begin":
                        in_field = True
                    elif ft == "end":
                        in_field = False
                if cur_span:
                    spans.append(cur_span)
                    cur_span = []
                continue
            if (
                in_field
                or ch.find(qn("w:instrText")) is not None
                or ch.find(qn("w:drawing")) is not None
                or ch.find(qn("w:pict")) is not None
                or ch.find(f"{{{ch.nsmap.get('mc', 'http://schemas.openxmlformats.org/markup-compatibility/2006')}}}AlternateContent") is not None
            ):
                if cur_span:
                    spans.append(cur_span)
                    cur_span = []
                continue
            t_el = ch.find(qn("w:t"))
            if t_el is not None:
                cur_span.append(t_el)
        if cur_span:
            spans.append(cur_span)

        for sp in spans:
            seg = "".join(t.text or "" for t in sp)
            matches = list(pat.finditer(seg))
            if not matches:
                continue
            for m in reversed(matches):
                rep = _repl(m)
                if rep == m.group(0):
                    continue
                ms, me = m.start(), m.end()
                pos = 0
                for t_el in sp:
                    txt_t = t_el.text or ""
                    ts, te = pos, pos + len(txt_t)
                    pos = te
                    if te <= ms or ts >= me:
                        continue
                    ov_s = max(ms, ts) - ts
                    ov_e = min(me, te) - ts
                    if ts <= ms:
                        t_el.text = txt_t[:ov_s] + rep + txt_t[ov_e:]
                    else:
                        t_el.text = txt_t[:ov_s] + txt_t[ov_e:]
                    if (not (t_el.text or "").strip() and t_el.text) or (t_el.text or "").startswith(" ") or (t_el.text or "").endswith(" "):
                        t_el.set(qn("xml:space"), "preserve")

    for child in chap_children:
        if child.tag == qn("w:p"):
            _rewrite_refs(p_by_el[child])
        elif child.tag == qn("w:tbl"):
            tbl = t_by_el[child]
            for row in tbl.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        _rewrite_refs(p)

    assert tbl_counter > 0 and img_counter > 0, f"Renumber Bab {chap_num} gagal mendeteksi caption! ({tbl_counter}, {img_counter})"
    changelog.append({
        "info_renumber": (
            f"Bab {chap_num}: Tabel={tbl_counter} ({tbl_old_to_new} | new={tbl_tag_to_new}), "
            f"Gambar={img_counter} ({img_old_to_new} | new={img_tag_to_new}), "
            f"Persamaan={eq_counter} ({eq_old_to_new} | new={eq_tag_to_new})"
        )
    })


# =============================================================================
# VERIFIKASI PASCA-POLISHING & PENULISAN CHANGELOG
# =============================================================================

def verify_and_write_changelog(
    doc_path: Path,
    csl_before: int,
    ay_before: Dict[str, int],
    dp_before: List[str],
    secs_before: List[Tuple[float, float, float, float, float, float]],
    changelog: List[Dict[str, str]],
) -> None:
    """Mengaudit dokumen hasil akhir dan menyusun laporan `docs/CHANGELOG_POLISH_BUKU_TA.md`."""
    d_out = Document(str(doc_path))
    csl_after = count_csl_tags(d_out)
    ay_after = count_author_year_citations(d_out)
    dp_after = snapshot_daftar_pustaka(d_out)
    secs_after = [
        (round(s.page_width.cm, 2), round(s.page_height.cm, 2), round(s.top_margin.cm, 2),
         round(s.left_margin.cm, 2), round(s.bottom_margin.cm, 2), round(s.right_margin.cm, 2))
        for s in d_out.sections
    ]

    assert csl_after == csl_before, f"Jumlah tag CSL berubah: {csl_before} -> {csl_after}"
    assert dp_after == dp_before, "Daftar Pustaka mengalami perubahan!"
    assert secs_after == secs_before, f"Layout section/margin berubah: {secs_before} -> {secs_after}"

    # Cek kebersihan pola terlarang pasca-polishing pada area sasaran
    leaks: List[str] = []
    target_patterns = [
        ("perancangan gan", r"perancangan\s+gan\s+arsitektur"),
        ("FRESIDEN REPUBUK", r"FRESIDEN\s+REPUBUK"),
        ("top_k=10", r"top_k\s*=\s*10\b"),
        ("has_penjelasan = false (Tabel 4.4 / 3.2)", r"has_penjelasan\s*=\s*false"),
        ("header_footer_noise_rate", r"header_footer_noise_rate"),
        ("Llama-3 8B (Tabel 3.8)", r"Llama-3\s+8B\s*\(Kuantisasi"),
    ]
    all_texts = [(f"P{i}", p.text) for i, p in enumerate(d_out.paragraphs)]
    for ti, tbl in enumerate(d_out.tables):
        all_texts.append((f"T{ti}", " ".join(c.text for r in tbl.rows for c in r.cells)))

    for label, pat in target_patterns:
        for loc, txt in all_texts:
            if "{REFTBL:" in txt or "{REFIMG:" in txt or "{REFEQ:" in txt or "NEWTBL_" in txt:
                leaks.append(f"Placeholder belum ter-resolve di {loc}")
        for loc, txt in all_texts:
            # Kecualikan Tabel 3.11 (T17) jika metadata Pydantic memang menampilkan has_penjelasan
            if label == "has_penjelasan = false (Tabel 4.4 / 3.2)" and loc == "T17":
                continue
            if re.search(pat, txt, re.I):
                leaks.append(f"{label} masih ditemukan di {loc}")

    # Pastikan urutan caption Tabel 4.1..4.18 lengkap & bebas celah (saring gaya Caption, bukan Daftar Tabel)
    tbl4_caps = [
        p.text.strip()
        for p in d_out.paragraphs
        if p.style and p.style.name == "Caption" and re.match(r"^Tabel 4\.\s*\d+\b", p.text.strip())
    ]
    assert len(tbl4_caps) == 18, f"Harus tepat 18 caption Tabel 4.x, ditemukan {len(tbl4_caps)}: {tbl4_caps}"

    # Cek Bab V khusus
    in_b5 = False
    for i, p in enumerate(d_out.paragraphs):
        t = p.text.strip()
        if p.style and p.style.name == "Heading 1" and t.startswith("BAB V"):
            in_b5 = True
        elif in_b5 and p.style and p.style.name == "Heading 1" and t.startswith("DAFTAR PUSTAKA"):
            break
        if in_b5:
            for bad in ("A_459_3", "B_01_NOODWEER_BEGAL", "A_252_2", "STRICTLY_GROUNDED", "WARNING_UNGROUNDED_CITATIONS"):
                if bad in t:
                    leaks.append(f"Token mentah `{bad}` masih tersisa di Bab V P{i}")

    assert not leaks, f"Ditemukan sisa anomali pasca-polishing: {leaks}"

    mendeley_skipped = [c for c in changelog if "lama" in c]
    renumbers = [c["info_renumber"] for c in changelog if "info_renumber" in c]
    items = [c for c in changelog if "item" in c]

    lines = [
        "# CHANGELOG POLISHING FINAL BUKU TUGAS AKHIR",
        "",
        f"- **Berkas Masukan (Read-Only):** `{INPUT_DOCX.relative_to(PROJECT_ROOT)}`",
        f"- **Cadangan Asli (Backup):** `{BACKUP_DOCX.relative_to(PROJECT_ROOT)}`",
        f"- **Berkas Hasil Final:** `{OUTPUT_DOCX.relative_to(PROJECT_ROOT)}`",
        "",
        "## 1. Audit Proteksi Sitasi, Daftar Pustaka, dan Tata Letak",
        f"- **Tag Sitasi XML Mendeley/CSL:** Sebelum = `{csl_before}`, Sesudah = `{csl_after}` (**Identik 100%**).",
        f"- **Paragraf Berisi Sitasi Penulis-Tahun Unik:** Sebelum = `{len(ay_before)}` entri, Sesudah = `{len(ay_after)}` entri.",
        f"- **Keutuhan Bab `DAFTAR PUSTAKA`:** `{len(dp_after)}/{len(dp_before)}` paragraf (**Identik 100%, 0 perubahan**).",
        f"- **Orientasi & Margin Seluruh {len(secs_after)} Section:** **Identik 100%** (Portrait & Landscape terjaga penuh).",
        f"- **Pemeriksaan Sisa Anomali Sasaran:** **0 temuan** (seluruh target Bab III, Tabel 3.1/3.2/3.3/3.8/3.14, Tabel 4.4, dan Bab V bersih).",
        "",
        "> **TINDAKAN WAJIB DI MICROSOFT WORD (PERBARUI FIELD):** Setelah membuka berkas `152023007_Buku_TA_Rainova_Rahaniawan_FINAL_POLISHED.docx` di Microsoft Word, tekan **`Ctrl + A`** lalu **`F9`** (pilih ***Update entire table*** bila muncul konfirmasi) untuk memperbarui seluruh nomor halaman pada **Daftar Isi**, **Daftar Gambar**, **Daftar Tabel** (termasuk `Tabel 4.6` baru dan pergeseran `Tabel 4.7` s.d. `Tabel 4.18`), dan **Daftar Rumus** secara otomatis.",
        "",
        "## 2. Daftar Perbaikan yang Diterapkan",
    ]
    for it in items:
        lines.append(f"- **{it['item']}:** {it['detail']}")

    lines.extend(["", "## 3. Rekapitulasi Penomoran Ulang Otomatis (`SEQ` + Rujukan Silang)"])
    for rn in renumbers:
        lines.append(f"- `{rn}`")

    lines.extend(["", "## 4. Daftar Paragraf Terproteksi XML Mendeley (Untuk Edit Manual Word jika Ada)"])
    if not mendeley_skipped:
        lines.append("- *Nihil* — Tidak ada paragraf ber-XML Mendeley/CSL yang bersinggungan dengan penomoran ulang tabel/gambar/rumus atau perubahan teks.")
    else:
        for ms in mendeley_skipped:
            lines.append(f"- **{ms['lokasi']}**: Lama `{ms['lama'][:100]}...` -> Saran `{ms['saran_baru'][:100]}...`")

    CHANGELOG_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    assert INPUT_DOCX.exists(), f"Input tidak ditemukan: {INPUT_DOCX}"
    shutil.copy2(INPUT_DOCX, BACKUP_DOCX)
    print(f"[OK] Backup dibuat: {BACKUP_DOCX}")

    doc_before = Document(str(INPUT_DOCX))
    csl_before = count_csl_tags(doc_before)
    ay_before = count_author_year_citations(doc_before)
    dp_before = snapshot_daftar_pustaka(doc_before)
    secs_before = [
        (round(s.page_width.cm, 2), round(s.page_height.cm, 2), round(s.top_margin.cm, 2),
         round(s.left_margin.cm, 2), round(s.bottom_margin.cm, 2), round(s.right_margin.cm, 2))
        for s in doc_before.sections
    ]

    changelog = apply_polishing(doc_before)
    doc_before.save(str(OUTPUT_DOCX))
    print(f"[OK] Dokumen hasil polishing disimpan: {OUTPUT_DOCX}")

    verify_and_write_changelog(OUTPUT_DOCX, csl_before, ay_before, dp_before, secs_before, changelog)
    print(f"[OK] Audit & changelog selesai ditulis: {CHANGELOG_MD}")


if __name__ == "__main__":
    main()
