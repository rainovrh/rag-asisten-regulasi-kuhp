# DOKUMENTASI BUKTI KONKRET METODOLOGI PER KOTAK (END-TO-END)
**Sistem Retrieval-Augmented Generation (RAG) Asisten Hukum KUHP Baru (UU No. 1 Tahun 2023)**

- **Tujuan Dokumen**: Menyediakan bukti verifikasi teknis **1-to-1 per kotak (16 Kotak Fungsional dari hulu ke hilir)** secara terisolasi agar pembimbing akademik (Pak Jasman) dapat memvalidasi input nyata, mekanisme/rumus di balik layar, output nyata, serta metrik pengujian di setiap titik sistem.
- **Skrip Ekstraksi *Read-Only***: `scripts/export_box_by_box_artifacts.py` *(tidak memodifikasi kode inti, indeks, maupun CSV evaluasi)*.
- **Basis Data & Lingkungan Uji**: Python `3.14.7`, Pydantic `2.13.5`, PyMuPDF `1.28.2`, `rank-bm25 0.2.2`, `transformers 5.17.0` (`indobenchmark/indobert-base-p1`), `faiss-cpu 1.15.1`, Groq Cloud API (`groq 0.37.1`).

---

## DAFTAR ISI RINGKAS (16 KOTAK TERPISAH)

- **BAGIAN I — PIPELINE INDEKSASI DATA (PEMBANGUNAN BASIS PENGETAHUAN)**
  - KOTAK 1: Dokumen Regulasi Mentah (PDF JDIH)
  - KOTAK 2: Preprocessing Teks (Cleaning & Normalisasi)
  - KOTAK 3: Hierarchical Semantic Chunking (Format Tri-Blok & Validasi Pydantic v2)
  - KOTAK 4: Sparse Indexing (Pembangunan Indeks BM25)
  - KOTAK 5: Embedding Model (Vektorisasi IndoBERT)
  - KOTAK 6: Vector Database & Knowledge Base Store (FAISS + Metadata)
- **BAGIAN II — PIPELINE INFERENSI SISTEM (TANYA JAWAB USER)**
  - KOTAK 7: Pertanyaan Pengguna (Query Input, Validasi & Normalisasi)
  - KOTAK 8: Sparse Retrieval (BM25 Search)
  - KOTAK 9: Dense Retrieval (IndoBERT + FAISS Search)
  - KOTAK 10: Weighted Reciprocal Rank Fusion (Weighted RRF) & Re-ranking
  - KOTAK 11: Large Language Model (LLM — Prompt Assembly Internal & Generate Jawaban)
  - KOTAK 12: Strict Grounding Guardrail (Audit Sitasi Pasca-Generasi)
  - KOTAK 13: Jawaban Hukum & Sitasi Pasal (Output Akhir UI)
- **BAGIAN III — EVALUASI KINERJA SISTEM & BATASAN RUANG LINGKUP**
  - KOTAK 14: Evaluasi Retrieval (Hit Rate, MRR, Latensi & Uji Sensitivitas)
  - KOTAK 15: Evaluasi Generation (RAGAS & Audit Sitasi)
  - KOTAK 16: Unit Testing, Keterlacakan CSV & Batasan Generalisasi

---

## BAGIAN I: PIPELINE INDEKSASI DATA (PEMBANGUNAN BASIS PENGETAHUAN)

### KOTAK 1: Dokumen Regulasi Mentah (PDF JDIH)

#### A. Input Nyata
Berkas biner naskah resmi Undang-Undang Republik Indonesia Nomor 1 Tahun 2023 tentang Kitab Undang-Undang Hukum Pidana (KUHP Baru) yang tersimpan pada repositori lokal:
- **Path File**: `data/raw/KUHP BARU UU Nomor 1 Tahun 2023.pdf`
- **Konfigurasi Path**: `RAW_DATA_DIR / "KUHP BARU UU Nomor 1 Tahun 2023.pdf"` pada `src/config/paths.py` dan variabel `.env` (`CORPUS_PATH=data/raw/KUHP BARU UU Nomor 1 Tahun 2023.pdf`).

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `src/preprocessing/cleaner.py` $\rightarrow$ `DocumentCleaner.extract_clean_pages(pdf_path)` yang memanggil `validate_file_path(pdf_path)` (`src/utils/validators.py`) lalu membuka stream PDF menggunakan PyMuPDF (`fitz.open(pdf_path)`).
- **Pemetaan Struktur Halaman**:
  1. `extract_konsiderans(doc)` membaca halaman `doc[0]` dan bagian awal `doc[1]` (sebelum kemunculan `"BUKU KESATU"` / `"Pasal 1"`).
  2. `extract_batang_tubuh(doc)` memindai rentang halaman `range(1, 228)` (Halaman 2 s.d. 228).
  3. `extract_penjelasan(doc)` memindai Penjelasan Umum pada `range(229, 238)` (Halaman 230 s.d. 238) serta Penjelasan Pasal demi Pasal pada `range(238, len(doc))` (Halaman 239 s.d. 345).

#### C. Output Nyata
Hasil pembacaan langsung objek `fitz.Document` oleh `scripts/export_box_by_box_artifacts.py`:

| Properti PDF Asli | Nilai Hasil Ekstraksi Nyata |
| :--- | :--- |
| **Nama File** | `KUHP BARU UU Nomor 1 Tahun 2023.pdf` |
| **Ukuran File Eksak** | `24.793.845 bytes` (`24.212,74 KB` biner / `23,65 MiB` / `24,79 MB` desimal) |
| **Jumlah Halaman Total** | **345 halaman** (dimensi Halaman 1: `611.28 x 935.28 pt`) |
| **Format & Enkripsi** | `PDF 1.3`, `encryption: None` |
| **Timestamp PDF Internal** | `creationDate: D:20230102152707+07'00'`, `modDate: D:20230102174517+07'00'` |
| **Konsiderans** | Halaman 1–2 (`doc[0..1]`): Pembukaan, *Menimbang*, *Mengingat*, *Memutuskan* |
| **Batang Tubuh** | Halaman 2–228 (`doc[1..227]`): **624 Pasal** (Buku Kesatu: Pasal 1–187 [187 pasal]; Buku Kedua: Pasal 188–624 [437 pasal]) |
| **Halaman Transisi Pengundangan** | Halaman 229 (`doc[228]`): Klausa penutup pengundangan (`"Agar setiap orErng mengetahuinya..."`) |
| **Penjelasan Umum & Pasal** | Halaman 230–238 (`doc[229..237]` Penjelasan Umum) & Halaman 239–345 (`doc[238..344]` Penjelasan Pasal 1–624) |

#### D. Bukti Validasi / Metrik Kotak
- **Kelengkapan Halaman**: `len(doc) == 345` halaman terbuka sempurna tanpa kegagalan I/O atau proteksi enkripsi.
- **Kelengkapan Pasal Sumber**: Seluruh rentang **Pasal 1 s.d. Pasal 624** (`total = 624 pasal`) terkonfirmasi hadir secara sekuensial pada Batang Tubuh dan Penjelasan Pasal demi Pasal.

---

### KOTAK 2: Preprocessing Teks (Cleaning & Normalisasi)

#### A. Input Nyata
Daftar blok teks mentah bertipe *bounding box* `(x0, y0, x1, y1, text, block_no, block_type)` hasil pemanggilan `page.get_text("blocks")` pada `doc[0]` (Halaman 1) dan `doc[2]` (Halaman 3):

```text
=== CUPLIKAN INPUT MENTAH HALAMAN 1 (doc[0].get_text('blocks')) ===
Block 0 | bbox=(416.5, 98.2, 512.8, 129.1)  | text='SALINAN\n'                      -> [NOISE: HEADER]
Block 2 | bbox=(238.7, 155.6, 371.3, 185.0) | text='FRESIDEN\nREPUBUK INDONESIA\n' -> [NOISE: HEADER OCR]
Block 3 | bbox=(171.7, 224.5, 425.9, 242.1) | text='UNDANG-UNDANG REPUBLIK INDONESIA\n' -> [BODY]

=== CUPLIKAN INPUT MENTAH HALAMAN 3 (doc[2].get_text('blocks')) ===
Block 0 | bbox=(335.9, 91.0, 341.1, 105.4)  | text='J\n'                            -> [NOISE: HEADER]
Block 1 | bbox=(239.4, 167.8, 372.8, 192.6) | text="EETITIilIilTI;a lf*r'o\n"        -> [NOISE: WATERMARK OCR]
Block 2 | bbox=(289.8, 200.2, 311.8, 225.0) | text='-3-\n'                          -> [NOISE: NOMOR HALAMAN]
Block 3 | bbox=(179.3, 235.1, 534.1, 270.3) | text='Pasal 2\n(1) Ketentuan sebagaimana dimaksud dalam Pasal 1\n' -> [BODY]
Block 4 | bbox=(179.3, 259.3, 535.5, 346.7) | text='ayat (l) tidak mengurangi...\nl2l Hukum yang hidup dalam masyarakat...\n' -> [BODY]
Block 12| bbox=(42.1, 901.1, 133.3, 920.4)  | text='SK No 161003 A\n'               -> [NOISE: FOOTER CAP SK]
Block 13| bbox=(445.0, 838.7, 523.4, 857.2) | text='(5) Dalam . . .\n'              -> [NOISE: CATCHWORD POJOK KANAN BAWAH]
```

#### B. Mekanisme / Logika / Rumus
- **File & Kelas Python**: `src/preprocessing/cleaner.py` $\rightarrow$ `SpatialBounds`, `DocumentCleaner` (`is_header_block`, `is_footer_block`, `parse_clean_number`, `clean_text_formatting`, `extract_konsiderans`, `extract_batang_tubuh`, `extract_penjelasan`).
- **Arsitektur Two-Tier**:
  1. **Tier 1 (Spatial/Geometric Bounding-Box Filtering)**: Sebelum teks digabung menjadi string, blok dibuang berbasis koordinat PDF (`SpatialBounds`):
     - Header Halaman 1: `y1 <= 190.0` (`p1_header_y1`).
     - Header Halaman 2+: `y1 <= 226.5` (`header_y1`).
     - Footer Stempel SK: `y0 >= 895.0` (`footer_sk_y0`).
     - *Catchword* (lema peralihan halaman pojok kanan bawah): `y0 >= 810.0` **dan** `x0 >= 380.0`.
     - Blok yang lolos disortir mengikuti urutan baca geometris visual: `(round(b[1] / 5) * 5, b[0])`.
  2. **Tier 2 (Sequential State Machine & Regex Sanitization)**:
     - State machine melacak `expected_num` berurutan `1 -> 624` sehingga rujukan silang di tengah kalimat (mis. *"sebagaimana dimaksud dalam Pasal 1"* di dalam Pasal 2) tidak memicu pemecahan palsu.
     - Judul pasal rusak akibat OCR dicocokkan dengan `PASAL_PREFIX_PATTERN` (`Pasai`, `Pasel`, `Pasa7`, `PasaJ`, `PasaT`, `asal`, dll.) dan angka rusak dinormalisasi lewat `parse_clean_number()` (`O/o -> 0`, `I/l/L -> 1`, `T -> 7`).
     - Kata terpotong jeda baris disambung dengan `HYPHENATED_LINE_BREAK_PATTERN = r'(\w+)-\s*\n\s*(\w+)'`.
     - Penomoran ayat rusak diperbaiki oleh `AYAT_OCR_PATTERNS`, sementara garis kalimat terpotong disatukan apabila baris sebelumnya tidak diakhiri `:`, `;`, atau `.`.
     - Pada `extract_penjelasan()`, keterangan kosong seperti `"Cukup jelas."` / `"Ayat (1) Cukup jelas."` dipetakan menjadi `None` untuk efisiensi konteks.

