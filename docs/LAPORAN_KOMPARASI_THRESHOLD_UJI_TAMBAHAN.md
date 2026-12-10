# Evaluasi Komparatif Metode Retrieval, Analisis Ambang Batas (*Threshold*) Weighted RRF, dan Uji Ketahanan Kueri pada Sistem RAG KUHP (UU No. 1 Tahun 2023)

Dokumen ini menyajikan hasil eksperimen lanjutan (**Milestone 2**) yang dirancang untuk menjawab kebutuhan validasi komprehensif pada Bab IV Tugas Akhir dan naskah publikasi ilmiah. Seluruh metrik, skor, peringkat kandidat, dan contoh kasus diekstraksi secara langsung melalui eksekusi skrip *read-only* `scripts/run_milestone2_evaluation.py` terhadap indeks BM25, indeks *Dense* IndoBERT-FAISS, *Golden Dataset* (`data/datasets/golden_dataset_rag_hukum_indonesia_rev3.csv`, 50 kueri), serta dataset uji tambahan (`data/uji_tambahan_milestone2.json`, 26 kueri) tanpa mengubah kode inti maupun menimpa berkas hasil eksperimen sebelumnya.

---

## Bagian 1: Matriks Perbandingan Kinerja Lengkap (Per Variasi *Chunk* dan Metode *Retrieval*)

### 1.1 Matriks Kinerja Kuantitatif pada *Golden Dataset* ($N = 50$ Kueri)

Evaluasi dijalankan secara seragam pada empat metode *retrieval*—yakni **Sparse Murni (BM25)**, **Dense Murni (IndoBERT + FAISS)**, **Hybrid RRF Standar** ($w_{\text{BM25}} = 1{,}0; w_{\text{Dense}} = 1{,}0; k = 60$ tanpa *primacy guardrail*), dan **Weighted RRF Terkalibrasi** ($w_{\text{BM25}} = 2{,}0; w_{\text{Dense}} = 0{,}3; k = 60$ dengan *Lexical Primacy Guardrail* sesuai konfigurasi baku `HybridRetriever`)—melintasi empat variasi ukuran *Fixed-Size Chunking* (128, 256, 384, dan 500 token) serta skema usulan **Hierarchical Semantic Chunking (Tri-Blok)**.

Hasil agregat dari berkas `logs/comparison/milestone2_full_comparison.csv` disajikan pada Tabel 1.1.

| Ukuran / Metode Chunk | Jumlah Chunk | Metode Retrieval | Hit@1 | Hit@3 | Hit@5 | MRR | Latensi (ms) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| Fixed-Size 128 Token | 865 | Sparse Murni (BM25) | 52,00% | 66,00% | 72,00% | 0,5973 | 1,56 |
| Fixed-Size 128 Token | 865 | Dense Murni (IndoBERT + FAISS) | 30,00% | 38,00% | 42,00% | 0,3423 | 47,98 |
| Fixed-Size 128 Token | 865 | Hybrid RRF Standar ($w=1{,}0:1{,}0, k=60$) | 38,00% | 60,00% | 66,00% | 0,4817 | 54,02 |
| Fixed-Size 128 Token | 865 | Weighted RRF Terkalibrasi ($w=2{,}0:0{,}3, k=60$) | 50,00% | 66,00% | 78,00% | 0,5927 | 48,02 |
| Fixed-Size 256 Token | 623 | Sparse Murni (BM25) | 54,00% | 68,00% | 74,00% | 0,6097 | 1,35 |
| Fixed-Size 256 Token | 623 | Dense Murni (IndoBERT + FAISS) | 30,00% | 38,00% | 44,00% | 0,3463 | 42,83 |
| Fixed-Size 256 Token | 623 | Hybrid RRF Standar ($w=1{,}0:1{,}0, k=60$) | 38,00% | 58,00% | 68,00% | 0,4840 | 43,78 |
| Fixed-Size 256 Token | 623 | Weighted RRF Terkalibrasi ($w=2{,}0:0{,}3, k=60$) | 54,00% | 68,00% | 78,00% | 0,6230 | 48,34 |
| Fixed-Size 384 Token | 611 | Sparse Murni (BM25) | 56,00% | 68,00% | 74,00% | 0,6197 | 1,29 |
| Fixed-Size 384 Token | 611 | Dense Murni (IndoBERT + FAISS) | 26,00% | 34,00% | 42,00% | 0,3157 | 43,78 |
| Fixed-Size 384 Token | 611 | Hybrid RRF Standar ($w=1{,}0:1{,}0, k=60$) | 38,00% | 58,00% | 68,00% | 0,4873 | 44,68 |
| Fixed-Size 384 Token | 611 | Weighted RRF Terkalibrasi ($w=2{,}0:0{,}3, k=60$) | 54,00% | 68,00% | 78,00% | 0,6273 | 50,66 |
| Fixed-Size 500 Token | 606 | Sparse Murni (BM25) | 56,00% | 68,00% | 74,00% | 0,6197 | 1,38 |
| Fixed-Size 500 Token | 606 | Dense Murni (IndoBERT + FAISS) | 30,00% | 38,00% | 44,00% | 0,3430 | 43,46 |
| Fixed-Size 500 Token | 606 | Hybrid RRF Standar ($w=1{,}0:1{,}0, k=60$) | 38,00% | 60,00% | 68,00% | 0,4890 | 46,56 |
| Fixed-Size 500 Token | 606 | Weighted RRF Terkalibrasi ($w=2{,}0:0{,}3, k=60$) | 54,00% | 68,00% | 78,00% | 0,6273 | 47,02 |
| Hierarchical Semantic (Tri-Blok) | 643 | Sparse Murni (BM25) | 58,00% | 78,00% | 82,00% | 0,6733 | 1,34 |
| Hierarchical Semantic (Tri-Blok) | 643 | Dense Murni (IndoBERT + FAISS) | 20,00% | 32,00% | 34,00% | 0,2540 | 41,48 |
| Hierarchical Semantic (Tri-Blok) | 643 | Hybrid RRF Standar ($w=1{,}0:1{,}0, k=60$) | 28,00% | 56,00% | 66,00% | 0,4220 | 45,68 |
| **Hierarchical Semantic (Tri-Blok)** | **643** | **Weighted RRF Terkalibrasi ($w=2{,}0:0{,}3, k=60$)** | **60,00%** | **80,00%** | **88,00%** | **0,7057** | **43,14** |

