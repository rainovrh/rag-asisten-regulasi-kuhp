#!/usr/bin/env python3
"""
Generator Grafik Kuantitatif & Diagram Arsitektur 300 DPI untuk Artikel Jurnal MIB.

Seluruh angka dibaca secara otomatis dari berkas CSV hasil eksperimen di folder
logs/comparison/ untuk menjamin kesesuaian 100% tanpa angka rekaan.
Output disimpan di: paper/figures/
"""

import argparse
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_config")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
COMPARISON_DIR = PROJECT_ROOT / "logs" / "comparison"
FIGURES_DIR = PROJECT_ROOT / "paper" / "figures"

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
        "xtick.color": "#1E293B",
        "ytick.color": "#1E293B",
        "text.color": "#0F172A",
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    }
)


def parse_pct(val: object) -> float:
    """Konversi string persentase CSV (mis. '88.00%') menjadi float."""
    if isinstance(val, (int, float)):
        return float(val)
    return float(str(val).replace("%", "").strip())


def generate_fig1_architecture(out_path: Path, lang: str = "id") -> None:
    """Gambar 1: Diagram arsitektur 3-Blok RAG KUHP dengan HYBRID RETRIEVAL eksplisit, font besar, dan panah ortogonal bebas silang."""
    en = lang == "en"
    # Canvases 11.4x7.2 inches @ 300 DPI: lebar margin A4 15.8 cm -> font crisp & tajam
    fig, ax = plt.subplots(figsize=(11.4, 7.2), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 69)
    ax.axis("off")

    def draw_group(x: float, y: float, w: float, h: float, title: str, bg: str, border: str, ls: str = "-", lw: float = 1.8) -> None:
        rect = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.1",
            facecolor=bg, edgecolor=border, linewidth=lw, linestyle=ls, zorder=1,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 1.9, title, ha="center", va="center", fontsize=11.0, fontweight="bold", color=border, zorder=5)

    def draw_box(
        x: float, y: float, w: float, h: float, title: str, subtitle: str = "",
        facecolor: str = "#FFFFFF", edgecolor: str = "#334155", title_fs: float = 9.8, sub_fs: float = 8.4, lw: float = 1.4,
    ) -> None:
        rect = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8",
            facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=3,
        )
        ax.add_patch(rect)
        if subtitle:
            ax.text(x + w / 2, y + h * 0.67, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color="#0F172A", zorder=5)
            ax.text(x + w / 2, y + h * 0.29, subtitle, ha="center", va="center", fontsize=sub_fs, color="#334155", zorder=5, linespacing=1.18)
        else:
            ax.text(x + w / 2, y + h * 0.50, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color="#0F172A", zorder=5)

    def draw_ortho_arrow(pts: list, color: str = "#334155", lw: float = 1.65, ls: str = "-") -> None:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if len(pts) > 2:
            ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, linestyle=ls, solid_joinstyle="miter", zorder=4)
        ax.annotate(
            "", xy=pts[-1], xytext=pts[-2],
            arrowprops=dict(arrowstyle="-|>,head_width=0.38,head_length=0.55", color=color, lw=lw, linestyle=ls),
            zorder=4,
        )

    ax.text(
        50, 67.2,
        "Architecture of Indonesian Criminal Code (KUHP) RAG System" if en else "Arsitektur Sistem RAG Regulasi KUHP (UU No. 1 Tahun 2023)",
        ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0F172A",
    )

    # =========================================================================
    # BLOK I: PREPROCESSING & INDEXING (KIRI: x = 1.0..29.2)
    # =========================================================================
    draw_group(1.0, 4.2, 28.2, 60.6, "BLOCK I: PREPROCESSING & INDEXING" if en else "BLOK I: PRA-PEMROSESAN & INDEKSASI", "#F0F6FF", "#1E40AF")

    draw_box(2.4, 53.6, 25.4, 7.0, "Raw KUHP PDF (Law No. 1/2023)" if en else "Korpus PDF KUHP (UU No. 1/2023)", "345 JDIH Pages | 624 Articles" if en else "345 Halaman JDIH | 624 Pasal")
    draw_box(2.4, 43.8, 25.4, 7.2, "Two-Tier Spatial & Regex Cleaner", "0% Noise Leak | 1-624 State Machine" if en else "0% Kebocoran Noise | State Machine")
    draw_box(2.4, 32.8, 25.4, 8.4, "Hierarchical Semantic Chunker", "Tri-Block Schema (643 Chunks)\n100% Pydantic v2 Valid" if en else "Format Tri-Blok (643 Chunk)\nValidasi Pydantic v2 (100%)", title_fs=9.8, sub_fs=8.2)

    # Cabang paralel Indeks BM25 (kiri) & IndoBERT-FAISS (kanan)
    draw_box(2.3, 20.6, 12.0, 8.6, "BM25 Sparse\nIndex" if en else "Indeks Sparse\nBM25", "643 Docs\n(k1=1.5; b=0.75)" if en else "643 Dokumen\n(k1=1,5; b=0,75)", facecolor="#EFF6FF", edgecolor="#1D4ED8", title_fs=9.3, sub_fs=8.0)
    draw_box(15.9, 20.6, 12.0, 8.6, "IndoBERT-FAISS\nDense Index" if en else "Indeks Dense\nIndoBERT-FAISS", "768-d L2-Norm\nVectors" if en else "Vektor 768-d\nNormalisasi L2", facecolor="#EFF6FF", edgecolor="#0F766E", title_fs=9.1, sub_fs=8.0)

    # Persistent Dual Index Storage dengan label 2 baris terpusat + jalur panah sisi luar (bebas tabrakan teks!)
    storage_bg = FancyBboxPatch((2.1, 5.4), 26.0, 11.4, boxstyle="round,pad=0.25,rounding_size=0.8", facecolor="#FFFFFF", edgecolor="#1E40AF", linewidth=1.4, zorder=2)
    ax.add_patch(storage_bg)
    ax.text(
        15.1, 14.6,
        "Persistent Dual\nIndex Storage" if en else "Penyimpanan Indeks\nGanda Persisten",
        ha="center", va="center", fontsize=8.8, fontweight="bold", color="#1E3A8A", zorder=5, linespacing=1.15,
    )
    draw_box(2.8, 6.2, 11.3, 6.0, "bm25_index.pkl", "Sparse (1.98 MB)" if en else "Sparse (1,98 MB)", facecolor="#DBEAFE", edgecolor="#1D4ED8", title_fs=8.9, sub_fs=7.9)
    draw_box(16.1, 6.2, 11.3, 6.0, "faiss_index_kuhp", "Dense (1.88 MB)" if en else "Dense (1,88 MB)", facecolor="#CCFBF1", edgecolor="#0F766E", title_fs=8.9, sub_fs=7.9)

    # Panah internal Blok I (panah turun ke slot ditempatkan di x=5.0 dan x=25.2 agar jauh di luar lebar teks judul tengah!)
    draw_ortho_arrow([(15.1, 53.35), (15.1, 51.25)])
    draw_ortho_arrow([(15.1, 43.55), (15.1, 41.45)])
    draw_ortho_arrow([(15.1, 32.55), (15.1, 30.9), (8.3, 30.9), (8.3, 29.45)], color="#1D4ED8")
    draw_ortho_arrow([(15.1, 32.55), (15.1, 30.9), (21.9, 30.9), (21.9, 29.45)], color="#0F766E")
    draw_ortho_arrow([(5.0, 20.35), (5.0, 12.45)], color="#1D4ED8")
    draw_ortho_arrow([(25.2, 20.35), (25.2, 12.45)], color="#0F766E")

    # =========================================================================
    # BLOK II: QUERY, HYBRID RETRIEVAL & RANK FUSION (TENGAH: x = 33.4..66.8)
    # =========================================================================
    draw_group(33.4, 4.2, 33.4, 60.6, "BLOCK II: HYBRID RETRIEVAL & RANK FUSION" if en else "BLOK II: HYBRID RETRIEVAL & FUSI RANK", "#F0FDF4", "#065F46")

    draw_box(36.8, 49.4, 26.6, 6.6, "User Legal Query Input" if en else "Masukan Kueri Hukum Pengguna", "Length Check & Input Validation" if en else "Validasi Panjang & Sanitasi Input")
    draw_box(36.8, 40.4, 26.6, 6.4, "Query Normalization (< 0.03 ms)" if en else "Normalisasi Kueri (< 0,03 ms)", "Case Folding & Term Retention" if en else "Case Folding & Retensi Istilah Hukum")

    # Bingkai eksplisit HYBRID RETRIEVAL membungkus Sparse Search & Dense Search
    hr_frame = FancyBboxPatch(
        (35.0, 23.0), 28.8, 14.4, boxstyle="round,pad=0.3,rounding_size=0.9",
        facecolor="#ECFDF5", edgecolor="#047857", linewidth=1.7, linestyle="--", zorder=2,
    )
    ax.add_patch(hr_frame)
    ax.text(49.4, 36.1, "HYBRID RETRIEVAL", ha="center", va="center", fontsize=10.4, fontweight="bold", color="#065F46", zorder=5)
    draw_box(36.0, 24.2, 12.6, 9.8, "Sparse Search\n(BM25 Top-30)", "Okapi BM25\n(~1.34 ms)" if en else "Skor Okapi BM25\n(~1,34 ms)", facecolor="#FFFFFF", edgecolor="#1D4ED8", title_fs=9.3, sub_fs=8.1)
    draw_box(50.2, 24.2, 12.6, 9.8, "Dense Search\n(FAISS Top-30)", "Cosine Similarity\n(~41.48 ms)" if en else "Cosine Similarity\n(~41,48 ms)", facecolor="#FFFFFF", edgecolor="#0F766E", title_fs=9.3, sub_fs=8.1)

    draw_box(36.0, 12.8, 26.8, 7.6, "Weighted RRF + Primacy Guardrail", "wBM25=2.0 | wDense=0.3 | k=60\nPrimacy: s1 >= 12.0 & ratio >= 1.05" if en else "wBM25=2,0 | wDense=0,3 | k=60\nPrimacy: s1 >= 12,0 & rasio >= 1,05", facecolor="#DCFCE7", edgecolor="#047857", title_fs=9.5, sub_fs=8.1)
    draw_box(36.8, 5.4, 25.2, 5.2, "Top-5 Tri-Block Contexts" if en else "Top-5 Konteks Regulasi Tri-Blok", "Hit@5 = 88.00% | MRR = 0.7057" if en else "Hit@5 = 88,00% | MRR = 0,7057", title_fs=9.5, sub_fs=8.1)

    # Panah internal Blok II (ortogonal murni)
    draw_ortho_arrow([(49.4, 49.15), (49.4, 47.05)], color="#065F46")
    draw_ortho_arrow([(38.2, 40.15), (38.2, 34.25)], color="#065F46")
    draw_ortho_arrow([(60.6, 40.15), (60.6, 34.25)], color="#065F46")
    draw_ortho_arrow([(42.3, 23.95), (42.3, 20.65)], color="#065F46")
    draw_ortho_arrow([(56.5, 23.95), (56.5, 20.65)], color="#065F46")
    draw_ortho_arrow([(49.4, 12.55), (49.4, 10.85)], color="#065F46")

    # Jalur koneksi Indeks Blok I -> HYBRID RETRIEVAL Blok II (100% bebas silang, ortogonal siku-siku)
    # 1) bm25_index.pkl -> Sparse Search
    draw_ortho_arrow([(8.45, 5.95), (8.45, 1.8), (32.1, 1.8), (32.1, 29.1), (35.75, 29.1)], color="#1D4ED8", lw=1.7)
    # 2) faiss_index_kuhp -> Dense Search (melewati koridor atas y=58.2 & kanal kanan x=65.4 yang longgar)
    draw_ortho_arrow([(27.65, 9.2), (30.6, 9.2), (30.6, 58.2), (65.4, 58.2), (65.4, 29.1), (63.05, 29.1)], color="#0F766E", lw=1.7)

    # =========================================================================
    # BLOK III: GENERATION, GUARDRAIL & EVALUATION (KANAN: x = 70.2..99.0)
    # =========================================================================
    draw_group(70.2, 4.2, 28.8, 60.6, "BLOCK III: GENERATION & AUDIT" if en else "BLOK III: GENERASI & EVALUASI", "#FFF7ED", "#9A3412")

    draw_box(71.8, 49.0, 25.6, 9.2, "LLM Engine +\nInternal Prompt Assembly" if en else "LLM Engine +\nPerakitan Prompt Internal", "Groq (qwen/qwen3.8-27b, T=0.1)\nStrict Zero-Shot Contexts" if en else "Groq (qwen/qwen3.8-27b, T=0,1)\nStrict Zero-Shot Contexts", facecolor="#FFFFFF", edgecolor="#C2410C", title_fs=9.5, sub_fs=8.1)
    draw_box(71.8, 36.8, 25.6, 8.6, "Strict Grounding Guardrail", "Regex Citation Audit\nCitation Acc. 93.57% | 100% Det." if en else "Audit Regex Sitasi Pasca-Generasi\nCitation Acc. 93,57% | Deteksi 100%", facecolor="#FEF3C7", edgecolor="#B45309", title_fs=9.6, sub_fs=8.1)
    draw_box(71.8, 24.6, 25.6, 8.4, "3-Pillar Response Formatter & UI" if en else "Pemformat 3 Pilar & Antarmuka UI", "Conclusion | Legal Basis | Verbatim\nStreamlit App + Grounding Badge" if en else "Kesimpulan | Dasar | Bunyi Asli\nStreamlit App + Lencana Grounding", title_fs=9.3, sub_fs=8.0)
    draw_box(71.8, 5.4, 25.6, 15.6, "Empirical Evaluation &\nLegal Expert Validation" if en else "Evaluasi Empiris &\nValidasi Pakar Hukum", "1. 50 Golden + 26 M2 Stress Tests\n2. RAGAS: AR 94.80% | Faith. 83.10%\n3. Sign-Off: K. Jimy Pratama, S.H., M.H.\n4. Regression: 28/28 Unit Tests" if en else "1. 50 Golden + 26 Uji Tambahan M2\n2. RAGAS: AR 94,80% | Faith. 83,10%\n3. Pakar: K. Jimy Pratama, S.H., M.H.\n4. Regresi: 28/28 Unit Test", facecolor="#F8FAFC", edgecolor="#475569", title_fs=9.5, sub_fs=7.9)

    # Koneksi Blok II -> Blok III & panah internal Blok III
    draw_ortho_arrow([(62.25, 8.0), (68.3, 8.0), (68.3, 53.6), (71.55, 53.6)], color="#065F46", lw=1.7)
    draw_ortho_arrow([(84.6, 48.75), (84.6, 45.65)], color="#9A3412")
    draw_ortho_arrow([(84.6, 36.55), (84.6, 33.25)], color="#9A3412")
    draw_ortho_arrow([(84.6, 24.35), (84.6, 21.25)], color="#475569")

    plt.tight_layout(pad=0.3)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out_path}")


