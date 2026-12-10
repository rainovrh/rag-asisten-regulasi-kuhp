#!/usr/bin/env python3
"""
Inspektor Lengkap Struktur OpenXML, Gaya, Gambar, Tabel, Rumus, dan Sitasi Mendeley
untuk naskah asli: docs/proposal/152023007_File_Proposal_Rainova_Rahaniawan_rev4.docx.
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from docx.oxml.ns import qn

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REV4_DOCX = PROJECT_ROOT / "docs" / "proposal" / "152023007_File_Proposal_Rainova_Rahaniawan_rev4.docx"
OUT_JSON = PROJECT_ROOT / "logs" / "rev4_structure_map.json"


def inspect_paragraph_xml(p_el: Any) -> Dict[str, Any]:
    """Memeriksa tag XML kritis (Mendeley/Zotero field, gambar, equation OMML, numbering)."""
    xml_str = p_el.xml
    has_fld_char = bool(p_el.findall(f".//{qn('w:fldChar')}"))
    instr_texts = [el.text or "" for el in p_el.findall(f".//{qn('w:instrText')}")]
    instr_joined = " ".join(instr_texts).strip()
    has_mendeley = (
        "CSL_CITATION" in xml_str
        or "ZOTERO" in xml_str
        or "Mendeley" in xml_str
        or "ADDIN" in instr_joined
    )
    has_drawing = "w:drawing" in xml_str or "v:imagedata" in xml_str or "pic:pic" in xml_str
    has_math = "oMath" in xml_str
    has_numpr = p_el.find(f".//{qn('w:numPr')}") is not None
    has_toc = "TOC" in instr_joined or "PAGEREF" in instr_joined
    has_ref_field = "REF " in instr_joined or "SEQ " in instr_joined
    return {
        "has_fld_char": has_fld_char,
        "instr_preview": instr_joined[:120],
        "has_mendeley_xml": has_mendeley,
        "has_toc_field": has_toc,
        "has_ref_field": has_ref_field,
        "has_drawing": has_drawing,
        "has_math": has_math,
        "has_numpr": has_numpr,
    }


def main() -> None:
    if not REV4_DOCX.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {REV4_DOCX}")

    doc = Document(str(REV4_DOCX))

    print("=" * 80)
    print(f"INSPEKSI DOKUMEN: {REV4_DOCX}")
    print("=" * 80)

    # 1. Sections & Page Setup
    sections_info = []
    for i, sec in enumerate(doc.sections):
        sec_d = {
            "idx": i,
            "width_cm": round(sec.page_width.cm, 2),
            "height_cm": round(sec.page_height.cm, 2),
            "top_cm": round(sec.top_margin.cm, 2),
            "bottom_cm": round(sec.bottom_margin.cm, 2),
            "left_cm": round(sec.left_margin.cm, 2),
            "right_cm": round(sec.right_margin.cm, 2),
            "orientation": str(sec.orientation),
            "diff_first_page": sec.different_first_page_header_footer,
            "header_texts": [p.text for p in sec.header.paragraphs if p.text.strip()],
            "footer_texts": [p.text for p in sec.footer.paragraphs if p.text.strip()],
        }
        sections_info.append(sec_d)
        print(f"Section {i}: {sec_d}")

    # 2. Traverse body children in exact document order
    body = doc.element.body
    p_map = {p._element: (idx, p) for idx, p in enumerate(doc.paragraphs)}
    t_map = {t._element: (idx, t) for idx, t in enumerate(doc.tables)}

    total_csl_citations = 0
    mendeley_paragraphs = []
    chapters = []
    headings = []
    captions = []
    equations = []
    images = []
    tables_info = []
    all_blocks: List[Dict[str, Any]] = []

    current_chapter = "PREAMBLE"
    for child in body:
        if child.tag == qn("w:p"):
            p_idx, p = p_map[child]
            txt = p.text.strip()
            xml_info = inspect_paragraph_xml(child)
            style_name = p.style.name if p.style else "None"

            # Deteksi jumlah CSL_CITATION
            csl_hits = len(re.findall(r"ADDIN CSL_CITATION|ADDIN Mendeley|ADDIN ZOTERO", xml_info["instr_preview"] + " " + child.xml))
            # lebih akurat: hitung instrText yang mengandung CSL_CITATION
            exact_csl = sum(
                1
                for el in child.findall(f".//{qn('w:instrText')}")
                if "CSL_CITATION" in (el.text or "") or "ZOTERO" in (el.text or "")
            )
            total_csl_citations += exact_csl

            if xml_info["has_mendeley_xml"]:
                mendeley_paragraphs.append({"p_idx": p_idx, "chapter": current_chapter, "csl_count": exact_csl, "text": txt[:140]})

            upper = txt.upper()
            if re.match(r"^(BAB\s+[IVX]+|DAFTAR PUSTAKA|LAMPIRAN|KATA PENGANTAR|ABSTRAK|ABSTRACT|DAFTAR ISI|DAFTAR GAMBAR|DAFTAR TABEL)", upper) and not xml_info["has_toc_field"]:
                current_chapter = txt
                chapters.append({"p_idx": p_idx, "style": style_name, "text": txt})

            is_heading = (
                style_name.startswith("Heading")
                or re.match(r"^(\d+\.\d+(\.\d+)?)\s+\S+", txt)
                or re.match(r"^(BAB\s+[IVX]+|DAFTAR PUSTAKA)", upper)
            ) and not xml_info["has_toc_field"]
            if is_heading and txt:
                headings.append({"p_idx": p_idx, "chapter": current_chapter, "style": style_name, "text": txt})

            if re.match(r"^(Gambar|Tabel)\s+\d+", txt, re.IGNORECASE) and not xml_info["has_toc_field"]:
                captions.append({"p_idx": p_idx, "chapter": current_chapter, "style": style_name, "align": str(p.alignment), "text": txt})

            if xml_info["has_math"]:
                equations.append({"p_idx": p_idx, "chapter": current_chapter, "style": style_name, "text": txt})

            if xml_info["has_drawing"]:
                # Ekstrak dimensi dan rId
                extents = child.findall(f".//{qn('wp:extent')}")
                ext_dims = [(round(int(e.get("cx", 0)) / 360000, 2), round(int(e.get("cy", 0)) / 360000, 2)) for e in extents]
                blips = child.findall(f".//{qn('a:blip')}")
                rids = [b.get(qn("r:embed")) for b in blips]
                targets = []
                for rid in rids:
                    if rid and rid in p.part.related_parts:
                        targets.append(p.part.related_parts[rid].partname)
                images.append({"p_idx": p_idx, "chapter": current_chapter, "dims_cm": ext_dims, "targets": targets, "align": str(p.alignment)})

            all_blocks.append({
                "type": "P",
                "idx": p_idx,
                "chapter": current_chapter,
                "style": style_name,
                "align": str(p.alignment),
                "has_mendeley": xml_info["has_mendeley_xml"],
                "has_drawing": xml_info["has_drawing"],
                "has_math": xml_info["has_math"],
                "has_toc": xml_info["has_toc_field"],
                "text": txt[:200],
            })

        elif child.tag == qn("w:tbl"):
            t_idx, tbl = t_map[child]
            rows = len(tbl.rows)
            cols = len(tbl.columns) if rows else 0
            hdr = [c.text.strip().replace("\n", " ")[:40] for c in tbl.rows[0].cells] if rows else []
            tbl_xml = child.xml
            tbl_csl = sum(
                1
                for el in child.findall(f".//{qn('w:instrText')}")
                if "CSL_CITATION" in (el.text or "") or "ZOTERO" in (el.text or "")
            )
            total_csl_citations += tbl_csl
            tables_info.append({
                "t_idx": t_idx,
                "chapter": current_chapter,
                "rows": rows,
                "cols": cols,
                "hdr": hdr,
                "has_csl": tbl_csl,
            })
            all_blocks.append({
                "type": "T",
                "idx": t_idx,
                "chapter": current_chapter,
                "rows": rows,
                "cols": cols,
                "hdr": hdr,
            })

    print(f"\nTotal Paragraphs : {len(doc.paragraphs)}")
    print(f"Total Tables     : {len(doc.tables)}")
    print(f"Total Images     : {len(images)}")
    print(f"Total Math Para  : {len(equations)}")
    print(f"Total CSL Tags   : {total_csl_citations} across {len(mendeley_paragraphs)} paragraphs")

    print("\n--- CHAPTERS / MAJOR DIVISIONS ---")
    for c in chapters:
        print(f"  P{c['p_idx']:04d} [{c['style']}]: {c['text']}")

    print("\n--- HEADINGS IN BODY ---")
    for h in headings:
        print(f"  P{h['p_idx']:04d} [{h['style']}]: {h['text'][:90]}")

    print("\n--- IMAGES ---")
    for im in images:
        print(f"  P{im['p_idx']:04d} ({im['chapter'][:25]}): dims={im['dims_cm']} targets={im['targets']} align={im['align']}")

    print("\n--- CAPTIONS ---")
    for cp in captions:
        print(f"  P{cp['p_idx']:04d} [{cp['style']} align={cp['align']}]: {cp['text'][:100]}")

    print("\n--- MATH PARAGRAPHS ---")
    for eq in equations:
        print(f"  P{eq['p_idx']:04d} [{eq['style']}]: {eq['text'][:80]}")

    print("\n--- TABLES ---")
    for tb in tables_info:
        print(f"  T{tb['t_idx']:03d} ({tb['chapter'][:25]}): {tb['rows']}x{tb['cols']} hdr={tb['hdr']} csl={tb['has_csl']}")

    print("\n--- MENDELEY XML PARAGRAPHS SUMMARY BY CHAPTER ---")
    by_chap: Dict[str, List[int]] = {}
    for mp in mendeley_paragraphs:
        by_chap.setdefault(mp["chapter"], []).append(mp["p_idx"])
    for ch, idxs in by_chap.items():
        print(f"  {ch[:45]}: {len(idxs)} paragraphs -> P{idxs[:12]}{'...' if len(idxs) > 12 else ''}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "sections": sections_info,
                "chapters": chapters,
                "headings": headings,
                "captions": captions,
                "images": images,
                "equations": equations,
                "tables": tables_info,
                "mendeley_paragraphs": mendeley_paragraphs,
                "total_csl_citations": total_csl_citations,
                "blocks": all_blocks,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\n[OK] Full inspection map saved to {OUT_JSON}")


if __name__ == "__main__":
    main()