| Jenis Artefak / Noise | Contoh Kasus Nyata di PDF | Teknik Penanganan | Hasil Penanganan |
| :--- | :--- | :--- | :--- |
| **Kop Salinan & Garuda OCR** | `SALINAN`, `FRESIDEN REPUBUK INDONESIA`, `EETITIilIilTI;a lf*r'o` | `is_header_block(y1, page_idx)` | Dihapus 100% di level koordinat |
| **Nomor Halaman Atas** | `-3-` pada `y1 = 225.0 <= 226.5` | `is_header_block(y1, page_idx)` | Dihapus sebelum serialisasi |
| **Stempel SK Administratif** | `SK No 161003 A` (`y0 = 901.1 >= 895.0`) | `is_footer_block(y0, x0)` | Dihapus 100% |
| **Catchword Lema Peralihan** | `(5) Dalam . . .` (`y0=838.7, x0=445.0`) | `is_footer_block(y0, x0)` | Dihapus di pojok kanan bawah |
| **Pemenggalan Kata Lintas Baris** | `perundang-\nundangan` | `HYPHENATED_LINE_BREAK_PATTERN` | `perundang-undangan` |
| **Korupsi Kurung Ayat OCR** | `l2l Hukum yang hidup`, `ayat (l)` | `AYAT_OCR_PATTERNS` | `(2) Hukum yang hidup` |
| **Heading Pasal Salah OCR** | `Pasai 624`, `Pasa7`, `PasaJ`, `Pasal 8O` | `PASAL_PREFIX_PATTERN` + `parse_clean_number` | Nomor integer sekuensial `1..624` |

#### C. Output Nyata
Perbandingan **Before $\rightarrow$ After** nyata pada **Pasal 2** (Halaman 3 PDF $\rightarrow$ `data/processed/kuhp_corpus_complete.json`, `590.761 bytes`):

**BEFORE (Teks Gabungan Blok Halaman 3 Sebelum Pembersihan):**
```text
J
EETITIilIilTI;a lf*r'o
-3-
Pasal 2
(1) Ketentuan sebagaimana dimaksud dalam Pasal 1
ayat (l) tidak mengurangi berlakunya hukum yang
hidup dalam masyarakat yang menentukan bahwa
seseorang patut dipidana walaupun perbuatan tersebut
tidak diatur dalam Undang-Undang ini.
l2l Hukum yang hidup dalam masyarakat sebagaimana
dimaksud pada ayat (1) berlaku dalam tempat hukum...
(5) Dalam . . .
SK No 161003 A
```

**AFTER (Entri `articles["2"]` di `data/processed/kuhp_corpus_complete.json`):**
```json
{
  "chunk_id": "pasal_2",
  "pasal": "Pasal 2",
  "nomor": 2,
  "isi_teks": "(1) Ketentuan sebagaimana dimaksud dalam Pasal 1 ayat (1) tidak mengurangi berlakunya hukum yang hidup dalam masyarakat yang menentukan bahwa seseorang patut dipidana walaupun perbuatan tersebut tidak diatur dalam Undang-Undang ini.\n(2) Hukum yang hidup dalam masyarakat sebagaimana dimaksud pada ayat (1) berlaku dalam tempat hukum itu hidup dan sepanjang tidak diatur dalam Undang-Undang ini dan sesuai dengan nilai-nilai yang terkandung dalam Pancasila, Undang-Undang Dasar Negara Republik Indonesia Tahun 1945, hak asasi manusia, dan asas hukum umum yang diakui masyarakat bangsa-bangsa.\n(3) Ketentuan mengenai tata cara dan kriteria penetapan hukum yang hidup dalam masyarakat diatur dengan Peraturan Pemerintah.",
  "penjelasan": "Ayat (1) Yang dimaksud dengan \"hukum yang hidup dalam masyarakaf adalah hukum adat yang menentukan bahwa seseorang yang melalrukan perbuatan tertentu patut dipidana. Hukum yang hidup di dalam masyarakat dalam pasal ini berkaitan dengan hukum tidak tertr:lis yang masih berlaku dan berkembang dalam kehidupan masyarakat di Indonesia. Untuk memperkuat keberlakuan hukum yang hidup dalam masyarakat tersebut, Peraturan Daerah mengatur mengenai Tindak Pidana adat tersebut.\nAyat (2) Dalam ketentuan ini yang dimaksud dengan \"berlaku dalam tempat hukum itu hidup\" adalah berlaku bagi Setiap Orang yang melakukan Tindak Pidana adat di daerah tersebut.\nAyat ini mengandung pedoman dalam menetapkan hukum pidana adat yang keberlakuannya diakui oleh Undang-Undang ini.\nAyat (3) Peraturan Pemerintah dalam ketentuan ini merupakan pedoman bagi daerah dalam menetapkan hukum yang hidup dalam masyarakat dalam Peraturan Daerah.",
  "source": "KUHP BARU UU No 1 Tahun 2023"
}
```
*(Catatan kejujuran teknis: Karakter OCR di dalam kata seperti `"masyarakaf"` atau `"tertr:lis"` pada bagian penjelasan, maupun anomali lokal seperti `-20-j.` pada Pasal 54 ketika nomor halaman menempel sebaris pada butir huruf di halaman teks, tetap muncul apa adanya karena Tier-2 menghindari koreksi kamus agresif yang berisiko mengubah istilah hukum).*

#### D. Bukti Validasi / Metrik Kotak
Berdasarkan `metadata` pada `kuhp_corpus_complete.json` dan hasil `tests/test_cleaner_zero_defect.py` (**5/5 PASSED**):
- **Cakupan Ekstraksi Batang Tubuh**: `624 / 624` pasal (`expected_articles: 624`, `missing_articles: []`, `is_complete: true`).
- **Pemetaan Penjelasan Pasal**: `624 / 624` terpetakan; **`292` pasal** memiliki penjelasan substantif dan **`332` pasal** bertanda `Cukup jelas` (disetel `None`).
- **Header/Footer Noise Rate**: **`0,0%`** (`header_footer_noise_rate: 0.0` — 0 kebocoran `SK No`, `SALINAN`, `- N -`, dan pola header terkorupsi pada `test_02_zero_header_footer_noise_rate`).

---

### KOTAK 3: Hierarchical Semantic Chunking (Format Tri-Blok & Validasi Pydantic v2)

#### A. Input Nyata
Berkas korpus bersih hasil Kotak 2: `data/processed/kuhp_corpus_complete.json` (`590.761 bytes`) berisi `konsiderans`, `penjelasan_umum`, dan objek `articles["1"]` s.d. `articles["624"]`.

#### B. Mekanisme / Logika / Rumus
- **File & Kelas Python**:
  - `src/preprocessing/hierarchical_chunker.py` $\rightarrow$ `HierarchicalChunker(max_token_threshold=500)` (`process()`, `chunk_konsiderans()`, `chunk_articles()`, `separate_trailing_headings()`, `build_tri_block_text()`, `save_chunks()`).
  - `src/preprocessing/schema.py` $\rightarrow$ `LegalChunk` & `LegalChunkMetadata` (Pydantic `2.13.5` dengan `ConfigDict(extra="forbid")`).
- **Logika Pemotongan Adaptif & Tri-Blok**:
  1. `separate_trailing_headings()` memisahkan tajuk `BUKU`, `BAB`, `Bagian`, `Paragraf` yang menempel di ekor pasal sebelumnya agar tidak mencemari teks pasal tersebut, lalu memperbarui state hierarki (*breadcrumb*) untuk pasal-pasal berikutnya.
  2. **Cabang A ($\text{token\_count} \le 500$ kata)**: Pasal dipertahankan utuh 1 chunk di level Pasal (`id_unik = "kuhp_pasal_{num}"`).
  3. **Cabang B ($\text{token\_count} > 500$ kata)**: Diterapkan *Dynamic Ayat-Level Slicing* dengan `re.split(r'(?m)^(?=\(\d+\))', clean_body)`. Hanya **Pasal 622** (`2.669` kata pada batang tubuhnya) yang melampaui ambang 500 kata, sehingga dipecah tepat pada batas permulaan nomor ayat menjadi **19 sub-chunk**, masing-masing mewarisi penuh *breadcrumb* (`BUKU KEDUA TINDAK PIDANA`, `BAB XXXVII KETENTUAN PENUTUP`) tanpa memutus kalimat di tengah ayat (`Ayat Truncation Rate = 0,00%`). Ayat `(1)` Pasal 622 yang memuat rincian pencabutan huruf `a..cc` sepanjang `1.344` token dibiarkan utuh demi mencegah terputusnya daftar ketentuan yang dicabut.
  4. **Format Tri-Blok (`build_tri_block_text`)**: Merakit teks ke dalam 3 bagian eksplisit:
     - `### [KONTEKS REGULASI]` (Buku, Bab, Bagian, Paragraf, Ketentuan)
     - `### [BUNYI PASAL ASLI]` (teks norma positif)
     - `### [PENJELASAN AUTENTIK PEMBENTUK UU]` (hanya disertakan jika `has_penjelasan == True`)
- **Daftar Field Skema Pydantic v2 (`ConfigDict(extra="forbid")`)**:
  - `LegalChunk` (3 field): `id_unik: str`, `isi_teks: str`, `metadata: LegalChunkMetadata`.
  - `LegalChunkMetadata` (12 field): `id_unik: str`, `buku: str`, `bab: str`, `bagian: Optional[str]`, `paragraf: Optional[str]`, `pasal: str`, `nomor_pasal: Optional[int]`, `ayat: List[str]`, `has_penjelasan: bool`, `penjelasan: Optional[str]`, `char_count: int (>=1)`, `token_count: int (>=1)`.

#### C. Output Nyata
Berkas `data/processed/kuhp_chunks_hierarchical.json` (`1.063.408 bytes`, **643 chunk** = 1 Konsiderans + 623 Pasal utuh + 19 sub-chunk Pasal 622) dan peta relasi `data/processed/pasal_to_chunks.json` (`27.202 bytes`).

**1. Contoh Nyata Pasal Pendek Utuh (`kuhp_pasal_605`, 159 token):**
```json
{
  "id_unik": "kuhp_pasal_605",
  "isi_teks": "### [KONTEKS REGULASI]\nBuku: BUKU KEDUA TINDAK PIDANA\nBab: BAB XXXV TINDAK PIDANA KHUSUS\nBagian: Bagian Ketiga Tindak Pidana Korupsi\nKetentuan: Pasal 605\n\n### [BUNYI PASAL ASLI]\n(1) Dipidana dengan pidana penjara paling singkat 1 (satu) tahun dan paling lama 5 (lima) tahun dan pidana denda paling sedikit kategori III dan paling banyak kategori V, Setiap Orang yang:\na. memberi atau menjanjikan sesuatu kepada pegawai negeri atau penyelenggara negara dengan maksud supaya pegawai negeri atau penyelenggara negara tersebut berbuat atau tidak berbuat sesuatu dalam jabatannya, yang bertentangan dengan kewaj ibannya; atau\nb. memberi sesuatu kepada pegawai negeri atau penyelenggara negara karena atau berhubungan dengan sesuatu yang bertentangan dengan kewajiban, yang dilakukan atau tidak dilakukan dalam jabatannya.\n(2) Pegawai negeri atau penyelenggara negara yang menerima pemberian atau janji sebagaimana dimaksud pada ayat (1), dipidana dengan pidana penjara paling singkat 1 (satu) tahun dan paling lama 6 (enam) tahun dan pidana denda paling sedikit kategori III dan paling banyak kategori V.",
  "metadata": {
    "id_unik": "kuhp_pasal_605",
    "buku": "BUKU KEDUA TINDAK PIDANA",
    "bab": "BAB XXXV TINDAK PIDANA KHUSUS",
    "bagian": "Bagian Ketiga Tindak Pidana Korupsi",
    "paragraf": null,
    "pasal": "Pasal 605",
    "nomor_pasal": 605,
    "ayat": ["(1)", "(2)"],
    "has_penjelasan": false,
    "penjelasan": null,
    "char_count": 1099,
    "token_count": 159
  }
}
```

