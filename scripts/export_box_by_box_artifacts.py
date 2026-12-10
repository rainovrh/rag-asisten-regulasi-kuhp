#!/usr/bin/env python3
"""Read-Only Verification & Artifact Extraction Script for All 16 RAG KUHP Boxes.

Strictly READ-ONLY:
- Never modifies files in src/, data/, or logs/.
- Extracts concrete Inputs, Mechanisms, Outputs, and Validation Metrics for
  KOTAK 1 through KOTAK 16 directly from the live repository, PDF, JSONs,
  FAISS/BM25 indices, .env, CSV evaluation logs, and unittest runner.
- Outputs structured JSON artifacts to /tmp/box_by_box_artifacts.json and prints
  a concise verification summary to stdout.
"""

import json
import os
import re
import sys
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(str(PROJECT_ROOT))

import faiss
import fitz  # PyMuPDF
import numpy as np
import pandas as pd
import pydantic
from dotenv import dotenv_values

from src.config.constants import (
    BM25_B,
    BM25_K1,
    DEFAULT_DENSE_TOP_K,
    DEFAULT_FINAL_TOP_K,
    DEFAULT_LLM_MAX_TOKENS,
    DEFAULT_LLM_MODEL,
    DEFAULT_LLM_TEMPERATURE,
    DEFAULT_RRF_K,
    DEFAULT_SPARSE_TOP_K,
    EMBEDDING_DIMENSION,
)
from src.config.paths import DATASETS_DIR, INDEXES_DIR, LOGS_DIR, PROCESSED_DATA_DIR, RAW_DATA_DIR
from src.config.settings import settings
from src.generation.guardrail import StrictLegalGroundingGuardrail
from src.generation.prompts import AugmentedPromptBuilder, SYSTEM_PROMPT_TEMPLATE, USER_PROMPT_TEMPLATE
from src.preprocessing.cleaner import DocumentCleaner, SpatialBounds
from src.preprocessing.normalizer import LegalQueryNormalizer, UserQueryValidator
from src.preprocessing.schema import LegalChunk, LegalChunkMetadata
from src.retrieval.bm25_retriever import BM25Retriever, indonesian_legal_tokenizer
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.indobert_embedding import IndoBERTEmbedding