Sebagai analisis diagnostik tambahan terhadap kontribusi mekanisme *Lexical Primacy Guardrail*, Tabel 1.2 membandingkan varian fusi RRF murni (tanpa *guardrail*) dengan varian yang dilengkapi *guardrail* pada indeks **Hierarchical Semantic (Tri-Blok)**.

| Varian Fusi pada Hierarchical Semantic (643 Chunk) | Hit@1 | Hit@3 | Hit@5 | MRR | Latensi (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Hybrid RRF Standar Murni ($w=1{,}0:1{,}0$, tanpa *primacy*) | 28,00% | 56,00% | 66,00% | 0,4220 | 45,68 |
| Hybrid RRF Standar + *Lexical Primacy Guardrail* ($w=1{,}0:1{,}0$) | 60,00% | 72,00% | 80,00% | 0,6713 | 42,75 |
| Weighted RRF Murni ($w=2{,}0:0{,}3$, tanpa *primacy*) | 36,00% | 74,00% | **88,00%** | 0,5587 | 42,91 |
| **Weighted RRF Terkalibrasi + *Primacy* ($w=2{,}0:0{,}3$, Sistem Baku)** | **60,00%** | **80,00%** | **88,00%** | **0,7057** | **43,14** |

### 1.2 Analisis Kuantitatif Lintas Skema *Chunk* dan Metode *Retrieval*

Berdasarkan data empiris pada Tabel 1.1 dan Tabel 1.2, dapat ditarik empat temuan kunci:

1. **Dominasi Segmentasi Semantik Hierarkis (*Tri-Blok*) dibandingkan *Fixed-Size*:**  
   Pada metode BM25 murni maupun Weighted RRF, skema *Hierarchical Semantic (Tri-Blok)* menghasilkan kinerja tertinggi di seluruh ukuran *chunk*. Dibandingkan *Fixed-Size* 500 token (yang menduduki puncak konfigurasi *baseline* dengan `Hit@5 = 78,00%` dan `MRR = 0,6273`), skema *Tri-Blok* dengan Weighted RRF meningkatkan `Hit@1` sebesar $+6{,}00\%$ (`54,00% -> 60,00%`), `Hit@3` sebesar $+12{,}00\%$ (`68,00% -> 80,00%`), `Hit@5` sebesar $+10{,}00\%$ (`78,00% -> 88,00%`), serta `MRR` sebesar $+0{,}0784$ (`0,6273 -> 0,7057`). Pada *Fixed-Size* 128 token, fragmentasi berlebihan (865 *chunk*) memutus keutuhan ayat dan penjelasan sehingga menekan `Hit@5` BM25 ke titik terendah (`72,00%`).

2. **Keterbatasan *Dense Murni* (`indobert-base-p1`) pada Korpus Statutori dan Paradoks *Tri-Blok*:**  
   Secara jujur dan objektif, metode *Dense Murni* mencatat akurasi yang rendah di seluruh variasi (`Hit@5` antara `34,00%` hingga `44,00%`). Menariknya, kinerja *Dense Murni* justru lebih tinggi pada *Fixed-Size* (`44,00%` pada 256/500 token) daripada pada *Tri-Blok* (`34,00%`). Hal ini terjadi karena dua faktor teknis: pertama, `models/indobert-base-p1` adalah model pralatih (*pre-trained Masked LM/NSP*) umum yang belum di-*fine-tune* secara kontrastif untuk tugas *bi-encoder retrieval* hukum (*embedding anisotropy*); kedua, format *Tri-Blok* menyisipkan tajuk seragam berulang (`### [KONTEKS REGULASI] ... ### [BUNYI PASAL ASLI] ... ### [PENJELASAN AUTENTIK]`) dan teks penjelasan panjang yang memicu dilusi *mean-pooling* serta pemotongan pada batas `max_length = 512` token IndoBERT. Sebaliknya, BM25 justru sangat diuntungkan oleh metadata hierarki dan uraian istilah doktriner di blok `[PENJELASAN AUTENTIK]` (`Hit@5 = 82,00%`).

3. **Runtuhnya Kinerja pada *Hybrid RRF Standar* ($w = 1{,}0 : 1{,}0$) Akibat Pembobotan Simetris:**  
   Ketika *Hybrid RRF Standar* menggabungkan BM25 dan Dense secara simetris ($1{,}0:1{,}0$) tanpa kalibrasi bobot maupun *primacy guardrail*, kinerja justru merosot di bawah BM25 tunggal di seluruh skema (`82,00% -> 66,00%` pada *Tri-Blok*; `74,00% -> 68,00%` pada *Fixed-Size* 500). Penyebabnya adalah masuknya derau (*noise*) peringkat dari cabang Dense yang lemah dengan bobot suara yang setara dengan BM25, sehingga menggeser pasal target keluar dari *Top-5*.

4. **Sinergi *Weighted RRF* ($2{,}0 : 0{,}3$) dan *Lexical Primacy Guardrail*:**  
   Pada Tabel 1.2 terlihat bahwa tanpa *guardrail*, *Weighted RRF* murni ($2{,}0:0{,}3$) sudah mampu menaikkan `Hit@5` dari `82,00%` (BM25) menjadi `88,00%` ($+6{,}00\%$) dengan menginjeksikan sinyal semantik ke batas *Top-5*, namun peringkat teratasnya (`Hit@1 = 36,00%`) masih sering kalah bersaing dari dokumen yang muncul di kedua cabang meski skor BM25-nya sedang. Penambahan *Lexical Primacy Guardrail* mempertahankan `Hit@5 = 88,00%` sembari memulihkan presisi puncak hingga mencapai **`Hit@1 = 60,00%`**, **`Hit@3 = 80,00%`**, dan **`MRR = 0,7057`**, dengan latensi rata-rata **`43,14 ms`** per kueri (masih jauh di bawah ambang waktu nyata interaktif).

### 1.3 Analisis Keunggulan Komparatif (Kualitatif) dari 50 Kueri *Golden Dataset*

Ekstraksi otomatis pada indeks **Hierarchical Semantic (Tri-Blok)** atas 50 kueri menghasilkan distribusi komparatif nyata sebagai berikut:

- **Kasus BM25 Berhasil (*Hit@5*) sedangkan Dense Gagal (*Miss Top-5*): 27 dari 50 kueri.**
- **Kasus Dense Berhasil (*Hit@5*) sedangkan BM25 Gagal (*Miss Top-5*): 3 dari 50 kueri** (dan **4 kueri** dengan peringkat Dense lebih baik daripada BM25).
- **Kasus Kegagalan Simultan di *Top-5* Kedua Metode Tunggal yang Berhasil Ditemukan Hybrid *Top-5*: 0 dari 50 kueri.**
- **Kasus Kegagalan BM25 di *Top-5* yang Diselamatkan Masuk *Top-5* oleh Weighted RRF: 3 dari 50 kueri** (ID 1, ID 12, ID 13).
- **Kasus Kedua Metode Tunggal Gagal di *Rank 1* namun Weighted RRF Mengangkat ke *Rank 1*: 2 dari 50 kueri** (ID 10 dan ID 13).

Tabel 1.3 merangkum contoh kasus nyata dari masing-masing kategori komparatif tersebut.

| Kategori Kasus | ID Kueri & Target | Kueri Pengujian | Peringkat BM25 | Peringkat Dense | Peringkat Weighted RRF | Analisis Mekanisme |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **BM25 Unggul, Dense Gagal** | **ID 2** (`kuhp_pasal_1`, Pasal 1 ayat (2)) | *"Apakah hakim boleh menggunakan analogi untuk menentukan tindak pidana?"* | **Rank 1** | Gagal (`>5`) | **Rank 1** | Kata kunci normatif spesifik `"analogi"` tertangkap eksak oleh pembobotan IDF pada BM25 di bunyi ayat (2) dan penjelasan `kuhp_pasal_1`, sedangkan representasi vektor umum IndoBERT tersebar ke pasal prosedural hakim (`kuhp_pasal_131`, `kuhp_pasal_618`). |
| **BM25 Unggul, Dense Gagal** | **ID 4** (`kuhp_pasal_3`, Pasal 3 ayat (1)) | *"Peraturan mana yang dipakai jika undang-undang berubah setelah tindak pidana terjadi?"* | **Rank 1** | Gagal (`>5`) | **Rank 1** | BM25 mencocokkan frasa hukum `"peraturan"` dan `"perubahan"` pada `Pasal 3`, sedangkan Dense tertahan di kelompok ketentuan peralihan penutup (`Pasal 616–619`) akibat kesamaan topik semantik umum tentang keberlakuan UU. |
| **Dense Unggul (*Top-5*), BM25 Gagal (*Top-5*)** | **ID 1** (`kuhp_pasal_1`, Pasal 1 ayat (1)) | *"Apakah seseorang bisa dipidana atas perbuatan yang belum diatur undang-undang?"* | Gagal (`Rank 9` di Top-30) | **Rank 1** | **Rank 3** (*Diselamatkan*) | Kueri tidak menyebut kata `"asas legalitas"` atau `"analogi"`, melainkan parafrasa awam `"belum diatur"`. BM25 terjebak kata umum `"perbuatan"` dan `"dipidana"` (`kuhp_pasal_187`), sementara Dense menangkap kedekatan semantik aturan legalitas pada Rank 1 dan Weighted RRF mengangkat `kuhp_pasal_1` masuk *Top-3*. |
| **Dense Unggul + Promosi Weighted RRF** | **ID 13** (`kuhp_pasal_11`, Pasal 11) | *"Di mana tempat tindak pidana dianggap terjadi?"* | Gagal (`Rank 10` di Top-30) | **Rank 3** | **Rank 1** (*Menyalip kedua cabang*) | BM25 menempatkan `kuhp_pasal_11` di Rank 10 karena frasa `"tempat tindak pidana"` juga banyak muncul di pasal yurisdiksi (`Pasal 4`, `Pasal 22`, `Pasal 8`). Dense menempatkan target di Rank 3; suara gabungan Weighted RRF mempromosikan `kuhp_pasal_11` langsung ke **Rank 1**. |
| **Keduanya Gagal *Rank 1*, Weighted RRF *Rank 1*** | **ID 10** (`kuhp_pasal_8`, Pasal 8 ayat (1)) | *"Apakah WNI yang melakukan tindak pidana di luar negeri tetap bisa dipidana di Indonesia?"* | Rank 3 | Rank 3 | **Rank 1** (*Konsensus ganda*) | Baik BM25 (Rank 3, kalah dari `kuhp_pasal_199`) maupun Dense (Rank 3, kalah dari `kuhp_pasal_542`) tidak meletakkan `kuhp_pasal_8` di posisi puncak. Karena `kuhp_pasal_8` konsisten hadir di *Top-3* kedua cabang sementara pesaing masing-masing hanya kuat di satu cabang, penjumlahan skor Weighted RRF mengangkat `kuhp_pasal_8` menjadi **Rank 1**. |

Sebagai catatan ilmiah tambahan di luar 50 kueri Buku Kesatu, pada pengujian tambahan (Bagian 3, kueri **`A_459_3`** tentang studi kasus pembunuhan berencana dengan membeli racun tiga hari sebelumnya tanpa menyebut istilah `"rencana terlebih dahulu"`), **Dense Murni berhasil menemukan `kuhp_pasal_459` pada Rank 2**, sedangkan BM25 gagal total (`>5`). Temuan ini menegaskan bahwa sinyal semantik IndoBERT tetap berharga untuk menjembatani kesenjangan kosakata meskipun akurasi globalnya berada di bawah BM25.

---

## Bagian 2: Mekanisme Peringkat, Perhitungan Matematis Weighted RRF, dan Simulasi *Threshold*

### 2.1 Formulasi Matematis Weighted RRF dan *Lexical Primacy Guardrail*

Sistem menggabungkan daftar peringkat kandidat *Top-$K_{\text{cand}}$* ($K_{\text{cand}} = 30$) dari cabang leksikal (**BM25**, peringkat $r_{\text{BM25}}(d)$) dan cabang semantik (**IndoBERT-FAISS**, peringkat $r_{\text{Dense}}(d)$) menggunakan fungsi skor *Weighted Reciprocal Rank Fusion* (WRRF):

$$S_{\text{WRRF}}(d) = \frac{w_{\text{BM25}}}{k + r_{\text{BM25}}(d)} \cdot \mathbb{I}\!\left(d \in \mathcal{R}_{\text{BM25}}\right) + \frac{w_{\text{Dense}}}{k + r_{\text{Dense}}(d)} \cdot \mathbb{I}\!\left(d \in \mathcal{R}_{\text{Dense}}\right)$$

dengan nilai parameter baku terkalibrasi pada sistem adalah:
- $w_{\text{BM25}} = 2{,}0$ (bobot cabang leksikal BM25),
- $w_{\text{Dense}} = 0{,}3$ (bobot cabang semantik IndoBERT-FAISS),
- $k = 60$ (konstanta peredam peringkat untuk membatasi dominasi ekstrem kandidat peringkat paling atas),
- $\mathbb{I}(\cdot)$ adalah fungsi indikator bernilai $1$ apabila dokumen $d$ masuk dalam daftar *Top-30* cabang terkait, dan $0$ apabila tidak ditemukan.

Dalam implementasi `src/retrieval/hybrid_retriever.py`, apabila kandidat teratas BM25 ($r_{\text{BM25}}(d_1)=1$) memiliki skor leksikal mentah yang sangat dominan—yakni memenuhi ambang $\text{BM25\_Score}(d_1) \ge 12{,}0$ dan rasio dominasi $\frac{\text{BM25\_Score}(d_1)}{\text{BM25\_Score}(d_2)} \ge 1{,}05$—maka **Lexical Primacy Guardrail** mempertahankan kecocokan eksak tersebut agar tidak tergeser oleh derau semantik.

### 2.2 Contoh Nyata Perhitungan *Step-by-Step* pada Kueri *Golden Dataset*

Untuk mendemonstrasikan mekanisme peringkat secara transparan, digunakan **Kueri ID 1** dari *Golden Dataset*:
> **Kueri:** *"Apakah seseorang bisa dipidana atas perbuatan yang belum diatur undang-undang?"*  
> **Target Konteks:** `kuhp_pasal_1` (Pasal 1 ayat (1) — Asas Legalitas)

Pada eksekusi kueri ini, perbandingan skor BM25 Rank 1 (`kuhp_pasal_187`, skor $= 14{,}5833$) terhadap Rank 2 (`kuhp_pasal_2`, skor $= 14{,}4892$) menghasilkan rasio $\frac{14{,}5833}{14{,}4892} = 1{,}0065 < 1{,}05$, sehingga *Lexical Primacy Guardrail* **tidak aktif** dan pemeringkatan berjalan 100% mengikuti persamaan Weighted RRF murni. Tabel 2.1 merinci langkah perhitungan lima kandidat teratas secara persis.

| Peringkat Akhir | Chunk ID | Target? | $r_{\text{BM25}}$ (Skor Mentah) | $r_{\text{Dense}}$ ($d_{L_2}^2$ / Kosinus) | Komponen BM25 $\frac{2{,}0}{60 + r_{\text{BM25}}}$ | Komponen Dense $\frac{0{,}3}{60 + r_{\text{Dense}}}$ | Skor Akhir $S_{\text{WRRF}}$ |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | `kuhp_pasal_2` | Tidak | $2$ ($14{,}4892$) | $6$ ($0{,}766521$ / $0{,}616739$) | $\frac{2{,}0}{62} = 0{,}032258$ | $\frac{0{,}3}{66} = 0{,}004545$ | **0,036804** |
| **2** | `kuhp_pasal_125` | Tidak | $3$ ($13{,}2570$) | $11$ ($0{,}782473$ / $0{,}608763$) | $\frac{2{,}0}{63} = 0{,}031746$ | $\frac{0{,}3}{71} = 0{,}004225$ | **0,035971** |
| **3** | **`kuhp_pasal_1`** | **Ya** | **$9$ ($11{,}3803$)** | **$1$ ($0{,}742373$ / $0{,}628814$)** | $\frac{2{,}0}{69} = 0{,}028986$ | $\frac{0{,}3}{61} = 0{,}004918$ | **0,033904** |
| **4** | `kuhp_pasal_187` | Tidak | $1$ ($14{,}5833$) | $\text{Tidak masuk Top-30}$ | $\frac{2{,}0}{61} = 0{,}032787$ | $0{,}000000$ | **0,032787** |
| **5** | `kuhp_pasal_417` | Tidak | $4$ ($13{,}0125$) | $\text{Tidak masuk Top-30}$ | $\frac{2{,}0}{64} = 0{,}031250$ | $0{,}000000$ | **0,031250** |

**Interpretasi Langkah Perhitungan:**  
Jika sistem hanya mengandalkan BM25 tunggal, `kuhp_pasal_1` tertahan di **peringkat ke-9** (gagal masuk *Top-5*), sementara `kuhp_pasal_187` menempati peringkat ke-1 dengan skor RRF cabang tunggal sebesar $0{,}032787$. Namun karena `kuhp_pasal_1` menempati **peringkat ke-1 pada cabang Dense** ($\cos\theta = 1 - \frac{0{,}742373}{2} = 0{,}628814$), kontribusi suara semantik sebesar $+0{,}004918$ menaikkan skor gabungannya menjadi $0{,}028986 + 0{,}004918 = 0{,}033904$. Nilai ini melampaui skor kandidat tunggal BM25 terbaik (`0,033904 > 0,032787`), sehingga `kuhp_pasal_1` berhasil diangkat masuk ke **peringkat ke-3 (*Top-3*)**.

### 2.3 Distribusi Skor dan Simulasi Ambang Batas (*Threshold Cut-Off*)

Pengukuran distribusi skor Weighted RRF terhadap seluruh kandidat **Top-10** dari 50 kueri ($50 \times 10 = 500$ slot kandidat) menghasilkan karakteristik statistik sebagai berikut:
- **Rentang Skor Empiris Weighted RRF ($k=60$):** Minimum $= 0{,}028571$, Maksimum $= 0{,}037705$ (batas teoretis $\frac{2{,}0}{61} + \frac{0{,}3}{61} = 0{,}037705$).
- **Titik Persentil ($N = 500$):** $P_{10} = 0{,}029412$, $P_{25} = 0{,}030303$, $P_{50} = 0{,}031746$, $P_{75} = 0{,}033651$, dan $P_{90} = 0{,}036159$.
- **Perbandingan Rerata Kelas:** Rerata skor pasal target (*relevan*) $= 0{,}034799$, sedangkan rerata skor pasal bukan target (*noise*) $= 0{,}031867$.

Simulasi pemotongan (*cut-off*) diuji pada 12 titik evaluasi yang dibagi atas pemotongan kardinalitas tetap (*Top-$K$*), ambang batas absolut berbasis persentil skor RRF, dan rasio relatif terhadap skor kandidat Rank-1 per kueri ($\rho \cdot S_{\text{Top-1}}$). Hasil dari `logs/comparison/milestone2_threshold_analysis.csv` ditampilkan pada Tabel 2.2.

| Tipe Threshold | Konfigurasi Ambang Batas | Nilai Ambang | Rerata Kandidat Lolos | *Noise* Dibuang (%) | *Precision* Lolos (%) | *Recall* / Hit Rate (%) | $F_1$ Harmonik (%) | Kueri Tanpa Konteks ($0$ Chunk) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `top_k` | Baseline Top-10 (Tanpa Filtering) | 10,00 | 10,00 | 0,00% | 9,20% | 92,00% | 16,73% | 0 |
| `top_k` | **Pemotongan Top-5 (Konfigurasi Sistem)** | **5,00** | **5,00** | **54,63%** | **17,60%** | **88,00%** | **29,33%** | **0** |
| `top_k` | Pemotongan Top-3 (Ketat) | 3,00 | 3,00 | 75,77% | 26,67% | 80,00% | 40,00% | 0 |
| `abs_rrf` | Persentil $P_{10}$ Skor Weighted RRF | 0,029412 | 9,24 | 8,37% | 9,96% | 92,00% | 17,97% | 0 |
| `abs_rrf` | Persentil $P_{25}$ Skor Weighted RRF | 0,030303 | 7,80 | 24,01% | 11,54% | 90,00% | 20,45% | 0 |
| `abs_rrf` | Persentil $P_{50}$ (Median) Weighted RRF | 0,031746 | 5,02 | 54,41% | 17,53% | 88,00% | 29,24% | 0 |
| `abs_rrf` | Persentil $P_{75}$ Skor Weighted RRF | 0,033651 | 2,50 | 77,97% | 20,00% | 50,00% | 28,57% | 5 |
| `abs_rrf` | Persentil $P_{90}$ Skor Weighted RRF | 0,036159 | 1,00 | 93,17% | 38,00% | 38,00% | 38,00% | 14 |
| `rel_top1` | Rasio $\ge 50\%$ Skor Top-1 | 0,50 | 10,00 | 0,00% | 9,20% | 92,00% | 16,73% | 0 |
| `rel_top1` | Rasio $\ge 70\%$ Skor Top-1 | 0,70 | 10,00 | 0,00% | 9,20% | 92,00% | 16,73% | 0 |
| `rel_top1` | Rasio $\ge 85\%$ Skor Top-1 | 0,85 | 6,22 | 41,41% | 14,47% | 90,00% | 24,93% | 0 |
| `rel_top1` | Rasio $\ge 90\%$ Skor Top-1 | 0,90 | 4,08 | 64,32% | 20,59% | 84,00% | 33,07% | 0 |

### 2.4 Analisis *Trade-Off* dan Rekomendasi Ambang Batas Optimal

Tiga kesimpulan teknis krusial terungkap dari Tabel 2.2:

1. **Fenomena Kompresi Rentang Skor RRF akibat $k=60$:**  
   Seluruh kandidat Top-10 berada dalam pita skor yang sangat sempit (`0,028571` s.d. `0,037705`). Rasio minimum teoretis antara peringkat ke-10 cabang tunggal terhadap skor maksimal teoretis mencapai $\frac{0{,}028571}{0{,}037705} = 0{,}7578$ ($75{,}78\%$). Oleh karena itu, penetapan *threshold* relatif $\rho \le 0{,}70$ (`50%` maupun `70%` dari skor Top-1) sama sekali tidak menyaring satu pun kandidat derau (`Noise Dibuang = 0,00%`).

2. **Bahaya *Empty Retrieval* pada *Hard Absolute Threshold* ($\ge P_{75}$):**  
   Menaikkan ambang absolut di atas median—misalnya $P_{75} = 0{,}033651$ atau $P_{90} = 0{,}036159$—memang meningkatkan pembuangan *noise* hingga `77,97%–93,17%`, namun menghancurkan *Recall* menjadi `50,00%` hingga `38,00%` serta menyebabkan **`5` hingga `14` kueri (`10%–28%`) kehilangan seluruh konteks (0 *chunk* lolos)**. Pada RAG hukum pidana, kehilangan pasal kunci berakibat fatal karena LLM dipaksa menjawab tanpa rujukan atau menolak menjawab kueri yang sebenarnya ada di korpus.

3. **Rekomendasi Titik Operasi Optimal:**  
   Konfigurasi **Top-5 (`k_final = 5`)** terbukti berada tepat pada titik keseimbangan optimal (*sweet spot*), membuang **`54,63%` *noise*** dari jendela Top-10, meningkatkan *Precision* hampir dua kali lipat (`9,20% -> 17,60%`), mempertahankan **`Recall = 88,00%`** tanpa satu pun kueri kosong (*zero-context*), dan bekerja hampir identik dengan persentil median $P_{50} = 0{,}031746$ (`Recall 88,00%`, `Noise Dibuang 54,41%`, rerata `5,02` kandidat). Apabila dibutuhkan penyaringan jumlah konteks secara dinamis pada sistem produksi, direkomendasikan mengombinasikan batas atas **Top-5** dengan *guardrail* minimum konservatif **rasio relatif $\ge 85\%$ skor Top-1** (atau batas bawah $P_{50} = 0{,}031746$ dengan jaminan *fallback* minimal Top-3), sebab menjaga *Recall* pasal target dan pasal pengecualian jauh lebih prioritas dalam konsultasi hukum daripada memangkas 1–2 potongan teks tambahan di *prompt* LLM.

---

## Bagian 3: Evaluasi Skenario Uji Tambahan (Multi-Kueri dan Kasus Salah Kaprah)

Seluruh pengujian pada Bagian 3 dieksekusi menggunakan indeks **Hierarchical Semantic (Tri-Blok)** terhadap 26 kueri baru di luar *Golden Dataset* (`data/uji_tambahan_milestone2.json`) yang diekspor lengkap ke `logs/comparison/milestone2_additional_tests.csv`.

### 3.1 Skenario A: Uji Ketahanan Multi-Kueri per Pasal Terpilih ($7$ Pasal $\times 3$ Variasi = $21$ Kueri)

Dipilih tujuh pasal representatif melintasi berbagai karakteristik korpus KUHP: pasal pendek satu kalimat (`Pasal 459`), pasal penutup panjang berayat banyak yang dipecah per ayat (`Pasal 622 Ayat (4)`), pasal fenomena sosial dengan istilah parafrasa (`Pasal 252`), serta empat pasal delik utama pada Buku Kedua (`Pasal 476`, `Pasal 466`, `Pasal 492`, `Pasal 605`). Setiap pasal diuji dalam tiga register bahasa: **Normatif/Baku**, **Awam/Sehari-hari**, dan **Studi Kasus Singkat**.

#### Ringkasan Kinerja Agregat Skenario A ($N = 21$ Kueri)
- **BM25 Sparse Murni:** `Hit@3 = 11/21 (52,38%)` | `Hit@5 = 16/21 (76,19%)`
- **Dense Murni (IndoBERT + FAISS):** `Hit@3 = 4/21 (19,05%)` | `Hit@5 = 5/21 (23,81%)`
- **Weighted RRF Terkalibrasi:** `Hit@3 = 12/21 (57,14%)` | `Hit@5 = 14/21 (66,67%)`

#### Rincian per Variasi Gaya Bahasa ($n = 7$ per Variasi)
- **Normatif/Baku:** BM25 `Hit@3 = 7/7`, `Hit@5 = 7/7` (`100%`) | Dense `Hit@3 = 2/7`, `Hit@5 = 2/7` | Weighted RRF `Hit@3 = 7/7`, `Hit@5 = 7/7` (`100%`).
- **Awam/Sehari-hari:** BM25 `Hit@3 = 3/7`, `Hit@5 = 5/7` | Dense `Hit@3 = 1/7`, `Hit@5 = 2/7` | Weighted RRF `Hit@3 = 3/7`, `Hit@5 = 3/7`.
- **Studi Kasus Singkat:** BM25 `Hit@3 = 1/7`, `Hit@5 = 4/7` | Dense `Hit@3 = 1/7`, `Hit@5 = 1/7` | Weighted RRF `Hit@3 = 2/7`, `Hit@5 = 4/7`.

Tabel 3.1 menyajikan ringkasan konsistensi per pasal, sedangkan Tabel 3.2 memuat rincian hasil per kueri.

| Pasal Target | Kategori Struktur / Topik | BM25 (Hit@3 / Hit@5) | Dense (Hit@3 / Hit@5) | Weighted RRF (Hit@3 / Hit@5) | Catatan Perilaku Sistem |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Pasal 459** (`kuhp_pasal_459`) | Pasal Pendek (Pembunuhan Berencana) | 2/3 \| 2/3 | **3/3 \| 3/3** | 2/3 \| 2/3 | **Dense 100%** termasuk studi kasus racun (`A_459_3`, Rank 2), sedangkan BM25 & WRRF gagal di `A_459_3`. |
| **Pasal 622 Ayat (4)** (`kuhp_pasal_622_ayat_4`) | Pasal Panjang 19 Ayat (Peralihan Tipikor) | 1/3 \| **3/3** | 0/3 \| 0/3 | 1/3 \| 2/3 | Pada `A_622_1`, **WRRF naik ke Rank 1** (BM25 Rank 3); pada `A_622_2`, BM25 Rank 4 tergeser oleh suara Dense pada *chunk* ayat lain. |
| **Pasal 252** (`kuhp_pasal_252`) | Pasal Parafrasa Sosial (Kekuatan Gaib / Santet) | **2/3 \| 2/3** | 0/3 \| 0/3 | **2/3 \| 2/3** | Berhasil **Rank 1** pada normatif & kasus `"teluh/keuntungan"`; ketiga metode gagal pada slang `"dukun santet"` (`A_252_2`). |
| **Pasal 476** (`kuhp_pasal_476`) | Delik Umum Harta Benda (Pencurian Biasa) | 1/3 \| **3/3** | 0/3 \| 0/3 | 1/3 \| 2/3 | Normatif Rank 1; pada awam listrik/saldo (`A_476_2`), BM25 Rank 5 tergeser ke `>5` pada WRRF akibat tumpang tindih pasal listrik (`Pasal 319–320`). |
| **Pasal 466** (`kuhp_pasal_466`) | Delik Umum Tubuh (Penganiayaan) | 1/3 \| 1/3 | 0/3 \| 0/3 | 1/3 \| 1/3 | Hanya normatif masuk *Top-3*; kueri awam/kasus `"mukulin / cacat permanen"` tertarik ke `Pasal 337` / `Pasal 155` yang mengandung istilah luka fisik militer/kelalaian. |
| **Pasal 492** (`kuhp_pasal_492`) | Delik Umum Perbuatan Curang (Penipuan) | 2/3 \| 3/3 | 1/3 \| 2/3 | **3/3 \| 3/3** | **Weighted RRF unggul sempurna 3/3 Hit@3 & Hit@5**, mempromosikan `A_492_3` dari Rank 4 BM25 ke **Rank 2**. |
| **Pasal 605** (`kuhp_pasal_605`) | Tindak Pidana Khusus (Suap Korupsi) | **2/3 \| 2/3** | 0/3 \| 0/3 | **2/3 \| 2/3** | Normatif Rank 1 & Awam masuk *Top-3*; studi kasus kontraktor/proyek (`A_605_3`) teralihkan ke pasal pemalsuan surat (`Pasal 347`). |

| ID Uji | Pasal Target | Variasi Kueri | Top-3 BM25 (Rank) | Top-3 Dense (Rank) | Top-3 Weighted RRF (Rank) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `A_459_1` | Pasal 459 | Normatif/Baku | `459, 460, 461` (**1**) | `459, 601, 309` (**1**) | `459, 601, 600` (**1**) |
| `A_459_2` | Pasal 459 | Awam/Sehari-hari | `619, 459, 458` (**2**) | `98, 459, 619` (**2**) | `619, 459, 617` (**2**) |
| `A_459_3` | Pasal 459 | Studi Kasus Singkat | `1, 137, 458` (`>5`) | `462, 459, 156` (**2**) | `1, 137, 458` (`>5`) |
| `A_622_1` | Pasal 622(4) | Normatif/Baku | `622(1), 622(2), 622(4)` (**3**) | `622(2), 622(3), 622(19)` (`>5`) | `622(4), 622(1), 622(2)` (**1**) |
| `A_622_2` | Pasal 622(4) | Awam/Sehari-hari | `622(2), 622(1), 617` (**4**) | `622(2), 619, 616` (`>5`) | `617, 622(2), 622(1)` (`>5`) |
| `A_622_3` | Pasal 622(4) | Studi Kasus Singkat | `622(1), 617, 620` (**4**) | `622(2), 622(19), 622(12)` (`>5`) | `617, 622(1), 620` (**4**) |
| `A_252_1` | Pasal 252 | Normatif/Baku | `252, 496, 249` (**1**) | `156, 432, 507` (`>5`) | `252, 156, 496` (**1**) |
| `A_252_2` | Pasal 252 | Awam/Sehari-hari | `496, 188, 332` (`>5`) | `156, 500, 600` (`>5`) | `496, 188, 332` (`>5`) |
| `A_252_3` | Pasal 252 | Studi Kasus Singkat | `252, 103, 496` (**1**) | `156, 500, 496` (`>5`) | `252, 496, 492` (**1**) |
| `A_476_1` | Pasal 476 | Normatif/Baku | `476, 486, 479` (**1**) | `290, 486, 500` (`>5`) | `476, 486, 492` (**1**) |
| `A_476_2` | Pasal 476 | Awam/Sehari-hari | `147, 319, 320` (**5**) | `515, 505, 600` (`>5`) | `147, 319, 320` (`>5`) |
| `A_476_3` | Pasal 476 | Studi Kasus Singkat | `486, 277, 548` (**5**) | `500, 495, 507` (`>5`) | `486, 277, 548` (**5**) |
| `A_466_1` | Pasal 466 | Normatif/Baku | `466, 337, 468` (**1**) | `156, 598, 600` (`>5`) | `472, 466, 337` (**2**) |
| `A_466_2` | Pasal 466 | Awam/Sehari-hari | `337, 329, 327` (`>5`) | `598, 320, 311` (`>5`) | `337, 321, 319` (`>5`) |
| `A_466_3` | Pasal 466 | Studi Kasus Singkat | `155, 22, 149` (`>5`) | `472, 156, 601` (`>5`) | `155, 149, 22` (`>5`) |
| `A_492_1` | Pasal 492 | Normatif/Baku | `492, 209, 506` (**1**) | `506, 492, 549` (**2**) | `492, 506, 209` (**1**) |
| `A_492_2` | Pasal 492 | Awam/Sehari-hari | `492, 375, 378` (**1**) | `552, 506, 427` (**5**) | `492, 552, 506` (**1**) |
| `A_492_3` | Pasal 492 | Studi Kasus Singkat | `334, 292, 401` (**4**) | `552, 498, 549` (`>5`) | `334, 492, 506` (**2**) |
| `A_605_1` | Pasal 605 | Normatif/Baku | `605, 606, 128` (**1**) | `348, 538, 352` (`>5`) | `605, 348, 518` (**1**) |
| `A_605_2` | Pasal 605 | Awam/Sehari-hari | `348, 605, 606` (**2**) | `427, 351, 348` (`>5`) | `348, 541, 605` (**3**) |
| `A_605_3` | Pasal 605 | Studi Kasus Singkat | `347, 551, 539` (`>5`) | `348, 552, 396` (`>5`) | `347, 351, 348` (`>5`) |

*(Catatan notasi Tabel 3.2: angka merujuk pada nomor `kuhp_pasal_X` atau `kuhp_pasal_622_ayat_X`.)*

### 3.2 Skenario B: Uji Kasus Salah Kaprah / Miskonsepsi Hukum Sehari-hari ($5$ Skenario)

Pengujian ini mengukur kemampuan *retriever* menolak godaan kata kunci jebakan (*trap*) dan tetap mengambil pasal doktrinal / pasal pengecualian yang benar (*ground truth*). Secara keseluruhan, **BM25 dan Weighted RRF berhasil menempatkan pasal target tepat di Rank 1 pada `4/5` kasus (`80,00%`)**, sedangkan **Dense Murni berhasil pada `2/5` kasus (`40,00%`)**. Namun, terdapat **1 kegagalan kritis yang sangat penting pada kasus *noodweer* (begal)**. Tabel 3.3 merangkum keseluruhan hasil Skenario B.

| Kasus Uji | Kueri Kasus (Ringkas) | Pasal Trap (Miskonsepsi) | Pasal Target (Ground Truth) | Top-3 BM25 (Rank Target) | Top-3 Dense (Rank Target) | Top-3 Weighted RRF (Rank Target) | Analisis Kinerja |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`B_01_NOODWEER_BEGAL`** | Pengendara motor diserang begal bersenjata di malam hari, panik lalu melawan hingga begal tewas; apakah otomatis dipidana? | `Pasal 458` (Pembunuhan) / `Pasal 466` (Penganiayaan) | **`Pasal 34`** (Pembelaan Terpaksa) / **`Pasal 43`** (Melampaui Batas) | `434, 477, 458` (**Gagal `>5`**; *Trap 458 di Rank 3*; `Pasal 33 & 42` di Rank 4–5) | `462, 600, 601` (**Gagal `>5`**) | `434, 477, 458` (**Gagal `>5`**; *Trap 458 di Rank 3*; `Pasal 33 & 42` di Rank 4–5) | **Kegagalan Kritis (Seluruh Metode):** Kata sehari-hari `"membela diri"`, `"malam hari"`, dan `"membunuh"` menjebak BM25 ke `Pasal 434` (membela diri pada fitnah), `Pasal 477` (pencurian malam hari), dan **Trap `Pasal 458`** (Rank 3), sedangkan target sejati `Pasal 34` dan `Pasal 43` memakai frasa statutori `"pembelaan terpaksa"`. Menariknya, alasan pembenar/pemaaf bertetangga (`Pasal 33` Keadaan Darurat & `Pasal 42` Daya Paksa) masih sempat masuk Rank 4–5 pada BM25 & WRRF. |
| **`B_02_DELIK_ADUAN_KOHABITASI`** | Warga dan ketua RT menggerebek pasangan kumpul kebo; apakah polisi bisa memproses laporan warga/RT tersebut? | Anggapan delik ketertiban umum biasa (`Pasal 256` / pelaporan warga) | **`Pasal 412`** (Kohabitasi sebagai delik aduan absolut keluarga) / `Pasal 24` | **`412`**, `288, 26` (**Rank 1**) | `255, 290, 281` (**Gagal `>5`**) | **`412`**, `288, 481` (**Rank 1**) | **BM25 & Weighted RRF Berhasil Rank 1:** Frasa `"hidup bersama sebagai suami istri"` dan `"kohabitasi"` di penjelasan `Pasal 412` memastikan ayat (2) mengenai syarat aduan eksklusif keluarga ikut terambil utuh (juga mengaitkan `Pasal 26` pada BM25 & `Pasal 27` di Rank 4 WRRF). Dense teralihkan ke pasal pengawasan ketertiban umum. |
| **`B_03_KRITIK_VS_PENGHINAAN`** | Mahasiswa menyampaikan kritik tajam terhadap kebijakan Presiden & pemerintah untuk kepentingan umum saat demo damai; apakah dipidana? | `Pasal 217` (Penyerangan Diri Presiden) / `Pasal 256` (Unjuk Rasa Huru-Hara) | **`Pasal 218`** (ayat 2 & Penjelasan mengecualikan kritik kepentingan umum) / **`Pasal 240`** | **`218, 240`**, `256` (**Rank 1**) | `256, 230, 226` (**Gagal `>5`**, *Trap 256 Rank 1*) | **`218`**, `256, 219` (**Rank 1**) | **BM25 & Weighted RRF Berhasil Rank 1:** Dense terjebak Trap `Pasal 256` (demo) di Rank 1, sedangkan BM25 dan WRRF menaruh **`kuhp_pasal_218`** tepat di **Rank 1** (memuat ayat (2) dan Penjelasan Autentik mengenai perlindungan kritik demokratis). |
| **`B_04_PENCURIAN_RINGAN`** | Mengambil barang di teras luar rumah bernilai di bawah Rp500.000,00; benarkah pasti dipenjara 5 tahun seperti pencurian biasa? | `Pasal 476` (Pencurian Biasa 5 th) / `Pasal 477` | **`Pasal 478`** (Pencurian Ringan: denda maks kategori II) | **`478`**, `535, 593` (**Rank 1**) | **`478`**, `487, 494` (**Rank 1**) | **`478`**, `593, 494` (**Rank 1**) | **Seluruh Metode Berhasil Rank 1:** Nominal eksak `"Rp500.000,00"` dan konteks `"pekarangan tertutup"` membuat BM25, Dense, dan Weighted RRF sama-sama menempatkan `Pasal 478` tepat di Rank 1 dan menyingkirkan Trap `Pasal 476–477`. |
| **`B_05_PENGGELAPAN_VS_PENCURIAN`** | Menjual barang titipan atau jaminan utang yang sudah dikuasai secara sah; apakah tergolong pencurian? | `Pasal 476` (Pencurian Biasa) | **`Pasal 486`** (Penggelapan + Penjelasan pembedaan dari pencurian) | **`486`**, `289, 492` (**Rank 1**) | **`486`**, `489, 495` (**Rank 1**) | **`486`**, `492, 289` (**Rank 1**) | **Seluruh Metode Berhasil Rank 1:** Penjelasan Autentik `Pasal 486` secara eksplisit memuat contoh `"jaminan utang"` dan membedakannya dengan `"pencurian"`, sehingga seluruh cabang berhasil langsung mengunci `Pasal 486` pada Rank 1. |

### 3.3 Sintesis Temuan Uji Tambahan dan Implikasi Arsitektural

1. **Kesenjangan Terminologi Doktriner pada Kueri Awam dan Kasus *Noodweer*:**  
   Kegagalan seluruh cabang pada kasus `B_01_NOODWEER_BEGAL` (`Pasal 34` dan `Pasal 43` gagal masuk *Top-5*) serta rendahnya skor pada kasus awam/slang ekstrem (`A_252_2` *"dukun santet"*, `A_466_2` *"mukulin"*) membuktikan secara ilmiah keterbatasan pada dua aspek: (a) ketiadaan kamus perluasan istilah hukum (*Legal Query Expansion*), dan (b) fakta bahwa model `indobert-base-p1` pralatih belum memiliki penyelarasan (*alignment*) semantik antara narasi awam (`"membela diri dari begal"`) dengan nomenklatur doktrin hukum pidana (`"pembelaan terpaksa"`, `"alasan pembenar"`, `"alasan pemaaf"`).

2. **Signifikansi Pembeda Blok `[PENJELASAN AUTENTIK]`:**  
   Keberhasilan sempurna (`Rank 1`) pada `B_02`, `B_03`, dan `B_05` terjadi secara langsung karena skema **Hierarchical Semantic (Tri-Blok)** menggabungkan bunyi pasal dengan `[PENJELASAN AUTENTIK PEMBENTUK UU]` di dalam satu *chunk* utuh (seperti istilah `"kohabitasi"` di `Pasal 412`, definisi `"kritik"` di `Pasal 218`, dan contoh `"jaminan utang"` di `Pasal 486`). Tanpa blok Penjelasan Autentik yang utuh, kueri salah kaprah masyarakat cenderung gagal menemukan pengecualian atau pembeda doktrin delik.

3. **Rekomendasi Pengembangan Lanjutan:**  
   Sebagai tindak lanjut arsitektural pasca-Tugas Akhir, sistem dapat ditingkatkan secara signifikan melalui: (i) penambahan modul **Legal Query Rewriting / Synonym Expansion** (memetakan *membela diri/begal* $\rightarrow$ *pembelaan terpaksa, alasan pembenar*; *dukun santet* $\rightarrow$ *kekuatan gaib*), serta (ii) *contrastive fine-tuning* model *bi-encoder* berbahasa Indonesia atau penyisipan *Cross-Encoder Reranker* di antara tahap fusi RRF dan generasi LLM.