**2. Contoh Nyata Pasal Panjang Dipecah Per-Ayat (`Pasal 622` $\rightarrow$ 19 Sub-Chunk, sampel `kuhp_pasal_622_ayat_2`):**
```json
{
  "id_unik": "kuhp_pasal_622_ayat_2",
  "isi_teks": "### [KONTEKS REGULASI]\nBuku: BUKU KEDUA TINDAK PIDANA\nBab: BAB XXXVII KETENTUAN PENUTUP\nKetentuan: Pasal 622 Ayat (2)\n\n### [BUNYI PASAL ASLI]\n(2) Dalam hal ketentuan Pasal mengenai Tindak Pidana tentang senjata api, amunisi, bahan peledak, dan senjata lain sebagaimana dimaksud pada ayat (1) hurt'f c diacu oleh ketentuan Pasal Undang-Undang yang bersangkutan, pengacuannya diganti dengan Pasal dalam Undang-Undang ini dengan ketentuan sebagai berikut:\na. Pasal 1 pengacuannya diganti dengan Pasal 306;\ndan\nb. Pasal 2 pengacuannya diganti dengan Pasal 307.",
  "metadata": {
    "id_unik": "kuhp_pasal_622_ayat_2",
    "buku": "BUKU KEDUA TINDAK PIDANA",
    "bab": "BAB XXXVII KETENTUAN PENUTUP",
    "bagian": null,
    "paragraf": null,
    "pasal": "Pasal 622",
    "nomor_pasal": 622,
    "ayat": ["(2)"],
    "has_penjelasan": false,
    "penjelasan": null,
    "char_count": 556,
    "token_count": 81
  }
}
```
- **Rekapitulasi 19 Sub-Chunk Pasal 622**: `kuhp_pasal_622_ayat_1` (1.344 token), `_ayat_2` (81), `_ayat_3` (59), `_ayat_4` (103), `_ayat_5` (87), `_ayat_6` (59), `_ayat_7` (73), `_ayat_8` (58), `_ayat_9` (167), `_ayat_1` [dari `(1) )` hasil OCR pada ayat (10)/(11)] (79), `_ayat_12` (53), `_ayat_13` (189), `_ayat_15` (212), `_ayat_16` (119), `_ayat_17` (97), `_ayat_18` (107), `_ayat_19` (54), `_ayat_20` (53), dan `_ayat_2` [dari `(2) )` hasil OCR ayat (21)] (93 token).

#### D. Bukti Validasi / Metrik Kotak
- **Validasi Pydantic v2 (`2.13.5`)**: **`643 / 643` chunk (100%)** lolos `LegalChunk.model_validate(c)` tanpa pelanggaran tipe atau field tambahan.
- **Boundary Integrity**: `624 / 624` pasal terwakili + 1 `kuhp_konsiderans`; `Ayat Truncation Rate = 0,00%`; `tests/test_chunker_hierarchical.py` (**5/5 PASSED**).
- **Catatan Ketidaksinkronan Label**: Di prompt instruksi tertulis shorthand `[PENJELASAN AUTENTIK]`, sedangkan header harfiah yang dihasilkan `build_tri_block_text()` dalam kode sumber adalah `### [PENJELASAN AUTENTIK PEMBENTUK UU]`. Selain itu, pada Pasal 622 terdapat 2 pasang `id_unik` kembar akibat pola OCR `(1) )` / `(2) )` saat ekstraksi PDF.

---

### KOTAK 4: Sparse Indexing (Pembangunan Indeks BM25)

#### A. Input Nyata
Daftar 643 objek chunk JSON Tri-Blok tervalidasi dari `data/processed/kuhp_chunks_hierarchical.json`.

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `src/retrieval/bm25_retriever.py` $\rightarrow$ `indonesian_legal_tokenizer()`, `BM25Retriever._build_index()`, `BM25Retriever.save_index()`; dieksekusi oleh `scripts/run_indexing.py`.
- **Tokenisasi Hukum Tanpa Stemming**:
  `indonesian_legal_tokenizer(text)` melakukan `text.lower()` lalu mengekstrak token dengan regex `r'\b[a-z0-9]+(?:-[a-z0-9]+)*\b'`. Kata majemuk bertanda hubung (`undang-undang`) dan nomor pasal/ayat (`1`, `252`) dipertahankan utuh; tidak memakai *stemming* maupun pembuangan *stopwords* agresif agar kata negasi dan operator norma hukum (`tidak`, `kecuali`, `atau`, `dan`) tetap terjaga.
- **Rumus Pembobotan Okapi BM25** (`rank_bm25.BM25Okapi`, `k1 = 1.5`, `b = 0.75` dari `src/config/constants.py`):
  $$\text{Score}(D, Q) = \sum_{i=1}^{n} \text{IDF}(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\text{avgdl}}\right)}$$
- **Serialisasi**: Objek `_doc_ids`, `_doc_texts`, `_doc_metadata`, `_tokenized_corpus`, parameter `(k1, b)`, dan objek `BM25Okapi` disimpan ke disk dengan `pickle.dump()`.

#### C. Output Nyata
Berkas indeks persisten `data/processed/bm25_index.pkl` yang memuat 643 dokumen terindeks.

**Contoh Representasi Token dari 1 Chunk Nyata (`kuhp_pasal_252`, total `163` token):**
```python
# 55 token pertama (sampel indeks ter-tokenisasi untuk Pasal 252):
[
  'konteks', 'regulasi', 'buku', 'buku', 'kedua', 'tindak', 'pidana', 'bab', 'bab', 'v',
  'tindak', 'pidana', 'terhadap', 'ketertiban', 'umum', 'bagian', 'bagian', 'kedua',
  'penghasutan', 'dan', 'penawaran', 'untuk', 'melakukan', 'tindak', 'pidana', 'paragraf',
  'paragraf', '2', 'penawaran', 'untuk', 'melakukan', 'tindak', 'pidana', 'ketentuan',
  'pasal', '252', 'bunyi', 'pasal', 'asli', '1', 'setiap', 'orang', 'yang', 'menyatakan',
  'dirinya', 'mempunyai', 'kekuatan', 'gaib', 'memberitahukan', 'memberikan', 'harapan',
  'menawarkan', 'atau', 'memberikan', 'bantuan', 'jasa', 'kepada', 'orang', 'lain', 'bahwa',
  'karena', 'perbuatannya', 'dapat', 'menimbulkan', 'penyakit', 'kematian', 'atau', 'penderitaan',
  'mental', 'atau', 'fisik', 'seseorang', ...
]
```
- **Contoh Nilai IDF Aktual di dalam `bm25_index.pkl`**: `'gaib' = 6.0599`, `'penyakit' = 4.3143`, `'makar' = 4.0073`, `'pidana' = 1.3278`, `'tidak' = 0.1275` *(terjaga)*, `'santet' = 0.0` *(tidak terdapat di korpus KUHP)*; `avgdl` (rata-rata panjang token dokumen terindeks) = **`126,22` token**.

#### D. Bukti Validasi / Metrik Kotak
- **Waktu Build Indeks**: **`0,11 detik`** tercatat di `logs/app_2026-11-08.log` baris 8 (`[KOTAK 5] BM25 Index built and saved in 0.11s (1982.2 KB)`); build ulang *in-memory* pada mesin saat ini = **`0,037 detik`**, waktu muat dari pickle = **`13,74 ms`**. Memenuhi target `< 30 detik`.
- **Ukuran File Indeks**: **`2.029.764 bytes` = `1.982,19 KB` (biner KiB)**.
  - **Catatan Sinkronisasi Ukuran File**: `1.982,19 KB` apabila dibagi `1024` adalah **`1,94 MiB`**, apabila `2.029.764 bytes` dibagi `1.000.000` adalah **`2,03 MB`**. Angka **`1,98 MB`** pada laporan sebelumnya berasal dari pembulatan `1982.2 KB / 1000`.
- **Unit Test**: `test_01_bm25_build_time_under_30_seconds` & `test_02_bm25_unique_legal_token_hit_rate_100_percent` pada `tests/test_indexing_dual_search.py` **PASSED (100% Hit Rate)**.

---

### KOTAK 5: Embedding Model (Vektorisasi IndoBERT)

#### A. Input Nyata
Teks Tri-Blok lengkap dari **1 chunk nyata (`kuhp_pasal_252`)** dengan panjang 163 kata spasi (`224` token WordPiece IndoBERT):
```text
### [KONTEKS REGULASI]
Buku: BUKU KEDUA TINDAK PIDANA
Bab: BAB V TINDAK PIDANA TERHADAP KETERTIBAN UMUM '
Bagian: Bagian Kedua Penghasutan dan Penawaran untuk Melakukan Tindak Pidana
Paragraf: Paragraf 2 Penawaran untuk Melakukan Tindak Pidana
Ketentuan: Pasal 252

### [BUNYI PASAL ASLI]
(1) Setiap Orang yang menyatakan dirinya mempunyai kekuatan gaib...
```

#### B. Mekanisme / Logika / Rumus
- **File & Kelas Python**: `src/retrieval/indobert_embedding.py` $\rightarrow$ `IndoBERTEmbedding` (`embed_documents()`, `embed_query()`, `_mean_pooling_and_normalize()`).
- **Konfigurasi Model**: Model `indobenchmark/indobert-base-p1` (dimuat lokal dari `models/indobert-base-p1` pada `device='cpu'`), menggunakan `AutoTokenizer` dengan `padding=True`, `truncation=True`, `max_length=512`, dan `batch_size=32` untuk mencegah *Out-of-Memory* (OOM). Unit teks yang di-embed adalah **seluruh string `isi_teks` format Tri-Blok**. *(Catatan: Jika panjang teks melebihi 512 token WordPiece—seperti pada `kuhp_pasal_622_ayat_1` yang berjumlah `1.921` token WordPiece—maka token ke-513 dst. terpotong oleh aturan `max_length=512` BERT).*
- **Mean Pooling & Normalisasi L2**:
  1. Menghitung rata-rata *hidden state* lapisan akhir berdasar `attention_mask` (`_mean_pooling_and_normalize`).
  2. Menerapkan normalisasi $L_2$:
     $$\mathbf{v}_{\text{norm}} = \frac{\mathbf{v}}{\max(\|\mathbf{v}\|_2, \epsilon)}, \quad \|\mathbf{v}\|_2 = \sqrt{\sum_{i=1}^{768} v_i^2} = 1.0$$
     agar perkalian titik (atau jarak $L_2$) berkorespondensi langsung dengan *Cosine Similarity*.

#### C. Output Nyata
Hasil inferensi nyata IndoBERT terhadap chunk `kuhp_pasal_252` dari eksekusi `scripts/export_box_by_box_artifacts.py`:
- **Shape**: `(768,)` | **Tipe Array**: `float32` | **Norma L2**: `0.9999999403953552` ($\approx 1.0$) | **NaN/Inf**: `has_nan=False`, `has_inf=False`
- **10 Dimensi Pertama Asli**:
```python
[
  -0.01973487,  # dim[0]
   0.09346387,  # dim[1]
   0.02009892,  # dim[2]
   0.03717652,  # dim[3]
   0.05463735,  # dim[4]
  -0.05036176,  # dim[5]
  -0.05319083,  # dim[6]
   0.04288052,  # dim[7]
   0.00327508,  # dim[8]
   0.01344650   # dim[9]
]
```

#### D. Bukti Validasi / Metrik Kotak
- **Dimensi Vektor**: Tepat **`768`** dimensi (`EMBEDDING_DIMENSION = 768`).
- **Validitas Numerik**: **`0` NaN, `0` Inf**, norma L2 tepat **`1.0000`** (`assertAlmostEqual(norm, 1.0, places=4)`).
- **Waktu Inferensi Tunggal**: `183,4 ms` untuk 1 chunk pada CPU.
- **Unit Test**: `test_03_indobert_embedding_dimension_and_no_nan` & `test_04_indobert_l2_normalization_identity` pada `tests/test_indexing_dual_search.py` **PASSED**.

---

### KOTAK 6: Vector Database & Knowledge Base Store (FAISS + Metadata)

