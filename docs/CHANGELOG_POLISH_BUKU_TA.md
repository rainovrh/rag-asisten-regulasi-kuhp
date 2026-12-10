# CHANGELOG POLISHING FINAL BUKU TUGAS AKHIR

- **Berkas Masukan (Read-Only):** `docs/152023007_Buku_TA_Rainova_Rahaniawan_FINAL.docx`
- **Cadangan Asli (Backup):** `docs/152023007_Buku_TA_Rainova_Rahaniawan_FINAL_backup.docx`
- **Berkas Hasil Final:** `docs/152023007_Buku_TA_Rainova_Rahaniawan_FINAL_POLISHED.docx`

## 1. Audit Proteksi Sitasi, Daftar Pustaka, dan Tata Letak
- **Tag Sitasi XML Mendeley/CSL:** Sebelum = `0`, Sesudah = `0` (**Identik 100%**).
- **Paragraf Berisi Sitasi Penulis-Tahun Unik:** Sebelum = `15` entri, Sesudah = `15` entri.
- **Keutuhan Bab `DAFTAR PUSTAKA`:** `30/30` paragraf (**Identik 100%, 0 perubahan**).
- **Orientasi & Margin Seluruh 9 Section:** **Identik 100%** (Portrait & Landscape terjaga penuh).
- **Pemeriksaan Sisa Anomali Sasaran:** **0 temuan** (seluruh target Bab III, Tabel 3.1/3.2/3.3/3.8/3.14, Tabel 4.4, dan Bab V bersih).

> **TINDAKAN WAJIB DI MICROSOFT WORD (PERBARUI FIELD):** Setelah membuka berkas `152023007_Buku_TA_Rainova_Rahaniawan_FINAL_POLISHED.docx` di Microsoft Word, tekan **`Ctrl + A`** lalu **`F9`** (pilih ***Update entire table*** bila muncul konfirmasi) untuk memperbarui seluruh nomor halaman pada **Daftar Isi**, **Daftar Gambar**, **Daftar Tabel** (termasuk `Tabel 4.6` baru dan pergeseran `Tabel 4.7` s.d. `Tabel 4.18`), dan **Daftar Rumus** secara otomatis.