def run_read_only_extraction() -> Dict[str, Any]:
    artifacts: Dict[str, Any] = {}

    # =========================================================================
    # KOTAK 1: Dokumen Regulasi Mentah (PDF JDIH)
    # =========================================================================
    pdf_path = RAW_DATA_DIR / "KUHP BARU UU Nomor 1 Tahun 2023.pdf"
    doc = fitz.open(pdf_path)
    pdf_stat = pdf_path.stat()
    page_229_preview = doc[228].get_text().strip()[:120] if len(doc) > 228 else ""
    page_230_preview = doc[229].get_text().strip()[:200] if len(doc) > 229 else ""

    artifacts["kotak_1"] = {
        "file_path": str(pdf_path.relative_to(PROJECT_ROOT)),
        "size_bytes": pdf_stat.st_size,
        "size_kb_bin": round(pdf_stat.st_size / 1024, 2),
        "size_mib_bin": round(pdf_stat.st_size / (1024 * 1024), 4),
        "size_mb_dec": round(pdf_stat.st_size / 1_000_000, 4),
        "page_count": len(doc),
        "pdf_metadata": doc.metadata,
        "page_1_rect": [round(x, 2) for x in doc[0].rect],
        "page_229_preview": page_229_preview,
        "page_230_preview": page_230_preview,
        "structure_pages": {
            "konsiderans": "Halaman 1-2 (index 0-1)",
            "batang_tubuh": "Halaman 2-228 (index 1-227)",
            "penjelasan_umum": "Halaman 230-238 (index 229-237)",
            "penjelasan_pasal": "Halaman 239-345 (index 238-344)",
        },
    }

    # =========================================================================
    # KOTAK 2: Preprocessing Teks (Cleaning & Normalisasi)
    # =========================================================================
    bounds = SpatialBounds()
    p3_raw_blocks = [
        {
            "bbox": [round(x, 1) for x in b[:4]],
            "text": b[4],
            "filtered_as": (
                "HEADER"
                if DocumentCleaner(bounds).is_header_block(b[3], 2)
                else ("FOOTER/CATCHWORD" if DocumentCleaner(bounds).is_footer_block(b[1], b[0]) else "BODY")
            ),
        }
        for b in doc[2].get_text("blocks")
    ]
    p1_raw_blocks = [
        {
            "bbox": [round(x, 1) for x in b[:4]],
            "text": b[4],
            "filtered_as": (
                "HEADER"
                if DocumentCleaner(bounds).is_header_block(b[3], 0)
                else ("FOOTER/CATCHWORD" if DocumentCleaner(bounds).is_footer_block(b[1], b[0]) else "BODY")
            ),
        }
        for b in doc[0].get_text("blocks")[:6]
    ]

    corpus_complete_path = PROCESSED_DATA_DIR / "kuhp_corpus_complete.json"
    with open(corpus_complete_path, "r", encoding="utf-8") as f:
        corpus_complete = json.load(f)

    artifacts["kotak_2"] = {
        "spatial_bounds": {
            "p1_header_y1": bounds.p1_header_y1,
            "header_y1": bounds.header_y1,
            "footer_sk_y0": bounds.footer_sk_y0,
            "catchword_y0": bounds.catchword_y0,
            "catchword_x0": bounds.catchword_x0,
        },
        "page_1_sample_blocks": p1_raw_blocks,
        "page_3_all_blocks": p3_raw_blocks,
        "clean_pasal_2": corpus_complete["articles"]["2"],
        "clean_pasal_3": corpus_complete["articles"]["3"],
        "corpus_metadata": corpus_complete["metadata"],
        "output_file_bytes": corpus_complete_path.stat().st_size,
    }

    # =========================================================================
    # KOTAK 3: Hierarchical Semantic Chunking & Validasi Pydantic v2
    # =========================================================================
    chunks_path = PROCESSED_DATA_DIR / "kuhp_chunks_hierarchical.json"
    with open(chunks_path, "r", encoding="utf-8") as f:
        chunks_json = json.load(f)

    valid_pydantic_count = 0
    for c in chunks_json:
        LegalChunk.model_validate(c)
        valid_pydantic_count += 1

    pasal_605_chunk = next(c for c in chunks_json if c["id_unik"] == "kuhp_pasal_605")
    pasal_622_chunks = [c for c in chunks_json if c["metadata"].get("nomor_pasal") == 622]

    artifacts["kotak_3"] = {
        "pydantic_version": pydantic.__version__,
        "total_chunks": len(chunks_json),
        "valid_pydantic_count": valid_pydantic_count,
        "chunks_file_bytes": chunks_path.stat().st_size,
        "schema_legal_chunk_fields": list(LegalChunk.model_fields.keys()),
        "schema_metadata_fields": {
            k: str(v.annotation) for k, v in LegalChunkMetadata.model_fields.items()
        },
        "pasal_605_example": pasal_605_chunk,
        "pasal_622_summary": [
            {
                "index": idx + 1,
                "id_unik": c["id_unik"],
                "ayat": c["metadata"]["ayat"],
                "token_count": c["metadata"]["token_count"],
                "char_count": c["metadata"]["char_count"],
                "buku": c["metadata"]["buku"],
                "bab": c["metadata"]["bab"],
            }
            for idx, c in enumerate(pasal_622_chunks)
        ],
        "pasal_622_ayat_1_sample": pasal_622_chunks[0],
        "pasal_622_ayat_2_sample": pasal_622_chunks[1],
    }

    # =========================================================================
    # KOTAK 4: Sparse Indexing (Pembangunan Indeks BM25)
    # =========================================================================
    bm25_path = PROCESSED_DATA_DIR / "bm25_index.pkl"
    t0 = time.perf_counter()
    bm25 = BM25Retriever.load_index(bm25_path)
    bm25_load_ms = (time.perf_counter() - t0) * 1000.0

    # Measure in-memory rebuild latency read-only (does not overwrite disk)
    t0_rebuild = time.perf_counter()
    _bm25_temp = BM25Retriever(chunks_data=chunks_json)
    bm25_rebuild_s = time.perf_counter() - t0_rebuild

    p252_chunk = next(c for c in chunks_json if c["id_unik"] == "kuhp_pasal_252")
    p252_tokens = indonesian_legal_tokenizer(p252_chunk["isi_teks"])
    sample_idfs = {
        term: round(float(bm25._bm25.idf.get(term, 0.0)), 4)
        for term in ["gaib", "penyakit", "pidana", "makar", "santet", "tidak"]
    }

    # Extract historical log line for build time
    app_log_2026_11_08 = LOGS_DIR / "app_2026-11-08.log"
    log_bm25_line = ""
    log_faiss_line = ""
    if app_log_2026_11_08.exists():
        for line in app_log_2026_11_08.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "[KOTAK 5] BM25 Index built" in line:
                log_bm25_line = line.strip()
            if "[KOTAK 6 & 7] FAISS IndexFlatIP built" in line:
                log_faiss_line = line.strip()

    bm25_bytes = bm25_path.stat().st_size
    artifacts["kotak_4"] = {
        "index_path": str(bm25_path.relative_to(PROJECT_ROOT)),
        "size_bytes": bm25_bytes,
        "size_kb_bin": round(bm25_bytes / 1024, 2),
        "size_mib_bin": round(bm25_bytes / (1024 * 1024), 4),
        "size_mb_dec": round(bm25_bytes / 1_000_000, 4),
        "corpus_size": bm25.corpus_size,
        "k1": bm25.k1,
        "b": bm25.b,
        "load_ms": round(bm25_load_ms, 2),
        "live_in_memory_build_s": round(bm25_rebuild_s, 4),
        "historical_log_line": log_bm25_line,
        "sample_chunk_id": "kuhp_pasal_252",
        "sample_input_text": p252_chunk["isi_teks"],
        "sample_token_count": len(p252_tokens),
        "sample_tokens_first_40": p252_tokens[:40],
        "sample_idfs": sample_idfs,
        "avgdl": round(float(bm25._bm25.avgdl), 2),
    }

    # =========================================================================
    # KOTAK 5: Embedding Model (Vektorisasi IndoBERT)
    # =========================================================================
    emb = IndoBERTEmbedding("models/indobert-base-p1")
    t0_emb = time.perf_counter()
    vec_list = emb.embed_documents([p252_chunk["isi_teks"]])[0]
    emb_single_ms = (time.perf_counter() - t0_emb) * 1000.0
    vec_f32 = np.array(vec_list, dtype=np.float32)

    tokenized_wp = emb.tokenizer(p252_chunk["isi_teks"], truncation=False)["input_ids"]
    tokenized_622_1 = emb.tokenizer(pasal_622_chunks[0]["isi_teks"], truncation=False)["input_ids"]

    artifacts["kotak_5"] = {
        "model_name": "indobenchmark/indobert-base-p1",
        "local_model_path": emb.model_path,
        "device": emb.device,
        "max_length": emb.max_length,
        "batch_size": emb.batch_size,
        "dimension": emb.dimension,
        "sample_chunk_id": "kuhp_pasal_252",
        "sample_input_text_preview": p252_chunk["isi_teks"][:350],
        "wordpiece_tokens_pasal_252": len(tokenized_wp),
        "wordpiece_tokens_pasal_622_ayat_1": len(tokenized_622_1),
        "single_embed_ms": round(emb_single_ms, 2),
        "vector_shape": list(vec_f32.shape),
        "vector_dtype": str(vec_f32.dtype),
        "vector_l2_norm": float(np.linalg.norm(vec_f32)),
        "has_nan": bool(np.isnan(vec_f32).any()),
        "has_inf": bool(np.isinf(vec_f32).any()),
        "first_10_dims": [round(float(x), 8) for x in vec_f32[:10]],
    }

    # =========================================================================
    # KOTAK 6: Vector Database & Knowledge Base Store (FAISS Index + Metadata)
    # =========================================================================
    faiss_dir = PROCESSED_DATA_DIR / "faiss_index_kuhp"
    index_faiss_path = faiss_dir / "index.faiss"
    index_pkl_path = faiss_dir / "index.pkl"
    raw_faiss = faiss.read_index(str(index_faiss_path))

    dense = DenseRetriever.load_from_dir(faiss_dir, embedding=emb)
    vs = dense._vectorstore

    sample_mappings = []
    for fid in [0, 1, 2, 252, 642]:
        uuid = vs.index_to_docstore_id[fid]
        doc_obj = vs.docstore.search(uuid)
        v_stored = raw_faiss.reconstruct(fid)
        sample_mappings.append({
            "faiss_numeric_id": fid,
            "docstore_uuid": uuid,
            "chunk_id": doc_obj.metadata.get("chunk_id"),
            "pasal": doc_obj.metadata.get("pasal"),
            "ayat": doc_obj.metadata.get("ayat"),
            "stored_vector_l2_norm": float(np.linalg.norm(v_stored)),
            "text_preview": doc_obj.page_content[:180].replace("\n", " "),
        })

    artifacts["kotak_6"] = {
        "faiss_dir": str(faiss_dir.relative_to(PROJECT_ROOT)),
        "index_faiss_bytes": index_faiss_path.stat().st_size,
        "index_faiss_mib": round(index_faiss_path.stat().st_size / (1024 * 1024), 4),
        "index_pkl_bytes": index_pkl_path.stat().st_size,
        "index_pkl_mib": round(index_pkl_path.stat().st_size / (1024 * 1024), 4),
        "faiss_class": str(type(raw_faiss)),
        "faiss_metric_type": int(raw_faiss.metric_type),
        "faiss_metric_constants": {
            "METRIC_INNER_PRODUCT": int(faiss.METRIC_INNER_PRODUCT),
            "METRIC_L2": int(faiss.METRIC_L2),
        },
        "ntotal": int(raw_faiss.ntotal),
        "d": int(raw_faiss.d),
        "historical_log_line": log_faiss_line,
        "sample_mappings": sample_mappings,
    }

    # =========================================================================
    # KOTAK 7: Pertanyaan Pengguna (Query Input, Validasi & Normalisasi)
    # =========================================================================
    validator = UserQueryValidator()
    normalizer = LegalQueryNormalizer()

    raw_cases = [
        "  UU No. 1/2023 KUHP: Sanksi bagi dukun SANTET atau kekuatan gaib??  ",
        "Sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit",
        "",
        "   \n\t   ",
        "<script>alert('xss')</script> Psl. 252 KUHP; DROP TABLE users; --",
    ]
    kotak7_samples = []
    latencies_norm = []
    for raw_q in raw_cases:
        val_res = validator.validate(raw_q)
        norm_q = ""
        dur_ms = 0.0
        if val_res.is_valid:
            norm_q, dur_ms = normalizer.measure_latency(val_res.sanitized_query)
            latencies_norm.append(dur_ms)
        kotak7_samples.append({
            "raw_input": raw_q,
            "is_valid": val_res.is_valid,
            "error_message": val_res.error_message,
            "sanitized_query": val_res.sanitized_query,
            "normalized_query": norm_q,
            "norm_latency_ms": round(dur_ms, 4),
        })

    artifacts["kotak_7"] = {
        "abbreviations_count": len(normalizer.ABBREVIATIONS),
        "abbreviations": normalizer.ABBREVIATIONS,
        "max_words": validator.MAX_WORDS,
        "max_char_length": validator.MAX_CHAR_LENGTH,
        "samples": kotak7_samples,
        "avg_norm_latency_ms": round(sum(latencies_norm) / len(latencies_norm), 4),
    }

    # =========================================================================
    # KOTAK 8, 9, 10: Sparse Retrieval, Dense Retrieval & Weighted RRF (Santet)
    # =========================================================================
    main_santet_query = "Sanksi pidana menyatakan memiliki kekuatan gaib atau santet untuk menimbulkan penyakit"
    norm_main_q = normalizer.normalize(main_santet_query)
    literal_santet_query = "santet"

    # Measure BM25 (Kotak 8)
    t0 = time.perf_counter()
    bm25_30 = bm25.search(norm_main_q, top_k=30)
    bm25_ms = (time.perf_counter() - t0) * 1000.0
    bm25_literal = bm25.search(literal_santet_query, top_k=5)

    # Measure Dense (Kotak 9)
    t0 = time.perf_counter()
    dense_30 = dense.search(norm_main_q, top_k=30)
    dense_ms = (time.perf_counter() - t0) * 1000.0
    dense_literal = dense.search(literal_santet_query, top_k=30)

    # Measure Hybrid Weighted RRF (Kotak 10)
    hybrid = HybridRetriever(
        bm25_retriever=bm25,
        dense_retriever=dense,
        rrf_k=60,
        candidate_k=30,
        w_bm25=2.0,
        w_dense=0.3,
        bm25_primacy_threshold=12.0,
        bm25_primacy_ratio=1.05,
    )
    t0 = time.perf_counter()
    hybrid_5 = hybrid.search(main_santet_query, top_k=5)
    hybrid_ms = (time.perf_counter() - t0) * 1000.0

    # Manual exact calculation trace for Weighted RRF
    bm25_rank_map = {cid: (idx + 1, sc) for idx, (cid, sc) in enumerate(bm25_30)}
    dense_rank_map = {cid: (idx + 1, sc) for idx, (cid, sc) in enumerate(dense_30)}

    rrf_steps = []
    for chunk in hybrid_5:
        cid = chunk.chunk_id
        b_rank, b_sc = bm25_rank_map.get(cid, (None, None))
        d_rank, d_sc = dense_rank_map.get(cid, (None, None))
        b_term = (2.0 / (60 + b_rank)) if b_rank is not None else 0.0
        d_term = (0.3 / (60 + d_rank)) if d_rank is not None else 0.0
        cos_sim = (1.0 - (d_sc / 2.0)) if d_sc is not None else None
        rrf_steps.append({
            "final_rank": chunk.rank,
            "chunk_id": cid,
            "pasal": chunk.pasal,
            "bm25_rank": b_rank,
            "bm25_score": round(b_sc, 4) if b_sc is not None else None,
            "bm25_rrf_term": round(b_term, 6),
            "dense_rank": d_rank,
            "dense_l2_sq": round(d_sc, 6) if d_sc is not None else None,
            "dense_cosine_equiv": round(cos_sim, 6) if cos_sim is not None else None,
            "dense_rrf_term": round(d_term, 6),
            "final_rrf_score": round(chunk.score, 6),
            "formula_sum_check": round(b_term + d_term, 6),
        })

    # Also read calibration summaries
    df_grid = pd.read_csv(LOGS_DIR / "comparison" / "hybrid_tuning_grid_search.csv")
    df_cal = pd.read_csv(LOGS_DIR / "comparison" / "kalibrasi_weighted_rrf.csv")

    artifacts["kotak_8"] = {
        "query": main_santet_query,
        "normalized_query": norm_main_q,
        "tokenized_query": indonesian_legal_tokenizer(norm_main_q),
        "live_latency_ms": round(bm25_ms, 2),
        "top_5_bm25": [
            {
                "rank": i + 1,
                "chunk_id": cid,
                "pasal": bm25.get_metadata(cid).get("pasal", ""),
                "bm25_score": round(sc, 4),
            }
            for i, (cid, sc) in enumerate(bm25_30[:5])
        ],
        "literal_single_word_santet_results": bm25_literal,
    }

    artifacts["kotak_9"] = {
        "query": main_santet_query,
        "normalized_query": norm_main_q,
        "live_latency_ms": round(dense_ms, 2),
        "top_5_dense": [
            {
                "rank": i + 1,
                "chunk_id": cid,
                "pasal": dense.get_metadata(cid).get("pasal", ""),
                "l2_squared_distance": round(sc, 6),
                "cosine_similarity_equiv": round(1.0 - sc / 2.0, 6),
            }
            for i, (cid, sc) in enumerate(dense_30[:5])
        ],
        "pasal_252_in_dense_top30": {
            "rank": dense_rank_map.get("kuhp_pasal_252", (None, None))[0],
            "l2_squared_distance": round(dense_rank_map["kuhp_pasal_252"][1], 6)
            if "kuhp_pasal_252" in dense_rank_map
            else None,
            "cosine_similarity_equiv": round(1.0 - dense_rank_map["kuhp_pasal_252"][1] / 2.0, 6)
            if "kuhp_pasal_252" in dense_rank_map
            else None,
        },
        "literal_single_word_santet_top5": [
            {
                "rank": i + 1,
                "chunk_id": cid,
                "l2_sq": round(sc, 6),
                "cos": round(1.0 - sc / 2.0, 6),
            }
            for i, (cid, sc) in enumerate(dense_literal[:5])
        ],
        "literal_single_word_santet_pasal_252_rank": next(
            (i + 1 for i, (cid, _) in enumerate(dense_literal) if cid == "kuhp_pasal_252"),
            None,
        ),
    }

    artifacts["kotak_10"] = {
        "params": {
            "w_bm25": hybrid._w_bm25,
            "w_dense": hybrid._w_dense,
            "rrf_k": hybrid._rrf_k,
            "candidate_k": hybrid._candidate_k,
            "bm25_primacy_threshold": hybrid._bm25_primacy_threshold,
            "bm25_primacy_ratio": hybrid._bm25_primacy_ratio,
        },
        "live_hybrid_latency_ms": round(hybrid_ms, 2),
        "step_by_step_top5": rrf_steps,
        "grid_search_total_experiments": len(df_grid),
        "kalibrasi_weighted_rrf": df_cal.to_dict(orient="records"),
    }

    # =========================================================================
    # KOTAK 11: Large Language Model (LLM — Prompt Assembly Internal & Generate)
    # =========================================================================
    env_vals = dotenv_values(PROJECT_ROOT / ".env")
    # Mask API key except prefix/suffix for security while showing presence
    raw_key = env_vals.get("GROQ_API_KEY", "")
    masked_key = f"{raw_key[:8]}...{raw_key[-6:]}" if len(raw_key) > 14 else "(unset)"

    prompt_builder = AugmentedPromptBuilder()
    messages = prompt_builder.build_messages(main_santet_query, hybrid_5)
    sys_msg = messages[0]["content"]
    user_msg = messages[1]["content"]
    full_prompt_chars = len(sys_msg) + len(user_msg)
    full_prompt_words = len(sys_msg.split()) + len(user_msg.split())

    df_eval = pd.read_csv(LOGS_DIR / "comparison" / "evaluasi_lengkap_skripsi_bab4.csv")
    clean_inf = df_eval[df_eval["Inference_Time_s"] <= 5.0]["Inference_Time_s"]

    artifacts["kotak_11"] = {
        "env_config": {
            "LLM_MODEL": env_vals.get("LLM_MODEL"),
            "LLM_TEMPERATURE": env_vals.get("LLM_TEMPERATURE"),
            "LLM_MAX_TOKENS": env_vals.get("LLM_MAX_TOKENS"),
            "GROQ_API_KEY_MASKED": masked_key,
        },
        "code_fallback_constants": {
            "DEFAULT_LLM_MODEL": DEFAULT_LLM_MODEL,
            "DEFAULT_LLM_TEMPERATURE": DEFAULT_LLM_TEMPERATURE,
            "DEFAULT_LLM_MAX_TOKENS": DEFAULT_LLM_MAX_TOKENS,
        },
        "runtime_settings": {
            "model": settings.llm_model,
            "temperature": settings.llm_temperature,
            "max_tokens": settings.llm_max_tokens,
        },
        "system_prompt_template": SYSTEM_PROMPT_TEMPLATE,
        "user_prompt_template": USER_PROMPT_TEMPLATE,
        "injected_prompt_stats_santet_top5": {
            "num_chunks": len(hybrid_5),
            "chunk_ids": [c.chunk_id for c in hybrid_5],
            "total_chars": full_prompt_chars,
            "total_words": full_prompt_words,
            "estimated_tokens_approx": int(full_prompt_words * 1.35),
            "system_prompt_chars": len(sys_msg),
            "user_prompt_chars": len(user_msg),
            "user_prompt_preview": user_msg[:1500],
        },
        "inference_latency_stats": {
            "csv_raw_mean_s_includes_429_sleeps": round(float(df_eval["Inference_Time_s"].mean()), 2),
            "csv_median_s": round(float(df_eval["Inference_Time_s"].median()), 2),
            "csv_min_s": round(float(df_eval["Inference_Time_s"].min()), 2),
            "csv_clean_no_retry_count": int(len(clean_inf)),
            "csv_clean_no_retry_mean_s": round(float(clean_inf.mean()), 2),
        },
    }

    # =========================================================================
    # KOTAK 12: Strict Grounding Guardrail (Audit Sitasi Pasca-Generasi)
    # =========================================================================
    row_grounded = df_eval[df_eval["ID"] == 50].iloc[0]
    row_warning = df_eval[df_eval["ID"] == 48].iloc[0]

    # Re-run guardrail pattern extraction on row_warning answer to show exact valid vs hallucinated
    guardrail = StrictLegalGroundingGuardrail()
    hybrid_kotak12 = HybridRetriever(bm25, dense, rrf_k=60, candidate_k=30, w_bm25=2.0, w_dense=0.3)
    q48_chunks = hybrid_kotak12.search(row_warning["Query"], top_k=5)
    raw_llm_sim_48 = f"{row_warning['AI_Kesimpulan']}\n\n{row_warning['AI_Dasar_Hukum']}"
    gr_res_48_partial = guardrail.validate_grounding(raw_llm_sim_48, q48_chunks)

    artifacts["kotak_12"] = {
        "regex_pattern": StrictLegalGroundingGuardrail.CITATION_PATTERN.pattern,
        "summary_counts": df_eval["Grounding_Status"].value_counts().to_dict(),
        "mean_citation_accuracy": round(float(df_eval["Citation_Accuracy"].mean()), 4),
        "example_grounded_id_50": {
            "ID": int(row_grounded["ID"]),
            "Query": row_grounded["Query"],
            "Konteks_Pasal": row_grounded["Konteks_Pasal"],
            "Grounding_Status": row_grounded["Grounding_Status"],
            "Citation_Accuracy": float(row_grounded["Citation_Accuracy"]),
            "Sitasi_Valid": row_grounded["Sitasi_Valid"],
            "AI_Kesimpulan": row_grounded["AI_Kesimpulan"],
        },
        "example_warning_id_48": {
            "ID": int(row_warning["ID"]),
            "Query": row_warning["Query"],
            "Konteks_Pasal": row_warning["Konteks_Pasal"],
            "Top5_Retrieved_Pasals": [c.pasal for c in q48_chunks],
            "Grounding_Status": row_warning["Grounding_Status"],
            "Citation_Accuracy": float(row_warning["Citation_Accuracy"]),
            "Sitasi_Valid_CSV": row_warning["Sitasi_Valid"],
            "AI_Kesimpulan": row_warning["AI_Kesimpulan"],
            "AI_Dasar_Hukum": row_warning["AI_Dasar_Hukum"],
            "Warning_Banner": row_warning["AI_Full_Markdown"][row_warning["AI_Full_Markdown"].find("---"):],
            "Reverified_Partial_Body_Guardrail": {
                "valid_citations": gr_res_48_partial.valid_citations,
                "hallucinated_citations": gr_res_48_partial.hallucinated_citations,
                "accuracy": gr_res_48_partial.citation_accuracy,
            },
        },
    }

    # =========================================================================
    # KOTAK 13: Jawaban Hukum & Sitasi Pasal (Output Akhir UI)
    # =========================================================================
    row_50 = df_eval[df_eval["ID"] == 50].iloc[0]
    artifacts["kotak_13"] = {
        "example_id": 50,
        "Query": row_50["Query"],
        "Grounding_Status": row_50["Grounding_Status"],
        "Citation_Accuracy": float(row_50["Citation_Accuracy"]),
        "RAGAS_Faithfulness": float(row_50["RAGAS_Faithfulness"]),
        "RAGAS_Answer_Relevance": float(row_50["RAGAS_Answer_Relevance"]),
        "AI_Full_Markdown": row_50["AI_Full_Markdown"],
        "streamlit_ui_file": "app.py",
        "expander_title": "📚 Referensi Pasal Asli (Klik untuk membaca)",
    }

    # =========================================================================
    # KOTAK 14: Evaluasi Retrieval (Hit Rate, MRR, Latensi & Uji Sensitivitas)
    # =========================================================================
    df_ablation = pd.read_csv(LOGS_DIR / "comparison" / "ringkasan_studi_ablasi_bab4.csv")
    df_fixed_var = pd.read_csv(LOGS_DIR / "comparison" / "uji_variasi_fixed_size.csv")

    artifacts["kotak_14"] = {
        "golden_dataset_rows": 50,
        "ablation_table": df_ablation.to_dict(orient="records"),
        "fixed_size_ablation_table": df_fixed_var.to_dict(orient="records"),
    }

    # =========================================================================
    # KOTAK 15: Evaluasi Generation (RAGAS & Audit Sitasi)
    # =========================================================================
    err_rows = df_eval[
        df_eval["Reasoning_Faithfulness"].astype(str).str.contains("Error", na=False)
        | df_eval["Reasoning_Relevance"].astype(str).str.contains("Error", na=False)
    ]

    artifacts["kotak_15"] = {
        "total_evaluated": len(df_eval),
        "error_row_count": int(len(err_rows)),
        "faithfulness": {
            "mean": round(float(df_eval["RAGAS_Faithfulness"].mean()), 4),
            "median": round(float(df_eval["RAGAS_Faithfulness"].median()), 4),
            "min": float(df_eval["RAGAS_Faithfulness"].min()),
            "max": float(df_eval["RAGAS_Faithfulness"].max()),
            "ge_085_count": int((df_eval["RAGAS_Faithfulness"] >= 0.85).sum()),
        },
        "answer_relevance": {
            "mean": round(float(df_eval["RAGAS_Answer_Relevance"].mean()), 4),
            "median": round(float(df_eval["RAGAS_Answer_Relevance"].median()), 4),
            "min": float(df_eval["RAGAS_Answer_Relevance"].min()),
            "max": float(df_eval["RAGAS_Answer_Relevance"].max()),
            "eq_100_count": int((df_eval["RAGAS_Answer_Relevance"] == 1.0).sum()),
        },
        "citation_accuracy": {
            "mean": round(float(df_eval["Citation_Accuracy"].mean()), 4),
            "median": round(float(df_eval["Citation_Accuracy"].median()), 4),
        },
        "grounding_distribution": df_eval["Grounding_Status"].value_counts().to_dict(),
        "ids_34_38_39_post_repair": df_eval[df_eval["ID"].isin([34, 38, 39])][
            ["ID", "RAGAS_Faithfulness", "RAGAS_Answer_Relevance", "Citation_Accuracy", "Grounding_Status"]
        ].to_dict(orient="records"),
    }

    # =========================================================================
    # KOTAK 16: Unit Testing, Keterlacakan CSV & Batasan Generalisasi
    # =========================================================================
    test_dir = PROJECT_ROOT / "tests"
    all_test_files = sorted(p.name for p in test_dir.glob("test_*.py"))

    # Run the 5 official unittest regression suites cleanly
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    core_test_files = [
        "test_cleaner_zero_defect.py",
        "test_chunker_hierarchical.py",
        "test_indexing_dual_search.py",
        "test_retrieval_pipeline.py",
        "test_generation.py",
    ]
    per_suite_counts = {}
    for tf in core_test_files:
        s_sub = loader.discover(start_dir="tests", pattern=tf)
        per_suite_counts[tf] = s_sub.countTestCases()
        suite.addTests(s_sub)

    with open(os.devnull, "w") as devnull:
        runner = unittest.TextTestRunner(stream=devnull, verbosity=0)
        t0_ut = time.perf_counter()
        ut_result = runner.run(suite)
        ut_elapsed = time.perf_counter() - t0_ut

    csv_files = []
    for p in sorted((LOGS_DIR / "comparison").glob("*.csv")):
        try:
            df_c = pd.read_csv(p)
            csv_files.append({
                "path": str(p.relative_to(PROJECT_ROOT)),
                "rows": len(df_c),
                "cols": len(df_c.columns),
                "bytes": p.stat().st_size,
            })
        except Exception as e:
            csv_files.append({"path": str(p.relative_to(PROJECT_ROOT)), "error": str(e)})

    artifacts["kotak_16"] = {
        "all_test_files": all_test_files,
        "core_unittest_suites": per_suite_counts,
        "unittest_total_run": ut_result.testsRun,
        "unittest_passed": ut_result.testsRun - len(ut_result.failures) - len(ut_result.errors),
        "unittest_was_successful": ut_result.wasSuccessful(),
        "unittest_elapsed_s": round(ut_elapsed, 3),
        "legacy_pytest_files": ["test_preprocessing.py", "test_retrieval.py", "test_evaluation.py"],
        "csv_inventory": csv_files,
    }

    return artifacts