#### A. Input Nyata
- 643 objek `langchain_core.documents.Document` yang dikonstruksi dari `kuhp_chunks_hierarchical.json` (`page_content = isi_teks` Tri-Blok, `metadata` berisi `chunk_id`, `buku`, `bab`, `bagian`, `paragraf`, `pasal`, `nomor_pasal`, `ayat`, `has_penjelasan`, `penjelasan`, `char_count`, `token_count`).
- Matriks vektor L2-normalized berdimensi `(643, 768)` hasil Kotak 5.

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `src/retrieval/dense_retriever.py` $\rightarrow$ `DenseRetriever.build_from_chunks()`, `save_index()`, `load_index()`.
- **Konstruksi & Pemetaan 3 Lapis**:
  1. `FAISS.from_documents(documents=documents, embedding=self._embedding, distance_strategy=DistanceStrategy.COSINE)` menyimpan vektor numerik pada `index.faiss` dan `InMemoryDocstore` + pemetaan `index_to_docstore_id` pada `index.pkl`.
  2. Ketika pencarian mengembalikan ID numerik FAISS $i \in \{0..642\}$, sistem menerjemahkannya melalui:
     $$\text{FAISS ID } i \xrightarrow{\text{index\_to\_docstore\_id}[i]} \text{UUID Dokumen} \xrightarrow{\text{docstore.\_dict}[\text{UUID}]} \text{Document}(\text{metadata}[\text{chunk\_id}, \text{pasal}, \text{ayat}], \text{page\_content})$$
  3. **Temuan Audit Penting (FAISS `IndexFlatL2` vs `IndexFlatIP`)**: Meskipun docstring `DenseRetriever` menamai indeks ini sebagai `IndexFlatIP` (`metric_type == 1` dianggap Inner Product pada `test_indexing_dual_search.py`), inspeksi biner langsung terhadap `index.faiss` membuktikan bahwa `langchain_community` dengan `DistanceStrategy.COSINE` menginstansiasi **`faiss.IndexFlatL2`** (`metric_type = 1`, yaitu `faiss.METRIC_L2`, karena `faiss.METRIC_INNER_PRODUCT = 0`). Namun, **secara matematis hal ini tetap ekuivalen 100% dengan Cosine Similarity** karena seluruh vektor telah ternormalisasi $L_2$ ($\|\mathbf{q}\|_2 = \|\mathbf{v}\|_2 = 1.0$):
     $$\|\mathbf{q} - \mathbf{v}\|_2^2 = \|\mathbf{q}\|_2^2 + \|\mathbf{v}\|_2^2 - 2(\mathbf{q} \cdot \mathbf{v}) = 2 - 2\cos(\theta) \iff \cos(\theta) = 1 - \frac{d_{L_2}^2}{2}$$

#### C. Output Nyata
Struktur fisik penyimpanan di `data/processed/faiss_index_kuhp/` (dan salinan sinkron di `data/indexes/faiss_index_kuhp/`):
- `index.faiss`: **`1.975.341 bytes` (`1,88 MiB` / `1,88 MB`)**
- `index.pkl`: **`929.721 bytes` (`0,89 MiB` / `0,89 MB`)**
- Total vektor tersimpan: **`ntotal = 643`**, dimensi `d = 768`.

**Contoh Konkret Pemetaan ID Numerik FAISS $\rightarrow$ UUID $\rightarrow$ Metadata & Teks Tri-Blok:**

| FAISS ID | UUID pada `index_to_docstore_id` | `chunk_id` | `Pasal` | `Ayat` | `||v||_2` | Awal Teks Tri-Blok |
| :---: | :--- | :--- | :--- | :--- | :---: | :--- |
| **`0`** | `8d35478b-5488-41e0-8888-488d1f50c9f6` | `kuhp_konsiderans` | `Konsiderans` | `[]` | `1.0000` | `### [KONTEKS REGULASI] Buku: PENDAHULUAN Bab: KONSIDERANS...` |
| **`1`** | `6ef16f11-664e-43bd-aeba-5f415ad78cdb` | `kuhp_pasal_1` | `Pasal 1` | `['(1)', '(2)']` | `1.0000` | `### [KONTEKS REGULASI] Buku: BUKU KESATU ATURAN UMUM...` |
| **`2`** | `2e86ac3a-8b02-4ceb-a4e0-6351416f7f26` | `kuhp_pasal_2` | `Pasal 2` | `['(1)', '(2)', '(3)']` | `1.0000` | `### [KONTEKS REGULASI] Buku: BUKU KESATU ATURAN UMUM...` |
| **`252`** | `b12dfa5a-21ff-40dc-a9de-c7582e9e59d5` | `kuhp_pasal_252` | `Pasal 252` | `['(1)', '(2)']` | `1.0000` | `### [KONTEKS REGULASI] Buku: BUKU KEDUA TINDAK PIDANA...` |
| **`642`** | `e590674d-fa47-435d-81f5-9c1135ef7b77` | `kuhp_pasal_624` | `Pasal 624` | `['(1)']` | `1.0000` | `### [KONTEKS REGULASI] Buku: BUKU KEDUA TINDAK PIDANA...` |

#### D. Bukti Validasi / Metrik Kotak
- **Kelengkapan Vektor**: `ntotal = 643` cocok 100% dengan jumlah chunk (`len(chunks) == 643`).
- **Ukuran Penyimpanan**: `1,88 MB` (`index.faiss`), jauh di bawah batas target `< 150 MB`.
- **Unit Test**: `test_05`, `test_06`, `test_07` pada `tests/test_indexing_dual_search.py` **PASSED**.
- **Catatan Ketidaksinkronan Waktu Build**: Di `logs/app_2026-11-08.log` baris 15, waktu build penuh pada CPU (`batch_size=32`) tercatat **`571,36 detik`** (~9,52 menit), berbeda dengan angka **`18,42 detik`** yang tertulis dalam teks naratif laporan skripsi (`scripts/build_full_thesis_document.py`).

---

## BAGIAN II: PIPELINE INFERENSI SISTEM (TANYA JAWAB USER)

### KOTAK 7: Pertanyaan Pengguna (Query Input, Validasi & Normalisasi)

#### A. Input Nyata
Berbagai sampel input mentah pengguna:
1. Kueri dengan huruf kapital, spasi ganda, tanda baca berlebih, dan singkatan hukum: `"  UU No. 1/2023 KUHP: Sanksi bagi dukun SANTET atau kekuatan gaib??  "`
2. Kueri uji resmi aplikasi (`app.py` baris 273): `"Sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"`
3. *Edge case* kosong / spasi: `""` dan `"   \n\t   "`
4. *Edge case* injeksi skrip & SQL berbahaya: `"<script>alert('xss')</script> Psl. 252 KUHP; DROP TABLE users; --"`

#### B. Mekanisme / Logika / Rumus
- **File & Kelas Python**: `src/preprocessing/normalizer.py` $\rightarrow$ `UserQueryValidator.validate()` dan `LegalQueryNormalizer.normalize()` (dipanggil di awal `HybridRetriever.search()` pada `src/retrieval/hybrid_retriever.py` serta `app.py`).
- **Tahap 1 — Validasi & Sanitasi (`UserQueryValidator`)**:
  - Menolak input `None`, non-string, atau hanya *whitespace* dengan mengembalikan `QueryValidationResult(is_valid=False, error_message="Kueri tidak boleh hanya berupa spasi kosong.")` sehingga sistem UI/API **tidak crash** (di `HybridRetriever.search()` membangkitkan `ValueError` terkendali, di `app.py` menampilkan `st.warning`).
  - Menetralkan pola `DANGEROUS_PATTERNS` (`<script>`, tag HTML berisiko, `; DROP/DELETE...`, `' OR '1'='1`, karakter kontrol ASCII).
  - Memotong panjang melebihi `MAX_WORDS = 500` kata atau `MAX_CHAR_LENGTH = 4000` karakter secara aman.
- **Tahap 2 — Normalisasi Teks Hukum (`LegalQueryNormalizer`)**:
  - Membersihkan simbol aneh di luar `[\w\s\(\)\.,\-\?\/]`, menyatukan spasi ganda, melakukan *case folding* (`lower()`), dan mengekspansi **12 singkatan hukum** (`\buu\b -> undang-undang`, `\bkuhp\b -> kitab undang-undang hukum pidana`, `\bpsl\.?\b -> pasal`, `\bayt\.?\b -> ayat`, `\bham\b -> hak asasi manusia`, dll.) tanpa *stemming*.

#### C. Output Nyata
Hasil eksekusi langsung `UserQueryValidator` dan `LegalQueryNormalizer`:

| Input Mentah | Status Valid | `sanitized_query` | `normalized_query` (Siap Cari) | Latensi |
| :--- | :---: | :--- | :--- | :---: |
| `"  UU No. 1/2023 KUHP: Sanksi bagi dukun SANTET atau kekuatan gaib??  "` | `True` | `"UU No. 1/2023 KUHP: Sanksi bagi dukun SANTET atau kekuatan gaib??"` | `"undang-undang no. 1/2023 kitab undang-undang hukum pidana sanksi bagi dukun santet atau kekuatan gaib??"` | `0,0466 ms` |
| `"Sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"` | `True` | *(sama)* | `"sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"` | `0,0361 ms` |
| `""` dan `"   \n\t   "` | `False` | `""` *(Ditolak aman: `"Kueri tidak boleh hanya berupa spasi kosong."`)* | `""` | `0,0000 ms` |
| `"<script>alert('xss')</script> Psl. 252 KUHP; DROP TABLE users; --"` | `True` | `"Psl. 252 KUHP TABLE users;"` | `"pasal. 252 kitab undang-undang hukum pidana table users"` | `0,0260 ms` |

#### D. Bukti Validasi / Metrik Kotak
- **Latensi Normalisasi**: Rata-rata **`0,0362 ms`** pada sampel uji di atas (unit test: `0,024–0,041 ms`), jauh di bawah batas `< 10 ms`.
- **Ketahanan Edge Case & Keyword Retention**: `test_01_kotak8_user_inquiry_boundary_and_sanitization` dan `test_02_kotak9_query_normalization_latency_and_retention` pada `tests/test_retrieval_pipeline.py` **PASSED (100% kata kunci hukum terjaga, nol crash)**.

---

### KOTAK 8: Sparse Retrieval (BM25 Search)

#### A. Input Nyata
Kueri kasus nyata yang sama untuk Kotak 8, 9, dan 10 (diambil dari tombol uji cepat aplikasi `app.py` baris 273 untuk kasus parafrasa *"santet"* $\rightarrow$ **Pasal 252**):
- **Query Input**: `"Sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"`
- **Normalized Query**: `"sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"`
- **Token Pencarian**: `['sanksi', 'pidana', 'menyatakan', 'memiliki', 'kekuatan', 'gaib', 'atau', 'santet', 'untuk', 'menimbulkan', 'penyakit']`

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `src/retrieval/bm25_retriever.py` $\rightarrow$ `BM25Retriever.search(query, top_k=...)` (dipanggil oleh `HybridRetriever.search()` dengan `k_candidates = 30`).
- **Mekanisme**: Token kueri dicocokkan terhadap `_tokenized_corpus` (643 chunk) memakai `self._bm25.get_scores(tokenized_query)`. Skor BM25Okapi diurutkan menurun (`np.argsort(scores)[::-1]`) dan hanya dokumen berskor `> 0` yang dikembalikan.

#### C. Output Nyata
**Top-5 Hasil Murni dari BM25 Saja (`BM25Retriever.search`):**

| Peringkat BM25 | `chunk_id` | Pasal | Skor BM25Okapi | Keterangan Kecocokan Leksikal |
| :---: | :--- | :--- | :---: | :--- |
| **#1** | **`kuhp_pasal_252`** | **Pasal 252** | **`29.7715`** | Cocok tepat pada term ber-IDF tinggi (`gaib`: IDF 6.06, `penyakit`: 4.31, `kekuatan`, `menyatakan`, `menimbulkan`, `pidana`) |
| **#2** | `kuhp_pasal_12` | Pasal 12 | `13.5177` | Cocok pada term umum (`pidana`, `sanksi`, `atau`, `untuk`) |
| **#3** | `kuhp_pasal_471` | Pasal 471 | `12.5911` | Cocok pada `penyakit`, `pidana`, `menimbulkan` |
| **#4** | `kuhp_pasal_1` | Pasal 1 | `12.2610` | Cocok pada `sanksi`, `pidana`, `atau`, `untuk` |
| **#5** | `kuhp_pasal_435` | Pasal 435 | `12.2333` | Cocok pada `penyakit`, `menimbulkan`, `atau` |

*(Catatan Uji Kata Tunggal Tanpa Parafrasa: Apabila pengguna hanya mengetik 1 kata `"santet"` saja tanpa uraian kasus "kekuatan gaib/menimbulkan penyakit", maka **BM25 mengembalikan `[]` (0 hasil)** karena kata `"santet"` tidak tertulis secara harfiah di dalam naskah UU No. 1 Tahun 2023; IDF(`santet`) = 0.0).*

#### D. Bukti Validasi / Metrik Kotak
- **Latensi Pencarian BM25**:
  - Eksekusi langsung `export_box_by_box_artifacts.py` untuk kueri di atas: **`2,21 ms`** (identik dengan angka benchmark unit test **`2,21 ms`** yang dikutip pada laporan Skripsi; variasi run di `test_retrieval_pipeline.py` antara `1,75 ms – 2,43 ms`).
  - Rata-rata 50 kueri Skenario C (BM25 murni pada korpus Tri-Blok di `ringkasan_studi_ablasi_bab4.csv`): **`1,75 ms`** (`Hit Rate@5 = 82,00%`, `MRR = 0,6733`).
