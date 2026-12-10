#!/usr/bin/env python3
"""
Uji Sensitivitas dan Ablasi Variasi Ukuran Fixed-Size Chunking (Read-Only).
Menguji variasi ukuran chunk: 128, 256, 384, dan 500 token.
Metode Temu Kembali:
1. BM25 Leksikal Murni (Skenario A)
2. Hybrid RRF Standar BM25 + FAISS Dense (Skenario B)

Evaluasi dieksekusi terhadap 50 kueri Golden Dataset KUHP.
Hasil disimpan ke: logs/comparison/uji_variasi_fixed_size.csv
"""

import os
import sys
import time
import json
from pathlib import Path
from collections import defaultdict
from typing import Any, Dict, List, Tuple
import pandas as pd

# Pastikan path project root tersedia
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(str(PROJECT_ROOT))

from src.config.paths import DATASETS_DIR, PROCESSED_DATA_DIR, INDEXES_DIR, LOGS_DIR
from src.preprocessing.chunker import FixedSizeChunker
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.indobert_embedding import IndoBERTEmbedding
from src.evaluation.golden_dataset import GoldenDataset
from scripts.run_evaluation import evaluate_retrieval_scenario

def reconstruct_segments_from_fixed_corpus(fixed_corpus_path: Path) -> List[Tuple[str, str]]:
    """Rekonstruksi segmen teks pasal asli dari korpus fixed-size yang ada."""
    with open(fixed_corpus_path, "r", encoding="utf-8") as f:
        fixed_dict = json.load(f)
        
    pasal_texts = defaultdict(list)
    for k, v in fixed_dict.items():
        prefix = k.rsplit("_chunk_", 1)[0]
        pasal_texts[prefix].append(v)
        
    segments = []
    for prefix, chunks in pasal_texts.items():
        full_text = chunks[0]
        for next_chunk in chunks[1:]:
            tokens_next = next_chunk.split()
            # buang overlap 50 token yang berulang
            if len(tokens_next) > 50:
                full_text += " " + " ".join(tokens_next[50:])
            else:
                full_text += " " + next_chunk
        segments.append((prefix, full_text))
        
    return segments