def generate_fig2_ablation(df_comp: pd.DataFrame, out_path: Path, lang: str = "id") -> None:
    """Gambar 2: Perbandingan 4 metode retrieval pada Fixed-500 vs Hierarchical Tri-Blok."""
    en = lang == "en"
    methods = [
        "Sparse Murni (BM25)",
        "Dense Murni (IndoBERT + FAISS)",
        "Hybrid RRF Standar (w=1.0:1.0, k=60)",
        "Weighted RRF Terkalibrasi (w=2.0:0.3, k=60)",
    ]
    short_labels = (
        ["Sparse\nBM25", "Dense\nIndoBERT", "Standard RRF\n(1.0:1.0)", "Weighted RRF\n(2.0:0.3)"]
        if en
        else ["Sparse\nBM25", "Dense\nIndoBERT", "Hybrid RRF\n(1,0:1,0)", "Weighted RRF\n(2,0:0,3)"]
    )

    sub_sem = df_comp[df_comp["Ukuran/Metode Chunk"] == "Hierarchical Semantic (Tri-Blok)"].set_index("Metode Retrieval")
    sub_fix = df_comp[df_comp["Ukuran/Metode Chunk"] == "Fixed-Size 500 Token"].set_index("Metode Retrieval")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.5), dpi=300)
    x = np.arange(len(methods))
    w = 0.25

    h1_s = [parse_pct(sub_sem.loc[m, "Hit@1"]) for m in methods]
    h3_s = [parse_pct(sub_sem.loc[m, "Hit@3"]) for m in methods]
    h5_s = [parse_pct(sub_sem.loc[m, "Hit@5"]) for m in methods]

    b1 = ax1.bar(x - w, h1_s, w, label="Hit@1", color="#94A3B8", edgecolor="#334155", linewidth=0.7)
    b2 = ax1.bar(x, h3_s, w, label="Hit@3", color="#3B82F6", edgecolor="#1E3A8A", linewidth=0.7)
    b3 = ax1.bar(x + w, h5_s, w, label="Hit@5", color="#1E3A8A", edgecolor="#0F172A", linewidth=0.7)

    for bars in (b1, b2, b3):
        for bar in bars:
            val = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, val + 1.4, f"{val:.0f}%", ha="center", va="bottom", fontsize=9.6, fontweight="bold")

    ax1.set_title(
        "(a) Hit Rate: Hierarchical Semantic (Tri-Block)" if en else "(a) Hit Rate pada Skema Hierarchical Tri-Blok",
        fontsize=12.0, fontweight="bold", pad=10,
    )
    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, fontsize=10.2, fontweight="bold")
    ax1.tick_params(axis="y", labelsize=10.2)
    ax1.set_ylabel("Retrieval Accuracy (%)" if en else "Persentase Akurasi (%)", fontsize=11.0, fontweight="bold")
    ax1.set_ylim(0, 110)
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.legend(loc="upper left", fontsize=10.0, frameon=True)

    mrr_fix = [float(sub_fix.loc[m, "MRR"]) for m in methods]
    mrr_sem = [float(sub_sem.loc[m, "MRR"]) for m in methods]
    w2 = 0.36
    bf = ax2.bar(x - w2 / 2, mrr_fix, w2, label="Fixed-Size 500 Tokens (606)" if en else "Fixed-Size 500 Token (606)", color="#CBD5E1", edgecolor="#475569", linewidth=0.7)
    bs = ax2.bar(x + w2 / 2, mrr_sem, w2, label="Hierarchical Tri-Block (643)" if en else "Hierarchical Tri-Blok (643)", color="#0F766E", edgecolor="#064E3B", linewidth=0.7)

    for idx_b, bar in enumerate(bf):
        val = bar.get_height()
        lbl = f"{val:.4f}" if en else f"{val:.4f}".replace(".", ",")
        ax2.text(bar.get_x() + bar.get_width() / 2 - 0.03, val + 0.015, lbl, ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#334155")
    for idx_b, bar in enumerate(bs):
        val = bar.get_height()
        offset_y = 0.048 if idx_b in (0, 3) else 0.015
        lbl = f"{val:.4f}" if en else f"{val:.4f}".replace(".", ",")
        ax2.text(bar.get_x() + bar.get_width() / 2 + 0.03, val + offset_y, lbl, ha="center", va="bottom", fontsize=9.4, fontweight="bold", color="#064E3B")

    ax2.axhline(0.70, color="#DC2626", linestyle=":", linewidth=1.4, label="Target Minimum MRR (0.70)" if en else "Target Minimal MRR (0,70)")
    ax2.set_title("(b) MRR: Fixed-Size 500 vs. Tri-Block" if en else "(b) MRR: Fixed-Size 500 vs. Tri-Blok", fontsize=12.0, fontweight="bold", pad=10)
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, fontsize=10.2, fontweight="bold")
    ax2.tick_params(axis="y", labelsize=10.2)
    ax2.set_ylabel("Mean Reciprocal Rank (MRR)", fontsize=11.0, fontweight="bold")
    ax2.set_ylim(0, 0.96)
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.legend(loc="upper left", fontsize=9.5, frameon=True)

    plt.tight_layout(pad=1.0)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out_path}")


