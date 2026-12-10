#!/usr/bin/env python3
"""
Evaluasi Komprehensif Milestone 2 Sistem RAG KUHP (UU No. 1 Tahun 2023) [Read-Only].

Cakupan Eksekusi:
1. Bagian 1 - Matriks Perbandingan Lengkap (5 Variasi Chunk x 4 Metode Retrieval) pada 50 kueri Golden Dataset,
   disertai ekstraksi otomatis studi kasus kualitatif (BM25 vs Dense vs Weighted RRF).
   Output: logs/comparison/milestone2_full_comparison.csv
2. Bagian 2 - Data Perhitungan Manual Weighted RRF Step-by-Step + Simulasi Ambang Batas (Threshold Cut-Off)
   pada Top-10 kandidat dari 50 kueri (persentil skor absolut Weighted RRF, rasio relatif terhadap Top-1, dan Top-5).
   Output: logs/comparison/milestone2_threshold_analysis.csv
3. Bagian 3 - Evaluasi Skenario Uji Tambahan (Skenario A Multi-Kueri per Pasal + Skenario B Kasus Salah Kaprah)
   pada BM25, Dense Murni, dan Weighted RRF Terkalibrasi.
   Output: logs/comparison/milestone2_additional_tests.csv

Selain itu, ringkasan diagnostik dan contoh perhitungan tersimpan pada scratch JSON (/tmp/milestone2_summary.json)
tanpa menimpa berkas eksperimen lama di folder logs/comparison/.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(str(PROJECT_ROOT))

from scripts.run_evaluation import check_is_hit
from scripts.run_fixed_size_ablation import reconstruct_segments_from_fixed_corpus
from src.config.paths import DATA_DIR, DATASETS_DIR, INDEXES_DIR, LOGS_DIR, PROCESSED_DATA_DIR
from src.evaluation.golden_dataset import GoldenDataset
from src.preprocessing.chunker import FixedSizeChunker
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever, RetrievedLegalChunk
from src.retrieval.indobert_embedding import IndoBERTEmbedding


COMPARISON_DIR = LOGS_DIR / "comparison"
SUMMARY_JSON_PATH = Path("/tmp/milestone2_summary.json")


def evaluate_retriever_50q(
    chunk_label: str,
    num_chunks: int,
    method_label: str,
    retriever: HybridRetriever,
    dataset: GoldenDataset,
    top_k: int = 5,
) -> Tuple[Dict[str, Any], Dict[int, Dict[str, Any]]]:
    """Evaluasi satu kombinasi skema chunk dan metode retrieval di atas 50 kueri Golden Dataset."""
    hits_1 = 0
    hits_3 = 0
    hits_5 = 0
    rr_list: List[float] = []
    latencies_ms: List[float] = []
    per_query: Dict[int, Dict[str, Any]] = {}

    for scenario in dataset.scenarios:
        t0 = time.perf_counter()
        results: List[RetrievedLegalChunk] = retriever.search(scenario.query, top_k=top_k)
        lat_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(lat_ms)

        cids = [r.chunk_id for r in results]
        h1 = any(check_is_hit(cid, scenario.target_chunk_id, scenario.context) for cid in cids[:1])
        h3 = any(check_is_hit(cid, scenario.target_chunk_id, scenario.context) for cid in cids[:3])
        h5 = any(check_is_hit(cid, scenario.target_chunk_id, scenario.context) for cid in cids[:5])

        if h1:
            hits_1 += 1
        if h3:
            hits_3 += 1
        if h5:
            hits_5 += 1

        first_rank: Optional[int] = None
        rr = 0.0
        for rank_idx, cid in enumerate(cids, start=1):
            if check_is_hit(cid, scenario.target_chunk_id, scenario.context):
                first_rank = rank_idx
                rr = 1.0 / rank_idx
                break
        rr_list.append(rr)

        per_query[int(scenario.id)] = {
            "id": int(scenario.id),
            "query": scenario.query,
            "konteks_pasal": scenario.context,
            "target_chunk_id": scenario.target_chunk_id,
            "hit_1": h1,
            "hit_3": h3,
            "hit_5": h5,
            "rank": first_rank,
            "rr": rr,
            "top5_ids": cids[:5],
            "top1_score": float(results[0].score) if results else 0.0,
            "latency_ms": lat_ms,
        }

    n = len(dataset.scenarios)
    h1_pct = (hits_1 / n) * 100.0
    h3_pct = (hits_3 / n) * 100.0
    h5_pct = (hits_5 / n) * 100.0
    mrr_val = sum(rr_list) / n
    avg_lat = sum(latencies_ms) / n

    summary_row = {
        "Ukuran/Metode Chunk": chunk_label,
        "Jumlah Chunk": num_chunks,
        "Metode Retrieval": method_label,
        "Hit@1": f"{h1_pct:.2f}%",
        "Hit@3": f"{h3_pct:.2f}%",
        "Hit@5": f"{h5_pct:.2f}%",
        "MRR": f"{mrr_val:.4f}",
        "Latensi (ms)": f"{avg_lat:.2f}",
        "_h1": h1_pct,
        "_h3": h3_pct,
        "_h5": h5_pct,
        "_mrr": mrr_val,
        "_lat": avg_lat,
    }
    print(
        f"  [{chunk_label} | {method_label}] "
        f"Hit@1={h1_pct:.2f}% | Hit@3={h3_pct:.2f}% | Hit@5={h5_pct:.2f}% | "
        f"MRR={mrr_val:.4f} | Lat={avg_lat:.2f} ms",
        flush=True,
    )
    return summary_row, per_query


def build_retrievers_for_methods(
    bm25: BM25Retriever,
    dense: DenseRetriever,
) -> List[Tuple[str, HybridRetriever]]:
    """Menyusun keempat metode retrieval wajib untuk satu indeks chunk."""
    return [
        (
            "Sparse Murni (BM25)",
            HybridRetriever(bm25, None, use_bm25=True, use_dense=False),
        ),
        (
            "Dense Murni (IndoBERT + FAISS)",
            HybridRetriever(None, dense, use_bm25=False, use_dense=True),
        ),
        (
            "Hybrid RRF Standar (w=1.0:1.0, k=60)",
            HybridRetriever(
                bm25,
                dense,
                use_bm25=True,
                use_dense=True,
                rrf_k=60,
                w_bm25=1.0,
                w_dense=1.0,
                bm25_primacy_threshold=0.0,
            ),
        ),
        (
            "Weighted RRF Terkalibrasi (w=2.0:0.3, k=60)",
            HybridRetriever(
                bm25,
                dense,
                use_bm25=True,
                use_dense=True,
                rrf_k=60,
                w_bm25=2.0,
                w_dense=0.3,
            ),
        ),
    ]


def extract_qualitative_cases(
    per_query_by_method: Dict[str, Dict[int, Dict[str, Any]]],
    bm25_sem: BM25Retriever,
    dense_sem: DenseRetriever,
    dataset: GoldenDataset,
) -> Dict[str, Any]:
    """Mengekstrak studi kasus kualitatif nyata dari 50 kueri pada indeks Semantic Tri-Blok."""
    q_bm25 = per_query_by_method["Sparse Murni (BM25)"]
    q_dense = per_query_by_method["Dense Murni (IndoBERT + FAISS)"]
    q_std = per_query_by_method["Hybrid RRF Standar (w=1.0:1.0, k=60)"]
    q_wrrf = per_query_by_method["Weighted RRF Terkalibrasi (w=2.0:0.3, k=60)"]

    bm25_win_dense_fail: List[Dict[str, Any]] = []
    dense_win_bm25_fail: List[Dict[str, Any]] = []
    dense_better_rank_than_bm25: List[Dict[str, Any]] = []
    both_fail_hit5_hybrid_wins: List[Dict[str, Any]] = []
    both_fail_hit1_hybrid_wins: List[Dict[str, Any]] = []
    wrrf_rescues_bm25_miss: List[Dict[str, Any]] = []

    scenario_map = {int(s.id): s for s in dataset.scenarios}

    for qid in sorted(scenario_map.keys()):
        rb = q_bm25[qid]
        rd = q_dense[qid]
        rs = q_std[qid]
        rw = q_wrrf[qid]

        rec = {
            "id": qid,
            "query": rb["query"],
            "konteks_pasal": rb["konteks_pasal"],
            "target_chunk_id": rb["target_chunk_id"],
            "bm25_rank": rb["rank"],
            "dense_rank": rd["rank"],
            "std_rrf_rank": rs["rank"],
            "weighted_rrf_rank": rw["rank"],
            "bm25_top5": rb["top5_ids"],
            "dense_top5": rd["top5_ids"],
            "weighted_rrf_top5": rw["top5_ids"],
        }

        if rb["hit_5"] and not rd["hit_5"]:
            bm25_win_dense_fail.append(rec)
        if rd["hit_5"] and not rb["hit_5"]:
            dense_win_bm25_fail.append(rec)
        if rd["rank"] is not None and (rb["rank"] is None or rd["rank"] < rb["rank"]):
            dense_better_rank_than_bm25.append(rec)
        if (not rb["hit_5"]) and (not rd["hit_5"]) and (rw["hit_5"] or rs["hit_5"]):
            both_fail_hit5_hybrid_wins.append(rec)
        if (not rb["hit_1"]) and (not rd["hit_1"]) and rw["hit_1"]:
            both_fail_hit1_hybrid_wins.append(rec)
        if (not rb["hit_5"]) and rw["hit_5"]:
            # Tambahkan info kandidat Top-30 masing-masing cabang agar jelas dari mana target terangkat
            s_obj = scenario_map[qid]
            b30 = bm25_sem.search(s_obj.query, top_k=30)
            d30 = dense_sem.search(s_obj.query, top_k=30)
            rec["bm25_rank_in_top30"] = next(
                (i + 1 for i, (cid, _) in enumerate(b30) if check_is_hit(cid, s_obj.target_chunk_id, s_obj.context)),
                None,
            )
            rec["dense_rank_in_top30"] = next(
                (i + 1 for i, (cid, _) in enumerate(d30) if check_is_hit(cid, s_obj.target_chunk_id, s_obj.context)),
                None,
            )
            wrrf_rescues_bm25_miss.append(rec)

    return {
        "counts": {
            "bm25_win_dense_fail": len(bm25_win_dense_fail),
            "dense_win_bm25_fail": len(dense_win_bm25_fail),
            "dense_strictly_better_rank": len(dense_better_rank_than_bm25),
            "both_fail_top5_hybrid_wins": len(both_fail_hit5_hybrid_wins),
            "both_fail_top1_wrrf_wins": len(both_fail_hit1_hybrid_wins),
            "wrrf_rescues_bm25_miss_top5": len(wrrf_rescues_bm25_miss),
        },
        "bm25_win_dense_fail": bm25_win_dense_fail[:5],
        "dense_win_bm25_fail": dense_win_bm25_fail[:5],
        "dense_better_rank_than_bm25": dense_better_rank_than_bm25[:5],
        "both_fail_hit5_hybrid_wins": both_fail_hit5_hybrid_wins[:5],
        "both_fail_hit1_hybrid_wins": both_fail_hit1_hybrid_wins[:5],
        "wrrf_rescues_bm25_miss": wrrf_rescues_bm25_miss,
    }


def run_bagian1_comparison(
    dataset: GoldenDataset,
    emb: IndoBERTEmbedding,
    bm25_sem: BM25Retriever,
    dense_sem: DenseRetriever,
) -> Dict[str, Any]:
    """Menjalankan evaluasi lengkap 5 variasi chunk x 4 metode retrieval pada 50 kueri."""
    print("\n" + "=" * 80, flush=True)
    print("BAGIAN 1: MATRIKS PERBANDINGAN LENGKAP (5 VARIASI CHUNK x 4 METODE)", flush=True)
    print("=" * 80, flush=True)

    fixed_corpus_path = PROCESSED_DATA_DIR / "kuhp_bersih_fixed.json"
    segments = reconstruct_segments_from_fixed_corpus(fixed_corpus_path)

    rows: List[Dict[str, Any]] = []

    # A. Empat Variasi Fixed-Size (128, 256, 384, 500)
    for size in [128, 256, 384, 500]:
        chunk_label = f"Fixed-Size {size} Token"
        print(f"\n--- Memproses {chunk_label} ---", flush=True)
        if size == 500:
            with open(fixed_corpus_path, "r", encoding="utf-8") as f:
                corpus_dict = json.load(f)
            num_chunks = len(corpus_dict)
            bm25_idx = BM25Retriever(chunks_path=fixed_corpus_path)
            dense_idx = DenseRetriever.load_from_dir(INDEXES_DIR / "faiss_index_kuhp_fixed", embedding=emb)
        else:
            chunker = FixedSizeChunker(chunk_size=size, overlap=50)
            chunks = chunker.chunk_segments(segments)
            num_chunks = len(chunks)
            dict_chunks = [
                {
                    "id_unik": c.chunk_id,
                    "isi_teks": c.text,
                    "metadata": {"pasal_refs": c.pasal_refs or []},
                }
                for c in chunks
            ]
            bm25_idx = BM25Retriever(chunks_data=dict_chunks)
            dense_idx = DenseRetriever(embedding=emb)
            print(f"  Membangun indeks FAISS sementara untuk {num_chunks} chunks...", flush=True)
            dense_idx.build_from_chunks(dict_chunks, batch_size=64)

        for method_label, retriever in build_retrievers_for_methods(bm25_idx, dense_idx):
            summary_row, _ = evaluate_retriever_50q(chunk_label, num_chunks, method_label, retriever, dataset)
            rows.append(summary_row)

    # B. Hierarchical Semantic Chunking (Tri-Blok) - Indeks Persisten (643 chunks)
    sem_label = "Hierarchical Semantic (Tri-Blok)"
    with open(PROCESSED_DATA_DIR / "kuhp_chunks_hierarchical.json", "r", encoding="utf-8") as f:
        sem_chunks = json.load(f)
    num_sem_chunks = len(sem_chunks)
    print(f"\n--- Memproses {sem_label} ({num_sem_chunks} chunks) ---", flush=True)

    sem_per_query: Dict[str, Dict[int, Dict[str, Any]]] = {}
    for method_label, retriever in build_retrievers_for_methods(bm25_sem, dense_sem):
        summary_row, pq = evaluate_retriever_50q(sem_label, num_sem_chunks, method_label, retriever, dataset)
        rows.append(summary_row)
        sem_per_query[method_label] = pq

    # Diagnostik tambahan peran Lexical Primacy Guardrail & Pure Weighted RRF pada Semantic Tri-Blok
    print("\n--- Diagnostik Tambahan Efek Lexical Primacy Guardrail (Semantic Tri-Blok) ---", flush=True)
    diag_specs = [
        (
            "Hybrid RRF Standar + Primacy (w=1.0:1.0)",
            HybridRetriever(bm25_sem, dense_sem, w_bm25=1.0, w_dense=1.0, rrf_k=60),
        ),
        (
            "Weighted RRF Murni Tanpa Primacy (w=2.0:0.3)",
            HybridRetriever(bm25_sem, dense_sem, w_bm25=2.0, w_dense=0.3, rrf_k=60, bm25_primacy_threshold=0.0),
        ),
    ]
    diag_rows: List[Dict[str, Any]] = []
    for diag_label, diag_ret in diag_specs:
        drow, _ = evaluate_retriever_50q(sem_label, num_sem_chunks, diag_label, diag_ret, dataset)
        diag_rows.append(
            {k: v for k, v in drow.items() if not k.startswith("_")}
        )

    export_cols = ["Ukuran/Metode Chunk", "Jumlah Chunk", "Metode Retrieval", "Hit@1", "Hit@3", "Hit@5", "MRR", "Latensi (ms)"]
    df_out = pd.DataFrame(rows)[export_cols]
    out_csv = COMPARISON_DIR / "milestone2_full_comparison.csv"
    df_out.to_csv(out_csv, index=False)
    print(f"\n[SAVED] {out_csv}", flush=True)

    qualitative = extract_qualitative_cases(sem_per_query, bm25_sem, dense_sem, dataset)
    return {
        "full_comparison_rows": df_out.to_dict(orient="records"),
        "primacy_diagnostics": diag_rows,
        "qualitative_cases": qualitative,
    }


def extract_manual_rrf_example(
    dataset: GoldenDataset,
    bm25_sem: BM25Retriever,
    dense_sem: DenseRetriever,
) -> Dict[str, Any]:
    """Mengekstrak 1 contoh nyata perhitungan manual Weighted RRF step-by-step dari Golden Dataset."""
    wrrf_pure = HybridRetriever(bm25_sem, dense_sem, w_bm25=2.0, w_dense=0.3, rrf_k=60, bm25_primacy_threshold=0.0)
    wrrf_default = HybridRetriever(bm25_sem, dense_sem, w_bm25=2.0, w_dense=0.3, rrf_k=60)

    # Pilih kueri representatif di mana target muncul di kedua cabang Top-30, masuk Top-3,
    # dan (diutamakan) skor pure RRF identik dengan skor sistem (tanpa distorsi boost primacy)
    # serta Weighted RRF memperbaiki atau mempertahankan peringkat terbaik.
    scored_candidates: List[Tuple[Tuple[int, int, int], Any, List[RetrievedLegalChunk]]] = []
    for s in dataset.scenarios:
        res_default = wrrf_default.search(s.query, top_k=10)
        target_hits = [r for r in res_default if check_is_hit(r.chunk_id, s.target_chunk_id, s.context)]
        if not target_hits:
            continue
        t = target_hits[0]
        if t.bm25_rank is not None and t.dense_rank is not None:
            pure_score = (2.0 / (60 + t.bm25_rank)) + (0.3 / (60 + t.dense_rank))
            no_boost = 1 if abs(float(t.score) - pure_score) <= 1e-6 else 0
            promoted_over_bm25 = 1 if t.bm25_rank > t.rank else 0
            top3_flag = 1 if t.rank <= 3 else 0
            scored_candidates.append(((no_boost, promoted_over_bm25, top3_flag), s, res_default))

    scored_candidates.sort(key=lambda x: (x[0], -int(x[1].id)), reverse=True)
    _, chosen_s, chosen_res = scored_candidates[0]
    res_pure = wrrf_pure.search(chosen_s.query, top_k=10)

    top5_breakdown = []
    for r in chosen_res[:5]:
        bm25_term = (2.0 / (60 + r.bm25_rank)) if r.bm25_rank is not None else 0.0
        dense_term = (0.3 / (60 + r.dense_rank)) if r.dense_rank is not None else 0.0
        rrf_raw = bm25_term + dense_term
        cos_sim = (1.0 - (float(r.dense_score) / 2.0)) if r.dense_score is not None else None
        top5_breakdown.append(
            {
                "rank_final": r.rank,
                "chunk_id": r.chunk_id,
                "is_target": check_is_hit(r.chunk_id, chosen_s.target_chunk_id, chosen_s.context),
                "bm25_rank": r.bm25_rank,
                "bm25_score": round(float(r.bm25_score), 4) if r.bm25_score is not None else None,
                "dense_rank": r.dense_rank,
                "dense_l2_sq": round(float(r.dense_score), 6) if r.dense_score is not None else None,
                "dense_cosine": round(cos_sim, 6) if cos_sim is not None else None,
                "rrf_bm25_component": round(bm25_term, 6),
                "rrf_dense_component": round(dense_term, 6),
                "rrf_pure_score": round(rrf_raw, 6),
                "system_returned_score": round(float(r.score), 6),
                "primacy_boost_applied": abs(float(r.score) - rrf_raw) > 1e-6,
            }
        )

    return {
        "query_id": int(chosen_s.id),
        "query": chosen_s.query,
        "konteks_pasal": chosen_s.context,
        "target_chunk_id": chosen_s.target_chunk_id,
        "w_bm25": 2.0,
        "w_dense": 0.3,
        "rrf_k": 60,
        "top5_breakdown": top5_breakdown,
        "top5_pure_wrrf_ids": [r.chunk_id for r in res_pure[:5]],
    }


def evaluate_threshold_point(
    all_candidates_per_query: List[Tuple[Any, List[Dict[str, Any]]]],
    mode: str,
    param_value: float,
    desc: str,
) -> Dict[str, Any]:
    """Menghitung metrik Precision, Noise Filtering, Hit Rate (Recall), dan F1 untuk satu titik threshold."""
    total_queries = len(all_candidates_per_query)
    total_raw_slots = sum(len(cands) for _, cands in all_candidates_per_query)  # 50 * 10 = 500
    total_raw_noise = sum(1 for _, cands in all_candidates_per_query for c in cands if not c["is_hit"])

    kept_counts: List[int] = []
    kept_hits_total = 0
    kept_total = 0
    noise_kept_total = 0
    queries_with_target_kept = 0
    zero_context_queries = 0

    for _, cands in all_candidates_per_query:
        if mode == "top_k":
            kept = cands[: int(param_value)]
        elif mode == "abs_rrf":
            kept = [c for c in cands if c["score_eval"] >= param_value]
        elif mode == "rel_top1":
            top1_s = cands[0]["score_eval"] if cands else 0.0
            cutoff = param_value * top1_s
            kept = [c for c in cands if c["score_eval"] >= cutoff]
        else:
            raise ValueError(f"Mode threshold tidak dikenal: {mode}")

        kept_counts.append(len(kept))
        if len(kept) == 0:
            zero_context_queries += 1

        n_rel = sum(1 for c in kept if c["is_hit"])
        kept_hits_total += n_rel
        kept_total += len(kept)
        noise_kept_total += len(kept) - n_rel
        if n_rel > 0:
            queries_with_target_kept += 1

    avg_kept = kept_total / total_queries
    noise_filtered_pct = ((total_raw_noise - noise_kept_total) / total_raw_noise) * 100.0 if total_raw_noise else 0.0
    precision_pct = (kept_hits_total / kept_total) * 100.0 if kept_total > 0 else 0.0
    recall_pct = (queries_with_target_kept / total_queries) * 100.0
    f1_pct = (
        (2.0 * precision_pct * recall_pct) / (precision_pct + recall_pct)
        if (precision_pct + recall_pct) > 0
        else 0.0
    )

    return {
        "Tipe_Threshold": mode,
        "Konfigurasi_Threshold": desc,
        "Nilai_Ambang": f"{param_value:.6f}" if mode == "abs_rrf" else f"{param_value:.2f}",
        "Rata2_Kandidat_Lolos": f"{avg_kept:.2f}",
        "Noise_Dibuang (%)": f"{noise_filtered_pct:.2f}%",
        "Precision_Lolos (%)": f"{precision_pct:.2f}%",
        "Recall_Hit_Rate (%)": f"{recall_pct:.2f}%",
        "F1_Harmonik (%)": f"{f1_pct:.2f}%",
        "Query_Tanpa_Konteks": zero_context_queries,
    }


def run_bagian2_rrf_and_threshold(
    dataset: GoldenDataset,
    bm25_sem: BM25Retriever,
    dense_sem: DenseRetriever,
) -> Dict[str, Any]:
    """Menjalankan simulasi threshold pada Top-10 Weighted RRF dan mengekstrak contoh hitungan manual."""
    print("\n" + "=" * 80, flush=True)
    print("BAGIAN 2: PERHITUNGAN MANUAL WEIGHTED RRF & ANALISIS THRESHOLD (TOP-10)", flush=True)
    print("=" * 80, flush=True)

    manual_example = extract_manual_rrf_example(dataset, bm25_sem, dense_sem)

    # Gunakan Weighted RRF murni (tanpa distorsi boost primacy) dan sistem default untuk inspeksi distribusi skor
    wrrf_sys = HybridRetriever(bm25_sem, dense_sem, w_bm25=2.0, w_dense=0.3, rrf_k=60)

    all_top10_sys: List[Tuple[Any, List[Dict[str, Any]]]] = []
    all_pure_scores: List[float] = []
    all_sys_scores: List[float] = []
    target_pure_scores: List[float] = []
    nontarget_pure_scores: List[float] = []
    ratio_to_top1_targets: List[float] = []
    ratio_to_top1_nontargets: List[float] = []

    for s in dataset.scenarios:
        res10 = wrrf_sys.search(s.query, top_k=10)
        cand_list: List[Dict[str, Any]] = []
        # Hitung juga skor pure Weighted RRF per kandidat Top-10
        pure_scores_q: List[float] = []
        for r in res10:
            bm25_comp = (2.0 / (60 + r.bm25_rank)) if r.bm25_rank is not None else 0.0
            dense_comp = (0.3 / (60 + r.dense_rank)) if r.dense_rank is not None else 0.0
            pure_rrf = bm25_comp + dense_comp
            is_hit = check_is_hit(r.chunk_id, s.target_chunk_id, s.context)
            pure_scores_q.append(pure_rrf)
            all_pure_scores.append(pure_rrf)
            all_sys_scores.append(float(r.score))
            if is_hit:
                target_pure_scores.append(pure_rrf)
            else:
                nontarget_pure_scores.append(pure_rrf)
            cand_list.append(
                {
                    "chunk_id": r.chunk_id,
                    "rank_sys": r.rank,
                    "sys_score": float(r.score),
                    "pure_rrf": pure_rrf,
                    "score_eval": pure_rrf,  # default eval pada pure RRF agar terukur matematis kontinyu
                    "is_hit": is_hit,
                }
            )
        top1_pure = cand_list[0]["pure_rrf"] if cand_list else 1.0
        for c in cand_list:
            rel_ratio = c["pure_rrf"] / top1_pure if top1_pure > 0 else 0.0
            if c["is_hit"]:
                ratio_to_top1_targets.append(rel_ratio)
            else:
                ratio_to_top1_nontargets.append(rel_ratio)
        all_top10_sys.append((s, cand_list))

    # Statistik distribusi skor pure RRF dan skor sistem
    arr_pure = np.array(all_pure_scores, dtype=float)
    pct_points = {p: float(np.percentile(arr_pure, p)) for p in [10, 25, 50, 75, 90]}
    dist_stats = {
        "n_candidates_total": int(len(arr_pure)),
        "pure_rrf_min": round(float(arr_pure.min()), 6),
        "pure_rrf_p10": round(pct_points[10], 6),
        "pure_rrf_p25": round(pct_points[25], 6),
        "pure_rrf_p50": round(pct_points[50], 6),
        "pure_rrf_p75": round(pct_points[75], 6),
        "pure_rrf_p90": round(pct_points[90], 6),
        "pure_rrf_max": round(float(arr_pure.max()), 6),
        "target_pure_rrf_mean": round(float(np.mean(target_pure_scores)), 6),
        "nontarget_pure_rrf_mean": round(float(np.mean(nontarget_pure_scores)), 6),
        "sys_score_min": round(float(min(all_sys_scores)), 6),
        "sys_score_max": round(float(max(all_sys_scores)), 6),
    }

    # Evaluasi threshold berbasis skor Weighted RRF murni vs baseline pemotongan Top-K & rasio Top-1
    # Gunakan urutan ranking sistem (wrrf_sys) tetapi evaluasi pula skor pure RRF & rasio Top-1 sistem.
    threshold_rows: List[Dict[str, Any]] = []

    # 1. Baseline Top-10 (tanpa cut-off) & Top-5 (konfigurasi produksi saat ini)
    threshold_rows.append(
        evaluate_threshold_point(all_top10_sys, "top_k", 10, "Baseline Top-10 (Tanpa Filtering)")
    )
    threshold_rows.append(
        evaluate_threshold_point(all_top10_sys, "top_k", 5, "Pemotongan Kardinalitas Top-5 (Konfigurasi Sistem)")
    )
    threshold_rows.append(
        evaluate_threshold_point(all_top10_sys, "top_k", 3, "Pemotongan Kardinalitas Top-3 (Ketat)")
    )

    # 2. Ambang Batas Absolut Berbasis Persentil Distribusi Skor Weighted RRF (P10, P25, P50, P75, P90)
    for p_label, p_val in [(10, pct_points[10]), (25, pct_points[25]), (50, pct_points[50]), (75, pct_points[75]), (90, pct_points[90])]:
        threshold_rows.append(
            evaluate_threshold_point(
                all_top10_sys,
                "abs_rrf",
                p_val,
                f"Persentil P{p_label} Skor Weighted RRF",
            )
        )

    # 3. Ambang Batas Rasio Relatif terhadap Skor Kandidat Top-1 (score >= rho * Top-1)
    # Evaluasi juga memakai skor aktual sistem (termasuk guardrail primacy) pada rasio relatif Top-1
    all_top10_rel_sys: List[Tuple[Any, List[Dict[str, Any]]]] = []
    for s, cands in all_top10_sys:
        cloned = [{**c, "score_eval": c["sys_score"]} for c in cands]
        all_top10_rel_sys.append((s, cloned))

    for rho in [0.50, 0.70, 0.85, 0.90]:
        threshold_rows.append(
            evaluate_threshold_point(
                all_top10_rel_sys,
                "rel_top1",
                rho,
                f"Rasio >= {int(rho * 100)}% Skor Top-1 (Skor Sistem Aktual)",
            )
        )

    df_thresh = pd.DataFrame(threshold_rows)
    out_csv = COMPARISON_DIR / "milestone2_threshold_analysis.csv"
    df_thresh.to_csv(out_csv, index=False)
    print(df_thresh.to_string(index=False), flush=True)
    print(f"[SAVED] {out_csv}", flush=True)

    return {
        "manual_rrf_example": manual_example,
        "score_distribution": dist_stats,
        "threshold_rows": threshold_rows,
    }


def check_additional_hit(cid: str, targets: List[str]) -> bool:
    """Pencocokan target presisi untuk uji tambahan (ayat spesifik harus cocok persis)."""
    for target in targets:
        if "_ayat_" in target:
            if cid == target:
                return True
        else:
            if cid == target or cid.startswith(target + "_ayat_"):
                return True
    return False


def format_top3(results: List[RetrievedLegalChunk]) -> str:
    """Memformat daftar Top-3 chunk beserta skor ringkas."""
    return " | ".join(f"{r.chunk_id} ({r.score:.4f})" for r in results[:3])


def find_first_rank(results: List[RetrievedLegalChunk], targets: List[str]) -> Optional[int]:
    """Mencari peringkat kemunculan pertama dari salah satu target chunk."""
    for idx, r in enumerate(results, start=1):
        if check_additional_hit(r.chunk_id, targets):
            return idx
    return None


def run_bagian3_additional_tests(
    bm25_sem: BM25Retriever,
    dense_sem: DenseRetriever,
) -> Dict[str, Any]:
    """Menjalankan Skenario A (Multi-Kueri) dan Skenario B (Salah Kaprah) pada 3 metode."""
    print("\n" + "=" * 80, flush=True)
    print("BAGIAN 3: SKENARIO UJI TAMBAHAN (MULTI-KUERI & KASUS SALAH KAPRAH)", flush=True)
    print("=" * 80, flush=True)

    test_path = DATA_DIR / "uji_tambahan_milestone2.json"
    with open(test_path, "r", encoding="utf-8") as f:
        test_data = json.load(f)

    retrievers = {
        "BM25": HybridRetriever(bm25_sem, None, use_bm25=True, use_dense=False),
        "Dense": HybridRetriever(None, dense_sem, use_bm25=False, use_dense=True),
        "Weighted_RRF": HybridRetriever(bm25_sem, dense_sem, use_bm25=True, use_dense=True, rrf_k=60, w_bm25=2.0, w_dense=0.3),
    }

    rows_export: List[Dict[str, Any]] = []
    scen_a_summary: List[Dict[str, Any]] = []
    scen_b_summary: List[Dict[str, Any]] = []

    # 1. Skenario A: Multi-Kueri per Pasal Terpilih
    print("\n--- Skenario A: Multi-Kueri per Pasal Terpilih ---", flush=True)
    for group in test_data["scenario_a_multi_query"]:
        pasal_id = group["pasal_id"]
        pasal_label = group["pasal_label"]
        category = group["category"]
        targets = [pasal_id]

        group_hits = {m: {"hit3": 0, "hit5": 0} for m in retrievers}
        for q_item in group["queries"]:
            query_text = q_item["query"]
            row: Dict[str, Any] = {
                "Skenario": "Skenario A (Multi-Kueri)",
                "ID_Uji": q_item["query_id"],
                "Kategori_Atau_Judul": category,
                "Variasi_Kueri": q_item["variant_type"],
                "Query": query_text,
                "Trap_Pasal": "-",
                "Target_Pasal": pasal_label,
                "Target_Chunk_IDs": pasal_id,
            }
            for m_name, ret in retrievers.items():
                res5 = ret.search(query_text, top_k=5)
                rk = find_first_rank(res5, targets)
                h3 = rk is not None and rk <= 3
                h5 = rk is not None and rk <= 5
                if h3:
                    group_hits[m_name]["hit3"] += 1
                if h5:
                    group_hits[m_name]["hit5"] += 1
                row[f"{m_name}_Top3"] = format_top3(res5)
                row[f"{m_name}_Rank"] = rk if rk is not None else ">5"
                row[f"{m_name}_Hit@3"] = h3
                row[f"{m_name}_Hit@5"] = h5
            rows_export.append(row)

        n_var = len(group["queries"])
        sa_rec = {
            "pasal_id": pasal_id,
            "pasal_label": pasal_label,
            "category": category,
            "bm25_hit3": f"{group_hits['BM25']['hit3']}/{n_var}",
            "bm25_hit5": f"{group_hits['BM25']['hit5']}/{n_var}",
            "dense_hit3": f"{group_hits['Dense']['hit3']}/{n_var}",
            "dense_hit5": f"{group_hits['Dense']['hit5']}/{n_var}",
            "wrrf_hit3": f"{group_hits['Weighted_RRF']['hit3']}/{n_var}",
            "wrrf_hit5": f"{group_hits['Weighted_RRF']['hit5']}/{n_var}",
        }
        scen_a_summary.append(sa_rec)
        print(
            f"  {pasal_label:16s} | BM25 Hit@3={sa_rec['bm25_hit3']} Hit@5={sa_rec['bm25_hit5']} | "
            f"Dense Hit@3={sa_rec['dense_hit3']} Hit@5={sa_rec['dense_hit5']} | "
            f"WRRF Hit@3={sa_rec['wrrf_hit3']} Hit@5={sa_rec['wrrf_hit5']}",
            flush=True,
        )

    # 2. Skenario B: Kasus Salah Kaprah / Interpretasi Keliru
    print("\n--- Skenario B: Kasus Salah Kaprah / Miskonsepsi Hukum ---", flush=True)
    for case in test_data["scenario_b_misconceptions"]:
        query_text = case["query"]
        targets = case["target_pasal"]
        traps = case["trap_pasal"]

        row = {
            "Skenario": "Skenario B (Salah Kaprah)",
            "ID_Uji": case["case_id"],
            "Kategori_Atau_Judul": case["title"],
            "Variasi_Kueri": "Kasus Miskonsepsi",
            "Query": query_text,
            "Trap_Pasal": case["trap_label"],
            "Target_Pasal": case["target_label"],
            "Target_Chunk_IDs": "|".join(targets),
        }
        case_diag: Dict[str, Any] = {
            "case_id": case["case_id"],
            "title": case["title"],
            "trap_label": case["trap_label"],
            "target_label": case["target_label"],
        }
        for m_name, ret in retrievers.items():
            res5 = ret.search(query_text, top_k=5)
            rk = find_first_rank(res5, targets)
            trap_rk = find_first_rank(res5, traps)
            h3 = rk is not None and rk <= 3
            h5 = rk is not None and rk <= 5
            row[f"{m_name}_Top3"] = format_top3(res5)
            row[f"{m_name}_Rank"] = rk if rk is not None else ">5"
            row[f"{m_name}_Hit@3"] = h3
            row[f"{m_name}_Hit@5"] = h5
            case_diag[m_name] = {
                "top3": [r.chunk_id for r in res5[:3]],
                "top5": [r.chunk_id for r in res5[:5]],
                "target_rank": rk,
                "trap_rank": trap_rk,
                "hit3": h3,
                "hit5": h5,
            }
        rows_export.append(row)
        scen_b_summary.append(case_diag)
        print(
            f"  {case['case_id']:28s} | "
            f"BM25 Top3={case_diag['BM25']['top3']} (rk={case_diag['BM25']['target_rank']}) | "
            f"Dense Top3={case_diag['Dense']['top3']} (rk={case_diag['Dense']['target_rank']}) | "
            f"WRRF Top3={case_diag['Weighted_RRF']['top3']} (rk={case_diag['Weighted_RRF']['target_rank']})",
            flush=True,
        )

    df_add = pd.DataFrame(rows_export)
    out_csv = COMPARISON_DIR / "milestone2_additional_tests.csv"
    df_add.to_csv(out_csv, index=False)
    print(f"\n[SAVED] {out_csv}", flush=True)

    return {
        "scenario_a_summary": scen_a_summary,
        "scenario_b_summary": scen_b_summary,
        "rows_count": len(rows_export),
    }


def main() -> None:
    """Titik masuk utama evaluasi lengkap Milestone 2 (read-only terhadap indeks & log lama)."""
    t_start = time.perf_counter()
    print("=" * 80, flush=True)
    print("EKSEKUSI EVALUASI LENGKAP MILESTONE 2 (READ-ONLY)", flush=True)
    print("=" * 80, flush=True)

    COMPARISON_DIR.mkdir(parents=True, exist_ok=True)
    dataset = GoldenDataset(DATASETS_DIR / "golden_dataset_rag_hukum_indonesia_rev3.csv")

    print("Memuat IndoBERT Embedding & Indeks Persisten Semantic Tri-Blok...", flush=True)
    emb = IndoBERTEmbedding("models/indobert-base-p1")
    bm25_sem = BM25Retriever.load_index(PROCESSED_DATA_DIR / "bm25_index.pkl")
    dense_sem = DenseRetriever.load_from_dir(PROCESSED_DATA_DIR / "faiss_index_kuhp", embedding=emb)

    b1 = run_bagian1_comparison(dataset, emb, bm25_sem, dense_sem)
    b2 = run_bagian2_rrf_and_threshold(dataset, bm25_sem, dense_sem)
    b3 = run_bagian3_additional_tests(bm25_sem, dense_sem)

    elapsed = time.perf_counter() - t_start
    summary_payload = {
        "elapsed_seconds": round(elapsed, 2),
        "bagian1": b1,
        "bagian2": b2,
        "bagian3": b3,
    }
    with open(SUMMARY_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 80, flush=True)
    print(f"SELESAI SELURUH EVALUASI MILESTONE 2 DALAM {elapsed:.2f} DETIK", flush=True)
    print(f"Ringkasan JSON disimpan di: {SUMMARY_JSON_PATH}", flush=True)
    print("=" * 80, flush=True)


if __name__ == "__main__":
    main()