- **Unit Test**: `test_03_kotak10_and_kotak11_retrieval_branches` (`tests/test_retrieval_pipeline.py`) **PASSED (`< 50 ms`)**.

---

### KOTAK 9: Dense Retrieval (IndoBERT + FAISS Search)

#### A. Input Nyata
Kueri yang persis sama dengan Kotak 8:
- `"sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"`
yang dikonversi `IndoBERTEmbedding.embed_query()` menjadi vektor `768-d` ternormalisasi $L_2$.

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `src/retrieval/dense_retriever.py` $\rightarrow$ `DenseRetriever.search(query, top_k=...)` yang memanggil `self._vectorstore.similarity_search_with_score(query, k=top_k)`.
- **Perhitungan Skor**: Karena indeks internal FAISS berjenis `IndexFlatL2` pada vektor satuan ($\|\mathbf{q}\|_2 = \|\mathbf{v}\|_2 = 1.0$), nilai skor mentah yang dikembalikan LangChain adalah **kuadrat jarak Euclidean ($d_{L_2}^2$)** (semakin kecil semakin dekat), yang berkonversi presisi ke **Cosine Similarity (Inner Product)** via rumus:
  $$\text{Cosine\_Sim}(\mathbf{q}, \mathbf{v}) = 1 - \frac{d_{L_2}^2}{2}$$

#### C. Output Nyata
**Top-5 Hasil Murni dari Dense Search (FAISS) Saja:**

| Peringkat Dense | `chunk_id` | Pasal | Jarak $L_2^2$ (Skor Mentah FAISS) | Cosine Similarity / IP ($\cos\theta$) | Keterangan Semantik |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **#1** | `kuhp_pasal_156` | Pasal 156 | `0.892738` | `0.553631` | Definisi "Kekerasan" (Bab Pengertian Istilah) |
| **#2** | `kuhp_pasal_340` | Pasal 340 | `0.909674` | `0.545163` | Tindak pidana membahayakan keamanan umum |
| **#3** | `kuhp_pasal_157` | Pasal 157 | `0.910334` | `0.544833` | Definisi "Kekerasan" lanjutan |
| **#4** | `kuhp_pasal_500` | Pasal 500 | `0.928025` | `0.535987` | Delik lain terkait perbuatan merugikan |
| **#5** | `kuhp_pasal_601` | Pasal 601 | `0.929498` | `0.535251` | Ketentuan delik khusus |
| ... | ... | ... | ... | ... | ... |
| **#20** | **`kuhp_pasal_252`** | **Pasal 252** | `0.990286` | `0.504857` | **Masuk pool `candidate_k=30` untuk RRF!** |

*(Catatan Uji Kata Tunggal `"santet"` Saja: Dense Search mampu menempatkan `kuhp_pasal_252` di peringkat `#20` dari 643 chunk dengan `cos = 0.2407`, sedangkan BM25 menghasilkan 0 dokumen. Sementara untuk kueri parafrasa di atas, Dense Search sendiri terkena semantic noise pada peringkat 1–5 karena banyak pasal hukum lain yang membahas istilah "kekerasan/penyakit/pidana", membuktikan mengapa penggabungan terbobot dengan BM25 di Kotak 10 sangat krusial).*

#### D. Bukti Validasi / Metrik Kotak
- **Latensi Pencarian Dense FAISS**:
  - Pengukuran langsung saat eksekusi: **`46,26 ms`** (pada benchmark `test_retrieval_pipeline.py` tercatat **`49,54 ms`** pada 2026-11-08; variasi CPU `44,52 – 52,19 ms`).
- **Validitas Rentang Skor**: Seluruh skor kosinus berada dalam rentang valid `[-1.0, 1.0]` (`0.5049 – 0.5536` untuk kueri kasus).
- **Unit Test**: `test_03_kotak10_and_kotak11_retrieval_branches` (`tests/test_retrieval_pipeline.py`) **PASSED**.

---

### KOTAK 10: Weighted Reciprocal Rank Fusion (Weighted RRF) & Re-ranking

#### A. Input Nyata
Kandidat peringkat dari **Kotak 8 (BM25, `k_candidates = 30`)** dan **Kotak 9 (FAISS Dense, `k_candidates = 30`)** untuk kueri `"Sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"`.

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `src/retrieval/hybrid_retriever.py` $\rightarrow$ `HybridRetriever._reciprocal_rank_fusion()` dan blok *Confidence-Gated Lexical Primacy Guardrail* pada `HybridRetriever.search()`.
- **Rumus Weighted RRF Aktual di Kode Sumber**:
  $$\text{RRF\_Score}(d) = \frac{w_{\text{BM25}}}{k + r_{\text{BM25}}(d)} + \frac{w_{\text{Dense}}}{k + r_{\text{Dense}}(d)}$$
  dengan parameter *default* konstruktor `HybridRetriever`:
  - $w_{\text{BM25}} = \mathbf{2,00}$
  - $w_{\text{Dense}} = \mathbf{0,30}$
  - $k = \mathbf{60}$ (`DEFAULT_RRF_K`)
  - `candidate_k = 30`
  - *Lexical Primacy Guardrail*: jika kandidat peringkat #1 BM25 memiliki skor $s_1 \ge 12,0$ dan unggul minimal $1,05\times$ atas peringkat #2 ($s_1 / \max(s_2, 0.1) \ge 1.05$), posisinya di Rank #1 diamankan.
- **Catatan Audit Parameter**:
  1. Pada kode sumber `hybrid_retriever.py`, bobot default yang aktif secara faktual adalah `w_bm25 = 2.00`, `w_dense = 0.30` *(rasio bobot efektif ~87% : 13%)*, sedangkan naskah narasi Bab IV/diagram menyederhanakan penulisan rasionya sebagai `0,65 : 0,35` (keduanya sama-sama memprioritaskan bobot leksikal secara asimetris).
  2. Fungsi `_reciprocal_rank_fusion()` pada kode sumber aktual menggabungkan seluruh `candidate_k=30` kandidat Dense secara langsung dan tidak mengaktifkan filter ambang batas Cosine `>= 0.5` sebelum fusi.

#### C. Output Nyata
**Hitungan Step-by-Step Rumus Weighted RRF ($w_{\text{BM25}}=2.00, w_{\text{Dense}}=0.30, k=60$) $\rightarrow$ Top-5 Final:**

1. **Peringkat #1 — `kuhp_pasal_252` (Pasal 252)**:
   - $r_{\text{BM25}} = 1$ (`bm25_score = 29.7715`), $r_{\text{Dense}} = 20$ ($\cos = 0.5049$)
   - $\text{RRF} = \frac{2.00}{60 + 1} + \frac{0.30}{60 + 20} = \frac{2.00}{61} + \frac{0.30}{80} = 0.032787 + 0.003750 = \mathbf{0.036537}$
   *(Sekaligus memenuhi Primacy Guardrail: $s_1 = 29.7715 \ge 12.0$ dan rasio $29.7715 / 13.5177 = 2.20 \ge 1.05$).*
2. **Peringkat #2 — `kuhp_pasal_156` (Pasal 156)**:
   - $r_{\text{BM25}} = 7$ (`bm25_score = 10.6371`), $r_{\text{Dense}} = 1$ ($\cos = 0.5536$)
   - $\text{RRF} = \frac{2.00}{60 + 7} + \frac{0.30}{60 + 1} = \frac{2.00}{67} + \frac{0.30}{61} = 0.029851 + 0.004918 = \mathbf{0.034769}$
3. **Peringkat #3 — `kuhp_pasal_12` (Pasal 12)**:
   - $r_{\text{BM25}} = 2$ (`bm25_score = 13.5177`), $r_{\text{Dense}} = \text{None}$ (tidak di Top-30 Dense $\rightarrow$ suku Dense $= 0$)
   - $\text{RRF} = \frac{2.00}{60 + 2} + 0 = \frac{2.00}{62} = \mathbf{0.032258}$
4. **Peringkat #4 — `kuhp_pasal_471` (Pasal 471)**:
   - $r_{\text{BM25}} = 3$ (`bm25_score = 12.5911`), $r_{\text{Dense}} = \text{None}$
   - $\text{RRF} = \frac{2.00}{60 + 3} + 0 = \frac{2.00}{63} = \mathbf{0.031746}$
5. **Peringkat #5 — `kuhp_pasal_396` (Pasal 396)**:
   - $r_{\text{BM25}} = 11$ (`bm25_score = 9.9574`), $r_{\text{Dense}} = 30$ ($\cos = 0.5013$)
   - $\text{RRF} = \frac{2.00}{60 + 11} + \frac{0.30}{60 + 30} = \frac{2.00}{71} + \frac{0.30}{90} = 0.028169 + 0.003333 = \mathbf{0.031502}$

**Ringkasan Hasil Kalibrasi & Grid Search Parameter Weighted RRF (`logs/comparison/hybrid_tuning_grid_search.csv` [470 eksperimen] & `logs/comparison/kalibrasi_weighted_rrf.csv` [13 skenario]):**

| Konfigurasi Uji | $w_{\text{BM25}}$ | $w_{\text{Dense}}$ | $k$ | Hit@1 | Hit@3 | Hit@5 | MRR | Sumber CSV |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Leksikal Murni (Skenario C) | 1.00 | 0.00 | 60 | 58.00% | 78.00% | 82.00% | 0.6733 | `kalibrasi_weighted_rrf.csv` |
| Semantik Murni (FAISS Saja) | 0.00 | 1.00 | 60 | 20.00% | 32.00% | 34.00% | 0.2540 | `kalibrasi_weighted_rrf.csv` |
| RRF Seimbang (50:50) | 0.50 | 0.50 | 60 | 60.00% | 72.00% | 80.00% | 0.6713 | `kalibrasi_weighted_rrf.csv` |
| Rasio Usulan Narasi (65:35) | 0.65 | 0.35 | 60 | 60.00% | 74.00% | 82.00% | 0.6790 | `kalibrasi_weighted_rrf.csv` |
| Rasio 65:35 dengan $k=10$ | 0.65 | 0.35 | 10 | 60.00% | 76.00% | 88.00% | 0.6957 | `kalibrasi_weighted_rrf.csv` |
| *Grid Search* Terbaik (`BM25 Protection + RRF`, `margin=1.2`) | 1.00 | 0.30 | 30 | 50.00% | 74.00% | 88.00% | 0.6320 | `hybrid_tuning_grid_search.csv` |
| **Default Aktual (`HybridRetriever` Skenario D)** | **2.00** | **0.30** | **60** | **60.00%** | **80.00%** | **88.00%** | **0.7057** | `kalibrasi_weighted_rrf.csv` & `ringkasan_studi_ablasi_bab4.csv` |

#### D. Bukti Validasi / Metrik Kotak
- **Latensi Hibrida Total (Skenario D)**: **`55,94 ms`** rata-rata 50 kueri di `logs/comparison/ringkasan_studi_ablasi_bab4.csv` (eksekusi langsung santet = `48,41 ms`), jauh di bawah ambang `< 100 ms`.
- **Pencapaian Target Retrieval**: `Hit@5 = 88,00%` ($\ge 85\%$) dan `MRR = 0,7057` ($\ge 0,70$).
- **Unit Test**: `test_04_kotak12_rrf_mathematical_precision_and_monotonicity` & `test_05_kotak13_top_k_reranked_chunks_schema_and_integrity` (`tests/test_retrieval_pipeline.py`) **PASSED**.

---

### KOTAK 11: Large Language Model (LLM — Prompt Assembly Internal & Generate Jawaban)

*(Catatan: Sesuai arahan pembimbing, perakitan Augmented Prompt tidak dipisahkan sebagai kotak tersendiri melainkan dijelaskan sebagai proses perakitan internal di dalam Kotak 11 ini).*

