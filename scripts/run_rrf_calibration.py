#!/usr/bin/env python3
"""
Uji Sensitivitas dan Kalibrasi Parameter Weighted RRF (Read-Only Evaluation).
Evaluasi pada 50 kueri Golden Dataset menggunakan korpus Hierarchical Semantic KUHP.

Konfigurasi yang diuji:
1. Variasi Bobot (w_bm25 : w_dense) pada k = 60:
   [1.00:0.00, 0.80:0.20, 0.70:0.30, 0.65:0.35, 0.60:0.40, 0.50:0.50, 0.40:0.60, 0.30:0.70, 0.00:1.00]
2. Variasi Konstanta Peredam (k) pada bobot 0.65:0.35:
   k in [10, 30, 60, 100]
3. Pembanding Tambahan: Konfigurasi Default Kode Sumber (w_bm25=2.00, w_dense=0.30, k=60).

Hasil diekspor ke: logs/comparison/kalibrasi_weighted_rrf.csv
"""

import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd

# Pastikan path project root tersedia
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(str(PROJECT_ROOT))

from src.config.paths import DATASETS_DIR, PROCESSED_DATA_DIR, LOGS_DIR
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.indobert_embedding import IndoBERTEmbedding
from src.evaluation.golden_dataset import GoldenDataset
from scripts.run_evaluation import check_is_hit

def evaluate_configuration(
    retriever: HybridRetriever,
    dataset: GoldenDataset,
    w_bm25: float,
    w_dense: float,
    k: int,
    config_label: str = "",
) -> Dict[str, Any]:
    """Evaluasi satu konfigurasi parameter pada 50 kueri."""
    hits_at_1 = 0
    hits_at_3 = 0
    hits_at_5 = 0
    reciprocal_ranks: List[float] = []
    latencies: List[float] = []
    
    for s in dataset.scenarios:
        t0 = time.perf_counter()
        retrieved_chunks = retriever.search(s.query, top_k=5)
        latency_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(latency_ms)
        
        cids = [c.chunk_id for c in retrieved_chunks]
        
        hit_1 = any(check_is_hit(cid, s.target_chunk_id, s.context) for cid in cids[:1])
        hit_3 = any(check_is_hit(cid, s.target_chunk_id, s.context) for cid in cids[:3])
        hit_5 = any(check_is_hit(cid, s.target_chunk_id, s.context) for cid in cids[:5])
        
        if hit_1:
            hits_at_1 += 1
        if hit_3:
            hits_at_3 += 1
        if hit_5:
            hits_at_5 += 1
            
        rr = 0.0
        for rank, cid in enumerate(cids, start=1):
            if check_is_hit(cid, s.target_chunk_id, s.context):
                rr = 1.0 / rank
                break
        reciprocal_ranks.append(rr)
        
    n = len(dataset.scenarios)
    h1_val = hits_at_1 / n
    h3_val = hits_at_3 / n
    h5_val = hits_at_5 / n
    mrr_val = sum(reciprocal_ranks) / n
    avg_lat = sum(latencies) / n
    
    return {
        "Keterangan": config_label,
        "w_bm25": w_bm25,
        "w_dense": w_dense,
        "k": k,
        "Hit@1": f"{h1_val * 100:.2f}%",
        "Hit@3": f"{h3_val * 100:.2f}%",
        "Hit@5": f"{h5_val * 100:.2f}%",
        "MRR": f"{mrr_val:.4f}",
        "Avg_Latency_ms": f"{avg_lat:.2f} ms",
        "_h1": h1_val,
        "_h3": h3_val,
        "_h5": h5_val,
        "_mrr": mrr_val,
        "_lat": avg_lat,
    }