def main() -> None:
    artifacts = run_read_only_extraction()
    out_path = Path("/tmp/box_by_box_artifacts.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(artifacts, f, ensure_ascii=False, indent=2)

    print("=" * 80)
    print(f"EXTRACTION COMPLETE (16 BOXES): {out_path}")
    print("=" * 80)
    print(f"Kotak 1  - PDF Pages: {artifacts['kotak_1']['page_count']}, Bytes: {artifacts['kotak_1']['size_bytes']}")
    print(f"Kotak 2  - Articles Extracted: {artifacts['kotak_2']['corpus_metadata']['total_articles']}/624")
    print(f"Kotak 3  - Pydantic v{artifacts['kotak_3']['pydantic_version']} Valid: {artifacts['kotak_3']['valid_pydantic_count']}/{artifacts['kotak_3']['total_chunks']}")
    print(f"Kotak 4  - BM25 Bytes: {artifacts['kotak_4']['size_bytes']} ({artifacts['kotak_4']['size_kb_bin']} KB), Docs: {artifacts['kotak_4']['corpus_size']}")
    print(f"Kotak 5  - IndoBERT Dim: {artifacts['kotak_5']['vector_shape']}, L2 Norm: {artifacts['kotak_5']['vector_l2_norm']:.6f}")
    print(f"Kotak 6  - FAISS Class: {artifacts['kotak_6']['faiss_class']}, ntotal: {artifacts['kotak_6']['ntotal']}, Size: {artifacts['kotak_6']['index_faiss_mib']} MiB")
    print(f"Kotak 7  - Avg Norm Latency: {artifacts['kotak_7']['avg_norm_latency_ms']} ms")
    print(f"Kotak 8  - BM25 Top-1 (Santet Paraphrase): {artifacts['kotak_8']['top_5_bm25'][0]}")
    print(f"Kotak 9  - Dense Top-1 (Santet Paraphrase): {artifacts['kotak_9']['top_5_dense'][0]} | Pasal 252 Rank: {artifacts['kotak_9']['pasal_252_in_dense_top30']}")
    print(f"Kotak 10 - Hybrid Top-1: {artifacts['kotak_10']['step_by_step_top5'][0]['chunk_id']} (Score={artifacts['kotak_10']['step_by_step_top5'][0]['final_rrf_score']})")
    print(f"Kotak 11 - Model (.env): {artifacts['kotak_11']['env_config']['LLM_MODEL']} (T={artifacts['kotak_11']['env_config']['LLM_TEMPERATURE']})")
    print(f"Kotak 12 - Grounding Counts: {artifacts['kotak_12']['summary_counts']}, Citation Acc: {artifacts['kotak_12']['mean_citation_accuracy']:.4f}")
    print(f"Kotak 13 - Example UI Output: ID {artifacts['kotak_13']['example_id']}")
    print(f"Kotak 14 - Ablation Rows: {len(artifacts['kotak_14']['ablation_table'])}, Fixed Var Rows: {len(artifacts['kotak_14']['fixed_size_ablation_table'])}")
    print(f"Kotak 15 - Faithfulness Mean: {artifacts['kotak_15']['faithfulness']['mean']:.4f}, Relevance Mean: {artifacts['kotak_15']['answer_relevance']['mean']:.4f}")
    print(f"Kotak 16 - Unittest: {artifacts['kotak_16']['unittest_passed']}/{artifacts['kotak_16']['unittest_total_run']} PASSED in {artifacts['kotak_16']['unittest_elapsed_s']}s")
    print("=" * 80)


if __name__ == "__main__":
    main()