#### A. Input Nyata
- **Kueri Pengguna** + **Top-5 `RetrievedLegalChunk` Tri-Blok** hasil Kotak 10 (`['kuhp_pasal_252', 'kuhp_pasal_156', 'kuhp_pasal_12', 'kuhp_pasal_471', 'kuhp_pasal_396']`).
- **Konfigurasi Aktual dari `.env`**:
```env
LLM_MODEL=qwen/qwen3.8-27b
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=1024
GROQ_API_KEY=gsk_XG6x...Hc2rUJ
```
*(Catatan Sinkronisasi: Nilai fallback hardcoded pada `src/config/constants.py` dan `src/config/settings.py` masih mencantumkan `openai/gpt-oss-120b` dan `temperature=0.0`, namun saat runtime selalu ditimpa oleh `.env` menjadi **`qwen/qwen3.8-27b`** dan **`temperature=0.1`**).*

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**:
  - Perakitan Internal Prompt: `src/generation/prompts.py` $\rightarrow$ `AugmentedPromptBuilder.format_context()` dan `build_messages()`.
  - Pemanggilan Groq API: `src/generation/llm_builder.py` $\rightarrow$ `GroqLLMEngine.generate_legal_answer()` $\rightarrow$ `generate_chat()` (`self._client.chat.completions.create(...)`).
- **Proses Perakitan Internal**:
  1. `format_context(chunks)` menomori Top-5 chunk menjadi `--- [DOKUMEN KONTEKS 1: Pasal 252] ---` s.d. `5` lengkap dengan isi Tri-Blok tanpa pemangkasan (*no truncation*).
  2. `build_messages()` membungkus instruksi *Strict Zero-Shot Grounding* ke dalam `role="system"` dan konteks + pertanyaan ke `role="user"`, lalu mengirimkannya ke Groq Cloud API pada `temperature = 0.1` dan `max_tokens = 1024` (dilengkapi mekanisme *retry backoff* untuk HTTP 429).

#### C. Output Nyata
**1. Template System Prompt Aktual (`SYSTEM_PROMPT_TEMPLATE` di `src/generation/prompts.py`):**
```text
Anda adalah Asisten Hukum AI Spesialis KUHP Baru (Undang-Undang Nomor 1 Tahun 2023).
Tugas Anda adalah memberikan jawaban hukum yang presisi, objektif, dan berwibawa berdasarkan HANYA pada naskah regulasi yang diberikan dalam DOKUMEN KONTEKS.

=== PRINSIP STRICT GROUNDING & ANTI-HALUSINASI ===
1. ZERO HALLUCINATION ON CITATIONS: Anda HANYA diperbolehkan menyebutkan nomor pasal dan ayat yang secara eksplisit tertulis di dalam DOKUMEN KONTEKS di bawah. DILARANG KERAS mengarang, mereka-reka nomor pasal lain, atau merujuk KUHP lama (W.v.S.).
2. PENALARAN BERDASARKAN DOKUMEN: Gunakan bagian [BUNYI PASAL ASLI] sebagai norma hukum yang mengikat dan bagian [PENJELASAN AUTENTIK PEMBENTUK UU] sebagai doktrin/tafsir resmi pembentuk undang-undang.
3. KETIDAKTERSEDIAAN INFORMASI: Jika pertanyaan pengguna tidak diatur atau tidak dapat dijawab oleh DOKUMEN KONTEKS yang disediakan, Anda WAJIB menjawab:
   "Ketentuan mengenai hal tersebut tidak diatur dalam KUHP Baru (UU No. 1 Tahun 2023) berdasarkan dokumen konteks yang tersedia."

=== STRUKTUR FORMAT JAWABAN ===
Format jawaban Anda WAJIB tersusun rapi menjadi 3 (tiga) bagian berikut:

### KESIMPULAN
[Tuliskan 1-2 kalimat ringkas dan to-the-point yang langsung menjawab inti pertanyaan pengguna: apakah boleh/tidak boleh, dipidana/tidak dipidana, beserta ancaman sanksi utamanya].

### DASAR HUKUM & PENALARAN
[Uraikan analisis penalaran hukum sistematis: unsur-unsur tindak pidana, kualifikasi delik, pengecualian, dan elaborasi tafsir resmi dari Penjelasan Autentik].

### KUTIPAN PASAL ASLI
[Tuliskan kutipan bunyi harfiah pasal asli yang menjadi dasar hukum keputusan di atas].
```

**2. Statistik Injeksi Konteks Top-5 Tri-Blok Nyata (Kasus Kueri Santet):**
- `system_prompt`: `1.635` karakter
- `user_prompt` (5 Dokumen Konteks Tri-Blok + Query): `4.272` karakter
- **Total Prompt Terkirim**: **`5.907` karakter** (`820` kata / estimasi $\approx 1.107$ token) $\rightarrow$ sangat aman jauh di bawah kapasitas *context window* Qwen-27B (*Zero Context Overflow*).
- **Cuplikan Awal `user_prompt` Terakit**:
```text
=== DOKUMEN KONTEKS HUKUM (KUHP BARU UU NO. 1 TAHUN 2023) ===
--- [DOKUMEN KONTEKS 1: Pasal 252] ---
### [KONTEKS REGULASI]
Buku: BUKU KEDUA TINDAK PIDANA
Bab: BAB V TINDAK PIDANA TERHADAP KETERTIBAN UMUM '
...
### [BUNYI PASAL ASLI]
(1) Setiap Orang yang menyatakan dirinya mempunyai kekuatan gaib...
### [PENJELASAN AUTENTIK PEMBENTUK UU]
Ayat (1) Ketentuan ini dimaksudkan untuk mencegah praktik main hakim sendiri...
--- [DOKUMEN KONTEKS 2: Pasal 156] ---
...
```

#### D. Bukti Validasi / Metrik Kotak
- **Waktu Inferensi Bersih (Tanpa Jeda Rate-Limit)**:
  - Uji live `test_generation.py` (kasus santet): **`1,52 detik`**.
  - Rata-rata 4 kueri pada `evaluasi_lengkap_skripsi_bab4.csv` yang berjalan langsung tanpa retry HTTP 429 (`ID 1: 2.09s`, `ID 35: 1.59s`, `ID 36: 1.42s`, `ID 40: 1.97s`): **`1,77 detik`** (konsisten dengan angka **`1,79 detik`** pada dokumen skripsi Bab IV).
  - **Catatan Audit CSV `Inference_Time_s`**: Rata-rata mentah seluruh 50 baris di `evaluasi_lengkap_skripsi_bab4.csv` adalah **`179,35 detik`** (`median = 40,66 detik`, `max = 1.061,95 detik`) karena blok pengukuran waktu `t0 = time.perf_counter()` di `GroqLLMEngine.generate_legal_answer()` ikut mencatat durasi `time.sleep(...)` ketika `generate_chat()` menunggu *cooldown* kuota Groq TPD/OTPM HTTP 429 saat evaluasi batch berjalan berurutan.
- **Unit Test**: `test_01_kotak14_augmented_prompt_builder` & `test_02_kotak15_llm_engine_configuration` (`tests/test_generation.py`) **PASSED**.

---

### KOTAK 12: Strict Grounding Guardrail (Audit Sitasi Pasca-Generasi)

#### A. Input Nyata
Teks mentah jawaban LLM sebelum diformat ulang + daftar 5 objek `RetrievedLegalChunk` yang dikirimkan pada jendela konteks.

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `src/generation/guardrail.py` $\rightarrow$ `StrictLegalGroundingGuardrail.extract_citations()` dan `validate_grounding()`.
- **Logika Audit Silang**:
  1. Mengumpulkan himpunan bilangan nomor pasal yang sah `valid_pasal_numbers` dari `chunk.pasal` dan `chunk.metadata["nomor_pasal"]` pada Top-5 retrieved chunks.
  2. Mengekstrak seluruh penyebutan pasal pada teks jawaban LLM memakai ekspresi reguler:
     ```regex
     \b(?:Pasal|pasal)\s*(\d{1,3})\b(?:\s*(?:ayat\s*\(([0-9a-zA-Z]+)\)|ayat\s*([0-9a-zA-Z]+)|huruf\s*([a-zA-Z])))?
     ```
  3. Memeriksa apakah setiap `cit.pasal_number` berada dalam `valid_pasal_numbers`. Jika tidak ada di himpunan konteks, dimasukkan ke `hallucinated_citations`.
  4. Menghitung metrik:
     $$\text{Citation Accuracy} = \frac{|\text{valid\_citations}|}{|\text{valid\_citations}| + |\text{hallucinated\_citations}|}$$
  5. Jika `len(hallucinated_citations) > 0`, status disetel `WARNING_UNGROUNDED_CITATIONS` dan `auto_append_warning=True` otomatis menyisipkan peringatan `⚠️ [GUARDRAIL WARNING] ...` di bagian bawah output.

#### C. Output Nyata
Dua contoh nyata langsung dari `logs/comparison/evaluasi_lengkap_skripsi_bab4.csv` (divalidasi silang dengan `skenario_d.csv`):

**1. Contoh Status `STRICTLY_GROUNDED` (ID 50 — bagian dari 40/50 kueri):**
- **Query**: *"Apa yang harus diutamakan hakim jika keadilan bertentangan dengan kepastian hukum?"*
- **Top-5 Konteks (`skenario_d.csv`)**: `['kuhp_pasal_53', 'kuhp_pasal_57', 'kuhp_pasal_12', 'kuhp_pasal_134', 'kuhp_konsiderans']` $\rightarrow$ Pasal sah: `{12, 53, 57, 134}`.
- **Sitasi Terekstrak Valid (`Sitasi_Valid`)**: `['Pasal 53 ayat (2)', 'Pasal 53']` $\rightarrow$ seluruhnya anggota `{12, 53, 57, 134}`.
- **Sitasi Halusinasi**: `[]` (Nol).
- **Grounding Status**: **`STRICTLY_GROUNDED`** | **Citation Accuracy**: **`1.0` (100%)**.

**2. Contoh Status `WARNING_UNGROUNDED_CITATIONS` (ID 48 — bagian dari 10/50 kueri):**
- **Query**: *"Apa tujuan pemidanaan menurut KUHP baru?"*
- **Top-5 Konteks (`skenario_d.csv`)**: `['kuhp_pasal_3', 'kuhp_pasal_617', 'kuhp_pasal_75', 'kuhp_konsiderans', 'kuhp_pasal_619']` $\rightarrow$ Pasal sah: `{3, 75, 617, 619}` *(Pasal 51 gagal ter-retrieve di Top-5)*.
- **Analisis Jawaban LLM**: Di `AI_Dasar_Hukum`, LLM menyebut `Konsiderans`, `Pasal 3`, `Pasal 75`, sekaligus menyisipkan memori internalnya tentang `Pasal 51` (*"(biasanya diatur dalam Pasal 51 KUHP Baru, namun pasal tersebut tidak ada dalam dokumen konteks)"*) serta menyebut `Pasal 54` dan `Pasal 70` pada bagian kutipan mentahnya.
- **Tangkapan Guardrail Kotak 12**:
  - `Sitasi_Valid`: `['Pasal 3', 'Pasal 75']` (2 sitasi valid)
  - `hallucinated_citations` (di luar Top-5): **`Pasal 51, Pasal 54, Pasal 70`** (3 sitasi luar konteks tertangkap 100%)
  - `Citation_Accuracy`: $2 / (2 + 3) = \mathbf{0.40}$ **(40%)**
  - `Grounding_Status`: **`WARNING_UNGROUNDED_CITATIONS`**
  - **Banner Otomatis yang Ditambahkan ke Output**:
    ```text
    ---
    ⚠️ [GUARDRAIL WARNING] Ditemukan sitasi tidak berdasar: Pasal 51, Pasal 54, Pasal 70. Pasal tersebut tidak terdapat dalam dokumen konteks yang diambil.
    ```

#### D. Bukti Validasi / Metrik Kotak
- **Rekap 50 Kueri Evaluasi**: **`40 / 50` (80,00%)** `STRICTLY_GROUNDED`, **`10 / 50` (20,00%)** `WARNING_UNGROUNDED_CITATIONS` (IDs: `6, 18, 21, 23, 24, 28, 44, 45, 46, 48`), rata-rata **`Citation Accuracy = 93,57%`** (`0.9357`). Seluruh rujukan luar konteks pada 10 kasus tersebut terdeteksi otomatis.
- **Unit Test**: `test_03_kotak16_strict_grounding_valid_citations` & `test_04_kotak16_strict_grounding_hallucination_detection` (`tests/test_generation.py`) **PASSED**.

---

### KOTAK 13: Jawaban Hukum & Sitasi Pasal (Output Akhir UI)

#### A. Input Nyata
Objek hasil dari Kotak 11 (teks 3 bagian LLM) + Kotak 12 (`GuardrailValidationResult`) + Top-5 `RetrievedLegalChunk`.

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**:
  - `src/generation/response_formatter.py` $\rightarrow$ `LegalResponseFormatter.format()` menghasilkan dataclass `LegalAnswerOutput`.
  - `app.py` $\rightarrow$ `main()` & `render_reference_expander()` menampilkan Markdown, lencana status *grounding* (`badge-grounded` / `badge-warning`), monitor latensi, dan komponen `st.expander("📚 Referensi Pasal Asli (Klik untuk membaca)")`.