## 2. Daftar Perbaikan yang Diterapkan
- **Judul BAB III & pembuka:** Terverifikasi sudah menggunakan huruf Latin standar 'BAB III' dan frasa bersih 'perancangan arsitektur'.
- **Gambar 3.1 (Arsitektur 3 Blok):** Diganti dengan `fig1_architecture_id.png` (300 DPI) ukuran presisi 19.6 x 12.7 cm.
- **Gambar 4.12 (Ablasi Tri-Blok & MRR):** Diganti dengan `fig2_komparasi_ablasi_retrieval.png` (300 DPI) ukuran presisi 14.0 x 6.11 cm.
- **Gambar 4.13 (Sensitivitas Chunk & RRF):** Diganti dengan `fig3_sensitivitas_chunk_dan_rrf.png` (300 DPI) ukuran presisi 14.0 x 6.11 cm.
- **Gambar 4.15 (Threshold & RAGAS):** Diganti dengan `fig4_threshold_dan_generasi.png` (300 DPI) ukuran presisi 14.0 x 6.32 cm.
- **Narasi Subbab 3.3.1 (Gambar 3.1):** Disusun ulang menjadi 1-to-1 per blok (Blok I, Blok II, Blok III) mengikuti persis urutan kotak pada `fig1_architecture_id.png`.
- **Tabel 3.1 & Narasi Subbab 3.2.2:** Pseudocode diperbarui dari pola lama `Halaman \d+` menjadi *Two-Tier Spatial Cleaner* (Tier 1 *bounding-box* + Tier 2 *State Machine* Pasal 1–624) selaras teks Subbab 3.2.2 & Tabel 3.3.
- **Tabel 3.2 & Tabel 3.3 (Pembersihan OCR/Flag):** Mengganti `FRESIDEN REPUBUK`, fragmen OCR korup, `header_footer_noise_rate = 0,0%`, dan nama fungsi/konstanta kode mentah menjadi deskripsi akademis standar.
- **Tabel 3.8 (UC-02) & Subbab 4.8 (UC-02):** Disinkronkan dari `Llama-3 8B (Kuantisasi 4-bit)` & `Augmented Prompt` terpisah ke Groq Cloud API (`qwen/qwen3.8-27b`, *T* = 0,1) dengan perakitan *prompt* internal serta penyesuaian narasi Bab IV.
- **Tabel 3.14 (Pseudocode Pencarian Paralel):** Memperbarui `top_k=10` menjadi `top_k=30` agar sinkron dengan parameter `candidate_k = 30` pada teks Subbab 3.4.3.
- **Definisi Simbol Persamaan (3.2), (3.5), & (3.6):** Menambahkan blok `Keterangan:` lengkap untuk cos(*θ*), sudut *θ* dan penurunannya, *d*_{L2}^{2}, *d*_{1}, *d*_{2}, *s*_{BM25}, 12,0, 1,05, ∧, *CA*, |*V*|, dan |*H*|.
- **Urutan Kronologis Subbab 3.4.5 (Persamaan 3.7–3.10):** Menyusun berurutan Rasio Primacy (3.7) -> Cosine *Pasal 1* (3.8) -> komponen & *Weighted RRF* `kuhp_pasal_1` (3.9) -> pembanding BM25 murni `kuhp_pasal_187` (3.10) dengan pengantar yang akurat.
- **Ketajaman Simbol Persamaan (3.13)–(3.16):** Mengganti delimiter `<m:d>` pada `sim(q, q_i)` di Persamaan (3.16) dengan tanda kurung teks OMML hitam solid serta melengkapi simbol `sim(q, q_i)` pada keterangan di bawahnya.
- **Tabel 4.4 (Pembersihan Flag & OCR):** Menghapus fragmen OCR `'J', watermark OCR`, `'l2l'`, `header_footer_noise_rate = 0,0%`, `has_penjelasan = false`, `kuhp_pasal_605`, serta `bernilai null`.
- **Bab V (Subbab 5.1 & 5.2):** Mengubah `A_459_3`, `B_01_NOODWEER_BEGAL`, `A_252_2`, `STRICTLY_GROUNDED`, dan `WARNING_UNGROUNDED_CITATIONS` menjadi penamaan akademis formal.
- **Tabel Baru Subbab 4.3.2 (Tabel 4.6):** Menyisipkan `Tabel 4.6` berisi bukti konkret ekstraksi fitur ganda (BM25 Pasal 252 163 token + IDF, vektor 768-d IndoBERT bernorma *L*_{2} = 1,0000, keterlacakan 3 lapis FAISS ID 0..642, dan batas 512 token *WordPiece* Pasal 622 Ayat (1)).

## 3. Rekapitulasi Penomoran Ulang Otomatis (`SEQ` + Rujukan Silang)
- `Bab 3: Tabel=18 ({'1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10, '11': 11, '12': 12, '13': 13, '14': 14, '15': 15, '16': 16, '17': 17, '18': 18} | new={}), Gambar=4 ({'1': 1, '2': 2, '3': 3, '4': 4} | new={}), Persamaan=16 ({'1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10, '11': 11, '12': 12, '13': 13, '14': 14, '15': 15, '16': 16} | new={})`
- `Bab 4: Tabel=18 ({'1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 7, '7': 8, '8': 9, '9': 10, '10': 11, '11': 12, '12': 13, '13': 14, '14': 15, '15': 16, '16': 17, '17': 18} | new={'NEWTBL_FEAT_SUMMARY': 6}), Gambar=19 ({'1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10, '11': 11, '12': 12, '13': 13, '14': 14, '15': 15, '16': 16, '17': 17, '18': 18, '19': 19} | new={}), Persamaan=1 ({'1': 1} | new={})`

## 4. Daftar Paragraf Terproteksi XML Mendeley (Untuk Edit Manual Word jika Ada)
- *Nihil* — Tidak ada paragraf ber-XML Mendeley/CSL yang bersinggungan dengan penomoran ulang tabel/gambar/rumus atau perubahan teks.
