#!/usr/bin/env python3
"""Generate clean 300 DPI Portrait 5-Block Implementation Architecture Diagram (Gambar 4.5)."""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_PATH = Path(__file__).resolve().parent.parent / "paper" / "figures" / "fig_4_5_arsitektur_implementasi_ta.png"


def _box(ax, x, y, w, h, title, subtitle="", fc="#FFFFFF", ec="#1E293B", lw=1.2, title_c="#0F172A", sub_c="#475569", tf=8.5, sf=7.0):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.14", fc=fc, ec=ec, linewidth=lw, zorder=3)
    ax.add_patch(p)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=tf, fontweight="bold", color=title_c, family="DejaVu Sans", zorder=4)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=sf, color=sub_c, family="DejaVu Sans", zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=tf, fontweight="bold", color=title_c, family="DejaVu Sans", zorder=4)


def _arrow(ax, x1, y1, x2, y2, color="#334155", rad=0.0, ls="-", lw=1.2):
    arr = FancyArrowPatch((x1, y1), (x2, y2), connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>,head_length=4.5,head_width=2.8", color=color, linewidth=lw, linestyle=ls, zorder=2)
    ax.add_patch(arr)


def main() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 13.5), dpi=300)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 13.5)
    ax.axis("off")

    ax.text(5.25, 13.15, "Arsitektur Implementasi Sistem RAG KUHP (5 Blok Pemrosesan Terkalibrasi)", ha="center", va="center", fontsize=11.5, fontweight="bold", color="#0F172A", family="DejaVu Sans")
    ax.text(5.25, 12.82, "Pipeline Produksi & Evaluasi (Skenario D: Tri-Blok + Weighted RRF 2,00:0,30 + qwen/qwen3.8-27b + Strict Grounding)", ha="center", va="center", fontsize=8.0, color="#475569", family="DejaVu Sans")

    # BLOK 1: Knowledge Base & Preprocessing (top-left)
    ax.add_patch(FancyBboxPatch((0.35, 7.60), 4.45, 4.90, boxstyle="round,pad=0.08,rounding_size=0.18", fc="#EFF6FF", ec="#1D4ED8", lw=1.5, zorder=1))
    ax.text(2.575, 12.23, "BLOK 1: KNOWLEDGE BASE & PREPROCESSING", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#1E3A8A")
    _box(ax, 0.65, 11.15, 3.85, 0.78, "Naskah PDF Resmi JDIH UU No. 1/2023", "345 Halaman | 624 Pasal Batang Tubuh + Penjelasan")
    _box(ax, 0.65, 10.05, 3.85, 0.80, "Two-Tier Spatial & Regex Cleaner", "Filtering Bounding Box + State Machine 1→624 (0% Noise)")
    _box(ax, 0.65, 8.95, 3.85, 0.80, "Hierarchical Semantic Chunker", "Format Tri-Blok | Dynamic Ayat Slicing P.622 → 19 Chunk")
    _box(ax, 0.65, 7.85, 3.85, 0.80, "Metadata Enrichment & Pydantic v2", "643/643 Chunk Valid (Konsiderans + 623 Pasal + 19 Ayat)")
    _arrow(ax, 2.575, 11.15, 2.575, 10.85, "#1D4ED8")
    _arrow(ax, 2.575, 10.05, 2.575, 9.75, "#1D4ED8")
    _arrow(ax, 2.575, 8.95, 2.575, 8.65, "#1D4ED8")

    # BLOK 3: Dual Indexing & Storage (bottom-left)
    ax.add_patch(FancyBboxPatch((0.35, 3.30), 4.45, 3.85, boxstyle="round,pad=0.08,rounding_size=0.18", fc="#F0FDFA", ec="#0F766E", lw=1.5, zorder=1))
    ax.text(2.575, 6.88, "BLOK 3: DUAL INDEXING & STORAGE (Offline)", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#115E59")
    _box(ax, 0.58, 5.55, 1.88, 0.98, "Indeks BM25 Okapi", "643 Dok (k1=1,5; b=0,75)\nTanpa Stemming (0,11 s)", fc="#FFFFFF", ec="#0D9488", tf=7.9, sf=6.4)
    _box(ax, 2.68, 5.55, 1.88, 0.98, "Embedding IndoBERT", "indobert-base-p1 (768-d)\nNorma L2 (||v||2 = 1,0)", fc="#FFFFFF", ec="#0D9488", tf=7.9, sf=6.4)
    _box(ax, 2.68, 4.30, 1.88, 0.92, "FAISS IndexFlatL2", "643 Vektor (1,88 MB)\nEkuivalen Cosine Sim.", fc="#FFFFFF", ec="#0D9488", tf=7.9, sf=6.4)
    _box(ax, 0.58, 3.52, 3.98, 0.56, "bm25_index.pkl (1,98 MB) & faiss_index_kuhp/", "", fc="#CCFBF1", ec="#0F766E", tf=6.9)
    _arrow(ax, 1.65, 7.85, 1.52, 6.53, "#0F766E")
    _arrow(ax, 3.45, 7.85, 3.62, 6.53, "#0F766E")
    _arrow(ax, 3.62, 5.55, 3.62, 5.22, "#0F766E")
    _arrow(ax, 1.52, 5.55, 1.52, 4.08, "#0F766E")
    _arrow(ax, 3.62, 4.30, 3.62, 4.08, "#0F766E")

    # BLOK 2: Query Processing & Hybrid Weighted RRF (top-right)
    ax.add_patch(FancyBboxPatch((5.35, 7.35), 4.80, 5.15, boxstyle="round,pad=0.08,rounding_size=0.18", fc="#ECFDF5", ec="#047857", lw=1.5, zorder=1))
    ax.text(7.75, 12.23, "BLOK 2: QUERY & HYBRID RETRIEVAL (Online)", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#065F46")
    _box(ax, 5.65, 11.15, 4.20, 0.78, "Masukan Kueri Hukum & Validasi Input", "UserQueryValidator (Tolak Kosong / XSS / >500 Kata)")
    _box(ax, 5.65, 10.10, 4.20, 0.78, "Legal Query Normalization (~0,036 ms)", "Case Folding + 12 Singkatan + Retensi Kata Kunci 100%")
    _box(ax, 5.58, 8.95, 2.02, 0.86, "BM25 Top-30", "Skor Okapi (~1,75 ms)", fc="#D1FAE5", ec="#047857", tf=7.9, sf=6.6)
    _box(ax, 7.88, 8.95, 2.02, 0.86, "FAISS Dense Top-30", "Cosine Sim. (~46,26 ms)", fc="#D1FAE5", ec="#047857", tf=7.9, sf=6.6)
    _box(ax, 5.58, 7.62, 4.32, 1.00, "Weighted RRF + Lexical Primacy Guardrail", "w_BM25=2,00 : w_Dense=0,30 | k=60 | Primacy (s1>=12,0; >=1,05)\nTop-5 Konteks Tri-Blok (Hit@5=88,00% | MRR=0,7057)", fc="#A7F3D0", ec="#065F46", lw=1.4, tf=8.0, sf=6.6)
    _arrow(ax, 7.75, 11.15, 7.75, 10.88, "#047857")
    _arrow(ax, 7.75, 10.10, 6.59, 9.81, "#047857")
    _arrow(ax, 7.75, 10.10, 8.89, 9.81, "#047857")
    _arrow(ax, 6.59, 8.95, 6.95, 8.62, "#047857")
    _arrow(ax, 8.89, 8.95, 8.50, 8.62, "#047857")

    # Orthogonal clean channel routing from Blok 3 to Blok 2 without crossing Blok 4
    ax.plot([4.56, 5.05, 5.05, 5.58], [3.80, 3.80, 9.38, 9.38], color="#0F766E", ls="--", lw=1.3, zorder=2)
    _arrow(ax, 5.05, 9.38, 5.58, 9.38, "#0F766E", ls="--", lw=1.3)
    ax.text(5.05, 7.20, "Indeks\nPersisten\n(4 MB)", ha="center", va="center", fontsize=6.4, color="#0F766E", fontweight="bold", bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#99F6E4"), zorder=5)

    # BLOK 4: LLM Engine (Internal Prompt Assembly) & Guardrail (middle-right)
    ax.add_patch(FancyBboxPatch((5.35, 3.30), 4.80, 3.70, boxstyle="round,pad=0.08,rounding_size=0.18", fc="#FFF7ED", ec="#C2410C", lw=1.5, zorder=1))
    ax.text(7.75, 6.73, "BLOK 4: GENERASI LLM & AUDIT GUARDRAIL (Online)", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#9A3412")
    _box(ax, 5.58, 5.42, 4.32, 1.02, "Groq API LLM Engine + Perakitan Prompt Internal", "Model: qwen/qwen3.8-27b (T=0,1; max_tokens=1024)\nInternal Zero-Shot Prompt (~5.907 char) | Latensi ~1,77-1,79 dtk", fc="#FFFFFF", ec="#EA580C", lw=1.3, tf=7.9, sf=6.5)
    _box(ax, 5.58, 4.35, 4.32, 0.84, "Strict Grounding Guardrail (Audit Sitasi Regex)", "Citation Acc. = 93,57% | 40/50 STRICTLY_GROUNDED | Deteksi 100%", fc="#FEF3C7", ec="#D97706", lw=1.3, tf=7.9, sf=6.5)
    _box(ax, 5.58, 3.48, 4.32, 0.68, "LegalResponseFormatter (3 Pilar Terverifikasi)", "KESIMPULAN HUKUM | DASAR HUKUM & PENALARAN | BUNYI PASAL ASLI", fc="#FFFFFF", ec="#C2410C", tf=7.7, sf=6.3)
    _arrow(ax, 7.75, 7.62, 7.75, 6.44, "#C2410C", lw=1.4)
    _arrow(ax, 7.75, 5.42, 7.75, 5.19, "#C2410C")
    _arrow(ax, 7.75, 4.35, 7.75, 4.16, "#C2410C")

    # BLOK 5: Application UI & Multi-Layer Evaluation (bottom full width)
    ax.add_patch(FancyBboxPatch((0.35, 0.35), 9.80, 2.55, boxstyle="round,pad=0.08,rounding_size=0.18", fc="#F8FAFC", ec="#334155", lw=1.5, zorder=1))
    ax.text(5.25, 2.65, "BLOK 5: ANTARMUKA PENGGUNA, EVALUASI EMPIRIS & VALIDASI PAKAR", ha="center", va="center", fontsize=8.3, fontweight="bold", color="#1E293B", zorder=4)
    _box(ax, 0.65, 0.62, 4.30, 1.72, "Aplikasi Web Interaktif Streamlit (app.py)", "Single-Page UI, Sidebar Parameter & Disclaimer,\nLencana Grounding Guardrail, Panel Expander Pasal Asli", fc="#FFFFFF", ec="#475569", tf=8.1, sf=6.7)
    _box(ax, 5.25, 0.62, 4.60, 1.72, "Evaluasi Multi-Lapis & Validasi Pakar Hukum", "1. Studi Ablasi & Sensitivitas (50 Kueri Buku I: Hit@5=88%, MRR=0,7057)\n2. Milestone 2 (Threshold Top-5, 21 Multi-Kueri, 5 Kasus Miskonsepsi)\n3. RAGAS (AR=94,80%, Faith.=83,10% / Med. 85%) & 28/28 Unit Test\n4. Validasi Pakar: Kristianus Jimy Pratama, S.H., M.H. (8 Des 2026)", fc="#FFFFFF", ec="#475569", tf=8.1, sf=6.5)
    # Orthogonal routing from Blok 4 down outside label text
    ax.plot([6.20, 6.20, 2.80], [3.48, 3.08, 3.08], color="#334155", lw=1.3, zorder=2)
    _arrow(ax, 2.80, 3.08, 2.80, 2.90, "#334155", lw=1.3)
    _arrow(ax, 8.60, 3.48, 8.60, 2.90, "#334155", lw=1.3)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=300, bbox_inches="tight", pad_inches=0.12, facecolor="white")
    plt.close(fig)
    print(f"[OK] Saved {OUT_PATH}")


if __name__ == "__main__":
    main()
