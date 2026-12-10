# Asisten Penelusuran & Penalaran Regulasi KUHP Baru (RAG KUHP)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![IndoBERT](https://img.shields.io/badge/Embedding-IndoBERT%20base--p1-0F766E)](https://huggingface.co/indobenchmark/indobert-base-p1)
[![FAISS](https://img.shields.io/badge/VectorDB-FAISS%20IndexFlatL2-1D4ED8)](https://github.com/facebookresearch/faiss)
[![BM25](https://img.shields.io/badge/Sparse-Okapi%20BM25-0369A1)](https://pypi.org/project/rank-bm25/)
[![Groq](https://img.shields.io/badge/LLM-Groq%20Qwen--3.8--27B-F97316)](https://groq.com/)
[![Pydantic](https://img.shields.io/badge/Schema-Pydantic%20v2-E92063)](https://docs.pydantic.dev/)
[![Unit Tests](https://img.shields.io/badge/Tests-28%2F28%20PASSED-16A34A)](#pengujian-regresi--evaluasi)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Repositori resmi lampiran **Tugas Akhir / Skripsi** Program Studi Informatika, Institut Teknologi Nasional (Itenas) Bandung. Proyek ini mengimplementasikan arsitektur *Retrieval-Augmented Generation* (**RAG**) untuk penelusuran dan penalaran regulasi **Kitab Undang-Undang Hukum Pidana (KUHP Baru — UU No. 1 Tahun 2023)** menggunakan **Hierarchical Semantic Chunking (Format Tri-Blok)**, **Hybrid Retrieval (Okapi BM25 + FAISS Dense IndoBERT)** dengan **Weighted Reciprocal Rank Fusion (Weighted RRF)** + **Lexical Primacy Guardrail**, serta **Strict Grounding Guardrail** berbasis audit sitasi regex pasca-generasi.

---

## Identitas Penelitian

| Komponen | Keterangan |
| :--- | :--- |
| **Judul Skripsi** | *Peningkatan Keandalan Jawaban RAG Regulasi Indonesia Melalui Hybrid Retrieval dan Semantic Chunking* |
| **Penulis** | **Rainova Rahaniawan** (NIM: `152023007`) |
| **Program Studi / Institusi** | Program Studi Informatika, Fakultas Teknologi Industri, Institut Teknologi Nasional (Itenas) Bandung — 2026 |
| **Dosen Pembimbing** | **Jasman Pardede** |
| **Validator *Ground Truth* Hukum** | **Kristianus Jimy Pratama, S.H., M.H.** (S.H. Universitas Sriwijaya, M.H. Universitas Gadjah Mada — Bagian Hukum / *Legal & Regulatory*, PT Bank Mandiri (Persero) Tbk.) |

---

## Arsitektur & Alur Kerja Sistem

![Diagram Alur Kerja Sistem RAG KUHP — 2 Jalur Pemrosesan](docs/figures/fig_1_system_workflow_final.png)

Alur sistem terbagi secara tegas ke dalam dua jalur pemrosesan lintas enam tahapan fungsional (lengkapnya beserta rincian arsitektur implementasi 5 blok tersedia pada [`docs/figures/gambar_4_5_arsitektur_5_blok_final.png`](docs/figures/gambar_4_5_arsitektur_5_blok_final.png)):
1. **Jalur 1 — Pembangunan Basis Pengetahuan & Evaluasi Metode (*Offline & Benchmark*):**
   - **Persiapan Data:** *Two-Tier Spatial & Regex Cleaner* pada 345 halaman PDF JDIH (`624` pasal utuh, `0%` *noise*) dilanjutkan *Hierarchical Semantic Chunking* berformat Tri-Blok (`643` chunk valid Pydantic v2).
   - **Ekstraksi Multi-Fitur:** Pembangunan paralel indeks *sparse* **Okapi BM25** (`k1=1.5`, `b=0.75`, tanpa stemming) dan indeks *dense* **IndoBERT (`indobert-base-p1`, 768-d ternormalisasi L2)** pada **FAISS `IndexFlatL2`**.
   - **Fusi Fitur & Evaluasi Seleksi:** Penggabungan **Weighted RRF** ($w_{\text{BM25}} = 2{,}00$, $w_{\text{Dense}} = 0{,}30$, $k = 60$) + *Lexical Primacy Guardrail*, lalu diuji di atas 50 kueri *Golden Dataset* (`Hit@1`, `Hit@3`, `Hit@5`, `MRR`) untuk menetapkan **Konfigurasi Terbaik**.
2. **Jalur 2 — Pengujian Kueri & Penyusunan Redaksi Jawaban (*Online Inference*):**
   - **Pengujian Kueri:** Validasi batas input dan normalisasi kueri (*case folding* & retensi negasi hukum).
   - **Inferensi & Redaksi LLM:** Penarikan Top-5 pasal menggunakan konfigurasi terbaik, perakitan redaksi berbasis **Groq Cloud API (`qwen/qwen3.8-27b`, `temperature=0.1`, `max_tokens=1024`)** yang dibatasi hanya merangkai narasi dari Top-5 pasal, validasi **Strict Grounding Guardrail** berbasis regex sitasi, serta luaran **3 Pilar Hukum** di aplikasi Streamlit.

---

## Ringkasan Inovasi & Capaian Empiris

### 1. Pra-pemrosesan & Segmentasi Hierarkis Tri-Blok
| Aspek Korpus & Chunking | Capaian Terverifikasi |
| :--- | :--- |
| **Sumber Regulasi** | UU No. 1 Tahun 2023 (KUHP Baru), naskah resmi PDF JDIH (345 halaman) |
| **Kelengkapan Ekstraksi** | **624 / 624 Pasal** terekstrak sekuensial (Buku I Pasal 1–187 & Buku II Pasal 188–624), **`0,00%` *noise* header/footer/stempel SK** |
| **Jumlah Chunk Tri-Blok** | **643 chunk** (`1` Konsiderans + `623` Pasal utuh + `19` sub-chunk ayat Pasal 622) |
| **Validasi Skema & Batas Ayat** | **`643 / 643` (`100%`) valid Pydantic v2**; **`0,00%` *Ayat Truncation Rate*** |
| **Sinkronisasi Penjelasan Autentik** | **292 pasal** berpenjelasan substantif tersinkronisasi (`332` pasal *Cukup jelas* diabaikan efisien) |

### 2. Evaluasi Retrieval — Studi Ablasi 50 Kueri *Golden Dataset*
| Skenario / Konfigurasi | Chunking (Jumlah Chunk) | Metode Retrieval | Hit@1 | Hit@3 | Hit@5 | MRR | Latensi Rata-rata |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Skenario A** *(Baseline)* | Fixed-Size 500 token (`606`) | Sparse Murni (BM25) | 56,00% | 68,00% | 74,00% | 0,6197 | 1,51 ms *(1,38 ms M2)* |
| **Skenario B** | Fixed-Size 500 token (`606`) | Hybrid RRF Standar (`1:1`, `k=60`) | 54,00% | 68,00% | 78,00% | 0,6273 | 58,86 ms |
| **Skenario C** | Hierarchical Tri-Blok (`643`) | Sparse Murni (BM25) | 58,00% | 78,00% | 82,00% | 0,6733 | 1,75 ms *(1,34 ms M2)* |
| Pembanding Dense Murni | Hierarchical Tri-Blok (`643`) | Dense Murni (IndoBERT + FAISS) | 20,00% | 32,00% | 34,00% | 0,2540 | 41,48 ms |
| Pembanding Hybrid 1:1 | Hierarchical Tri-Blok (`643`) | Hybrid RRF Standar (`1:1`, `k=60`) | 28,00% | 56,00% | 66,00% | 0,4220 | 45,68 ms |
| **Skenario D *(Usulan Utama)*** | **Hierarchical Tri-Blok (`643`)** | **Weighted RRF (`2,00:0,30`, `k=60`) + Lexical Primacy** | **60,00%** | **80,00%** | **88,00%** | **0,7057** | **43,14–55,94 ms** |

> Rincian sensitivitas ukuran *Fixed-Size* (128, 256, 384, 500 token), *grid search* kalibrasi Weighted RRF, dan simulasi *threshold* Top-10 terdokumentasi di [`logs/comparison/`](logs/comparison/) dan [`docs/LAPORAN_KOMPARASI_THRESHOLD_UJI_TAMBAHAN.md`](docs/LAPORAN_KOMPARASI_THRESHOLD_UJI_TAMBAHAN.md).

### 3. Evaluasi Generasi (RAGAS), Audit Guardrail, Uji Tambahan & Regresi
| Dimensi Evaluasi | Metrik / Indikator | Hasil Aktual | Catatan Verifikasi |
| :--- | :--- | :---: | :--- |
| **Generasi (50 Kueri)** | **RAGAS Answer Relevance** | **94,80%** | Dievaluasi via `RagasGroqJudge` di [`evaluasi_lengkap_skripsi_bab4.csv`](logs/comparison/evaluasi_lengkap_skripsi_bab4.csv) |
| **Generasi (50 Kueri)** | **RAGAS Faithfulness** | **83,10%** *(median **85,00%**)* | Konsistensi faktual terhadap Top-5 konteks Tri-Blok |
| **Audit Guardrail Sitasi** | **Citation Accuracy** | **93,57%** | **40/50** *strictly grounded*; **10/50** ditandai otomatis (**100%** deteksi sitasi luar konteks) |
| **Latensi Generasi** | Waktu Inferensi LLM Bersih | **1,77–1,79 detik** | Model `qwen/qwen3.8-27b` (`temperature=0,1`, `max_tokens=1024`) |
| **Uji Tambahan M2 (26 Skenario)** | Multi-Kueri Buku II (`21`) & Miskonsepsi (`5`) | **100% Normatif (`7/7`)** & **`4/5` (80%) Rank 1 Salah Kaprah** | Tercatat di [`milestone2_additional_tests.csv`](logs/comparison/milestone2_additional_tests.csv) beserta analisis keterbatasan kasus *noodweer* begal (Pasal 34/43) |
| **Regresi Otomatis** | Suite Inti 5 Modul (`unittest`) | **28 / 28 PASSED** | Terverifikasi melalui `python scripts/run_all_unit_tests.py` (`Ran 28 tests in 2.949s - OK`) |

---

## Struktur Direktori Repositori

```text
rag-asisten-regulasi-kuhp/
├── app.py                              # Antarmuka Web Interaktif Streamlit (UI 3 Pilar & Guardrail)
├── .env.example                        # Template konfigurasi environment aman (tanpa API key asli)
├── requirements.txt                    # Daftar dependensi Python lengkap untuk reproduksibilitas
├── pyproject.toml                      # Metadata proyek dan konfigurasi standar tooling Python
├── README.md                           # Dokumentasi utama repositori Skripsi / TA
│
├── src/                                # Kode sumber modular pipeline RAG (Blok 1 s.d. Blok 5)
│   ├── config/                         # Manajemen konfigurasi (.env, path, konstanta sistem)
│   ├── preprocessing/                  # Two-Tier PDF Cleaner, Query Validator/Normalizer, HierarchicalChunker, Pydantic v2
│   ├── retrieval/                      # Okapi BM25, IndoBERT Embedding, FAISS DenseRetriever, Weighted RRF HybridRetriever
│   ├── generation/                     # Prompt builder internal, Groq LLM Engine, Strict Regex Guardrail, 3-Pillar Formatter
│   ├── evaluation/                     # GoldenDataset loader, Retrieval Metrics, RagasGroqJudge, Batch Runner
│   ├── ui/                             # Modul antarmuka dan komponen pendukung
│   ├── api/                            # Endpoint REST FastAPI opsional
│   └── utils/                          # Logger terstruktur, custom exceptions, validator & helper
│
├── scripts/                            # Skrip eksekusi indexing, evaluasi, uji kalibrasi & otomasi artefak
│   ├── run_indexing.py                 # Pembangun indeks ganda persisten (BM25 + FAISS IndoBERT)
│   ├── run_all_unit_tests.py           # Runner suite uji regresi otomatis 28 unit tests
│   ├── run_evaluation.py               # Evaluasi batch Skenario A–D & RAGAS pada 50 Golden Dataset
│   ├── run_rrf_calibration.py          # Grid search kalibrasi bobot (w_BM25:w_Dense) dan konstanta k
│   ├── run_fixed_size_ablation.py      # Uji sensitivitas ukuran chunk Fixed-Size (128, 256, 384, 500 token)
│   ├── run_milestone2_evaluation.py    # Evaluasi matriks penuh, threshold Top-10 & 26 uji tambahan
│   ├── export_box_by_box_artifacts.py  # Generator artefak bukti nyata per kotak (Kotak 1 s.d. 16)
│   ├── generate_fig_1_paper.py         # Generator diagram alur sistem Fig. 1 (2-jalur, 300 DPI)
│   ├── generate_gambar_4_5.py          # Generator diagram arsitektur 5 blok resolusi 300 DPI
│   ├── generate_mib_figures.py         # Generator grafik kuantitatif 300 DPI
│   └── run_app.py / run_api.py         # Script launcher tambahan
│
├── tests/                              # Suite unit testing otomatis (28 test inti + test pendukung)
│   ├── test_cleaner_zero_defect.py     # Validasi 624 pasal & 0% noise header/footer
│   ├── test_chunker_hierarchical.py    # Validasi Pydantic v2 (643 chunk) & 0% ayat truncation
│   ├── test_indexing_dual_search.py    # Validasi build BM25, vektor 768-d L2=1.0 & FAISS completeness
│   ├── test_retrieval_pipeline.py      # Validasi Query Boundary/XSS, Normalizer, RRF, dan Top-K schema
│   └── test_generation.py              # Validasi Prompt Builder, LLM Engine, Guardrail Sitasi, & Formatter
│
├── data/                               # Korpus sumber dan dataset evaluasi tervalidasi pakar
│   ├── raw/                            # PDF resmi KUHP Baru (UU No. 1 Tahun 2023)
│   ├── datasets/                       # Golden Dataset (50 kueri tervalidasi: CSV rev3 & XLSX)
│   ├── uji_tambahan_milestone2.json    # 26 skenario uji ketahanan (21 multi-kueri + 5 salah kaprah)
│   ├── processed/                      # (Diabaikan Git; dibangun lokal: JSON Tri-Blok & bm25_index.pkl)
│   └── indexes/                        # (Diabaikan Git; dibangun lokal: faiss_index_kuhp/)
│
├── logs/comparison/                    # Artefak CSV hasil eksperimen Bab IV & Milestone 2
│   ├── evaluasi_lengkap_skripsi_bab4.csv
│   ├── ringkasan_studi_ablasi_bab4.csv
│   ├── skenario_a.csv .. skenario_d.csv
│   ├── kalibrasi_weighted_rrf.csv
│   ├── uji_variasi_fixed_size.csv
│   ├── milestone2_full_comparison.csv
│   ├── milestone2_threshold_analysis.csv
│   └── milestone2_additional_tests.csv
│
├── docs/                               # Dokumentasi teknis, laporan verifikasi, surat validasi & naskah final
│   ├── figures/fig_1_system_workflow_final.png
│   ├── figures/gambar_4_5_arsitektur_5_blok_final.png
│   ├── BUKTI_METODOLOGI_PER_KOTAK.md
│   ├── LAPORAN_KOMPARASI_THRESHOLD_UJI_TAMBAHAN.md
│   └── Surat_Pernyataan_Validasi_Ground_Truth_Kristianus_Jimy_Pratama.pdf
│
└── paper/                              # Draf artikel ilmiah (ID/EN), referensi BibTeX & grafik 300 DPI
```

---

## Panduan Instalasi & Reproduksibilitas (Quick Start)

### Prasyarat
- **Python 3.10+** (direkomendasikan Python 3.10–3.12)
- **Git**
- **Groq API Key** aktif (untuk menjalankan penalaran LLM `qwen/qwen3.8-27b` & evaluasi RAGAS online; uji regresi *unit test* dapat berjalan *offline* menggunakan `MockLLMEngine`).

### 1. Clone Repositori & Siapkan Virtual Environment
```bash
git clone https://github.com/rainovrh/rag-asisten-regulasi-kuhp.git
cd rag-asisten-regulasi-kuhp

# Buat virtual environment
python -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows PowerShell / CMD

# Pasang seluruh dependensi
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Konfigurasi Environment (`.env`)
Salin template `.env.example` menjadi `.env`, lalu masukkan `GROQ_API_KEY` milik Anda:
```bash
cp .env.example .env
```
Pastikan parameter inti pada `.env` minimal berisi:
```dotenv
GROQ_API_KEY=your_api_key_here
LLM_MODEL=qwen/qwen3.8-27b
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=1024
EMBEDDING_MODEL=indobenchmark/indobert-base-p1
```

### 3. Unduh Model IndoBERT & Bangun Basis Pengetahuan Lokal
Karena bobot model IndoBERT (~475 MB) dan indeks biner tidak disimpan langsung di Git, jalankan langkah berikut satu kali setelah *clone*:

```bash
# A. Simpan bobot lokal indobenchmark/indobert-base-p1 ke models/indobert-base-p1
python -c "
from transformers import AutoModel, AutoTokenizer
tok = AutoTokenizer.from_pretrained('indobenchmark/indobert-base-p1')
mdl = AutoModel.from_pretrained('indobenchmark/indobert-base-p1')
tok.save_pretrained('models/indobert-base-p1')
mdl.save_pretrained('models/indobert-base-p1')
"

# B. Ekstrak korpus bersih (624 Pasal) dan bangun 643 chunk hierarkis Tri-Blok
python -c "
import json
from pathlib import Path
from src.config.paths import RAW_DATA_DIR, PROCESSED_DATA_DIR
from src.preprocessing.cleaner import DocumentCleaner
from src.preprocessing.hierarchical_chunker import HierarchicalChunker

PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
cleaner = DocumentCleaner()
corpus = cleaner.extract_clean_pages(RAW_DATA_DIR / 'KUHP BARU UU Nomor 1 Tahun 2023.pdf')
with open(PROCESSED_DATA_DIR / 'kuhp_corpus_complete.json', 'w', encoding='utf-8') as f:
    json.dump(corpus, f, ensure_ascii=False, indent=2)

chunker = HierarchicalChunker(max_token_threshold=500)
chunks = chunker.process()
chunker.save_chunks(chunks)
"

# C. Bangun indeks persisten BM25 (bm25_index.pkl) & FAISS Dense (faiss_index_kuhp/)
python scripts/run_indexing.py
```

### 4. Menjalankan Aplikasi Web Interaktif (Streamlit)
```bash
streamlit run app.py
```
Aplikasi web akan terbuka pada `http://localhost:8501`, menampilkan jawaban berformat **3 Pilar Hukum**, lencana **Grounding Verified**, latensi *end-to-end*, dan *expander* bunyi pasal asli + penjelasan autentik pembentuk UU.

---

## Pengujian Regresi & Evaluasi

### Menjalankan Suite Uji Regresi Inti (28 Unit Tests)
```bash
python scripts/run_all_unit_tests.py
```
Keluaran yang diharapkan menampilkan hasil dari kelima *test suite* (`test_cleaner_zero_defect.py`, `test_chunker_hierarchical.py`, `test_indexing_dual_search.py`, `test_retrieval_pipeline.py`, dan `test_generation.py`) dengan ringkasan akhir:
`Ran 28 tests in ...s - OK (28/28 PASSED)`

Atau jalankan menggunakan `pytest`:
```bash
pytest tests/test_cleaner_zero_defect.py tests/test_chunker_hierarchical.py tests/test_indexing_dual_search.py tests/test_retrieval_pipeline.py tests/test_generation.py -v
```

### Menjalankan Skrip Evaluasi & Kalibrasi Empiris
```bash
# 1. Evaluasi Retrieval Skenario A–D pada 50 kueri (tanpa memanggil Groq API)
python scripts/run_evaluation.py --skip-ragas

# 2. Evaluasi penuh Skenario A–D + Generasi LLM + RAGAS Judge (membutuhkan GROQ_API_KEY)
python scripts/run_evaluation.py

# 3. Kalibrasi parameter bobot Weighted RRF dan konstanta peredam k
python scripts/run_rrf_calibration.py

# 4. Uji sensitivitas ukuran Fixed-Size Chunking (128, 256, 384, 500 token)
python scripts/run_fixed_size_ablation.py

# 5. Evaluasi matriks penuh, analisis threshold Top-10 & 26 skenario uji tambahan
python scripts/run_milestone2_evaluation.py
```

---

## Disclaimer Akademis

Perangkat lunak ini dikembangkan secara khusus sebagai **purwarupa penelitian akademis** (*decision support tool*) berbasis prinsip ***Human-Centered AI*** yang mengedepankan transparansi (*explainability*) dan keterverifikasian (*verifiability*) rujukan pasal. Meskipun sistem dilengkapi *Strict Grounding Guardrail* untuk meminimalkan halusinasi sitasi, keluaran model kecerdasan buatan **bukan merupakan nasihat hukum resmi (*legal opinion*)** dan **tidak menggantikan konsultasi profesional** dengan advokat atau praktisi hukum berlisensi dalam penanganan perkara hukum konkret. Seluruh implementasi dan pengujian empiris pada penelitian ini dibatasi secara spesifik pada korpus **Undang-Undang Republik Indonesia Nomor 1 Tahun 2023 tentang Kitab Undang-Undang Hukum Pidana (KUHP)**.

---

## Lisensi

Didistribusikan di bawah lisensi [MIT](LICENSE) © 2026 Rainova Rahaniawan — Program Studi Informatika, Itenas Bandung.
