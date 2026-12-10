#!/usr/bin/env python3
"""
Generator Gambar 4.5: Arsitektur Implementasi Sistem RAG KUHP (5 Blok Pemrosesan Terkalibrasi).

Desain standar editorial skripsi/jurnal (300 DPI, latar putih bersih):
- 5 Blok terstruktur: Blok 1 & 3 (kiri), Blok 2 & 4 (kanan), Blok 5 (bawah lebar penuh).
- Bingkai putus-putus eksplisit HYBRID RETRIEVAL membungkus Sparse Search & Dense Search.
- Koridor panah ortogonal (siku-siku) terpisah antara Load BM25 dan Load FAISS (0% tabrakan/silang).
- Tipografi sans-serif besar, kontras tinggi, bebas jargon kode mentah, dan seluruh teks muat lega.
"""

import os
import shutil
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_config")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DOCS_PNG = PROJECT_ROOT / "docs" / "figures" / "gambar_4_5_arsitektur_5_blok_final.png"
OUT_PAPER_PNG = PROJECT_ROOT / "paper" / "figures" / "gambar_4_5_arsitektur_5_blok_final.png"

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Liberation Sans"],
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    }
)


def main() -> None:
    """Bangun dan ekspor diagram Gambar 4.5 beresolusi 300 DPI dengan koridor bebas tabrakan."""
    # Kanvas lega 14,0 x 18,4 inci -> rasio ideal A4 Portrait dengan font 9-16 pt super tajam & lega
    fig, ax = plt.subplots(figsize=(14.0, 18.4), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 140)
    ax.axis("off")

    BLK_PAD = 0.35
    BOX_PAD = 0.25

    def draw_block(
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        bg: str,
        border: str,
        title_align: str = "center",
        title_fs: float = 12.2,
        title_y_offset: float = 2.2,
        title_x_pad: float = 1.4,
    ) -> None:
        rect = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle=f"round,pad={BLK_PAD},rounding_size=1.2",
            facecolor=bg,
            edgecolor=border,
            linewidth=2.1,
            zorder=1,
        )
        ax.add_patch(rect)
        if title_align == "left":
            ax.text(
                x + title_x_pad,
                y + h - title_y_offset,
                title,
                ha="left",
                va="center",
                fontsize=title_fs,
                fontweight="bold",
                color=border,
                linespacing=1.18,
                zorder=5,
            )
        else:
            ax.text(
                x + w / 2,
                y + h - title_y_offset,
                title,
                ha="center",
                va="center",
                fontsize=title_fs,
                fontweight="bold",
                color=border,
                linespacing=1.18,
                zorder=5,
            )

    def draw_box(
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        subtitle: str = "",
        fc: str = "#FFFFFF",
        ec: str = "#334155",
        lw: float = 1.6,
        title_fs: float = 10.9,
        sub_fs: float = 9.2,
        title_ratio: float = 0.67,
        sub_ratio: float = 0.28,
        title_c: str = "#0F172A",
        sub_c: str = "#2D3748",
    ) -> None:
        rect = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle=f"round,pad={BOX_PAD},rounding_size=0.85",
            facecolor=fc,
            edgecolor=ec,
            linewidth=lw,
            zorder=3,
        )
        ax.add_patch(rect)
        if subtitle:
            ax.text(
                x + w / 2,
                y + h * title_ratio,
                title,
                ha="center",
                va="center",
                fontsize=title_fs,
                fontweight="bold",
                color=title_c,
                linespacing=1.16,
                zorder=5,
            )
            ax.text(
                x + w / 2,
                y + h * sub_ratio,
                subtitle,
                ha="center",
                va="center",
                fontsize=sub_fs,
                color=sub_c,
                linespacing=1.22,
                zorder=5,
            )
        else:
            ax.text(
                x + w / 2,
                y + h * 0.50,
                title,
                ha="center",
                va="center",
                fontsize=title_fs,
                fontweight="bold",
                color=title_c,
                linespacing=1.16,
                zorder=5,
            )

    def draw_ortho_arrow(pts: list, color: str = "#334155", lw: float = 2.0, ls: str = "-") -> None:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if len(pts) > 2:
            ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, linestyle=ls, solid_joinstyle="miter", zorder=4)
        ax.annotate(
            "",
            xy=pts[-1],
            xytext=pts[-2],
            arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.65", color=color, lw=lw, linestyle=ls),
            zorder=4,
        )

    # =========================================================================
    # JUDUL UTAMA
    # =========================================================================
    ax.text(
        50.0,
        137.4,
        "Arsitektur Implementasi Sistem RAG KUHP (5 Blok Pemrosesan Terkalibrasi)",
        ha="center",
        va="center",
        fontsize=15.8,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        50.0,
        134.5,
        "Pipeline Produksi & Evaluasi (Skenario D: Tri-Blok + Weighted RRF 2,00:0,30 + qwen/qwen3.8-27b + Strict Grounding)",
        ha="center",
        va="center",
        fontsize=10.3,
        color="#2D3748",
    )

    # =========================================================================
    # BLOK 1: KNOWLEDGE BASE & PREPROCESSING (Kiri Atas: x=1.5..42.5, y=79.5..128.4)
    # Center X kiri = 22.0
    # =========================================================================
    draw_block(
        1.5,
        79.5,
        41.0,
        48.9,
        "BLOK 1: KNOWLEDGE BASE & PREPROCESSING",
        bg="#F0F6FF",
        border="#1E40AF",
        title_align="center",
        title_fs=11.5,
        title_y_offset=2.1,
    )
    draw_box(
        2.8,
        115.4,
        38.4,
        8.6,
        "Naskah PDF Resmi JDIH UU No. 1/2023",
        "345 Halaman | 624 Pasal Batang Tubuh + Penjelasan",
        ec="#1D4ED8",
        title_fs=10.6,
        sub_fs=8.9,
    )
    draw_box(
        2.8,
        104.0,
        38.4,
        8.6,
        "Two-Tier Spatial & Regex Cleaner",
        "Filtering Bounding-Box + State Machine 1\u2192624 | 0% Noise",
        ec="#1D4ED8",
        title_fs=10.6,
        sub_fs=8.8,
    )
    draw_box(
        2.8,
        92.6,
        38.4,
        8.6,
        "Hierarchical Semantic Chunker",
        "Format Tri-Blok | Dynamic Ayat Slicing Pasal 622 \u2192 19 Chunk",
        ec="#1D4ED8",
        title_fs=10.6,
        sub_fs=8.8,
    )
    draw_box(
        2.8,
        81.2,
        38.4,
        8.6,
        "Metadata Enrichment & Validasi Pydantic v2",
        "643/643 Chunk Valid: 1 Konsiderans + 623 Pasal + 19 Ayat",
        ec="#1D4ED8",
        title_fs=10.3,
        sub_fs=8.8,
    )
    draw_ortho_arrow([(22.0, 115.15), (22.0, 112.85)], color="#1D4ED8")
    draw_ortho_arrow([(22.0, 103.75), (22.0, 101.45)], color="#1D4ED8")
    draw_ortho_arrow([(22.0, 92.35), (22.0, 90.05)], color="#1D4ED8")

    # =========================================================================
    # BLOK 3: DUAL INDEXING & STORAGE (Offline) (Kiri Bawah: x=1.5..42.5, y=29.6..74.2)
    # Judul 3 baris rata kiri di x=2.5 (muat hingga ~x=17.5), meninggalkan panah tengah x=22.0 100% bebas!
    # =========================================================================
    draw_block(
        1.5,
        29.6,
        41.0,
        44.6,
        "BLOK 3:\nDUAL INDEXING &\nSTORAGE (Offline)",
        bg="#F0FDFA",
        border="#0F766E",
        title_align="left",
        title_fs=11.4,
        title_y_offset=3.7,
        title_x_pad=1.2,
    )
    # 1 panah lurus dari kotak terakhir Blok 1 (y=80.95) -> T-junction horizontal di y=66.4
    ax.plot([22.0, 22.0], [80.95, 66.4], color="#0F766E", lw=2.0, solid_joinstyle="miter", zorder=4)
    draw_ortho_arrow([(22.0, 66.4), (11.8, 66.4), (11.8, 63.35)], color="#1D4ED8", lw=1.9)
    draw_ortho_arrow([(22.0, 66.4), (32.2, 66.4), (32.2, 63.35)], color="#0F766E", lw=1.9)

    # Kolom Kiri Blok 3 (x=2.6..21.0, w=18.4, center=11.8)
    draw_box(
        2.6,
        52.4,
        18.4,
        10.7,
        "Indeks Sparse\nBM25 Okapi",
        "643 Dok | k1=1,5; b=0,75\nTanpa Stemming | 0,11 s",
        ec="#1D4ED8",
        title_fs=10.6,
        sub_fs=9.0,
        title_ratio=0.71,
        sub_ratio=0.26,
    )
    draw_box(
        2.6,
        31.2,
        18.4,
        8.6,
        "bm25_index.pkl",
        "Indeks Sparse | 1,98 MB",
        fc="#DBEAFE",
        ec="#1D4ED8",
        lw=1.7,
        title_fs=10.8,
        sub_fs=9.1,
    )
    draw_ortho_arrow([(11.8, 52.15), (11.8, 40.05)], color="#1D4ED8", lw=1.9)

    # Kolom Kanan Blok 3 (x=23.0..41.4, w=18.4, center=32.2)
    draw_box(
        23.0,
        52.4,
        18.4,
        10.7,
        "Embedding IndoBERT",
        "indobert-base-p1 | 768-d\nNorma L2 = 1,0",
        ec="#0F766E",
        title_fs=10.6,
        sub_fs=9.0,
        title_ratio=0.69,
        sub_ratio=0.27,
    )
    draw_box(
        23.0,
        41.8,
        18.4,
        8.4,
        "FAISS IndexFlatL2",
        "643 Vektor\nEkuivalen Cosine Sim.",
        ec="#0F766E",
        title_fs=10.6,
        sub_fs=9.0,
        title_ratio=0.69,
        sub_ratio=0.26,
    )
    draw_box(
        23.0,
        31.2,
        18.4,
        8.6,
        "faiss_index_kuhp/",
        "Indeks Dense | 1,88 MB",
        fc="#CCFBF1",
        ec="#0F766E",
        lw=1.7,
        title_fs=10.8,
        sub_fs=9.1,
    )
    draw_ortho_arrow([(32.2, 52.15), (32.2, 50.45)], color="#0F766E", lw=1.9)
    draw_ortho_arrow([(32.2, 41.55), (32.2, 40.05)], color="#0F766E", lw=1.9)

    # =========================================================================
    # BLOK 2: QUERY & HYBRID RETRIEVAL (Online) (Kanan Atas: x=54.6..96.4, y=67.0..128.4)
    # Center X kanan = 75.5
    # =========================================================================
    draw_block(
        54.6,
        67.0,
        41.8,
        61.4,
        "BLOK 2: QUERY & HYBRID RETRIEVAL (Online)",
        bg="#F0FDF4",
        border="#047857",
        title_align="center",
        title_fs=11.6,
        title_y_offset=2.1,
    )
    draw_box(
        56.2,
        115.6,
        38.6,
        8.2,
        "Masukan Kueri Hukum & Validasi Input",
        "Sanitasi Input, Cek Kosong/XSS & Batas \u2264 500 Kata",
        ec="#047857",
        title_fs=10.6,
        sub_fs=9.0,
    )
    draw_box(
        56.2,
        105.0,
        38.6,
        8.2,
        "Legal Query Normalization (~0,036 ms)",
        "Case Folding, 12 Singkatan & Retensi Kata Kunci 100%",
        ec="#047857",
        title_fs=10.6,
        sub_fs=9.0,
    )

    # Bingkai eksplisit HYBRID RETRIEVAL (x=55.8..95.2, y=87.4..102.4)
    hr_frame = FancyBboxPatch(
        (55.8, 87.4),
        39.4,
        15.0,
        boxstyle="round,pad=0.25,rounding_size=1.0",
        facecolor="#ECFDF5",
        edgecolor="#047857",
        linewidth=2.1,
        linestyle="--",
        zorder=2,
    )
    ax.add_patch(hr_frame)
    ax.text(
        75.5,
        100.8,
        "HYBRID RETRIEVAL",
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color="#065F46",
        bbox=dict(boxstyle="round,pad=0.18", fc="#ECFDF5", ec="none"),
        zorder=5,
    )
    draw_box(
        56.8,
        88.6,
        17.6,
        10.0,
        "Sparse Search\n(BM25 Top-30)",
        "Skor Okapi BM25\n(~1,34\u20131,75 ms)",
        fc="#FFFFFF",
        ec="#1D4ED8",
        lw=1.7,
        title_fs=10.6,
        sub_fs=9.0,
        title_ratio=0.68,
        sub_ratio=0.25,
    )
    draw_box(
        76.6,
        88.6,
        17.6,
        10.0,
        "Dense Search\n(FAISS Top-30)",
        "IndoBERT Cosine Sim.\n(~41,48\u201346,26 ms)",
        fc="#FFFFFF",
        ec="#0F766E",
        lw=1.7,
        title_fs=10.6,
        sub_fs=9.0,
        title_ratio=0.68,
        sub_ratio=0.25,
    )

    draw_box(
        56.2,
        76.4,
        38.6,
        9.0,
        "Weighted RRF + Lexical Primacy Guardrail",
        "wBM25=2,00; wDense=0,30; k=60\nPrimacy: s1 \u2265 12,0 & rasio \u2265 1,05",
        fc="#DCFCE7",
        ec="#047857",
        lw=1.7,
        title_fs=10.5,
        sub_fs=9.0,
        title_ratio=0.71,
        sub_ratio=0.28,
    )
    draw_box(
        57.4,
        68.2,
        36.2,
        6.2,
        "Top-5 Konteks Regulasi Tri-Blok",
        "Hit@5 = 88,00% | MRR = 0,7057",
        fc="#FFFFFF",
        ec="#065F46",
        lw=1.7,
        title_fs=10.6,
        sub_fs=9.1,
    )

    # Panah internal Blok 2 (x=65.6 dan x=85.4 jauh di luar label tengah HYBRID RETRIEVAL!)
    draw_ortho_arrow([(75.5, 115.35), (75.5, 113.45)], color="#047857")
    draw_ortho_arrow([(65.6, 104.75), (65.6, 98.85)], color="#047857")
    draw_ortho_arrow([(85.4, 104.75), (85.4, 98.85)], color="#047857")
    draw_ortho_arrow([(65.6, 88.35), (65.6, 85.65)], color="#047857")
    draw_ortho_arrow([(85.4, 88.35), (85.4, 85.65)], color="#047857")
    draw_ortho_arrow([(75.5, 76.15), (75.5, 74.65)], color="#047857")

    # =========================================================================
    # BLOK 4: GENERASI LLM & AUDIT GUARDRAIL (Online) (Kanan Bawah: x=54.6..96.4, y=29.6..63.2)
    # Judul 3 baris rata kiri (x=55.8..~70.2) agar panah tengah x=75.5 tetap 100% bebas!
    # =========================================================================
    draw_block(
        54.6,
        29.6,
        41.8,
        33.6,
        "BLOK 4: GENERASI LLM\n& AUDIT GUARDRAIL\n(Online)",
        bg="#FFF7ED",
        border="#C2410C",
        title_align="left",
        title_fs=10.6,
        title_y_offset=3.4,
        title_x_pad=1.2,
    )
    draw_box(
        56.2,
        47.8,
        38.6,
        9.4,
        "Groq API LLM Engine +\nPerakitan Prompt Internal",
        "qwen/qwen3.8-27b; T=0,1; max_tokens=1024 | Strict Zero-Shot",
        fc="#FFFFFF",
        ec="#EA580C",
        lw=1.7,
        title_fs=10.6,
        sub_fs=8.9,
        title_ratio=0.69,
        sub_ratio=0.24,
    )
    draw_box(
        56.2,
        38.6,
        38.6,
        7.4,
        "Strict Grounding Guardrail (Audit Sitasi Regex)",
        "Citation Acc. 93,57% | 40/50 Patuh | Deteksi 100%",
        fc="#FEF3C7",
        ec="#B45309",
        lw=1.7,
        title_fs=10.4,
        sub_fs=8.9,
    )
    draw_box(
        56.2,
        30.6,
        38.6,
        6.2,
        "Pemformat Jawaban 3 Pilar Terverifikasi",
        "Kesimpulan Hukum | Dasar Hukum & Penalaran | Bunyi Pasal Asli",
        fc="#FFFFFF",
        ec="#C2410C",
        lw=1.6,
        title_fs=10.5,
        sub_fs=8.8,
    )
    # Panah tengah lurus Blok 2 -> Blok 4 (x=75.5 bebas teks judul) + internal Blok 4
    draw_ortho_arrow([(75.5, 67.95), (75.5, 57.45)], color="#C2410C", lw=2.0)
    draw_ortho_arrow([(75.5, 47.55), (75.5, 46.25)], color="#C2410C")
    draw_ortho_arrow([(75.5, 38.35), (75.5, 37.05)], color="#C2410C")

    # =========================================================================
    # BLOK 5: ANTARMUKA PENGGUNA, EVALUASI EMPIRIS & VALIDASI PAKAR (Bawah: x=1.5..96.4, y=1.8..22.8)
    # =========================================================================
    draw_block(
        1.5,
        1.8,
        94.9,
        21.0,
        "BLOK 5: ANTARMUKA PENGGUNA, EVALUASI EMPIRIS & VALIDASI PAKAR",
        bg="#F8FAFC",
        border="#334155",
        title_align="center",
        title_fs=12.2,
        title_y_offset=2.1,
    )
    draw_box(
        3.0,
        3.6,
        41.4,
        14.8,
        "Aplikasi Web Interaktif Streamlit",
        "Single-Page UI, Sidebar Parameter & Disclaimer,\nLencana Grounding, Panel Expander Pasal Asli",
        fc="#FFFFFF",
        ec="#475569",
        lw=1.6,
        title_fs=11.1,
        sub_fs=9.3,
        title_ratio=0.68,
        sub_ratio=0.30,
    )
    draw_box(
        46.6,
        3.6,
        48.2,
        14.8,
        "Evaluasi Multi-Lapis & Validasi Pakar Hukum",
        "1. 50 Golden + 26 Uji M2  |  2. RAGAS: AR 94,80%, Faith. 83,10%\n3. Validasi: Kristianus Jimy Pratama, S.H., M.H.  |  4. 28/28 Unit Test",
        fc="#FFFFFF",
        ec="#475569",
        lw=1.6,
        title_fs=11.1,
        sub_fs=9.2,
        title_ratio=0.68,
        sub_ratio=0.30,
    )

    # =========================================================================
    # PANAH LINTAS BLOK (100% BEBAS PERSILANGAN & TABRAKAN TEKS/BINGKAI)
    # =========================================================================
    # Koridor tengah x=42.85 .. x=54.25 (lebar 11,4 unit) dibagi dua lajur bersih:
    # - Lajur Kiri (FAISS) = x=45.6 (pill x=43.8..47.4)
    # - Lajur Kanan (BM25) = x=51.4 (pill x=49.5..53.3)
    draw_ortho_arrow(
        [(16.2, 30.95), (16.2, 26.2), (51.4, 26.2), (51.4, 93.6), (56.55, 93.6)],
        color="#1D4ED8",
        lw=2.0,
    )
    ax.text(
        51.4,
        45.0,
        "Load\nBM25",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        color="#1D4ED8",
        bbox=dict(boxstyle="round,pad=0.25", fc="#FFFFFF", ec="#93C5FD", lw=1.2),
        zorder=6,
    )

    draw_ortho_arrow(
        [(41.65, 35.5), (45.6, 35.5), (45.6, 130.7), (98.3, 130.7), (98.3, 93.6), (94.45, 93.6)],
        color="#0F766E",
        lw=2.0,
    )
    ax.text(
        45.6,
        60.5,
        "Load\nFAISS",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        color="#0F766E",
        bbox=dict(boxstyle="round,pad=0.25", fc="#FFFFFF", ec="#5EEAD4", lw=1.2),
        zorder=6,
    )

    # Blok 3 -> Blok 5 (panah pendek lurus ke bawah di x=8.4, jauh kiri judul terpusat Blok 5)
    draw_ortho_arrow([(8.4, 30.95), (8.4, 18.65)], color="#334155", lw=1.9)

    # Blok 4 -> Blok 5 (panah lurus ke bawah di x=82.8, jauh kanan judul terpusat Blok 5)
    draw_ortho_arrow([(82.8, 30.35), (82.8, 23.15)], color="#C2410C", lw=2.0)

    OUT_DOCS_PNG.parent.mkdir(parents=True, exist_ok=True)
    OUT_PAPER_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DOCS_PNG, dpi=300, bbox_inches="tight", pad_inches=0.14, facecolor="white")
    plt.close(fig)
    shutil.copy2(OUT_DOCS_PNG, OUT_PAPER_PNG)
    print(f"[OK] Saved 300 DPI: {OUT_DOCS_PNG}")
    print(f"[OK] Copied 300 DPI: {OUT_PAPER_PNG}")


if __name__ == "__main__":
    main()
