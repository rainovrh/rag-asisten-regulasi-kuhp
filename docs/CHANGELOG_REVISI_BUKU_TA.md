# CHANGELOG & LAPORAN AUDIT REVISI BUKU TUGAS AKHIR

- **Berkas Sumber Asli (*Read-Only*)**: `docs/proposal/152023007_File_Proposal_Rainova_Rahaniawan_rev4.docx`
- **Berkas Final Dihasilkan**: `docs/152023007_Buku_TA_Rainova_Rahaniawan_FINAL.docx`
- **Skrip Otomasi**: `scripts/build_buku_ta_docx.py`

---

## 1. Status Audit Proteksi Sitasi, XML & Daftar Pustaka

| Parameter Audit Integritas | Sebelum Revisi (`rev4.docx`) | Sesudah Revisi (`FINAL.docx`) | Status |
| :--- | :---: | :---: | :---: |
| Tag XML Sitasi (`CSL_CITATION` / `ZOTERO` / `Mendeley`) | `0` | `0` | **IDENTIK (0 terhapus)** |
| Total Sitasi Teks `(Penulis, Tahun)` (Bab I–Daftar Pustaka) | `79` | `79` | **IDENTIK (100% utuh)** |
| Jumlah Paragraf Bab `DAFTAR PUSTAKA` | `30` | `30` | **IDENTIK 100% (tidak disentuh)** |
| Kesamaan Karakter Per-Baris `DAFTAR PUSTAKA` | `100%` | `100% Identik` | **LOLOS** |
| Jumlah `<w:sectPr>` (Margin & Orientasi Portrait/Landscape) | `8` | `8` | **TERJAGA 100%** |
| Jumlah Gambar (`w:drawing` inline) / Tabel Total | `809 para / 40 tbl` | `843 para / 56 tbl` | **VALID (tanpa galat XML)** |
| Estimasi Jumlah Halaman PDF (Konversi LibreOffice) | — | `190 halaman` | **TERBUKA BERSIH** |

> **Catatan Teknis Daftar Isi / Daftar Gambar / Daftar Tabel:** Seluruh label `Gambar 3.x`, `Tabel 3.x`, `(3.x)`, `Gambar 4.x`, `Tabel 4.x`, dan `(4.x)` yang baru ditambahkan memakai field asli Word `SEQ` beserta *cached text* yang telah diperbarui otomatis. Saat membuka berkas final di Microsoft Word, disarankan menekan **`Ctrl + A`** lalu **`F9` (*Update Entire Table*)** agar halaman *Daftar Isi*, *Daftar Gambar*, *Daftar Tabel*, dan *Daftar Rumus* di halaman depan tersinkron otomatis dengan tata letak halaman akhir.

---

## 2. Ringkasan Perubahan Per Bab

- **ABSTRAK & ABSTRACT**: Disinkronkan dengan FAISS IndexFlatL2 (ekuivalen Cosine), qwen/qwen3.8-27b (T=0,1), perakitan prompt internal, threshold Top-5, 26 skenario uji tambahan, dan validasi pakar hukum.
- **BAB III**: Mengganti Gambar 3.1 (Landscape), memperbarui narasi diagram, menyisipkan proses di balik layar & Before-After Pasal 2/Normalisasi/Tri-Blok/BM25/IndoBERT-FAISS/Guardrail, menyisipkan perhitungan nyata Kueri ID 1 & Santet Pasal 252, serta menambahkan klarsifikasi ruang lingkup generalisasi.
- **BAB IV**: Memperbarui Gambar 4.5 (diagram 5-Blok terkalibrasi), menyinkronkan IndexFlatL2/candidate_k=30/qwen3.8-27b T=0.1/CPU build 571,36s/latensi bersih 1,77-1,79s, menambahkan Tabel Transformasi Tri-Blok, Matriks 20 Kombinasi, Diagnostik Primacy Guardrail, Grafik 300 DPI (Fig 2-4), Analisis Kualitatif, Subbab 4.6.5 Threshold, Subbab 4.6.6 Milestone 2 (Skenario A & B termasuk analisis jujur gagalnya noodweer begal), dan Subbab 4.9 Validasi Pakar Hukum Kristianus Jimy Pratama, S.H., M.H.
- **BAB V**: Menyinkronkan metrik final, IndexFlatL2, qwen3.8-27b T=0,1, temuan Milestone 2 (threshold Top-5, validasi pakar), keterbatasan kasus noodweer begal (Pasal 34/43) & slang, serta rekomendasi Legal Query Expansion & cross-regulation RAG.

---

## 3. Log Hasil Penomoran Otomatis (*Sequential Auto-Renumbering*)

- `Bab 3: Tabel=18 ({'1': 1, '2': 2, '3': 4, '4': 5, '5': 6, '6': 7, '7': 8, '8': 9, '9': 10, '10': 13, '11': 14, '12': 15, '13': 16} | new={'NEWTBL_NOISE_SUMMARY': 3, 'NEWTBL_TRUBLOK_SAMPLE': 11, 'NEWTBL_KB_MAP': 12, 'NEWTBL_GUARD_DEMO': 17, 'NEWTBL_WRRF_ID1': 18}), Gambar=4 ({'1': 1, '2': 2, '3': 3, '4': 4} | new={}), Persamaan=16 ({'1': 1, '2': 3, '3': 4, '4': 7, '5': 8, '6': 9, '7': 10, '8': 11, '9': 12, '10': 13, '11': 14, '12': 15, '13': 16} | new={'NEWEQ_COS_L2': 2, 'NEWEQ_PRIMACY': 5, 'NEWEQ_CA': 6})`
- `Bab 4: Tabel=17 ({'1': 1, '2': 2, '3': 3, '4': 5, '5': 6, '6': 10, '7': 11, '8': 15, '9': 16} | new={'NEWTBL_TRANSFORM': 4, 'NEWTBL_MATRIX20': 7, 'NEWTBL_PRIMACY_DIAG': 8, 'NEWTBL_QUAL_CASES': 9, 'NEWTBL_THRESHOLD': 12, 'NEWTBL_SCEN_A': 13, 'NEWTBL_SCEN_B': 14, 'NEWTBL_EXPERT_VAL': 17}), Gambar=19 ({'1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10, '11': 11, '12': 14, '13': 16, '14': 17, '15': 18, '16': 19} | new={'NEWIMG_FIG2_COMP': 12, 'NEWIMG_FIG3_SENS': 13, 'NEWIMG_FIG4_THR_GEN': 15}), Persamaan=1 ({'1': 1} | new={})`

---

## 4. Daftar Paragraf Bersitasi Mendeley/Zotero yang Dilewati (*XML Guard*)

- **Tidak ada paragraf pada bagian yang direvisi (Abstrak, Bab III, Bab IV, Bab V) yang melewati pengeditan karena tag XML Mendeley.** Seluruh sitasi Mendeley/teks penulis-tahun berada pada **Bab I**, **Bab II**, dan **Daftar Pustaka**, yang keseluruhannya dibiarkan 100% utuh (*read-only*).