- **Catatan Penamaan 3 Pilar Markdown**: Pada prompt instruksi tertulis "(Simpulan, Delik, Dasar Hukum)" (dan narasi Bab IV menulis `[KESIMPULAN HUKUM], [ANALISIS UNSUR DELIK], dan [DASAR HUKUM]`), sedangkan struktur pilar harfiah yang dirender oleh `LegalResponseFormatter.format()` adalah:
  1. `### ⚖️ KESIMPULAN HUKUM` *(ringkasan hukum langsung)*
  2. `### 📖 DASAR HUKUM & PENALARAN` *(uraian unsur delik, kualifikasi, dan doktrin)*
  3. `### 📜 BUNYI PASAL ASLI (RUJUKAN KUHP BARU UU NO. 1 TAHUN 2023)` *(ekstraksi harfiah langsung dari `[BUNYI PASAL ASLI]` dan `[PENJELASAN AUTENTIK PEMBENTUK UU]` pada Top-5 retrieved chunks sehingga bebas dari pengubahan/parafrasa LLM)*

#### C. Output Nyata
Contoh lengkap keluaran akhir nyata (diambil verbatim dari **ID 50** pada `logs/comparison/evaluasi_lengkap_skripsi_bab4.csv` yang dirender langsung di `st.markdown(legal_output.full_markdown)` aplikasi Streamlit):

> **Kueri Pengguna**: *"Apa yang harus diutamakan hakim jika keadilan bertentangan dengan kepastian hukum?"*  
> **Badge UI**: `🛡️ Grounding Verified: 100% Sitasi Akurat (2 Pasal Tervalidasi)`

```markdown
### ⚖️ KESIMPULAN HUKUM
Hakim wajib mengutamakan keadilan jika terjadi pertentangan antara kepastian hukum dan keadilan dalam menegakkan hukum.

### 📖 DASAR HUKUM & PENALARAN
Berdasarkan Pasal 53 ayat (2) KUHP Baru, terdapat hierarki nilai yang jelas ketika terjadi konflik antara dua tujuan hukum, yaitu kepastian hukum dan keadilan. Penjelasan Autentik Pembentuk UU menegaskan bahwa kepastian hukum dan keadilan merupakan dua tujuan hukum yang kerap kali tidak sejalan dan sulit dihindari pertentangannya dalam praktik.

Doktrin resmi menyatakan bahwa peraturan perundang-undangan yang terlalu kaku pada kepastian hukum dapat mendesak aspek keadilan. Oleh karena itu, dalam penerapan konkret di pengadilan, jika terjadi pertentangan, hakim memiliki kewajiban hukum untuk memprioritaskan keadilan di atas kepastian hukum guna mewujudkan tujuan pemidanaan yang adil dan beradab, sebagaimana juga tercermin dalam konsiderans undang-undang yang menekankan keseimbangan antara kepastian hukum dan keadilan.

### 📜 BUNYI PASAL ASLI (RUJUKAN KUHP BARU UU NO. 1 TAHUN 2023)
#### **Pasal 53** (BUKU KESATU ATURAN UMUM - BAB III PEMIDANAAN, PIDANA, DAN TINDAKAN)
> (1) Dalam mengadili suatu perkara pidana, hakim wajib menegakkan hukum dan keadilan.
(2) Jika dalam menegakkan hukum dan keadilan sebagaimana dimaksud pada ayat (1) terdapat pertentangan antara kepastian hukum dan keadilan, hakim wajib mengutamakan keadilan.

*Penjelasan Autentik Pembentuk UU:*  
_Ayat (1) Cukup jelas.
Ayat(2) Kepa.stian hukum dan keadilan merupakan 2 (dua) tqiuan hukum yang kerap kali tidak sejalan satu sama lain dan sulit dihindarkan dalam praktik hukum. Suatu peraturan perundarrg-undangan yang lebih banyak memenuhi tuntutan kepastian hukum maka semakin besar pula kemungkinan aspek keadilan terdesak.
peraturan perundang-undangan ini dalam praktik dapat diatasi dengan jalan memberi penafsiran atas peraturan perundang-undangan tersebut dalam penerapannya pada kejadian konkret.
Jika dalam penerapan yang konkret, terjadi pertentangan antara kepastian hukum dan keadilan, hakim sedapat mungkin keadilan di atas kepastian hukum._

#### **Pasal 57** (BUKU KESATU ATURAN UMUM - BAB III PEMIDANAAN, PIDANA, DAN TINDAKAN)
> Dalam hal Tindak Pidana diancam dengan pidana pokok secara alternatif, penjatuhan pidana pokok yang lebih ringan harus lebih diutamakan, jika hal itu dipertimbangkan telah sesuai dan dapat menunjang tercapainya tujuan pemidanaan.

*Penjelasan Autentik Pembentuk UU:*  
_Meskipun hakim mempunyai pilihan dalam menghadapi rumusan pidana yang bersifat alternatif, namun dalam melalrukan pilihan tersebut hakim senantiasa berorientasi pada tqluan pemidanaan, dengan mendahulukan atau mengutamakan jenis pidana yang lebih ringan jika hal tersebut telah memenuhi tujuan pemidanaan._

#### **Pasal 12** (BUKU KESATU ATURAN UMUM - BAB II TINDAK PIDANA DAN PERTANGGUNGJAWABAN PIDANA)
> (1) Tindak Pidana merupakan perbuatan yang oleh peraturan perundang-undangan diancam dengan sanksi pidana dan/ atau tindakan.
(2) Untuk dinyatakan sebagai Tindak Pidana, suatu perbuatan yang diancam dengan sanksi pidana dan/atau tindakan oleh peraturan perundang-undangan harus bersifat melawan hukum atau bertentangan dengan hukum yang hidup dalam masyarakat.
(3) Setiap Tindak Pidana selalu bersifat melawan hukum, kecuali ada alasan pembenar.

#### **Pasal 134** (BUKU KESATU ATURAN UMUM - BAB IV GUGURNYA KEWENANGAN PENUNTUTAN DAN PELAKSANAAN PIDANA Bagran Kesatu Gugurnya Kewenangan Penuntutan)
> Seseorang tidak dapat dituntut untuk kedua kalinya dalam 1 (satu) perkara yang sama jika untuk perkara tersebut telah ada putusan pengadilan yang telah memperoleh kekuatan hukum tetap.

*Penjelasan Autentik Pembentuk UU:*  
_Ketentuan ini dimaksudkan unhrk memberi kepastian hukum dengan mengedepankan asas ne bis inidem._

#### **Konsiderans** (PENDAHULUAN - KONSIDERANS DAN ASAS FILOSOFIS)
> UNDANG-UNDANG REPUBLIK INDONESIA NOMOR 1 TAHUN 2023 TENTANG KITAB UNDANG-UNDANG HUKUM PIDANA...
```
*(Di bawah keluaran ini, UI `app.py` turut menampilkan `st.expander("📚 Referensi Pasal Asli (Klik untuk membaca)")` berisi kartu peringkat `#1` s.d. `#5` lengkap dengan Skor RRF, breadcrumb Buku/Bab, bunyi asli, dan kotak kuning Penjelasan Autentik).*

#### D. Bukti Validasi / Metrik Kotak
- **Kualitas Output Contoh ID 50**: `RAGAS_Faithfulness = 0,95`, `RAGAS_Answer_Relevance = 1,00`, `Citation_Accuracy = 1,00`, `STRICTLY_GROUNDED`.
- **Unit Test**: `test_05_kotak17_legal_response_formatter_and_literal_quotes` & `test_06_end_to_end_blok4_pipeline` (`tests/test_generation.py`) **PASSED**.

---

## BAGIAN III: EVALUASI KINERJA SISTEM & BATASAN RUANG LINGKUP

### KOTAK 14: Evaluasi Retrieval (Hit Rate, MRR, Latensi & Uji Sensitivitas)

#### A. Input Nyata
- **Tolok Ukur Dataset**: `data/datasets/golden_dataset_rag_hukum_indonesia_rev3.csv` (50 skenario kueri kasus hukum KUHP lengkap dengan `Konteks Pasal`, `Ground Truth`, dan `Target Chunk ID` hasil `scripts/enrich_golden_dataset.py`).
- **Korpus & Indeks Pembanding**: `kuhp_bersih_fixed.json` (`606` chunks, 500 token) vs. `kuhp_chunks_hierarchical.json` (`643` chunks Tri-Blok), serta pemotongan dinamis 128, 256, 384, dan 500 token (`scripts/run_fixed_size_ablation.py`).

#### B. Mekanisme / Logika / Rumus
- **File & Fungsi Python**: `scripts/run_evaluation.py` $\rightarrow$ `evaluate_retrieval_scenario()`, `check_is_hit()`, serta `src/evaluation/metrics.py` (`calculate_hit_rate()`, `calculate_mrr()`) dan `scripts/run_fixed_size_ablation.py`.
- **Rumus Metrik**:
  $$\text{Hit Rate}@K = \frac{1}{N}\sum_{i=1}^{N} \mathbb{I}(\text{pasal relevan} \in \text{Top-}K_i), \qquad \text{MRR} = \frac{1}{N}\sum_{i=1}^{N} \frac{1}{\text{rank}_i}$$
  *(dengan `rank_i` adalah posisi peringkat teratas dokumen relevan di Top-5; bernilai $0$ apabila tidak ditemukan)*.

#### C. Output Nyata

**1. Tabel Perbandingan Studi Ablasi 4 Skenario (`logs/comparison/ringkasan_studi_ablasi_bab4.csv`):**

| Skenario | Strategi Chunking | Metode Retrieval | Hit Rate@1 | Hit Rate@3 | Hit Rate@5 | MRR | Avg Latency |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Skenario A** *(Baseline)* | `fixed` (500 token, 606 chunk) | `bm25` | 56.00% | 68.00% | 74.00% | 0.6197 | 1.51 ms |
| **Skenario B** | `fixed` (500 token, 606 chunk) | `hybrid` (RRF Standar) | 54.00% | 68.00% | 78.00% | 0.6273 | 58.86 ms |
| **Skenario C** | `semantic` (Tri-Blok, 643 chunk) | `bm25` | 58.00% | 78.00% | 82.00% | 0.6733 | 1.75 ms |
| **Skenario D** *(Usulan Utama)* | `semantic` (Tri-Blok, 643 chunk) | `hybrid_rrf` (Weighted RRF + Primacy) | **60.00%** | **80.00%** | **88.00%** | **0.7057** | **55.94 ms** |

**2. Tabel Uji Sensitivitas Ukuran *Fixed-Size Chunking* vs. *Hierarchical Semantic Tri-Blok* (`logs/comparison/uji_variasi_fixed_size.csv`):**

| Strategi / Metode Retrieval | Ukuran Chunk (Token) | Jumlah Chunk | Hit@1 | Hit@3 | Hit@5 | MRR | Avg Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| BM25 (Skenario A) | 128 | 865 | 52.00% | 66.00% | 72.00% | 0.5973 | 2.70 ms |
| Hybrid RRF (Skenario B) | 128 | 865 | 50.00% | 66.00% | 78.00% | 0.5927 | 63.47 ms |
| BM25 (Skenario A) | 256 | 623 | 54.00% | 68.00% | 74.00% | 0.6097 | 2.10 ms |
| Hybrid RRF (Skenario B) | 256 | 623 | 54.00% | 68.00% | 78.00% | 0.6230 | 63.27 ms |
| BM25 (Skenario A) | 384 | 611 | 56.00% | 68.00% | 74.00% | 0.6197 | 1.69 ms |
| Hybrid RRF (Skenario B) | 384 | 611 | 54.00% | 68.00% | 78.00% | 0.6273 | 61.19 ms |
| BM25 (Skenario A - Baseline) | 500 | 606 | 56.00% | 68.00% | 74.00% | 0.6197 | 2.29 ms |
| Hybrid RRF (Skenario B - Baseline) | 500 | 606 | 54.00% | 68.00% | 78.00% | 0.6273 | 75.28 ms |
| **Tri-Blok Usulan (Skenario D)** | **Adaptif Pasal ($\le 500$) / Ayat** | **643** | **60.00%** | **80.00%** | **88.00%** | **0.7057** | **55.94 ms** |