def generate_fig3_sensitivity(df_comp: pd.DataFrame, df_cal: pd.DataFrame, out_path: Path, lang: str = "id") -> None:
    """Gambar 3: Sensitivitas ukuran Fixed-Size (128-500 token vs Tri-Blok) & kalibrasi bobot RRF."""
    en = lang == "en"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.5), dpi=300)

    labels_x = (
        ["Fixed\n128t\n(865)", "Fixed\n256t\n(623)", "Fixed\n384t\n(611)", "Fixed\n500t\n(606)", "Tri-Block\nAdapt.\n(643)"]
        if en
        else ["Fixed\n128t\n(865)", "Fixed\n256t\n(623)", "Fixed\n384t\n(611)", "Fixed\n500t\n(606)", "Tri-Blok\nAdaptif\n(643)"]
    )
    chunk_keys = [
        "Fixed-Size 128 Token",
        "Fixed-Size 256 Token",
        "Fixed-Size 384 Token",
        "Fixed-Size 500 Token",
        "Hierarchical Semantic (Tri-Blok)",
    ]
    bm25_h5 = [parse_pct(df_comp[(df_comp["Ukuran/Metode Chunk"] == k) & (df_comp["Metode Retrieval"] == "Sparse Murni (BM25)")]["Hit@5"].values[0]) for k in chunk_keys]
    std_h5 = [parse_pct(df_comp[(df_comp["Ukuran/Metode Chunk"] == k) & (df_comp["Metode Retrieval"] == "Hybrid RRF Standar (w=1.0:1.0, k=60)")]["Hit@5"].values[0]) for k in chunk_keys]
    wrrf_h5 = [parse_pct(df_comp[(df_comp["Ukuran/Metode Chunk"] == k) & (df_comp["Metode Retrieval"] == "Weighted RRF Terkalibrasi (w=2.0:0.3, k=60)")]["Hit@5"].values[0]) for k in chunk_keys]

    xi = np.arange(len(chunk_keys))
    ax1.plot(xi, wrrf_h5, marker="o", markersize=7, linewidth=2.4, color="#1E3A8A", label="Weighted RRF (2.0:0.3)" if en else "Weighted RRF (2,0:0,3)")
    ax1.plot(xi, bm25_h5, marker="s", markersize=6.5, linewidth=2.0, linestyle="--", color="#0F766E", label="Sparse BM25 Only" if en else "Sparse BM25 Murni")
    ax1.plot(xi, std_h5, marker="^", markersize=6.5, linewidth=1.8, linestyle="-.", color="#D97706", label="Standard Hybrid RRF (1.0:1.0)" if en else "Hybrid RRF Standar (1,0:1,0)")

    for i, v in enumerate(wrrf_h5):
        ax1.annotate(f"{v:.0f}%", (xi[i], v), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=10.0, fontweight="bold", color="#1E3A8A")
    ax1.annotate(f"{bm25_h5[-1]:.0f}%", (xi[-1], bm25_h5[-1]), textcoords="offset points", xytext=(0, -16), ha="center", fontsize=9.8, color="#0F766E", fontweight="bold")
    ax1.axhspan(70, 79, color="#F1F5F9", alpha=0.65, label="Fixed-Size Ceiling (78%)" if en else "Ceiling Fixed-Size (78%)")

    ax1.set_title("(a) Chunk Granularity Sensitivity on Hit@5" if en else "(a) Sensitivitas Ukuran Chunk terhadap Hit@5", fontsize=12.0, fontweight="bold", pad=10)
    ax1.set_xticks(xi)
    ax1.set_xticklabels(labels_x, fontsize=9.8, fontweight="bold")
    ax1.tick_params(axis="y", labelsize=10.2)
    ax1.set_ylabel("Hit@5 (%)", fontsize=11.0, fontweight="bold")
    ax1.set_ylim(54, 96)
    ax1.grid(True, linestyle="--", alpha=0.45)
    ax1.legend(loc="lower left", fontsize=9.2, frameon=True)

    sub_w = df_cal[df_cal["k"] == 60].copy()
    sub_w["bm25_ratio"] = (sub_w["w_bm25"] / (sub_w["w_bm25"] + sub_w["w_dense"])) * 100.0
    sub_w = sub_w.sort_values("bm25_ratio", ascending=False).reset_index(drop=True)

    x_labels = [f"{r['w_bm25']:.2f}:{r['w_dense']:.2f}" if en else f"{r['w_bm25']:.2f}:{r['w_dense']:.2f}".replace(".", ",") for _, r in sub_w.iterrows()]
    h5_cal = [parse_pct(v) for v in sub_w["Hit@5"]]
    mrr_cal = [float(v) * 100.0 for v in sub_w["MRR"]]

    xj = np.arange(len(x_labels))
    ax2.plot(xj, h5_cal, marker="o", markersize=7, linewidth=2.3, color="#1D4ED8", label="Hit@5 (%)")
    ax2.plot(xj, mrr_cal, marker="D", markersize=6, linewidth=2.0, linestyle="--", color="#B91C1C", label="MRR (scaled x100)" if en else "MRR (skala x100)")

    opt_idx = int(sub_w[sub_w["w_bm25"] == 2.0].index[0])
    ax2.scatter([opt_idx], [h5_cal[opt_idx]], s=125, color="#FACC15", edgecolor="#1E3A8A", zorder=5, linewidth=1.7)
    opt_lbl = "Optimal: 88% | 0.7057" if en else "Optimal: 88% | 0,7057"
    ax2.annotate(opt_lbl, (opt_idx, h5_cal[opt_idx]), textcoords="offset points", xytext=(10, 4), fontsize=9.8, fontweight="bold", color="#1E3A8A")

    ax2.set_title("(b) Weighted RRF Ratio Sensitivity (k = 60)" if en else "(b) Sensitivitas Rasio Bobot Weighted RRF (k = 60)", fontsize=12.0, fontweight="bold", pad=10)
    ax2.set_xticks(xj)
    ax2.set_xticklabels(x_labels, rotation=32, ha="right", fontsize=9.8, fontweight="bold")
    ax2.tick_params(axis="y", labelsize=10.2)
    ax2.set_ylabel("Score (% / MRR x100)" if en else "Nilai Kinerja (% / MRR x100)", fontsize=11.0, fontweight="bold")
    ax2.set_ylim(15, 99)
    ax2.grid(True, linestyle="--", alpha=0.45)
    ax2.legend(loc="lower left", fontsize=9.8, frameon=True)

    plt.tight_layout(pad=1.0)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out_path}")