def main():
    print("=" * 80)
    print("MEMULAI UJI KALIBRASI & SENSITIVITAS WEIGHTED RRF (SKENARIO D)")
    print("=" * 80)
    
    # 1. Pemuatan Dataset dan Indeks Persisten
    dataset_path = DATASETS_DIR / "golden_dataset_rag_hukum_indonesia_rev3.csv"
    print(f"Loading Golden Dataset: {dataset_path}")
    dataset = GoldenDataset(dataset_path)
    print(f"Total skenario pengujian: {len(dataset.scenarios)} kueri")
    
    print("Loading IndoBERT model & persistent indices...")
    emb = IndoBERTEmbedding("models/indobert-base-p1")
    bm25_semantic = BM25Retriever.load_index(PROCESSED_DATA_DIR / "bm25_index.pkl")
    dense_semantic = DenseRetriever.load_from_dir(PROCESSED_DATA_DIR / "faiss_index_kuhp", embedding=emb)
    
    results: List[Dict[str, Any]] = []
    
    # Bagian 1: Variasi Bobot pada k = 60
    weight_variations = [
        (1.00, 0.00, "Variasi Bobot (Leksikal Murni)"),
        (0.80, 0.20, "Variasi Bobot (80:20)"),
        (0.70, 0.30, "Variasi Bobot (70:30)"),
        (0.65, 0.35, "Variasi Bobot (65:35 - Usulan Skripsi)"),
        (0.60, 0.40, "Variasi Bobot (60:40)"),
        (0.50, 0.50, "Variasi Bobot (50:50 - RRF Seimbang)"),
        (0.40, 0.60, "Variasi Bobot (40:60)"),
        (0.30, 0.70, "Variasi Bobot (30:70)"),
        (0.00, 1.00, "Variasi Bobot (Semantik Murni)"),
    ]
    
    print("\n[Bagian 1] Menjalankan Uji Variasi Bobot (k = 60)...")
    for wb, wd, desc in weight_variations:
        retriever = HybridRetriever(
            bm25_retriever=bm25_semantic,
            dense_retriever=dense_semantic,
            rrf_k=60,
            use_bm25=(wb > 0),
            use_dense=(wd > 0),
            w_bm25=wb,
            w_dense=wd,
        )
        res = evaluate_configuration(retriever, dataset, wb, wd, 60, desc)
        print(f"  > w_bm25={wb:.2f}, w_dense={wd:.2f}, k=60 | Hit@1={res['Hit@1']} | Hit@5={res['Hit@5']} | MRR={res['MRR']} | Lat={res['Avg_Latency_ms']}")
        results.append(res)
        
    # Bagian 2: Variasi Konstanta Peredam (k) pada bobot 0.65 : 0.35
    k_variations = [10, 30, 60, 100]
    print("\n[Bagian 2] Menjalankan Uji Variasi Konstanta Peredam k (bobot 0.65 : 0.35)...")
    for k_val in k_variations:
        retriever = HybridRetriever(
            bm25_retriever=bm25_semantic,
            dense_retriever=dense_semantic,
            rrf_k=k_val,
            use_bm25=True,
            use_dense=True,
            w_bm25=0.65,
            w_dense=0.35,
        )
        desc = f"Variasi Konstanta k={k_val} (Bobot 0.65:0.35)"
        res = evaluate_configuration(retriever, dataset, 0.65, 0.35, k_val, desc)
        print(f"  > k={k_val:3d}, w_bm25=0.65, w_dense=0.35 | Hit@1={res['Hit@1']} | Hit@5={res['Hit@5']} | MRR={res['MRR']} | Lat={res['Avg_Latency_ms']}")
        # Hindari duplikasi jika k=60 sudah ada di bagian 1
        if k_val != 60:
            results.append(res)
            
    # Bagian 3: Baseline Parameter Kode Sumber (w_bm25=2.00, w_dense=0.30, k=60)
    print("\n[Bagian 3] Evaluasi Parameter Default Kode Sumber (w_bm25=2.00, w_dense=0.30, k=60)...")
    retriever_code = HybridRetriever(
        bm25_retriever=bm25_semantic,
        dense_retriever=dense_semantic,
        rrf_k=60,
        use_bm25=True,
        use_dense=True,
        w_bm25=2.00,
        w_dense=0.30,
    )
    res_code = evaluate_configuration(retriever_code, dataset, 2.00, 0.30, 60, "Default Kode Sumber (2.00 : 0.30)")
    print(f"  > w_bm25=2.00, w_dense=0.30, k=60 | Hit@1={res_code['Hit@1']} | Hit@5={res_code['Hit@5']} | MRR={res_code['MRR']} | Lat={res_code['Avg_Latency_ms']}")
    results.append(res_code)
    
    # 4. Simpan ke CSV
    output_path = LOGS_DIR / "comparison" / "kalibrasi_weighted_rrf.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Kolom sesuai instruksi: w_bm25, w_dense, k, Hit@1, Hit@3, Hit@5, MRR, Avg_Latency_ms
    export_cols = ["w_bm25", "w_dense", "k", "Hit@1", "Hit@3", "Hit@5", "MRR", "Avg_Latency_ms", "Keterangan"]
    df_export = pd.DataFrame(results)[export_cols]
    df_export.to_csv(output_path, index=False)
    
    print("\n" + "=" * 80)
    print(f"SUKSES: Hasil kalibrasi berhasil disimpan di: {output_path}")
    print("=" * 80)
    print(df_export.to_string(index=False))
    print("=" * 80)

if __name__ == "__main__":
    main()