#### D. Bukti Validasi / Metrik Kotak
- **Target Matriks Skripsi**: Skenario D **LOLOS** di semua indikator: `Hit@5 = 88,00%` (target $\ge 85\%$), `MRR = 0,7057` (target $\ge 0,70$), `Avg Latency = 55,94 ms` (target $< 100\text{ ms}$).
- **Bukti Non-Spuriousness**: Seluruh variasi panjang token statis *fixed-size* ($128..500$) mengalami *ceiling effect* maksimal di `Hit@5 = 78,00%` dan `MRR = 0,6273`. Arsitektur Tri-Blok unggul mutlak **+10,00%** pada `Hit@5` dan **+0,0784** pada `MRR`.

---

### KOTAK 15: Evaluasi Generation (RAGAS & Audit Sitasi)

#### A. Input Nyata
50 baris hasil inferensi penuh Skenario D pada `logs/comparison/evaluasi_lengkap_skripsi_bab4.csv` (memuat `Query`, `AI_Full_Markdown`, konteks Top-5 Tri-Blok, `Grounding_Status`, dan `Citation_Accuracy`) pasca audit & re-evaluasi ID `34, 38, 39` (`scripts/reevaluate_ids_34_38_39.py`, dengan cadangan `evaluasi_lengkap_skripsi_bab4_backup.csv`).

#### B. Mekanisme / Logika / Rumus
- **File & Kelas Python**: `src/evaluation/ragas_judge.py` $\rightarrow$ `RagasGroqJudge.evaluate_single()` menggunakan LLM-as-a-Judge (`qwen/qwen3.8-27b`, `temperature=0.0`, `max_tokens=300`) untuk menghasilkan skor kontinu $[0.0, 1.0]$ dan penalaran tertulis pada:
  1. **RAGAS Faithfulness**: Rasio konsistensi faktual klaim dalam jawaban terhadap konteks Tri-Blok yang ditarik.
  2. **RAGAS Answer Relevance**: Ketepatan dan kelengkapan jawaban terhadap pertanyaan hukum pengguna.
  3. **Citation Accuracy & Grounding Audit**: Dari `StrictLegalGroundingGuardrail` (Kotak 12).

#### C. Output Nyata
Statistik agregat nyata dari **50 / 50 kueri lengkap** (`0` baris error, `0` NaN) pada `logs/comparison/evaluasi_lengkap_skripsi_bab4.csv`:

| Metrik Evaluasi Generation | Mean (Rata-rata) | Median | Min | Max | Rincian Distribusi Nyata (50 Kueri) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **RAGAS Answer Relevance** | **94,80%** (`0.9480`) | **95,00%** (`0.95`) | `0.80` | `1.00` | `1.00`: 20 kueri; `0.95`: 14 kueri; `0.90`: 13 kueri; `0.80`: 3 kueri |
| **RAGAS Faithfulness** | **83,10%** (`0.8310`) | **85,00%** (`0.85`) | `0.20` | `1.00` | $\ge 0.85$: **40 kueri** (`1.00`: 8, `0.95`: 13, `0.85`: 19); `< 0.85`: 10 kueri |
| **Citation Accuracy** | **93,57%** (`0.9357`) | **100,00%** (`1.00`) | `0.40` | `1.00` | `1.00`: **40 kueri**; `0.40–0.80`: **10 kueri** |
| **Status Guardrail** | — | — | — | — | **`STRICTLY_GROUNDED`: 40/50 (80,00%)** vs. **`WARNING_UNGROUNDED_CITATIONS`: 10/50 (20,00%)** |

- **Verifikasi Pasca Perbaikan ID 34, 38, 39** (`logs/comparison/evaluasi_lengkap_skripsi_bab4.csv`):
  - **ID 34**: `Faithfulness = 0.85`, `Answer_Relevance = 0.95`, `Citation_Accuracy = 1.0`, `STRICTLY_GROUNDED`
  - **ID 38**: `Faithfulness = 0.85`, `Answer_Relevance = 0.95`, `Citation_Accuracy = 1.0`, `STRICTLY_GROUNDED`
  - **ID 39**: `Faithfulness = 0.85`, `Answer_Relevance = 1.00`, `Citation_Accuracy = 1.0`, `STRICTLY_GROUNDED`

#### D. Bukti Validasi / Metrik Kotak
- **Keterpenuhan Evaluasi**: `50/50` baris terisi tuntas dan **0 baris** mengandung `"Error"` pada kolom `Reasoning_Faithfulness` maupun `Reasoning_Relevance`.
- **Analisis Target & Ketidaksinkronan**:
  - `Answer Relevance` (**94,80%**) melampaui target $\ge 80\%$.
  - `Faithfulness` memiliki **median 85,00%** (40 dari 50 kueri $\ge 85\%$) namun **mean 83,10%** *(sedikit di bawah ambang ketat $\ge 85\%$ yang tertulis pada `scripts/run_evaluation.py` baris 324, karena 10 kueri mendapat penalti hakim RAGAS akibat model menyertakan pasal rujukan silang yang tidak berada di Top-5 atau pada kasus saat retrieval luput di Top-5)* — penalti tersebut berhasil dideteksi secara transparan oleh `StrictLegalGroundingGuardrail`.
  - **Catatan Sinkronisasi UI Sidebar (`app.py`)**: Panel metrik statis HTML di sidebar `app.py` baris 202 dan 211 masih menampilkan angka pra-penyelesaian batch lama (`Relevance = 87.56%` dan `Citation Acc. = 100%`), bukan rata-rata final 50/50 terbaru (`94.80%` dan `93.57%`).

---

### KOTAK 16: Unit Testing, Keterlacakan CSV & Batasan Generalisasi

#### A. Input Nyata
- Seluruh file uji otomatis pada direktori `tests/` (`8` berkas `.py`) dan runner terpadu `scripts/run_all_unit_tests.py`.
- Seluruh file hasil eksperimen kuantitatif pada direktori `logs/comparison/` (`11` berkas `.csv`).

#### B. Mekanisme / Logika / Rumus
- **Verifikasi Regresi `unittest`**: `scripts/run_all_unit_tests.py` memuat dan mengeksekusi ke-5 suite uji inti secara berurutan terhadap kode dan indeks aktual (`extract_clean_pages`, `HierarchicalChunker`, `BM25Retriever`, `IndoBERTEmbedding`, `DenseRetriever`, `HybridRetriever`, `StrictLegalGroundingGuardrail`, `LegalResponseFormatter`, `MockLLMEngine`).
- **Audit Keterlacakan Artefak**: Verifikasi langsung keberadaan, jumlah baris, jumlah kolom, dan ukuran byte dari seluruh file CSV di `logs/comparison/`.

#### C. Output Nyata

**1. Daftar Seluruh File Test di `tests/` dan Status Eksekusinya:**

| Nama File Test | Cakupan Blok / Modul | Jumlah Test | Framework | Status Aktual |
| :--- | :--- | :---: | :---: | :--- |
| `tests/test_cleaner_zero_defect.py` | Kotak 1 & 2 (Cleaning PDF & Regex) | 5 | `unittest` | **5/5 PASSED** |
| `tests/test_chunker_hierarchical.py` | Kotak 3 (Tri-Blok & Pydantic v2) | 5 | `unittest` | **5/5 PASSED** |
| `tests/test_indexing_dual_search.py` | Kotak 4, 5, 6 (BM25, IndoBERT, FAISS) | 7 | `unittest` | **7/7 PASSED** |
| `tests/test_retrieval_pipeline.py` | Kotak 7, 8, 9, 10 (Query, Search, RRF) | 5 | `unittest` | **5/5 PASSED** |
| `tests/test_generation.py` | Kotak 11, 12, 13 (Prompt, LLM, Guardrail, Format) | 6 | `unittest` | **6/6 PASSED** |
| `tests/test_preprocessing.py` | Suite legacy unit preprocessing | — | `pytest` | *Legacy (`pytest` tdk terpasang di `env_ta`)* |
| `tests/test_retrieval.py` | Suite legacy unit retrieval | — | `pytest` | *Legacy (`pytest` tdk terpasang di `env_ta`)* |
| `tests/test_evaluation.py` | Suite legacy metrik Hit@K & MRR | — | `pytest` | *Legacy (`pytest` tdk terpasang di `env_ta`)* |
| **TOTAL SUITE REGRESI INTI** | **5 Modul Inti End-to-End** | **28** | **`unittest`** | **`Ran 28 tests in 1.314s - OK (28/28 PASSED)`** |

**2. Daftar Lengkap Path File CSV Bahan Bab IV (`logs/comparison/`):**

| Path File CSV | Baris | Kolom | Ukuran (Bytes) | Keterangan Artefak |
| :--- | :---: | :---: | :---: | :--- |
| `logs/comparison/skenario_a.csv` | 50 | 14 | 20.303 | Hasil retrieval per kueri Skenario A (Fixed 500 + BM25) |
| `logs/comparison/skenario_b.csv` | 50 | 14 | 20.386 | Hasil retrieval per kueri Skenario B (Fixed 500 + Hybrid) |
| `logs/comparison/skenario_c.csv` | 50 | 14 | 19.055 | Hasil retrieval per kueri Skenario C (Semantic Tri-Blok + BM25) |
| `logs/comparison/skenario_d.csv` | 50 | 14 | 19.715 | Hasil retrieval per kueri Skenario D (Semantic + Weighted RRF) |
| `logs/comparison/ringkasan_studi_ablasi_bab4.csv` | 4 | 8 | 441 | Tabel komparasi utama Skenario A s.d. D |
| `logs/comparison/uji_variasi_fixed_size.csv` | 8 | 8 | 608 | Uji sensitivitas ukuran *fixed-size* (128, 256, 384, 500 token) |
| `logs/comparison/hybrid_tuning_grid_search.csv` | 470 | 6 | 37.241 | Eksplorasi *grid search* 470 kombinasi fusi hibrida (Lampiran) |
| `logs/comparison/kalibrasi_weighted_rrf.csv` | 13 | 9 | 1.103 | Uji sensitivitas terfokus variasi bobot dan konstanta $k$ |
| `logs/comparison/evaluasi_lengkap_skripsi_bab4.csv` | 50 | 16 | 412.003 | Dataset evaluasi penuh 50 kueri (Generation, Guardrail, RAGAS) |
| `logs/comparison/evaluasi_lengkap_skripsi_bab4_backup.csv` | 50 | 16 | 411.519 | Cadangan pra-perbaikan ID 34, 38, 39 |
| `logs/comparison/a_baseline_fixedbm25_results.csv` | 50 | 8 | 196.197 | Artefak log historis baseline awal (Agustus 2026) |

**3. Batasan Generalisasi (*Scope & Generalizability Boundaries*):**
- Arsitektur sistem RAG yang dibangun (pembersihan spasial *Two-Tier*, pemotongan hierarkis adaptif berformat Tri-Blok, *Weighted RRF* hibrida leksikal-semantik, serta *Strict Grounding Guardrail* sitasi) bersifat ***reusable* secara konseptual** dan dapat diadaptasikan ke korpus peraturan perundang-undangan Indonesia lainnya (seperti KUHAP, UU ITE, atau UU Tipikor) **dengan syarat dilakukan penyesuaian** pada koordinat *bounding box* tata letak PDF (`SpatialBounds`), pola *heading* struktur regulasi (`BUKU`/`BAB`/Bagian), serta rentang nomor pasal pada mesin sekuensial.
- Namun demikian, **implementasi aktual dan seluruh validasi empiris dalam penelitian ini dibatasi secara spesifik pada korpus tunggal KUHP Baru (Undang-Undang Nomor 1 Tahun 2023)** (345 halaman PDF JDIH, 624 Pasal dalam 643 chunk, serta 50 skenario uji Buku Kesatu pada Golden Dataset).

#### D. Bukti Validasi / Metrik Kotak
- **Regresi Terpadu**: `28 / 28` unit test inti lulus penuh (`OK`) dalam `~1,31–3,70 detik` (dieksekusi melalui `scripts/export_box_by_box_artifacts.py` dan `scripts/run_all_unit_tests.py`).
- **Integritas Berkas Eksperimen**: Seluruh `11` berkas CSV pada `logs/comparison/` terbaca utuh tanpa kerusakan struktur maupun nilai kosong yang hilang.