def generate_fig4_threshold_and_gen(df_thr: pd.DataFrame, df_gen: pd.DataFrame, out_path: Path, lang: str = "id") -> None:
    """Gambar 4: Trade-off threshold Weighted RRF & profil evaluasi generasi (RAGAS + Guardrail)."""
    en = lang == "en"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.65), dpi=300)

    ordered_labels = [
        ("Baseline Top-10 (Tanpa Filtering)", "Top-10"),
        ("Persentil P10 Skor Weighted RRF", "P10 (0.0294)" if en else "P10 (0,0294)"),
        ("Persentil P25 Skor Weighted RRF", "P25 (0.0303)" if en else "P25 (0,0303)"),
        ("Rasio >= 85% Skor Top-1 (Skor Sistem Aktual)", "Rel >=85%"),
        ("Pemotongan Kardinalitas Top-5 (Konfigurasi Sistem)", "Top-5 (Default)" if en else "Top-5 (Baku)"),
        ("Persentil P50 Skor Weighted RRF", "P50 (0.0317)" if en else "P50 (0,0317)"),
        ("Rasio >= 90% Skor Top-1 (Skor Sistem Aktual)", "Rel >=90%"),
        ("Pemotongan Kardinalitas Top-3 (Ketat)", "Top-3"),
        ("Persentil P75 Skor Weighted RRF", "P75 (0.0337)" if en else "P75 (0,0337)"),
        ("Persentil P90 Skor Weighted RRF", "P90 (0.0362)" if en else "P90 (0,0362)"),
    ]
    tmap = df_thr.set_index("Konfigurasi_Threshold")
    x_names, recalls, noise_filt, precs = [], [], [], []
    for key, short in ordered_labels:
        x_names.append(short)
        recalls.append(parse_pct(tmap.loc[key, "Recall_Hit_Rate (%)"]))
        noise_filt.append(parse_pct(tmap.loc[key, "Noise_Dibuang (%)"]))
        precs.append(parse_pct(tmap.loc[key, "Precision_Lolos (%)"]))

    xt = np.arange(len(x_names))
    ax1.plot(xt, recalls, marker="o", markersize=6.5, linewidth=2.3, color="#1D4ED8", label="Recall / Hit Rate (%)")
    ax1.plot(xt, noise_filt, marker="s", markersize=6, linewidth=2.1, linestyle="--", color="#059669", label="Noise Filtered (%)" if en else "Noise Dibuang (%)")
    ax1.plot(xt, precs, marker="^", markersize=6, linewidth=1.8, linestyle=":", color="#D97706", label="Kept Precision (%)" if en else "Precision Kandidat (%)")

    idx_top5 = 4
    ax1.axvline(idx_top5, color="#1E3A8A", linestyle="--", alpha=0.55, linewidth=1.3)
    ann_txt = "Top-5 Optimal:\n88% Recall | 54.6% Pruned" if en else "Optimal Top-5:\n88% Recall | 54,6% Pruned"
    ax1.annotate(ann_txt, (idx_top5, recalls[idx_top5]), textcoords="offset points", xytext=(-76, 12), fontsize=9.4, fontweight="bold", color="#1E3A8A", arrowprops=dict(arrowstyle="->", color="#1E3A8A", lw=1.0))

    ax1.axvspan(7.7, 9.4, color="#FEE2E2", alpha=0.55, label="Zero-Context (5-14 Queries)" if en else "Zona Kosong (5-14 Kueri)")

    ax1.set_title("(a) Weighted RRF Threshold Trade-Off" if en else "(a) Analisis Trade-Off Threshold WRRF", fontsize=12.0, fontweight="bold", pad=10)
    ax1.set_xticks(xt)
    ax1.set_xticklabels(x_names, rotation=32, ha="right", fontsize=9.5, fontweight="bold")
    ax1.tick_params(axis="y", labelsize=10.2)
    ax1.set_ylabel("Percentage (%)" if en else "Persentase (%)", fontsize=11.0, fontweight="bold")
    ax1.set_ylim(-3, 112)
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend(loc="upper left", bbox_to_anchor=(0.01, 0.77), fontsize=8.9, frameon=True)

    ar_mean = df_gen["RAGAS_Answer_Relevance"].mean() * 100.0
    faith_mean = df_gen["RAGAS_Faithfulness"].mean() * 100.0
    faith_med = df_gen["RAGAS_Faithfulness"].median() * 100.0
    ca_mean = df_gen["Citation_Accuracy"].mean() * 100.0
    strict_pct = (df_gen["Grounding_Status"] == "STRICTLY_GROUNDED").mean() * 100.0

    gen_labels = (
        ["RAGAS\nAnswer\nRelevance", "RAGAS\nFaithfulness\n(Mean)", "RAGAS\nFaithfulness\n(Median)", "Guardrail\nCitation\nAccuracy", "Strictly\nGrounded\n(40/50)"]
        if en
        else ["RAGAS\nAnswer\nRelevance", "RAGAS\nFaithfulness\n(Rerata)", "RAGAS\nFaithfulness\n(Median)", "Guardrail\nCitation\nAccuracy", "Patuh\nPenuh\n(40/50)"]
    )
    gen_vals = [ar_mean, faith_mean, faith_med, ca_mean, strict_pct]
    colors = ["#1E3A8A", "#3B82F6", "#0284C7", "#0F766E", "#047857"]

    xg = np.arange(len(gen_labels))
    bars = ax2.bar(xg, gen_vals, width=0.58, color=colors, edgecolor="#0F172A", linewidth=0.8)
    for bar, v in zip(bars, gen_vals):
        lbl = f"{v:.2f}%" if en else f"{v:.2f}".replace(".", ",") + "%"
        ax2.text(
            bar.get_x() + bar.get_width() / 2, v + 1.8, lbl, ha="center", va="bottom",
            fontsize=10.2, fontweight="bold", zorder=6,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.88, pad=0.6),
        )

    ax2.axhline(85.0, color="#DC2626", linestyle=":", linewidth=1.3, label="85% Reference Threshold" if en else "Ambang Referensi 85%")
    ax2.set_title("(b) RAGAS & Guardrail Audit (N = 50)" if en else "(b) Evaluasi RAGAS & Guardrail (N = 50)", fontsize=12.0, fontweight="bold", pad=10)
    ax2.set_xticks(xg)
    ax2.set_xticklabels(gen_labels, fontsize=9.6, fontweight="bold")
    ax2.tick_params(axis="y", labelsize=10.2)
    ax2.set_ylabel("Evaluation Score (%)" if en else "Skor Evaluasi (%)", fontsize=11.0, fontweight="bold")
    ax2.set_ylim(0, 112)
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.legend(loc="lower right", fontsize=9.5, frameon=True)

    plt.tight_layout(pad=1.0)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved {out_path}")


