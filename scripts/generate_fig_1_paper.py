#!/usr/bin/env python3
"""
Generator Diagram Alur Sistem Gaya Draw.io Akademik Standar (300 DPI).

Menghasilkan `paper/figures/fig_1_system_workflow_final.png` dan salinannya ke
`docs/figures/fig_1_system_workflow_final.png` dengan desain bersih tanpa header/caption
di luar bingkai dan tanpa sub-teks kecil di dalam kotak:
- Baris Atas (4 Bingkai Putus-Putus): Persiapan Data -> Ekstraksi Multi-Fitur ->
  Fusi Fitur -> Evaluasi & Seleksi
- Baris Bawah (2 Bingkai Putus-Putus): Pengujian Kueri -> Inferensi & Redaksi LLM
"""

import os
import shutil
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_config")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch, PathPatch
from matplotlib.path import Path as MplPath


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PAPER_PNG = PROJECT_ROOT / "paper" / "figures" / "fig_1_system_workflow_final.png"
OUT_DOCS_PNG = PROJECT_ROOT / "docs" / "figures" / "fig_1_system_workflow_final.png"

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Liberation Sans"],
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    }
)


def main() -> None:
    """Bangun dan ekspor diagram alur gaya Draw.io akademik standar pada 300 DPI."""
    # Kanvas landscape ~16:9 (16,5 x 9,2 inci -> 1 x-unit ~= 1 y-unit)
    fig, ax = plt.subplots(figsize=(16.5, 9.2), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 55.8)
    ax.axis("off")

    BLACK = "#000000"
    FRAME_EDGE = "#4B5563"

    # =========================================================================
    # HELPER BENTUK DRAW.IO STANDAR (BERSIH, TAJAM, TANPA SUB-TEKS KECIL)
    # =========================================================================
    def draw_stage_frame(x: float, y: float, w: float, h: float, title: str) -> None:
        rect = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.0,rounding_size=0.45",
            facecolor="#FFFFFF",
            edgecolor=FRAME_EDGE,
            linewidth=1.5,
            linestyle="--",
            zorder=1,
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2,
            y + h - 1.55,
            title,
            ha="center",
            va="center",
            fontsize=10.2,
            fontweight="bold",
            color="#111827",
            zorder=6,
        )

    def draw_box(
        x: float,
        y: float,
        w: float,
        h: float,
        label: str,
        fc: str,
        ec: str = BLACK,
        lw: float = 1.1,
        fs: float = 10.2,
        bold: bool = True,
    ) -> None:
        rect = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.0,rounding_size=0.18",
            facecolor=fc,
            edgecolor=ec,
            linewidth=lw,
            zorder=3,
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2,
            y + h / 2,
            label,
            ha="center",
            va="center",
            fontsize=fs,
            fontweight="bold" if bold else "normal",
            color="#000000",
            linespacing=1.24,
            zorder=6,
        )

    def draw_eval_box(
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        items: list,
        fc: str = "#E5E7EB",
        ec: str = BLACK,
        lw: float = 1.1,
    ) -> None:
        rect = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.0,rounding_size=0.18",
            facecolor=fc,
            edgecolor=ec,
            linewidth=lw,
            zorder=3,
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2,
            y + h * 0.79,
            title,
            ha="center",
            va="center",
            fontsize=10.2,
            fontweight="bold",
            color="#000000",
            zorder=6,
        )
        # Garis pemisah tipis opsional? Tidak perlu—pakai tata letak sejajar bersih
        ax.text(
            x + 1.5,
            y + h * 0.37,
            "\n".join(items),
            ha="left",
            va="center",
            fontsize=10.0,
            color="#000000",
            linespacing=1.32,
            zorder=6,
        )

    def draw_oval(
        x: float,
        y: float,
        w: float,
        h: float,
        label: str,
        fc: str = "#E5E7EB",
        ec: str = BLACK,
        lw: float = 1.1,
    ) -> None:
        ell = Ellipse(
            (x + w / 2, y + h / 2),
            width=w,
            height=h,
            facecolor=fc,
            edgecolor=ec,
            linewidth=lw,
            zorder=4,
        )
        ax.add_patch(ell)
        ax.text(
            x + w / 2,
            y + h / 2,
            label,
            ha="center",
            va="center",
            fontsize=10.4,
            fontweight="bold",
            color="#000000",
            zorder=6,
        )

    def draw_cylinder(
        x: float,
        y: float,
        w: float,
        h: float,
        label: str,
        fc: str,
        cap_fc: str,
        ec: str = BLACK,
        lw: float = 1.1,
        fs: float = 10.2,
    ) -> None:
        cap_ry = min(0.65, h * 0.095)
        y_bot_arc = y + cap_ry
        y_top_arc = y + h - cap_ry
        xm = x + w / 2
        xr = x + w
        k = 0.55228475
        rx = w / 2
        ry = cap_ry
        verts = [
            (x, y_top_arc),
            (x, y_bot_arc),
            (x, y_bot_arc - k * ry),
            (xm - k * rx, y),
            (xm, y),
            (xm + k * rx, y),
            (xr, y_bot_arc - k * ry),
            (xr, y_bot_arc),
            (xr, y_top_arc),
            (x, y_top_arc),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.LINETO,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.CURVE4,
            MplPath.LINETO,
            MplPath.CLOSEPOLY,
        ]
        body = PathPatch(MplPath(verts, codes), facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3)
        ax.add_patch(body)

        top_cap = Ellipse(
            (xm, y_top_arc),
            width=w,
            height=2 * cap_ry,
            facecolor=cap_fc,
            edgecolor=ec,
            linewidth=lw,
            zorder=4,
        )
        ax.add_patch(top_cap)

        usable_top = y + h - 2.05 * cap_ry
        usable_bot = y + cap_ry * 0.45
        ax.text(
            xm,
            (usable_top + usable_bot) / 2,
            label,
            ha="center",
            va="center",
            fontsize=fs,
            fontweight="bold",
            color="#000000",
            linespacing=1.22,
            zorder=6,
        )

    def draw_arrow(pts: list, color: str = BLACK, lw: float = 1.45) -> None:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if len(pts) > 2:
            ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, solid_joinstyle="miter", zorder=5)
        ax.annotate(
            "",
            xy=pts[-1],
            xytext=pts[-2],
            arrowprops=dict(arrowstyle="-|>,head_width=0.33,head_length=0.50", color=color, lw=lw),
            zorder=5,
        )

    # =========================================================================
    # BARIS ATAS: 4 BINGKAI PUTUS-PUTUS BERURUTAN (y = 27.8 .. 54.8, h = 27.0)
    # Garis sumbu horizontal utama baris atas = 39.4
    # =========================================================================

    # -------------------------------------------------------------------------
    # BINGKAI 1: Persiapan Data (x = 0.8 .. 35.8, w = 35.0)
    # -------------------------------------------------------------------------
    draw_stage_frame(0.8, 27.8, 35.0, 27.0, "Persiapan Data")

    # Oval Start: x=1.5..5.7 (w=4.2), y=37.6..41.2 (h=3.6, center y=39.4)
    draw_oval(1.5, 37.6, 4.2, 3.6, "Start", fc="#E5E7EB")

    # Silinder Korpus PDF KUHP: x=6.7..15.3 (w=8.6), y=34.9..43.9 (h=9.0, center y=39.4)
    draw_cylinder(6.7, 34.9, 8.6, 9.0, "Korpus PDF\nKUHP", fc="#F3F4F6", cap_fc="#E5E7EB", fs=10.0)

    # Kotak Two-Tier Spatial Cleaning: x=16.3..25.0 (w=8.7), y=35.4..43.4 (h=8.0, center y=39.4)
    draw_box(16.3, 35.4, 8.7, 8.0, "Two-Tier\nSpatial\nCleaning", fc="#F9FAFB", fs=10.0)

    # Kotak Hierarchical Tri-Blok Chunking: x=26.0..34.9 (w=8.9), y=35.4..43.4 (h=8.0, center y=39.4)
    draw_box(26.0, 35.4, 8.9, 8.0, "Hierarchical\nTri-Blok\nChunking", fc="#F9FAFB", fs=10.0)

    # Panah Internal Bingkai 1
    draw_arrow([(5.7, 39.4), (6.7, 39.4)])
    draw_arrow([(15.3, 39.4), (16.3, 39.4)])
    draw_arrow([(25.0, 39.4), (26.0, 39.4)])

    # -------------------------------------------------------------------------
    # BINGKAI 2: Ekstraksi Multi-Fitur (x = 37.6 .. 59.0, w = 21.4)
    # -------------------------------------------------------------------------
    draw_stage_frame(37.6, 27.8, 21.4, 27.0, "Ekstraksi Multi-Fitur")

    # Cabang Atas (Biru Draw.io): y=42.1..49.7 (center y=45.9)
    draw_box(38.5, 42.3, 8.4, 7.2, "Ekstraksi\nBM25", fc="#BFDBFE", fs=10.0)
    draw_cylinder(48.0, 41.9, 10.0, 8.0, "Indeks\nBM25", fc="#93C5FD", cap_fc="#BFDBFE", fs=10.0)
    draw_arrow([(46.9, 45.9), (48.0, 45.9)])

    # Cabang Bawah (Hijau Draw.io): y=29.3..36.9 (center y=33.1)
    draw_box(38.5, 29.5, 8.4, 7.2, "Embedding\nIndoBERT", fc="#BBF7D0", fs=10.0)
    draw_cylinder(48.0, 29.1, 10.0, 8.0, "Indeks Vektor\nFAISS", fc="#86EFAC", cap_fc="#BBF7D0", fs=9.9)
    draw_arrow([(46.9, 33.1), (48.0, 33.1)])

    # T-junction bercabang rapi dari Hierarchical Tri-Blok Chunking -> Bingkai 2
    ax.plot([34.9, 36.7], [39.4, 39.4], color=BLACK, lw=1.45, solid_joinstyle="miter", zorder=5)
    draw_arrow([(36.7, 39.4), (36.7, 45.9), (38.5, 45.9)])
    draw_arrow([(36.7, 39.4), (36.7, 33.1), (38.5, 33.1)])

    # -------------------------------------------------------------------------
    # BINGKAI 3: Fusi Fitur (x = 60.8 .. 73.4, w = 12.6)
    # -------------------------------------------------------------------------
    draw_stage_frame(60.8, 27.8, 12.6, 27.0, "Fusi Fitur")

    draw_box(61.7, 33.9, 10.8, 11.0, "Weighted RRF\n& Primacy\nGuardrail", fc="#D8B4FE", fs=10.0)

    # Penggabungan panah dari Indeks BM25 & Indeks FAISS -> Weighted RRF
    draw_arrow([(58.0, 45.9), (59.9, 45.9), (59.9, 41.6), (61.7, 41.6)])
    draw_arrow([(58.0, 33.1), (59.9, 33.1), (59.9, 37.2), (61.7, 37.2)])

    # -------------------------------------------------------------------------
    # BINGKAI 4: Evaluasi & Seleksi (x = 75.0 .. 99.2, w = 24.2)
    # -------------------------------------------------------------------------
    draw_stage_frame(75.0, 27.8, 24.2, 27.0, "Evaluasi & Seleksi")

    draw_eval_box(
        75.9,
        33.4,
        10.6,
        12.0,
        "Evaluasi Metrik",
        ["1. Hit@1", "2. Hit@3", "3. Hit@5", "4. MRR"],
        fc="#E5E7EB",
    )
    draw_box(87.9, 35.1, 10.3, 8.6, "Konfigurasi\nTerbaik", fc="#FDE68A", lw=1.6, fs=10.2)

    # Panah Fusi Fitur -> Evaluasi Metrik -> Konfigurasi Terbaik
    draw_arrow([(72.5, 39.4), (75.9, 39.4)])
    draw_arrow([(86.5, 39.4), (87.9, 39.4)])

    # =========================================================================
    # BARIS BAWAH: 2 BINGKAI PUTUS-PUTUS BERURUTAN (y = 1.0 .. 22.0, h = 21.0)
    # Garis sumbu horizontal utama baris bawah = 9.8
    # =========================================================================

    # -------------------------------------------------------------------------
    # BINGKAI 5: Pengujian Kueri (sejajar tepat di bawah Bingkai 1: x = 0.8 .. 35.8)
    # -------------------------------------------------------------------------
    draw_stage_frame(0.8, 1.0, 35.0, 21.0, "Pengujian Kueri")

    draw_cylinder(4.2, 5.3, 11.4, 9.0, "Kueri Uji\nHukum", fc="#F3F4F6", cap_fc="#E5E7EB")
    draw_box(19.6, 5.6, 12.6, 8.4, "Normalisasi\nKueri", fc="#F9FAFB")
    draw_arrow([(15.6, 9.8), (19.6, 9.8)])

    # -------------------------------------------------------------------------
    # BINGKAI 6: Inferensi & Redaksi LLM (sejajar di bawah Bingkai 2-4: x = 37.6 .. 99.2)
    # Label "Inferensi & Redaksi LLM" terpusat di x = 68.4 (panah vertikal masuk di x = 45.7 -> bebas!)
    # -------------------------------------------------------------------------
    draw_stage_frame(37.6, 1.0, 61.6, 21.0, "Inferensi & Redaksi LLM")

    draw_box(39.4, 5.6, 12.6, 8.4, "Penarikan\nTop-5 Pasal", fc="#FEF3C7")
    draw_box(54.8, 5.6, 13.6, 8.4, "Redaksi Jawaban\n(LLM)", fc="#FBCFE8")
    draw_box(71.2, 5.6, 14.2, 8.4, "Strict Grounding\nGuardrail", fc="#E0F2FE")
    draw_oval(88.4, 7.6, 8.4, 4.4, "End", fc="#E5E7EB")

    # Panah horizontal masuk dari Normalisasi Kueri & antar-kotak di Bingkai 6
    draw_arrow([(32.2, 9.8), (39.4, 9.8)])
    draw_arrow([(52.0, 9.8), (54.8, 9.8)])
    draw_arrow([(68.4, 9.8), (71.2, 9.8)])
    draw_arrow([(85.4, 9.8), (88.4, 9.8)])

    # =========================================================================
    # PANAH PENGHUBUNG ANTAR-BARIS (ORTOGONAL BERSIH):
    # Dari dasar Konfigurasi Terbaik (x=93.05, y=35.1) -> koridor putih (y=24.9)
    # -> turun tepat ke sisi atas Penarikan Top-5 Pasal (x=45.7, y=14.0)
    # =========================================================================
    draw_arrow([(93.05, 35.1), (93.05, 24.9), (45.7, 24.9), (45.7, 14.0)], color=BLACK, lw=1.6)

    # =========================================================================
    # EKSPOR 300 DPI KE DUA LOKASI GAMBAR
    # =========================================================================
    OUT_PAPER_PNG.parent.mkdir(parents=True, exist_ok=True)
    OUT_DOCS_PNG.parent.mkdir(parents=True, exist_ok=True)

    fig.savefig(OUT_PAPER_PNG, dpi=300, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)
    shutil.copy2(OUT_PAPER_PNG, OUT_DOCS_PNG)

    from PIL import Image

    for p in (OUT_PAPER_PNG, OUT_DOCS_PNG):
        im = Image.open(p)
        print(f"Saved: {p} | size={im.size} | dpi={im.info.get('dpi')}")


if __name__ == "__main__":
    main()
