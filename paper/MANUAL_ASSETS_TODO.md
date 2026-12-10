# Panduan Aset Gambar Manual — Artikel Jurnal MIB

Seluruh visualisasi kuantitatif dan diagram arsitektur utama pada naskah **`paper/draft/Draft_Artikel_MIB_Rainova.docx`** (versi Indonesia) dan **`paper/draft/Draft_Artikel_MIB_Rainova_EN.docx`** (versi Inggris) telah digenerasi secara otomatis pada resolusi 300 DPI menggunakan `scripts/generate_mib_figures.py --lang all` dan disematkan langsung ke dalam masing-masing dokumen:

### Versi Bahasa Indonesia (`Draft_Artikel_MIB_Rainova.docx`)
1. `paper/figures/fig1_arsitektur_rag_kuhp.png` — Diagram Arsitektur Sistem RAG Regulasi KUHP (UU No. 1/2023).
2. `paper/figures/fig2_komparasi_ablasi_retrieval.png` — Komparasi Kinerja Empat Metode Retrieval & MRR Lintas Skema Chunking.
3. `paper/figures/fig3_sensitivitas_chunk_dan_rrf.png` — Kurva Sensitivitas Ukuran Fixed-Size Chunk (128–500 token vs. Tri-Blok) dan Rasio Bobot Weighted RRF.
4. `paper/figures/fig4_threshold_dan_generasi.png` — Analisis *Trade-Off Threshold* Weighted RRF dan Profil Kinerja Generasi (RAGAS & Guardrail).

### Versi Bahasa Inggris (`Draft_Artikel_MIB_Rainova_EN.docx`)
1. `paper/figures/fig1_architecture_rag_kuhp_en.png` — End-to-End Architecture of KUHP (Law No. 1/2023) RAG System.
2. `paper/figures/fig2_retrieval_ablation_en.png` — Retrieval Ablation & MRR Comparison Across Chunking Schemes.
3. `paper/figures/fig3_chunk_rrf_sensitivity_en.png` — Chunk Granularity & Weighted RRF Sensitivity Curves.
4. `paper/figures/fig4_threshold_generation_en.png` — Weighted RRF Threshold Trade-Off & Generation Audit Profile.

Dengan demikian, **tidak ada gambar manual yang wajib dibuat** agar naskah siap dikirim.

---

## Opsional: Penambahan Screenshot Antarmuka Aplikasi Streamlit
Apabila penulis ingin menyertakan tangkapan layar (*screenshot*) antarmuka web Streamlit (`app.py`) sebagai pengayaan tambahan pada Subbab **3.3 Implementasi Sistem dan Audit Generasi**:
- **(a) Nama file persis:** `fig5_antarmuka_streamlit.png`
- **(b) Lokasi folder:** `paper/figures/fig5_antarmuka_streamlit.png`
- **(c) Yang harus dilakukan:** Jalankan `./env_ta/bin/streamlit run app.py`, ajukan kueri uji (misalnya kueri ID 50: *"Apa yang harus diutamakan hakim jika keadilan bertentangan dengan kepastian hukum?"*), pastikan keluaran tiga pilar (*Kesimpulan Hukum*, *Dasar Hukum & Penalaran*, *Bunyi Pasal Asli*), lencana status `Grounding Verified: 100% Sitasi Akurat`, serta panel referensi pasal terlihat jelas dalam satu frame bersih, lalu sisipkan tepat di akhir Subbab 3.3 apabila total halaman masih di bawah batas maksimal 13 halaman.