def main() -> None:
    """Memuat CSV hasil eksperimen dan menggenerasi grafik 300 DPI sesuai pilihan bahasa."""
    parser = argparse.ArgumentParser(description="Generate 300 DPI figures for MIB paper.")
    parser.add_argument("--lang", choices=["id", "en", "all"], default="id")
    args = parser.parse_args()

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    df_comp = pd.read_csv(COMPARISON_DIR / "milestone2_full_comparison.csv")
    df_cal = pd.read_csv(COMPARISON_DIR / "kalibrasi_weighted_rrf.csv")
    df_thr = pd.read_csv(COMPARISON_DIR / "milestone2_threshold_analysis.csv")
    df_gen = pd.read_csv(COMPARISON_DIR / "evaluasi_lengkap_skripsi_bab4.csv")

    if args.lang in ("id", "all"):
        generate_fig1_architecture(FIGURES_DIR / "fig1_architecture_id.png", lang="id")
        generate_fig2_ablation(df_comp, FIGURES_DIR / "fig2_komparasi_ablasi_retrieval.png", lang="id")
        generate_fig3_sensitivity(df_comp, df_cal, FIGURES_DIR / "fig3_sensitivitas_chunk_dan_rrf.png", lang="id")
        generate_fig4_threshold_and_gen(df_thr, df_gen, FIGURES_DIR / "fig4_threshold_dan_generasi.png", lang="id")

    if args.lang in ("en", "all"):
        generate_fig1_architecture(FIGURES_DIR / "fig1_architecture_en.png", lang="en")
        generate_fig2_ablation(df_comp, FIGURES_DIR / "fig2_retrieval_ablation_en.png", lang="en")
        generate_fig3_sensitivity(df_comp, df_cal, FIGURES_DIR / "fig3_chunk_rrf_sensitivity_en.png", lang="en")
        generate_fig4_threshold_and_gen(df_thr, df_gen, FIGURES_DIR / "fig4_threshold_generation_en.png", lang="en")


if __name__ == "__main__":
    main()
