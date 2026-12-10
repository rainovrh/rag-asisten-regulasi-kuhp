#!/usr/bin/env python3
"""
Re-evaluates RAGAS (Faithfulness and Answer Relevance) for IDs 34, 38, and 39
using RagasGroqJudge and updates logs/comparison/evaluasi_lengkap_skripsi_bab4.csv precisely.
"""

import os
import sys
import time
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(str(PROJECT_ROOT))

load_dotenv()

from src.config.paths import PROCESSED_DATA_DIR
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.indobert_embedding import IndoBERTEmbedding
from src.evaluation.ragas_judge import RagasGroqJudge

TARGET_IDS = [34, 38, 39]
CSV_PATH = PROJECT_ROOT / "logs" / "comparison" / "evaluasi_lengkap_skripsi_bab4.csv"

def main():
    print(f"Reading target CSV: {CSV_PATH}")
    df = pd.read_csv(CSV_PATH)
    
    # 1. Initialize Skenario D Retriever (Semantic Hybrid Weighted RRF)
    print("Initializing Skenario D Retriever...")
    emb = IndoBERTEmbedding("models/indobert-base-p1")
    bm25_semantic = BM25Retriever.load_index(PROCESSED_DATA_DIR / "bm25_index.pkl")
    dense_semantic = DenseRetriever.load_from_dir(PROCESSED_DATA_DIR / "faiss_index_kuhp", embedding=emb)
    retriever = HybridRetriever(bm25_semantic, dense_semantic, use_bm25=True, use_dense=True, rrf_k=60)
    
    # 2. Initialize RAGAS Judge
    print("Initializing RagasGroqJudge...")
    judge = RagasGroqJudge(model="qwen/qwen3.8-27b", temperature=0.0)
    
    new_results = {}
    
    for target_id in TARGET_IDS:
        row_mask = df["ID"] == target_id
        if not row_mask.any():
            print(f"ERROR: ID {target_id} not found in CSV!")
            continue
            
        row = df[row_mask].iloc[0]
        query = row["Query"]
        ai_full_markdown = row["AI_Full_Markdown"]
        
        print("\n" + "="*70)
        print(f"Processing ID {target_id}: '{query}'")
        
        # Retrieve Top-5 chunks for Skenario D
        chunks = retriever.search(query, top_k=5)
        chunk_ids = [c.chunk_id for c in chunks]
        print(f"Retrieved Top-5 Chunk IDs: {chunk_ids}")
        
        combined_context = "\n\n".join([f"[{c.pasal}]\n{c.text}" for c in chunks])
        
        # Evaluate via RAGAS Judge
        print("Calling RagasGroqJudge...")
        max_attempts = 5
        eval_res = None
        for attempt in range(max_attempts):
            eval_res = judge.evaluate_single(
                query=query,
                context=combined_context,
                answer=ai_full_markdown,
            )
            rf = eval_res.get("reasoning_faithfulness", "")
            rr = eval_res.get("reasoning_relevance", "")
            if "Error" not in rf and "Error" not in rr:
                break
            print(f"Attempt {attempt+1} encountered error, retrying in 15 seconds...")
            time.sleep(15)
            
        print(f"RAGAS Evaluation Result for ID {target_id}:")
        print(f"  Faithfulness: {eval_res['faithfulness']}")
        print(f"  Relevance: {eval_res['answer_relevance']}")
        print(f"  Reasoning Faithfulness: {eval_res['reasoning_faithfulness']}")
        print(f"  Reasoning Relevance: {eval_res['reasoning_relevance']}")
        
        new_results[target_id] = eval_res
        
        # Polite pause to avoid rate limits
        time.sleep(4)
        
    # 3. Update DataFrame precisely
    print("\nApplying updates to DataFrame for target rows...")
    for target_id, res in new_results.items():
        mask = df["ID"] == target_id
        df.loc[mask, "RAGAS_Faithfulness"] = res["faithfulness"]
        df.loc[mask, "RAGAS_Answer_Relevance"] = res["answer_relevance"]
        df.loc[mask, "Reasoning_Faithfulness"] = res["reasoning_faithfulness"]
        df.loc[mask, "Reasoning_Relevance"] = res["reasoning_relevance"]
        
    # Save back to CSV
    df.to_csv(CSV_PATH, index=False)
    print(f"Successfully updated and saved: {CSV_PATH}")
    
    # 4. Verification
    print("\n" + "="*70)
    print("VERIFIKASI AKHIR:")
    errors_found = []
    for idx, r in df.iterrows():
        rf = str(r["Reasoning_Faithfulness"])
        rr = str(r["Reasoning_Relevance"])
        if "Error" in rf or "Error" in rr:
            errors_found.append(r["ID"])
            
    if errors_found:
        print(f"WARNING: Masih ditemukan kata 'Error' pada ID: {errors_found}")
    else:
        print("SUKSES: Sudah TIDAK ADA kata 'Error' di seluruh kolom reasoning 50 kueri!")
        
    print("\nHASIL BARU UNTUK ID 34, 38, dan 39:")
    sub = df[df["ID"].isin(TARGET_IDS)]
    for idx, r in sub.iterrows():
        print(f"ID {r['ID']} ({r['Query'][:40]}...):")
        print(f"  - Faithfulness: {r['RAGAS_Faithfulness']}")
        print(f"  - Relevance: {r['RAGAS_Answer_Relevance']}")
        print(f"  - Citation_Accuracy: {r['Citation_Accuracy']}")
        print(f"  - Grounding_Status: {r['Grounding_Status']}")
        print(f"  - Reasoning Faithfulness: {r['Reasoning_Faithfulness'][:120]}...")
        print(f"  - Reasoning Relevance: {r['Reasoning_Relevance'][:120]}...")
        
    print("\nRATA-RATA FINAL KESELURUHAN (50/50 KUERI):")
    avg_f = df["RAGAS_Faithfulness"].mean()
    avg_r = df["RAGAS_Answer_Relevance"].mean()
    avg_c = df["Citation_Accuracy"].mean()
    grounding_counts = df["Grounding_Status"].value_counts().to_dict()
    
    print(f"  - Rata-rata RAGAS_Faithfulness: {avg_f:.4f} ({avg_f*100:.2f}%)")
    print(f"  - Rata-rata RAGAS_Answer_Relevance: {avg_r:.4f} ({avg_r*100:.2f}%)")
    print(f"  - Rata-rata Citation_Accuracy: {avg_c:.4f} ({avg_c*100:.2f}%)")
    print(f"  - Distribusi Grounding_Status: {grounding_counts}")

if __name__ == "__main__":
    main()