def main():
    print("=" * 80)
    print("MEMULAI UJI SENSITIVITAS VARIASI UKURAN FIXED-SIZE CHUNKING")
    print("=" * 80)
    
    # 1. Pemuatan Golden Dataset
    dataset_path = DATASETS_DIR / "golden_dataset_rag_hukum_indonesia_rev3.csv"
    print(f"Loading Golden Dataset: {dataset_path}")
    dataset = GoldenDataset(dataset_path)
    print(f"Total skenario pengujian: {len(dataset.scenarios)} kueri")
    
    # 2. Inisialisasi Model IndoBERT
    print("Loading IndoBERT embedding model...")
    emb = IndoBERTEmbedding("models/indobert-base-p1")
    
    # Rekonstruksi segmen dasar
    fixed_corpus_path = PROCESSED_DATA_DIR / "kuhp_bersih_fixed.json"
    segments = reconstruct_segments_from_fixed_corpus(fixed_corpus_path)
    print(f"Segmen pasal terekontruksi: {len(segments)} segmen")
    
    chunk_sizes = [128, 256, 384, 500]
    results: List[Dict[str, Any]] = []
    
    for size in chunk_sizes:
        print("\n" + "=" * 70)
        print(f"PROSES VARIASI UKURAN: {size} TOKEN")
        print("=" * 70)
        
        # Buat chunks untuk ukuran size
        if size == 500:
            # Gunakan langsung korpus dan indeks 500 token yang sudah ada (606 chunk)
            with open(fixed_corpus_path, "r", encoding="utf-8") as f:
                corpus_dict = json.load(f)
            num_chunks = len(corpus_dict)
            print(f"Menggunakan korpus 500 token resmi: {num_chunks} chunks")
            bm25 = BM25Retriever(chunks_path=fixed_corpus_path)
            dense = DenseRetriever.load_from_dir(INDEXES_DIR / "faiss_index_kuhp_fixed", embedding=emb)
        else:
            chunker = FixedSizeChunker(chunk_size=size, overlap=50)
            chunks = chunker.chunk_segments(segments)
            num_chunks = len(chunks)
            print(f"Berhasil menghasilkan {num_chunks} chunks untuk ukuran {size} token")
            
            # Konversi ke format dict_chunks untuk BM25 dan FAISS
            dict_chunks = []
            for c in chunks:
                dict_chunks.append({
                    "id_unik": c.chunk_id,
                    "isi_teks": c.text,
                    "metadata": {"pasal_refs": c.pasal_refs or []}
                })
                
            print(f"Membangun indeks BM25 untuk {num_chunks} chunks...")
            bm25 = BM25Retriever(chunks_data=dict_chunks)
            
            print(f"Membangun indeks FAISS Dense untuk {num_chunks} chunks (batch_size=64)...")
            dense_inst = DenseRetriever(embedding=emb)
            dense_inst.build_from_chunks(dict_chunks, batch_size=64)
            dense = dense_inst
            
        # Evaluasi Skenario A: BM25 Leksikal Murni
        print(f"Menjalankan Evaluasi Skenario A (BM25 Murni) pada size={size}...")
        retriever_a = HybridRetriever(bm25, None, use_bm25=True, use_dense=False)
        _, metrics_a = evaluate_retrieval_scenario(f"Fixed {size} - BM25", retriever_a, dataset)
        
        row_a = {
            "Metode_Retrieval": "BM25 (Skenario A)",
            "Chunk_Size_Token": size,
            "Jumlah_Chunk": num_chunks,
            "Hit@1": f"{metrics_a['Hit_Rate@1'] * 100:.2f}%",
            "Hit@3": f"{metrics_a['Hit_Rate@3'] * 100:.2f}%",
            "Hit@5": f"{metrics_a['Hit_Rate@5'] * 100:.2f}%",
            "MRR": f"{metrics_a['MRR']:.4f}",
            "Avg_Latency_ms": f"{metrics_a['Avg_Latency_ms']:.2f} ms",
        }
        results.append(row_a)
        print(f"  > [BM25] Hit@1={row_a['Hit@1']} | Hit@5={row_a['Hit@5']} | MRR={row_a['MRR']} | Lat={row_a['Avg_Latency_ms']}")
        
        # Evaluasi Skenario B: Hybrid RRF Standar (BM25 + FAISS Dense)
        print(f"Menjalankan Evaluasi Skenario B (Hybrid RRF) pada size={size}...")
        retriever_b = HybridRetriever(bm25, dense, use_bm25=True, use_dense=True, rrf_k=60)
        _, metrics_b = evaluate_retrieval_scenario(f"Fixed {size} - Hybrid RRF", retriever_b, dataset)
        
        row_b = {
            "Metode_Retrieval": "Hybrid RRF (Skenario B)",
            "Chunk_Size_Token": size,
            "Jumlah_Chunk": num_chunks,
            "Hit@1": f"{metrics_b['Hit_Rate@1'] * 100:.2f}%",
            "Hit@3": f"{metrics_b['Hit_Rate@3'] * 100:.2f}%",
            "Hit@5": f"{metrics_b['Hit_Rate@5'] * 100:.2f}%",
            "MRR": f"{metrics_b['MRR']:.4f}",
            "Avg_Latency_ms": f"{metrics_b['Avg_Latency_ms']:.2f} ms",
        }
        results.append(row_b)
        print(f"  > [Hybrid] Hit@1={row_b['Hit@1']} | Hit@5={row_b['Hit@5']} | MRR={row_b['MRR']} | Lat={row_b['Avg_Latency_ms']}")
        
    # 3. Simpan Hasil ke CSV
    output_path = LOGS_DIR / "comparison" / "uji_variasi_fixed_size.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    df_results = pd.DataFrame(results)
    df_results.to_csv(output_path, index=False)
    
    print("\n" + "=" * 80)
    print(f"SUKSES: Hasil pengujian sensitivitas fixed-size disimpan di: {output_path}")
    print("=" * 80)
    print(df_results.to_string(index=False))
    print("=" * 80)

if __name__ == "__main__":
    main()
