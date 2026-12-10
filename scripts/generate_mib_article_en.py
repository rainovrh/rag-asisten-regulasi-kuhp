#!/usr/bin/env python3
"""
English Scientific Manuscript Generator for Jurnal Media Informatika Budidarma (MIB - SINTA 3).

Generates paper/draft/Draft_Artikel_MIB_Rainova_EN.docx based on the official
paper/templates/Template MIB English 2023.docx template with all red template
instruction text removed, pulling verified empirical metrics directly from
logs/comparison/ and data/, embedding 300 DPI English charts from paper/figures/,
constructing native Word OMML equations, and running an automated MIB compliance audit.
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.generate_mib_article import (  # noqa: E402
    REFERENCES_IEEE as REFERENCES_IEEE_BASE,
    add_algorithm_block,
    add_body_paragraph,
    add_letter_list_item,
    add_mib_figure,
    add_omml_equation,
    add_rich_runs,
    add_run,
    add_section_heading,
    add_subsection_heading,
    clear_template_body,
    configure_mib_page_and_footer,
    convert_to_pdf_and_count_pages,
    count_words,
    load_all_metrics,
    mfrac,
    mnary_sum,
    mr,
    msub,
    msup,
    style_mib_table,
)

TEMPLATE_EN_PATH = PROJECT_ROOT / "paper" / "templates" / "Template MIB English 2023.docx"
FIGURES_DIR = PROJECT_ROOT / "paper" / "figures"
OUTPUT_EN_DOCX = PROJECT_ROOT / "paper" / "draft" / "Draft_Artikel_MIB_Rainova_EN.docx"


def _localize_ref_for_en(ref: str) -> str:
    """Translate editorial verification placeholders cleanly into English."""
    return (
        ref.replace(
            "[PERLU VERIFIKASI MENDELEY: lengkapi halaman dan DOI]",
            "[VERIFY IN MENDELEY: complete page numbers and DOI]",
        )
        .replace(
            "[PERLU VERIFIKASI MENDELEY: lengkapi ID arXiv]",
            "[VERIFY IN MENDELEY: complete arXiv ID]",
        )
    )


REFERENCES_IEEE_EN: List[str] = [_localize_ref_for_en(r) for r in REFERENCES_IEEE_BASE]


def build_article_en(output_docx: Path) -> Dict[str, Any]:
    """Assemble the complete English MIB 2023 manuscript into an editable DOCX file."""
    if not TEMPLATE_EN_PATH.exists():
        raise FileNotFoundError(f"English MIB template not found: {TEMPLATE_EN_PATH}")

    metrics = load_all_metrics()
    doc = Document(str(TEMPLATE_EN_PATH))
    clear_template_body(doc)
    configure_mib_page_and_footer(doc, first_author_short="Rainova Rahaniawan")

    word_counts: Dict[str, int] = {}
    section_texts: Dict[str, List[str]] = {
        "abstract_en": [],
        "introduction": [],
        "methodology": [],
        "results": [],
        "conclusion": [],
    }
    cited_numbers: List[int] = []

    def track(sec_key: str, txt: str) -> str:
        section_texts[sec_key].append(txt)
        for num_str in re.findall(r"\[(\d+)\]", txt):
            cited_numbers.append(int(num_str))
        return txt

    # =========================================================================
    # MANUSCRIPT HEADER: TITLE, AUTHORS, AFFILIATIONS, ABSTRACT, KEYWORDS
    # =========================================================================
    title_text = (
        "Optimizing Indonesian Criminal Code Retrieval-Augmented Generation "
        "via Hierarchical Semantic Chunking and Weighted RRF"
    )
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.0
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(12)
    add_run(p_title, title_text, size_pt=15.0, bold=True)
    word_counts["title"] = count_words(title_text)

    # Authors
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.line_spacing = 1.0
    p_auth.paragraph_format.space_before = Pt(0)
    p_auth.paragraph_format.space_after = Pt(6)
    add_run(p_auth, "Rainova Rahaniawan", size_pt=10.0, bold=True)
    add_run(p_auth, "1,*", size_pt=10.0, bold=True, superscript=True)
    add_run(p_auth, ", Jasman Pardede", size_pt=10.0, bold=True)
    add_run(p_auth, "2", size_pt=10.0, bold=True, superscript=True)

    # Affiliations & Emails
    for idx_lbl, aff_txt in [
        ("1", " Faculty of Industrial Technology, Informatics Study Program, Institut Teknologi Nasional, Bandung, Indonesia"),
        ("2", " Faculty of Industrial Technology, Informatics Study Program, Institut Teknologi Nasional, Bandung, Indonesia"),
    ]:
        p_af = doc.add_paragraph()
        p_af.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_af.paragraph_format.line_spacing = 1.0
        p_af.paragraph_format.space_before = Pt(0)
        p_af.paragraph_format.space_after = Pt(0)
        add_run(p_af, idx_lbl, size_pt=9.0, superscript=True)
        add_run(p_af, aff_txt, size_pt=9.0)

    p_em = doc.add_paragraph()
    p_em.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_em.paragraph_format.line_spacing = 1.0
    p_em.paragraph_format.space_before = Pt(0)
    p_em.paragraph_format.space_after = Pt(0)
    add_run(p_em, "Email: ", size_pt=9.0)
    add_run(p_em, "1,*", size_pt=9.0, superscript=True)
    add_run(p_em, "rainova.rahaniawan@mhs.itenas.ac.id, ", size_pt=9.0)
    add_run(p_em, "2", size_pt=9.0, superscript=True)
    add_run(p_em, "jasman@itenas.ac.id", size_pt=9.0)

    p_corr = doc.add_paragraph()
    p_corr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_corr.paragraph_format.line_spacing = 1.0
    p_corr.paragraph_format.space_before = Pt(0)
    p_corr.paragraph_format.space_after = Pt(6)
    add_run(p_corr, "Correspondence Author Email: rainova.rahaniawan@mhs.itenas.ac.id", size_pt=9.0)

    # Abstract (English template requires ONLY Abstract, 170-230 words, zero citations)
    abstract_body = (
        "Applying *Large Language Models* (*LLMs*) to Indonesian criminal law poses severe reliability challenges, "
        "including fabricated statutory citations and fragmented legal context caused by fixed-size chunking that "
        "arbitrarily splits articles and official legislative elucidations. Following the enactment of Law Number 1 of "
        "2023 on the Indonesian Criminal Code (KUHP), an automated legal question-answering system must ground every "
        "answer in authentic statutory provisions without reverting to obsolete colonial provisions. This study optimizes "
        "a *Retrieval-Augmented Generation* (*RAG*) architecture by integrating two-tier spatial and regex cleaning, "
        "adaptive *Hierarchical Semantic Chunking* in a schema-validated Tri-Block representation, calibrated *Weighted "
        "Reciprocal Rank Fusion* (*Weighted RRF*) combining Okapi BM25 and IndoBERT-FAISS with a *Lexical Primacy "
        "Guardrail*, and a post-generation regex citation audit. Empirical evaluation across 50 queries from an "
        "expert-validated Golden Dataset demonstrates that Tri-Block chunking produces 643 intact chunks with zero "
        "verse truncation, consistently outperforming all fixed-size baselines from 128 to 500 tokens. The proposed "
        "pipeline achieves peak retrieval performance of 60.00% Hit@1, 80.00% Hit@3, 88.00% Hit@5, and 0.7057 *Mean "
        "Reciprocal Rank* (*MRR*) with 43.14 ms average retrieval latency. Generation evaluation records 94.80% *Answer "
        "Relevance*, 83.10% mean *Faithfulness* (85.00% median), and 93.57% *Citation Accuracy*, corroborated by 26 "
        "additional stress-test scenarios, 28 passing unit tests, and legal expert validation."
    )
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.line_spacing = 1.0
    p_abs.paragraph_format.space_before = Pt(6)
    p_abs.paragraph_format.space_after = Pt(0)
    add_run(p_abs, "Abstract−", size_pt=9.0, bold=True)
    add_rich_runs(p_abs, track("abstract_en", abstract_body), size_pt=9.0)

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.line_spacing = 1.0
    p_kw.paragraph_format.space_before = Pt(6)
    p_kw.paragraph_format.space_after = Pt(6)
    add_run(p_kw, "Keywords: ", size_pt=9.0, bold=True)
    add_run(
        p_kw,
        "Citation Guardrail; Hierarchical Semantic Chunking; Hybrid Retrieval; Indonesian Criminal Code; "
        "Retrieval-Augmented Generation; Weighted RRF",
        size_pt=9.0,
    )

    # =========================================================================
    # 1. INTRODUCTION (TARGET >= 700 WORDS)
    # =========================================================================
    add_section_heading(doc, "1. INTRODUCTION")

    intro_paragraphs = [
        (
            "The enactment of Law of the Republic of Indonesia Number 1 of 2023 on the Indonesian Criminal Code (KUHP) "
            "represents a comprehensive overhaul of the national penal framework, replacing colonial-era codification with "
            "624 articles organized across Book I (General Provisions) and Book II (Criminal Offenses) [1]. Indonesian statutory "
            "drafting adheres to a strict juridical hierarchy spanning Book, Chapter, Part, Paragraph, Article (*Pasal*), and "
            "Verse (*Ayat*), supplemented by an Authentic Elucidation (*Penjelasan*) authored by legislators to clarify technical "
            "definitions and statutory exceptions [1]. For legal practitioners, law students, and citizens alike, tracing "
            "inter-article dependencies—such as distinguishing primary offense elements from justification or excuse defenses—"
            "requires extreme precision because misreferencing a single verse can invert a legal conclusion [2]."
        ),
        (
            "Recent advances in *Large Language Models* (*LLMs*) offer promising avenues for automated statutory consultation, "
            "yet standalone *LLMs* rely on static parametric weights that remain susceptible to factual hallucinations and "
            "ungrounded citations [2], [3]. When queried on newly enacted statutes such as Law No. 1 of 2023, ungrounded *LLMs* "
            "frequently conflate article numbering from the superseded Dutch colonial code (*Wetboek van Strafrecht*) with new "
            "provisions or fabricate plausible-sounding statutory references [4], [5]. Hallucination mitigation surveys further "
            "confirm that non-parametric external evidence injection is essential for high-stakes compliance [6], while multilingual "
            "evaluations highlight that low-resource and domain-specific non-English texts require localized pipeline engineering "
            "to match English *RAG* benchmarks [7], [8]. In this context, *Retrieval-Augmented Generation* (*RAG*) anchors model "
            "outputs by injecting authoritative statutory passages into the prompt prior to generation [3]."
        ),
        (
            "Over the past five years (2021–2026), substantial research has explored precision-oriented *RAG* architectures for "
            "legal and structured corpora. Hindi et al. [2] surveyed interpretability and citation verification techniques for "
            "legal *RAG*, while Ajay Mukund and Easwarakumar [9] proposed dynamic domain-adapted *RAG* for statutory summarization. "
            "Pipitone and Alami [10] introduced *LegalBench-RAG*, demonstrating that end-to-end legal QA quality hinges primarily "
            "on clause-level retrieval precision rather than generator parameter scale. Likewise, Wiratunga et al. [11] integrated "
            "case-based reasoning (*CBR-RAG*) for judicial question answering, and Chouhan and Gertz [12] applied *RAG* to assist "
            "legislative terminology drafting (*LexDrafter*). Nevertheless, most prior legal *RAG* studies target English common-law "
            "judgments and clean statutory APIs, leaving unexplored the structural artifacts of Indonesian government JDIH PDF "
            "releases—including scanned watermarks, administrative decree stamps, cross-page hyphenation, and spatially separated "
            "authentic elucidations."
        ),
        (
            "From a document segmentation perspective, standard chunking decisions strongly govern retrieval recall. Kshirsagar [13] "
            "analyzed fixed chunk sizes on retrieval effectiveness, whereas Zhao et al. [14] proposed perplexity-driven *Meta-Chunking* "
            "to detect logical discourse boundaries. More recently, Zhong et al. [15] formulated *Mix-of-Granularity* to adapt "
            "chunk scales dynamically per query complexity, and Brådland et al. [16] introduced an intrinsic evaluation framework "
            "(*HOPE*) for domain-agnostic text segmentation. However, neither arbitrary token windows nor statistical perplexity "
            "splitters natively preserve the tripartite integrity between statutory hierarchy headers, exact article body text, "
            "and legislative elucidation footnotes. Under fixed-size splitting on the Indonesian Criminal Code, exception clauses "
            "and elucidation definitions are routinely severed from their governing article, causing the retriever to return partial "
            "norms that mislead downstream *LLM* reasoning [10], [16]."
        ),
        (
            "From a retrieval optimization standpoint, fusing lexical (*sparse*) matching and dense vector semantics has gained wide "
            "adoption. Mala et al. [17] compared BM25 and dense retrievers combined via *Reciprocal Rank Fusion* (*RRF*) to curb "
            "hallucinations, Sawarkar et al. [18] presented *Blended RAG* using semantic hybrid queries, Nguyen et al. [19] refined "
            "unified hybrid scoring pipelines, and Kiran [20] integrated embedding vector stores into hybrid retrieval systems. "
            "Crucially, these frameworks typically apply symmetric *RRF* weights (1:1) under the assumption that dense embeddings "
            "rival lexical retrievers in precision. Gap analysis reveals that on Indonesian statutory law—where general pretrained "
            "encoders such as IndoBERT lack contrastive legal fine-tuning—over-weighting dense vectors introduces severe ranking "
            "noise that demotes exact statutory matches identified accurately by BM25."
        ),
        (
            "Addressing these research gaps, this study designs and empirically evaluates an optimized end-to-end *RAG* pipeline "
            "tailored for Law No. 1 of 2023 through four complementary mechanisms. First, a two-tier spatial bounding-box and "
            "sequential *state-machine* cleaner eliminates 100% of JDIH page headers and administrative artifacts across all 624 "
            "articles. Second, an adaptive *Hierarchical Semantic Chunking* module formats statutory units into a Pydantic-validated "
            "Tri-Block representation binding hierarchy context, verbatim articles, and authentic elucidations without severing "
            "individual verses. Third, an asymmetric *Weighted RRF* calibrator guarded by a *Lexical Primacy Guardrail* balances "
            "statutory exactness against paraphrased queries, accompanied by empirical candidate cut-off threshold analysis. Fourth, "
            "a post-generation regex *Strict Grounding Guardrail* audits every cited article prior to presentation. This study aims "
            "to quantify gains in retrieval accuracy (`Hit@K` and `MRR`), *RAGAS* faithfulness and relevance, citation adherence, "
            "and robustness under lay terminology and everyday legal misconceptions."
        ),
    ]
    for para in intro_paragraphs:
        add_body_paragraph(doc, track("introduction", para))

    # =========================================================================
    # 2. RESEARCH METHODOLOGY (MIN 500 WORDS, STRICT 1-TO-1 BLOCK ARCHITECTURE)
    # =========================================================================
    add_section_heading(doc, "2. RESEARCH METHODOLOGY")

    add_subsection_heading(doc, "2.1 Research Stages")
    m21_p0 = (
        "The system engineering and validation pipeline follows a three-block modular architecture illustrated in Figure 1. Conceptually, "
        "this workflow is reusable across other Indonesian legislative documents by adjusting page layout boundaries and structural patterns, "
        "whereas all corpus indexing and empirical evaluations in this study target Law No. 1 of 2023 on the Indonesian Criminal Code (KUHP)."
    )
    add_body_paragraph(doc, track("methodology", m21_p0))

    add_mib_figure(
        doc,
        FIGURES_DIR / "fig1_architecture_en.png",
        1,
        "Three-Block *RAG* Architecture for Law No. 1 of 2023 (KUHP) Incorporating Explicit *HYBRID RETRIEVAL*, *Weighted RRF*, and *Strict Grounding Guardrail*",
        width_cm=15.6,
        caption_label="Figure",
    )

    add_letter_list_item(
        doc,
        "a",
        track(
            "methodology",
            "**Block I (Preprocessing and Indexing):** Beginning at *Raw KUHP PDF (Law No. 1/2023)* (345 official JDIH pages covering 624 articles "
            "and elucidations [1]), text enters *Two-Tier Spatial & Regex Cleaner*, which filters header banners, corrupted scan watermarks, "
            "page numbers, administrative stamps, and corner catchwords via geometric bounding boxes before a monotonic `Pasal 1–624` state machine "
            "repairs line hyphenation and maps all 624 legislative elucidations. Clean text then feeds *Hierarchical Semantic Chunker*, which keeps "
            "articles up to 500 words intact while adaptively splitting longer composite articles strictly at verse boundaries, preserving full "
            "hierarchical breadcrumbs inside a schema-validated Tri-Block representation. Execution subsequently bifurcates into two parallel "
            "builders: *BM25 Sparse Index* (un-stemmed lexical tokenization preserving statutory negations at *k*_{1} = 1.5 and *b* = 0.75 [21]) and "
            "*IndoBERT-FAISS Dense Index* (768-dimensional L_{2}-normalized mean-pooled vectors via `indobert-base-p1` [22]), persisted into separate "
            "storage slots dedicated to the sparse lexical index and the dense FAISS vector store within *Persistent Dual Index Storage*.",
        ),
    )
    add_letter_list_item(
        doc,
        "b",
        track(
            "methodology",
            "**Block II (Hybrid Retrieval and Rank Fusion):** Incoming questions enter *User Legal Query Input* for length validation and "
            "sanitization, then pass through *Query Normalization* (< 0.03 ms) applying case folding while retaining negations and statutory labels. "
            "Normalized terms enter the explicit **HYBRID RETRIEVAL** module executing two non-overlapping parallel paths: *Sparse Search "
            "(BM25 Top-30)* fed directly from the persistent sparse index slot and *Dense Search (FAISS Top-30)* fed directly from the persistent "
            "dense FAISS index slot. Ranked candidates are fused in *Weighted RRF + Primacy Guardrail*, yielding the final *Top-5 Tri-Block Contexts*.",
        ),
    )
    add_letter_list_item(
        doc,
        "c",
        track(
            "methodology",
            "**Block III (Generation and Audit):** The top five Tri-Block contexts feed *LLM Engine + Internal Prompt Assembly* (Groq Cloud API "
            "executing `qwen/qwen3.8-27b` at temperature 0.1 and a 1,024-token ceiling), where prompt construction internally injects retrieved "
            "articles under strict zero-shot non-extrapolation rules. Completions pass through *Strict Grounding Guardrail* for regex citation "
            "verification, then render via *3-Pillar Response Formatter & UI* (Conclusion, Legal Basis, Verbatim Provision) inside a Streamlit "
            "application. Finally, *Empirical Evaluation & Legal Expert Validation* encompasses 50 Golden Dataset queries (*RAGAS* [25]), 26 "
            "additional stress scenarios, 28 regression unit tests, and legal expert sign-off.",
        ),
    )

    add_subsection_heading(doc, "2.2 Mathematical Formulation and Formal Algorithms")
    m22_p1 = (
        "On the sparse retrieval branch, the lexical relevance score between a statutory chunk *D* and an input query *Q* is computed via Okapi "
        "BM25 [21] as defined in Equation (1):"
    )
    add_body_paragraph(doc, track("methodology", m22_p1))

    # Equation (1): Okapi BM25
    add_omml_equation(
        doc,
        [
            mr("Score", italic=False),
            mr("(D,Q) = "),
            mnary_sum(
                [mr("i=1")],
                [mr("n")],
                [
                    mr("IDF", italic=False),
                    mr("("),
                    msub([mr("q")], [mr("i")]),
                    mr(") \u00b7 "),
                    mfrac(
                        [mr("f("), msub([mr("q")], [mr("i")]), mr(",D)\u00b7("), msub([mr("k")], [mr("1", italic=False)]), mr("+1)")],
                        [
                            mr("f("),
                            msub([mr("q")], [mr("i")]),
                            mr(",D)+"),
                            msub([mr("k")], [mr("1", italic=False)]),
                            mr("\u00b7(1-b+b\u00b7"),
                            mfrac([mr("|D|")], [mr("avgdl", italic=False)]),
                            mr(")"),
                        ],
                    ),
                ],
            ),
        ],
        "1",
    )
    add_body_paragraph(
        doc,
        track(
            "methodology",
            "where Score(*D*, *Q*) is the lexical relevance score of chunk *D* for query *Q*, *D* denotes a candidate statutory chunk, *Q* denotes "
            "the normalized user query, *q*_{i} is the *i*-th query token, *n* is the total count of unique query terms, IDF(*q*_{i}) is the inverse "
            "document frequency of *q*_{i} across all indexed chunks, *f*(*q*_{i}, *D*) is within-chunk term frequency of *q*_{i}, |*D*| is token "
            "length of chunk *D*, `avgdl` is the corpus mean document length (126.22 tokens), *k*_{1} = 1.5 controls term-frequency saturation, and "
            "*b* = 0.75 scales document-length normalization.",
        ),
        space_after_pt=2.5,
    )

    m22_p2 = (
        "On the dense branch, `FAISS IndexFlatL2` returns squared Euclidean distance *d*_{L2}^{2}, from which exact semantic cosine similarity is "
        "recovered via Equation (2) [22]:"
    )
    add_body_paragraph(doc, track("methodology", m22_p2))

    # Equation (2): Cosine similarity
    add_omml_equation(
        doc,
        [
            mr("cos", italic=False),
            mr("(\u03b8) = 1 - "),
            mfrac([msup([msub([mr("d")], [mr("L2", italic=False)])], [mr("2", italic=False)])], [mr("2", italic=False)]),
        ],
        "2",
    )
    add_body_paragraph(
        doc,
        track(
            "methodology",
            "where \u03b8 denotes the geometric angle between the query vector **q** and document vector **d** inside the 768-dimensional embedding "
            "space. Mathematically, because both vectors undergo unit *L*_{2}-normalization (||**q**||_{2} = ||**d**||_{2} = 1), the squared Euclidean "
            "distance *d*_{L2}^{2} satisfies *d*_{L2}^{2} = ||**q** \u2212 **d**||_{2}^{2} = ||**q**||_{2}^{2} + ||**d**||_{2}^{2} \u2212 "
            "2||**q**||_{2}||**d**||_{2} cos(\u03b8) = 2 \u2212 2 cos(\u03b8); rearranging immediately yields Equation (2) without explicitly computing \u03b8.",
        ),
        space_after_pt=2.5,
    )

    m22_p3 = (
        "Top-30 ranked lists from both branches are merged using *Weighted Reciprocal Rank Fusion* [23] in Equation (3), governed by the "
        "*Lexical Primacy Guardrail* [24] activation criteria in Equation (4):"
    )
    add_body_paragraph(doc, track("methodology", m22_p3))

    # Equation (3): Weighted RRF
    add_omml_equation(
        doc,
        [
            msub([mr("S")], [mr("WRRF", italic=False)]),
            mr("(d) = "),
            mfrac([msub([mr("w")], [mr("BM25", italic=False)])], [mr("k + "), msub([mr("r")], [mr("BM25", italic=False)]), mr("(d)")]),
            mr("\u00b7"),
            msub([mr("I")], [mr("BM25", italic=False)]),
            mr("(d) + "),
            mfrac([msub([mr("w")], [mr("Dense", italic=False)])], [mr("k + "), msub([mr("r")], [mr("Dense", italic=False)]), mr("(d)")]),
            mr("\u00b7"),
            msub([mr("I")], [mr("Dense", italic=False)]),
            mr("(d)"),
        ],
        "3",
    )
    add_body_paragraph(
        doc,
        track(
            "methodology",
            "where *S*_{WRRF}(*d*) is the fused ranking score of candidate chunk *d*, *d* indexes each unique chunk in the merged Top-30 candidate "
            "union, *w*_{BM25} = 2.0 and *w*_{Dense} = 0.3 are asymmetric sparse and dense weights, *k* = 60 is the rank-smoothing damping constant, "
            "*r*_{BM25}(*d*) and *r*_{Dense}(*d*) denote the 1-based ordinal rank (1 to 30) of *d* within BM25 and FAISS lists, respectively, and "
            "*I*_{BM25}(*d*) and *I*_{Dense}(*d*) are binary Top-30 membership indicators (equal to 1 if *d* appears in the branch list and 0 otherwise).",
        ),
        space_after_pt=2.5,
    )

    # Equation (4): Lexical Primacy Guardrail
    add_omml_equation(
        doc,
        [
            msub([mr("s")], [mr("BM25", italic=False)]),
            mr("("),
            msub([mr("d")], [mr("1", italic=False)]),
            mr(") \u2265 12.0   \u2227   "),
            mfrac(
                [msub([mr("s")], [mr("BM25", italic=False)]), mr("("), msub([mr("d")], [mr("1", italic=False)]), mr(")")],
                [msub([mr("s")], [mr("BM25", italic=False)]), mr("("), msub([mr("d")], [mr("2", italic=False)]), mr(")")],
            ),
            mr(" \u2265 1.05"),
        ],
        "4",
    )
    add_body_paragraph(
        doc,
        track(
            "methodology",
            "where *d*_{1} and *d*_{2} denote the Rank-1 and Rank-2 sparse candidates from BM25, *s*_{BM25}(*d*_{1}) and *s*_{BM25}(*d*_{2}) are their "
            "raw Okapi BM25 scores, 12.0 specifies the minimum absolute lexical strength floor, 1.05 specifies the minimum Rank-1 dominance ratio, and "
            "\u2227 denotes logical conjunction. Whenever Equation (4) holds, *d*_{1} is locked at Rank 1 to prevent dense semantic drift.",
        ),
        space_after_pt=2.5,
    )

    m22_p4 = (
        "Retrieval ranking accuracy is evaluated via *Hit Rate@K* in Equation (5) and *Mean Reciprocal Rank* (*MRR*) in Equation (6), while "
        "post-generation citation grounding is quantified by *Citation Accuracy* (*CA*) in Equation (7) [25]:"
    )
    add_body_paragraph(doc, track("methodology", m22_p4))

    # Equation (5): Hit Rate@K
    add_omml_equation(
        doc,
        [
            mr("Hit@K = ", italic=False),
            mfrac([mr("1", italic=False)], [mr("N")]),
            mnary_sum([mr("i=1")], [mr("N")], [msub([mr("h")], [mr("i")]), mr("(K)")]),
        ],
        "5",
    )
    add_body_paragraph(
        doc,
        track(
            "methodology",
            "where *Hit@K* is the retrieval success rate at top-*K* cut-off, *N* is the total number of evaluation queries (*N* = 50 in the Golden "
            "Dataset), *i* indexes the test query from 1 to *N*, *K* is the top-candidate cut-off cardinality (*K* \u2208 {1, 3, 5}), and *h*_{i}(*K*) "
            "denotes the binary indicator function equal to 1 if the ground-truth article appears within the top-*K* retrieved chunks for query "
            "*i* and 0 otherwise.",
        ),
        space_after_pt=2.5,
    )

    # Equation (6): MRR
    add_omml_equation(
        doc,
        [
            mr("MRR = ", italic=False),
            mfrac([mr("1", italic=False)], [mr("N")]),
            mnary_sum([mr("i=1")], [mr("N")], [mfrac([mr("1", italic=False)], [msub([mr("rank", italic=False)], [mr("i")])])]),
        ],
        "6",
    )
    add_body_paragraph(
        doc,
        track(
            "methodology",
            "where MRR is the mean reciprocal rank over all test queries, *N* is the evaluation query count (*N* = 50), *i* indexes the query from "
            "1 to *N*, and rank_{i} is the rank position of the first relevant ground-truth chunk retrieved for query *i* (with 1/rank_{i} = 0 if "
            "unretrieved).",
        ),
        space_after_pt=2.5,
    )

    # Equation (7): Citation Accuracy
    add_omml_equation(
        doc,
        [
            mr("CA = ", italic=False),
            mfrac([mr("|V|")], [mr("|V| + |H|")]),
        ],
        "7",
    )
    add_body_paragraph(
        doc,
        track(
            "methodology",
            "where CA denotes post-generation citation precision, |*V*| is the count of valid cited articles substantiated inside the Top-5 retrieved "
            "contexts, and |*H*| is the count of ungrounded extratextual article citations flagged by the regex guardrail. End-to-end execution logic "
            "is formalized in Algorithm 1 (corpus cleaning and dual indexing) and Algorithm 2 (hybrid retrieval and citation verification).",
        ),
        space_after_pt=3.0,
    )

    # Algorithm 1
    add_algorithm_block(
        doc,
        1,
        "Two-Tier Spatial Cleaning and Adaptive Hierarchical Tri-Block Chunking",
        "Official 345-page KUHP JDIH PDF (624 articles); adaptive article length threshold of 500 words.",
        "Set of 643 schema-validated Tri-Block chunks; persistent BM25 and FAISS `IndexFlatL2` indices.",
        [
            "**for** each PDF page *p* = 1 to 345 **do** discard blocks lying in header, physical page-number, stamp, and bottom-right catchword zones.",
            "Extract main body text using a monotonic *Pasal* 1 \u2192 624 state machine, rejoining hyphenated line wraps and normalizing scanned markers.",
            "Align all 624 legislative elucidations; omit uninformative boilerplate entries (*Cukup jelas*) to preserve dense representation clarity.",
            "**for** each statutory article *a* carrying hierarchy path *H* (Book, Chapter, Part, Paragraph) **do**",
            "    **if** body word count(*a*) \u2264 500 **then** keep *a* intact as one whole-article chunk paired with its authentic elucidation.",
            "    **else** split *a* strictly at verse (*Ayat*) boundaries inheriting full *H* (e.g., *Pasal 622* \u2192 19 sub-chunks).",
            "Serialize each unit into the Tri-Block layout (*Regulatory Context*, *Verbatim Provision*, and *Authentic Elucidation if available*).",
            "Enforce strict Pydantic v2 schema validation verifying field completeness across all generated objects.",
            "Construct un-stemmed Okapi BM25 index (*k*_{1}=1.5, *b*=0.75) over 643 chunks \u2192 persist inside the sparse index store.",
            "Encode chunks via mean-pooled 768-d `indobert-base-p1`, apply unit *L*_{2}-normalization, and persist inside FAISS `IndexFlatL2`.",
        ],
        caption_label="Algorithm",
    )

    # Algorithm 2
    add_algorithm_block(
        doc,
        2,
        "Hybrid Retrieval with Weighted RRF, Lexical Primacy Guardrail, and Citation Audit",
        "User query *Q*; persistent BM25 & FAISS indices; *k*_{cand}=30; *w*_{BM25}=2.0; *w*_{Dense}=0.3; *k*=60.",
        "Structured 3-pillar legal answer paired with *Citation Accuracy* (*CA*) and grounding status.",
        [
            "Validate *Q* against input constraints and normalize (< 0.03 ms) while retaining negations and statutory terms.",
            "Execute sparse and dense retrievers in parallel to fetch *Top-30* ranked candidate provisions from each branch.",
            "Convert FAISS squared Euclidean distance *d*_{L2}^{2} into cosine similarity cos(\u03b8) using Equation (2).",
            "**for** each unique candidate *d* in the Top-30 union **do** calculate composite *S*_{WRRF}(*d*) via Equation (3).",
            "Sort candidates in descending order of *S*_{WRRF}(*d*) and evaluate Equation (4) across top BM25 candidates *d*_{1} and *d*_{2}.",
            "**if** *s*_{BM25}(*d*_{1}) \u2265 12.0 and *s*_{BM25}(*d*_{1}) / *s*_{BM25}(*d*_{2}) \u2265 1.05 **then** preserve *d*_{1} at Rank 1.",
            "Select the *Top-5* Tri-Block chunks and assemble a strict zero-shot grounded prompt inside the LLM Engine (`qwen/qwen3.8-27b`, *T*=0.1).",
            "Extract all cited article identifiers from the generated output using regex matching against valid Top-5 article sets (*V* and *H*).",
            "Compute *CA* via Equation (7); attach an explicit warning banner whenever |*H*| > 0 before formatting the 3-pillar UI response.",
        ],
        caption_label="Algorithm",
    )

    # =========================================================================
    # 3. RESULT AND DISCUSSION (ORDERED BY SYSTEM BLOCKS I -> II -> III)
    # =========================================================================
    add_section_heading(doc, "3. RESULT AND DISCUSSION")

    # 3.1 Preprocessing & Hierarchical Semantic Chunking (Block I - Part 1)
    add_subsection_heading(doc, "3.1 Corpus Preprocessing and Hierarchical Semantic Chunking Results")
    h31_p1 = (
        "Executing two-tier spatial cleaning across the 345-page JDIH KUHP PDF (24,793,845 bytes) completely extracts all 624 operative "
        "articles with zero omitted provisions. In the geometric tier, extraneous page elements—including corrupted optical character recognition "
        "(OCR) letterhead banners, residual scan marks, centered physical page numbers, administrative stamps, and bottom-right transition "
        "catchwords—are removed at coordinate level prior to line concatenation, yielding 0.00% header and footer noise leakage. In the second "
        "tier, monotonic `Pasal 1–624` tracking prevents intra-verse cross-references (such as citing *Pasal 1* inside *Pasal 2*) from triggering "
        "erroneous splits, rejoins broken cross-line hyphenation, restores scanned verse parentheses, and aligns all 624 elucidation segments "
        "consisting of 292 substantive legislative commentaries and 332 brief boilerplate entries (*Cukup jelas*) omitted to preserve signal clarity. "
        "Table 1 details representative corpus transformations."
    )
    add_body_paragraph(doc, track("results", h31_p1))

    t1_rows = [
        [
            "PDF Page 3 (`Pasal 2`)",
            "Raw spans carry corrupted scan letterhead artifacts, page number, bottom catchword, and administrative stamp.",
            "Cleanly extracts all 3 verses of *Article 2* paired with Elucidation (1)–(3); 0.00% header/footer noise leakage.",
        ],
        [
            "Short Article (`Pasal 605`)",
            "Statutory body of 159 tokens (below 500-word limit) without an attached substantive elucidation block.",
            "Retained intact as 1 unified chunk (`Pasal 605`, 159 tokens) containing regulatory hierarchy and statutory text.",
        ],
        [
            "Long Article (`Pasal 622`)",
            "Transitional provision totaling 2,669 words across 19 subsections amending legacy penal statutes.",
            "Adaptively split strictly at verse boundaries into **19 verse sub-chunks** inheriting Chapter XXXVII; 0.00% verse truncation.",
        ],
        [
            "Full Corpus (*Tri-Block*)",
            "1 Preamble Considerans + 624 Operative Articles + 292 Substantive Legislative Elucidations.",
            "**643 chunks** (mean 128.11 tokens; min 26; max 1,344); **643/643 (100%) pass strict Pydantic v2 validation**.",
        ],
    ]
    style_mib_table(
        doc,
        1,
        "Summary of Two-Tier Preprocessing and *Hierarchical Semantic Chunking* (*Tri-Block*) Transformations",
        ["Corpus Object / Sample", "Raw Input State and Structural Challenge", "Verified System Output"],
        [3.5, 5.7, 6.8],
        t1_rows,
        bold_rows={3},
        caption_label="Table",
    )

    h31_p2 = (
        "Unlike fixed-size 500-token chunking (50-token overlap), which creates 606 anonymous text slices severed from chapter hierarchies and "
        "elucidations, *Hierarchical Semantic Chunking* produces **643 Tri-Block chunks** (1 Considerans unit, 623 whole-article units, and 19 "
        "verse-level sub-chunks from `Pasal 622`). For long composite provisions exceeding the 500-word limit such as `Pasal 622` (2,669 words), "
        "splitting triggers strictly at verse headers while inheriting full Chapter XXXVII breadcrumbs; allowing Verse (1)—an atomic 1,344-token "
        "statutory repeal list spanning letters `a` through `cc`—to remain whole avoids slicing any statutory clause (*0.00% verse truncation "
        "rate*). Selectively binding only the 292 substantive elucidations while dropping 332 uninformative confirmation lines keeps the mean "
        "chunk length compact at 128.11 tokens (minimum 26 tokens, maximum 1,344 tokens) and achieves 100% schema validation conformance under "
        "Pydantic v2 across all generated corpus objects."
    )
    add_body_paragraph(doc, track("results", h31_p2))

    # 3.2 Feature Extraction & Dual Indexing Results (Block I - Part 2) [NEW SUBCHAPTER]
    add_subsection_heading(doc, "3.2 Feature Extraction and Dual Indexing Results (BM25, IndoBERT, and FAISS)")
    h32_feat_p1 = (
        "All 643 validated Tri-Block chunks undergo dual feature extraction within Block I toward separate sparse and dense indices. On the sparse "
        "branch, un-stemmed legal tokenization on representative chunk `Pasal 252` yields **163 lexical tokens** (including `konteks`, `regulasi`, "
        "`ketertiban`, `umum`, `pasal`, `252`, `kekuatan`, `gaib`, `penyakit`) while keeping hyphenated compounds, numerical citations, and "
        "operators intact [21]. Across all 643 indexed chunks (corpus mean document length *avgdl* = **126.22 tokens**), BM25 index construction "
        "completes in **0.11 s**, producing a **1.98 MB** (1,982.19 KB) binary store whose learned IDF weights sharply isolate rare criminal "
        "terms—such as `gaib` (IDF = **6.0599**), `penyakit` (**4.3143**), and `makar` (**4.0073**)—while retaining foundational primitives "
        "(`pidana` = **1.3278**) and negation (`tidak` = **0.1275**); colloquial extratextual slang such as `santet` registers IDF **0.0000**."
    )
    add_body_paragraph(doc, track("results", h32_feat_p1))

    h32_feat_p2 = (
        "Concurrently on the dense branch, pre-trained `indobert-base-p1` encodes the full Tri-Block sequence of `Pasal 252` (224 WordPiece tokens, "
        "well below the 512-token limit; 183.4 ms single-chunk CPU encoding) through final-layer mean pooling and unit *L*_{2}-normalization into "
        "a **768-dimensional** `float32` vector with verified unit norm ||**v**||_{2} = **1.0000** (zero NaN/Inf anomalies) and ten leading "
        "coordinates measured at `[-0.019735, 0.093464, 0.020099, 0.037177, 0.054637, -0.050362, -0.053191, 0.042881, 0.003275, 0.013447]`. "
        "Because unit normalization guarantees equal vector radii, squared Euclidean distances returned by `FAISS IndexFlatL2` maintain an exact "
        "bijective correspondence with inner-product cosine similarity during query matching. For extraordinarily long clauses like Verse (1) of "
        "`Pasal 622` (1,921 WordPiece tokens), truncation beyond 512 tokens omits tail repeal clauses from single-pass vector representation, "
        "further underscoring why parallel lexical indexing remains indispensable. All 643 normalized vectors reside inside `FAISS IndexFlatL2` "
        "(**1.88 MB**; 571.36 s full CPU index build at batch size 32), traced cleanly via UUID lookup back to statutory metadata in Table 2."
    )
    add_body_paragraph(doc, track("results", h32_feat_p2))

    t2_feat_rows = [
        ["`0`", "Considerans Unit", "Considerans", "1.0000", "Opening statute preamble (28 BM25 tokens; verified unit vector)."],
        ["`1`", "Article 1 Unit", "Art. 1 [(1), (2)]", "1.0000", "Principle of legality & analogy ban + Elucidation (1)–(2)."],
        ["`2`", "Article 2 Unit", "Art. 2 [(1)–(3)]", "1.0000", "Living law recognition + Elucidation (1)–(3)."],
        ["`252`", "Article 252 Unit", "Art. 252 [(1), (2)]", "1.0000", "163 BM25 tokens (`gaib` IDF 6.0599); 768-d vector norm `1.0000`."],
        ["`642`", "Article 624 Unit", "Art. 624 [(1)]", "1.0000", "Closing enactment clause (three-year transition period)."],
    ]
    style_mib_table(
        doc,
        2,
        "Three-Layer Traceability Mapping Inside Persistent FAISS (`IndexFlatL2`) Vector Store and Extracted Features",
        ["FAISS ID", "Statutory Chunk Unit", "Article & Verses", "L2 Norm", "Extracted Feature Summary"],
        [1.5, 3.0, 2.9, 1.6, 7.0],
        t2_feat_rows,
        center_cols={0, 3},
        font_size_pt=8.0,
        caption_label="Table",
    )

    # 3.3 Retrieval Experiments (Block II)
    add_subsection_heading(
        doc,
        "3.3 Retrieval Experiments: Chunking Sensitivity, Single vs. Hybrid Fusion, RRF Calibration, Thresholds, and Stress Tests",
    )
    h33_p1 = (
        "Retrieval experiments spanned 50 expert-verified Golden Dataset queries (`Pasal 1–53`) across **20 experimental configurations** "
        "(Table 3, Figure 2, and Figure 3): four fixed-size windows (128, 256, 384, and 500 tokens) versus *Hierarchical Semantic (Tri-Block)* "
        "paired with Pure Sparse (BM25), Pure Dense (IndoBERT + FAISS), Standard Hybrid RRF (*w*=1.0:1.0; *k*=60), and Calibrated Weighted RRF "
        "(*w*=2.0:0.3; *k*=60 with *Lexical Primacy Guardrail*)."
    )
    add_body_paragraph(doc, track("results", h33_p1))

    chunk_map_en = {
        "Fixed-Size 128 Token": "Fixed-Size 128 Tokens",
        "Fixed-Size 256 Token": "Fixed-Size 256 Tokens",
        "Fixed-Size 384 Token": "Fixed-Size 384 Tokens",
        "Fixed-Size 500 Token": "Fixed-Size 500 Tokens",
        "Hierarchical Semantic (Tri-Blok)": "Hierarchical Semantic (Tri-Block)",
    }
    method_map_en = {
        "Sparse Murni (BM25)": "Pure Sparse (BM25)",
        "Dense Murni (IndoBERT + FAISS)": "Pure Dense (IndoBERT + FAISS)",
        "Hybrid RRF Standar (w=1.0:1.0, k=60)": "Standard Hybrid RRF (*w*=1.0:1.0; *k*=60)",
        "Weighted RRF Terkalibrasi (w=2.0:0.3, k=60)": "Calibrated Weighted RRF (*w*=2.0:0.3; *k*=60)",
    }
    t3_mat_rows = [
        [
            chunk_map_en.get(r["Ukuran/Metode Chunk"], r["Ukuran/Metode Chunk"]),
            r["Jumlah Chunk"],
            method_map_en.get(r["Metode Retrieval"], r["Metode Retrieval"]),
            r["Hit@1"],
            r["Hit@3"],
            r["Hit@5"],
            r["MRR"],
            r["Latensi (ms)"],
        ]
        for r in metrics["full_comparison"]
    ]
    style_mib_table(
        doc,
        3,
        "20-Configuration Retrieval Performance Matrix Across Chunking Schemes and Fusion Methods (50 Golden Queries)",
        ["Chunking Scheme / Size", "Chunks", "Retrieval Method", "Hit@1", "Hit@3", "Hit@5", "MRR", "Latency (ms)"],
        [3.50, 1.35, 4.60, 1.25, 1.25, 1.25, 1.30, 1.50],
        t3_mat_rows,
        center_cols={1, 3, 4, 5, 6, 7},
        bold_rows={len(t3_mat_rows) - 1},
        font_size_pt=7.7,
        caption_label="Table",
    )

    add_mib_figure(
        doc,
        FIGURES_DIR / "fig2_retrieval_ablation_en.png",
        2,
        "Hit@K Comparison Across Four Retrieval Methods Under *Hierarchical Tri-Block* and *MRR* Against Fixed-Size 500-Token Baseline",
        width_cm=15.0,
        caption_label="Figure",
    )
    add_mib_figure(
        doc,
        FIGURES_DIR / "fig3_chunk_rrf_sensitivity_en.png",
        3,
        "Sensitivity Curves of Fixed-Size Chunking (128–500 Tokens vs. *Tri-Block*) and *Weighted RRF* Ratio Calibration (*k* = 60)",
        width_cm=15.0,
        caption_label="Figure",
    )

    h33_p2 = (
        "Four empirical conclusions emerge from Table 3, Figure 2, and Figure 3 under Equations (5) and (6). First, *Tri-Block* paired with "
        "**Calibrated Weighted RRF** attains peak retrieval across every metric (`Hit@1 = 60.00%`, `Hit@3 = 80.00%`, `Hit@5 = 88.00%`, and "
        "`MRR = 0.7057` at 43.14 ms, matching our archived cold-cache ablation log at 55.94 ms). Across Equation (5) cut-offs, raising *K* from 1 to 3 "
        "and 5 expands recall monotonically by +28.00 percentage points while Equation (6) records a +0.0224 MRR gain over Pure BM25 (`0.6833`) and "
        "+0.0784 over Fixed-500 (`0.6273`), reflecting stronger first-occurrence concentration within Top-3 ranks. Second, sweeping fixed-size windows "
        "across 128 tokens (865 chunks), 256 tokens (623 chunks), 384 tokens (611 chunks), and 500 tokens (606 chunks) plateaus at a strict "
        "**78.00% Hit@5 ceiling** (`MRR = 0.6273`, Figure 3(a)), proving the +10.00-point advantage stems from verse-boundary preservation and Authentic "
        "Elucidations rather than window sizing. Third, Pure Dense trails at `34.00%` on Tri-Block (versus `44.00%` on Fixed-500) due to vector "
        "anisotropy in an un-fine-tuned legal encoder compounded by mean-pooling dilution over uniform Tri-Block prefixes and WordPiece truncation "
        "at 512 tokens, explaining why equal `1.0:1.0` Standard Hybrid pulls BM25 down from `82.00%` to `66.00%`. Fourth, Figure 3(b) clarifies why "
        "asymmetric weighting (*k* = 60) is essential: pure lexical (`1.00:0.00`) and moderate ratios (`0.80:0.20`, `0.70:0.30`, `0.65:0.35`) stall "
        "at `82.00%` (`MRR = 0.6733–0.6833`), whereas balanced or dense-skewed ratios (`0.50:0.50`–`0.30:0.70`) slide from `80.00%` to `76.00%` before "
        "collapsing to `34.00%` at `0.00:1.00`. Sweeping damping *k* \u2208 {10, 30, 60, 100} shows *k* = 10 narrows `Hit@3` (`76.00%`, `MRR = 0.6957`), "
        "whereas `2.0:0.3` at *k* = 60 balances recall and reciprocal rank (`88.00%` `Hit@5`, `80.00%` `Hit@3`, `0.7057` `MRR`). Crucially, ablating "
        "Equation (4) preserves `Hit@5 = 88.00%` but drops `Hit@1` from `60.00%` to `36.00%` (`MRR = 0.5587`), proving the *Lexical Primacy Guardrail* "
        "shields clear Rank-1 lexical winners from shallow dense tie-breakers."
    )
    add_body_paragraph(doc, track("results", h33_p2))

    h33_p3 = (
        "Qualitatively across the 50 Golden queries, BM25 outperforms Dense on 27 queries governed by precise legal terminology (e.g., ID 2 "
        "prohibiting statutory analogy in *Article 1(2)*), whereas Pure Dense succeeds inside Top-5 on 3 queries completely missed by BM25 "
        "(ID 1, ID 12, and ID 13), all of which are promoted into Top-3 by *Weighted RRF*. Moreover, on ID 10 (*Article 8(1)*) and "
        "ID 13 (*Article 11*), hybrid rank fusion elevates targets to **Rank 1** even though neither branch ranked them first alone. Table 4 "
        "traces this rescue on **Query ID 1** (*\"Can someone be punished for an act not yet regulated by statute?\"*, target *Article 1*): "
        "because the BM25 Rank-1 (*Article 187* = `14.5833`) to Rank-2 (*Article 2* = `14.4892`) ratio is `1.0065` (< 1.05), the guardrail "
        "remains dormant, permitting Dense Rank 1 (`cos = 0.628814`, `+0.004918`) to elevate *Article 1* from BM25 Rank 9 (`0.028986`) to "
        "**0.033904 (Rank 3)**, overtaking non-semantic BM25 Rank 1 *Article 187* (`0.032787` at Rank 4) behind *Article 2* (`0.036804`) and "
        "*Article 125* (`0.035971`)."
    )
    add_body_paragraph(doc, track("results", h33_p3))

    t4_trace_rows = [
        ["1", "*Article 2*", "No", "2 (14.4892)", "6 (0.6167)", "2.0 / 62 = 0.032258", "0.3 / 66 = 0.004545", "**0.036804**"],
        ["2", "*Article 125*", "No", "3 (13.2570)", "11 (0.6088)", "2.0 / 63 = 0.031746", "0.3 / 71 = 0.004225", "**0.035971**"],
        ["3", "**Article 1**", "**Yes**", "9 (11.3803)", "1 (0.6288)", "2.0 / 69 = 0.028986", "0.3 / 61 = 0.004918", "**0.033904**"],
        ["4", "*Article 187*", "No", "1 (14.5833)", ">30 (-)", "2.0 / 61 = 0.032787", "0.000000", "**0.032787**"],
        ["5", "*Article 417*", "No", "4 (13.0125)", ">30 (-)", "2.0 / 64 = 0.031250", "0.000000", "**0.031250**"],
    ]
    style_mib_table(
        doc,
        4,
        "Step-by-Step Mathematical Trace of *Weighted RRF* (*w*=2.0:0.3; *k*=60) Rescue on Golden Dataset Query ID 1",
        ["Rank", "Statutory Unit", "Target", "*r*_{BM25} (Score)", "*r*_{Dense} (Cos)", "BM25 Comp.", "Dense Comp.", "WRRF Score"],
        [0.9, 2.5, 1.1, 2.1, 2.0, 2.5, 2.5, 2.4],
        t4_trace_rows,
        center_cols={0, 2, 7},
        bold_rows={2},
        font_size_pt=7.8,
        caption_label="Table",
    )

    h33_p4 = (
        "Candidate threshold simulations across 500 Top-10 candidates (Table 5 and Figure 4(a)) reveal a critical compression effect caused by "
        "smoothing constant *k* = 60: *Weighted RRF* scores cluster tightly between `0.028571` and `0.037705` (median `P`_{50} = `0.031746`), even "
        "though target provisions retain a higher mean score (`0.034799`) than non-targets (`0.031867`). Consequently, relative cut-offs \u2264 70% "
        "of Top-1 eliminate `0.00%` noise because even a tenth-ranked single-branch candidate retains `75.78%` of the maximum possible RRF score "
        "(`2.0/61 + 0.3/61`), whereas aggressive percentile cut-offs (`P`_{75} = `0.033651` or `P`_{90} = `0.036159`) collapse Recall to "
        "`50.00%–38.00%` while starving 5–14 queries (10%–28%) of all context. Fixed **Top-5 truncation** remains optimal, pruning **54.63%** "
        "noise, doubling Precision (`17.60%`), preserving **88.00% Recall**, and guaranteeing zero empty retrievals; strictly tighter Top-3 "
        "pruning elevates precision to `26.67%` yet loses four target articles (`80.00%` Recall). If adaptive production gating is required, a "
        "conservative \u2265 85% Top-1 safeguard (`90.00%` Recall, `41.41%` noise pruned) safely preserves secondary statutory exceptions and provisos."
    )
    add_body_paragraph(doc, track("results", h33_p4))

    thr_label_map_en = {
        "Baseline Top-10 (Tanpa Filtering)": "Top-10 Baseline (No Filtering)",
        "Pemotongan Kardinalitas Top-5 (Konfigurasi Sistem)": "Top-5 Cut-Off (System Default)",
        "Pemotongan Kardinalitas Top-3 (Ketat)": "Top-3 Strict Cut-Off",
        "Persentil P10 Skor Weighted RRF": "Score Percentile P10 (WRRF)",
        "Persentil P25 Skor Weighted RRF": "Score Percentile P25 (WRRF)",
        "Persentil P50 Skor Weighted RRF": "Score Percentile P50 (WRRF)",
        "Persentil P75 Skor Weighted RRF": "Score Percentile P75 (WRRF)",
        "Persentil P90 Skor Weighted RRF": "Score Percentile P90 (WRRF)",
        "Rasio >= 70% Skor Top-1 (Skor Sistem Aktual)": "Relative Ratio \u2265 70% System Top-1",
        "Rasio >= 85% Skor Top-1 (Skor Sistem Aktual)": "Relative Ratio \u2265 85% System Top-1",
        "Rasio >= 90% Skor Top-1 (Skor Sistem Aktual)": "Relative Ratio \u2265 90% System Top-1",
    }
    t5_thr_rows = [
        [
            thr_label_map_en.get(r["Konfigurasi_Threshold"], r["Konfigurasi_Threshold"]),
            r["Nilai_Ambang"],
            r["Rata2_Kandidat_Lolos"],
            r["Noise_Dibuang (%)"],
            r["Precision_Lolos (%)"],
            r["Recall_Hit_Rate (%)"],
            r["F1_Harmonik (%)"],
            r["Query_Tanpa_Konteks"],
        ]
        for r in metrics["threshold"]
        if r["Konfigurasi_Threshold"] != "Rasio >= 50% Skor Top-1 (Skor Sistem Aktual)"
    ]
    style_mib_table(
        doc,
        5,
        "Sensitivity Trade-Off Simulation of *Weighted RRF* Score Cut-Off Thresholds Over Top-10 Candidates (50 Queries)",
        ["Threshold Configuration", "Cutoff", "Avg Kept", "Noise Pruned", "Precision", "Recall", "F1", "0-Context"],
        [5.3, 1.5, 1.5, 1.7, 1.5, 1.4, 1.4, 1.7],
        t5_thr_rows,
        center_cols={1, 2, 3, 4, 5, 6, 7},
        bold_rows={1},
        font_size_pt=7.7,
        caption_label="Table",
    )

    h33_p5 = (
        "Beyond Book I, 26 Book II stress tests evaluated linguistic robustness across diverse factual registers (Table 6 and Table 7). Under "
        "**Scenario A** (7 representative articles \u00d7 3 linguistic registers: formal statutory, colloquial lay phrasing, and short case study = "
        "21 queries), every formal statutory query (**7/7 = 100.00%**) succeeded within Top-3 across both BM25 and *Weighted RRF*, confirming "
        "reliability under codified legal vocabulary. Overall, *Weighted RRF* led aggregate `Hit@3` at **57.14%** (12/21 vs. 52.38% BM25 and "
        "19.05% Dense), whereas BM25 led `Hit@5` at **76.19%** (16/21 vs. 66.67% WRRF) because additive dense votes nudged borderline Rank 4–5 "
        "lay queries (*Article 622(4)* and *Article 476* electricity tapping) outside Top-5. Conversely, hybrid fusion promoted formal *Article "
        "622(4)* to Rank 1 and swept 3/3 on *Article 492*, while Pure Dense scored 3/3 on *Article 459*—capturing Query A3 (poison case narrative) "
        "at Rank 2 without matching statutory words—whereas extreme vernacular slang (*\"dukun santet\"*, *Article 252*) remained unresolved across "
        "all methods. Under **Scenario B** (5 everyday misconceptions, Table 7), BM25 and *Weighted RRF* locked **Rank 1 on 4/5 cases (80.00%)** "
        "(*Articles 412, 218, 478, and 486*) aided by disambiguating cues inside Authentic Elucidations (such as *kohabitasi*, *kritik*, and "
        "*jaminan utang*), substantially outperforming Pure Dense (`40.00%`, which confused peaceful policy criticism with public riot provisions). "
        "Conversely, *Case B1 (Necessary Self-Defense)* against an armed nocturnal mugger (*Articles 34 and 43*) missed Top-5 across every retriever "
        "because everyday phrasing (*membela diri*, *malam hari*, *membunuh*) matched trap offenses (*Articles 434, 477, and 458* at Rank 3) "
        "while necessity and duress clauses (*Articles 33 and 42*) reached Ranks 4–5—demonstrating an empirical gap for future legal query "
        "expansion integrating colloquial Indonesian idioms into codified terminology."
    )
    add_body_paragraph(doc, track("results", h33_p5))

    sa_groups: Dict[str, Dict[str, Any]] = {}
    for row in metrics["additional_tests"]:
        if "Skenario A" not in row["Skenario"]:
            continue
        p_lbl = row["Target_Pasal"]
        grp = sa_groups.setdefault(p_lbl, {"n": 0, "b3": 0, "b5": 0, "d3": 0, "d5": 0, "w3": 0, "w5": 0})
        grp["n"] += 1
        grp["b3"] += 1 if row["BM25_Hit@3"] == "True" else 0
        grp["b5"] += 1 if row["BM25_Hit@5"] == "True" else 0
        grp["d3"] += 1 if row["Dense_Hit@3"] == "True" else 0
        grp["d5"] += 1 if row["Dense_Hit@5"] == "True" else 0
        grp["w3"] += 1 if row["Weighted_RRF_Hit@3"] == "True" else 0
        grp["w5"] += 1 if row["Weighted_RRF_Hit@5"] == "True" else 0

    sa_article_en = {
        "Pasal 459": "Article 459",
        "Pasal 622 Ayat (4)": "Article 622(4)",
        "Pasal 252": "Article 252",
        "Pasal 476": "Article 476",
        "Pasal 466": "Article 466",
        "Pasal 492": "Article 492",
        "Pasal 605": "Article 605",
    }
    t6_notes_en = {
        "Pasal 459": "Dense leads 3/3 (poison case Rank 2); BM25 & WRRF 2/3.",
        "Pasal 622 Ayat (4)": "Normative promoted by WRRF to **Rank 1**; lay query shifted to sibling verse.",
        "Pasal 252": "Normative & witchcraft case Rank 1; slang *dukun santet* missed by all branches.",
        "Pasal 476": "Normative Rank 1; lay electricity query nudged outside WRRF Top-5 by dense votes.",
        "Pasal 466": "Normative succeeds; lay/case queries attracted to other assault articles (`Art. 337/155`).",
        "Pasal 492": "**WRRF achieves 3/3 on Hit@3 & Hit@5**, lifting bogus bank case to Rank 2.",
        "Pasal 605": "Normative & lay succeed; project bribery drifted to forgery (`Art. 347`).",
    }
    t6_rows = [
        [
            sa_article_en.get(p_lbl, p_lbl),
            f"{g['b3']}/{g['n']} | {g['b5']}/{g['n']}",
            f"{g['d3']}/{g['n']} | {g['d5']}/{g['n']}",
            f"{g['w3']}/{g['n']} | {g['w5']}/{g['n']}",
            t6_notes_en.get(p_lbl, "-"),
        ]
        for p_lbl, g in sa_groups.items()
    ]
    style_mib_table(
        doc,
        6,
        "Scenario A Multi-Query Robustness Across 7 Book II Statutory Articles (3 Linguistic Styles = 21 Queries)",
        ["Target Article", "BM25 (H@3|H@5)", "Dense (H@3|H@5)", "WRRF (H@3|H@5)", "Empirical Behavior Analysis"],
        [2.4, 2.2, 2.2, 2.2, 7.0],
        t6_rows,
        center_cols={1, 2, 3},
        font_size_pt=7.8,
        caption_label="Table",
    )

    t7_rows = []
    for row in metrics["additional_tests"]:
        if "Skenario B" not in row["Skenario"]:
            continue
        short_name_en = {
            "B_01_NOODWEER_BEGAL": "Necessary Defense vs. Mugger",
            "B_02_DELIK_ADUAN_KOHABITASI": "Cohabitation (Complaint Offense)",
            "B_03_KRITIK_VS_PENGHINAAN": "Policy Criticism vs. Insult",
            "B_04_PENCURIAN_RINGAN": "Petty Theft \u2264 IDR 500k",
            "B_05_PENGGELAPAN_VS_PENCURIAN": "Entrusted Collateral (Embezzlement)",
        }.get(row["ID_Uji"], row["ID_Uji"])
        trap_short_en = {
            "B_01_NOODWEER_BEGAL": "`Art. 458 / 466`",
            "B_02_DELIK_ADUAN_KOHABITASI": "Public / Neighbor Report",
            "B_03_KRITIK_VS_PENGHINAAN": "`Art. 217 / 256`",
            "B_04_PENCURIAN_RINGAN": "`Art. 476 / 477`",
            "B_05_PENGGELAPAN_VS_PENCURIAN": "`Art. 476`",
        }[row["ID_Uji"]]
        tgt_short_en = {
            "B_01_NOODWEER_BEGAL": "`Art. 34 / 43`",
            "B_02_DELIK_ADUAN_KOHABITASI": "`Art. 412 / 24`",
            "B_03_KRITIK_VS_PENGHINAAN": "`Art. 218 / 240`",
            "B_04_PENCURIAN_RINGAN": "`Art. 478`",
            "B_05_PENGGELAPAN_VS_PENCURIAN": "`Art. 486`",
        }[row["ID_Uji"]]
        def _clean_top3_en(s: str) -> str:
            return ", ".join(part.split(" (")[0].replace("kuhp_pasal_", "Art. ") for part in s.split(" | "))
        t7_rows.append(
            [
                short_name_en,
                trap_short_en,
                tgt_short_en,
                f"{_clean_top3_en(row['BM25_Top3'])} (**{row['BM25_Rank']}**)",
                f"{_clean_top3_en(row['Dense_Top3'])} (**{row['Dense_Rank']}**)",
                f"{_clean_top3_en(row['Weighted_RRF_Top3'])} (**{row['Weighted_RRF_Rank']}**)",
            ]
        )
    style_mib_table(
        doc,
        7,
        "Scenario B Legal Misconception Stress Tests Across 5 Everyday Criminal Law Fallacies",
        ["Test Case", "Misconception Trap", "True Target", "Top-3 BM25 (Rank)", "Top-3 Dense (Rank)", "Top-3 WRRF (Rank)"],
        [2.7, 2.1, 1.9, 3.1, 3.1, 3.1],
        t7_rows,
        center_cols=set(),
        font_size_pt=7.5,
        caption_label="Table",
    )

    # 3.4 Generation Evaluation (RAGAS), Guardrail Audit, and Expert Validation (Block III)
    add_subsection_heading(
        doc,
        "3.4 Generation Evaluation (RAGAS), Strict Grounding Guardrail, and Legal Expert Validation",
    )
    h34_p1 = (
        "Within Block III, end-to-end generation performance across all 50 Golden Dataset queries evaluated via an automated LLM judge (`qwen/qwen3.8-27b`, "
        "temperature = 0.0, following rate-limit recovery on ID 34, 38, and 39) is presented in Figure 4(b) and Table 8. The pipeline achieves "
        "**94.80% Answer Relevance** (95.00% median; 20/50 queries at 1.00 and all 50/50 \u2265 0.80), confirming consistent topical fidelity to legal "
        "inquiries, alongside **83.10% mean Faithfulness** (**85.00% median**; 40/50 \u2265 0.85 including 8 perfect scores). Careful error inspection "
        "reveals that the 10-point divergence between mean and median Faithfulness tracks the exact 10 queries where either the model volunteered "
        "supplementary cross-references outside the top-five contexts or the retriever missed the controlling ground-truth provision."
    )
    add_body_paragraph(doc, track("results", h34_p1))

    add_mib_figure(
        doc,
        FIGURES_DIR / "fig4_threshold_generation_en.png",
        4,
        "*Weighted RRF* Score Threshold Trade-Off Curve (*Top-10*) and *RAGAS* Generation Plus Guardrail Audit Profile (*N* = 50)",
        width_cm=15.0,
        caption_label="Figure",
    )

    t8_rows = [
        ["**RAGAS Answer Relevance** (50 queries)", f"**{metrics['gen']['ar_mean']:.2f}%** (0.9480)", "95.00% (0.95)", "20 queries at 1.00; 50/50 queries \u2265 0.80"],
        ["**RAGAS Faithfulness** (50 queries)", f"**{metrics['gen']['faith_mean']:.2f}%** (0.8310)", "85.00% (0.85)", "40/50 queries \u2265 0.85; 10/50 penalized for external citations"],
        ["**Guardrail Citation Accuracy**", f"**{metrics['gen']['ca_mean']:.2f}%** (0.9357)", "100.00% (1.00)", "40/50 *strictly grounded*; 10/50 *ungrounded citation warning* (100% detected)"],
        ["LLM Generation Latency (Groq API)", "1.77 s (retry-free mean)", "\u2014", "Raw sequential batch 179.35 s due to HTTP 429 rate-limit backoff"],
        ["Functional & Regression Verification", "**28 / 28 PASSED (100%)**", "\u2014", "All five core pipeline layers verified regression-free"],
        ["Legal Expert *Ground Truth* Sign-Off", "**50 + 26 Valid Scenarios**", "\u2014", "Kristianus Jimy Pratama, S.H., M.H. (SH Unsri, MH UGM; Bank Mandiri Legal)"],
    ]
    style_mib_table(
        doc,
        8,
        "Consolidated Generation Quality (*RAGAS*), Citation Guardrail Audit, Unit Testing, and Legal Expert Validation Results",
        ["Evaluation Indicator", "Mean Value / Outcome", "Median", "Empirical Distribution Details"],
        [4.5, 3.2, 2.1, 6.2],
        t8_rows,
        center_cols={1, 2},
        font_size_pt=8.0,
        caption_label="Table",
    )

    h34_p2 = (
        "On post-generation verification via Equation (7), the **Strict Grounding Guardrail** achieves **93.57% Citation Accuracy**: **40 of 50 "
        "queries (80.00%)** verify as *strictly grounded* with every cited article substantiated inside Top-5 contexts, whereas **10 of 50 queries "
        "(20.00%)** (ID 6, 18, 21, 23, 24, 28, 44, 45, 46, and 48) trigger automated *ungrounded citation warning* banners. On Query ID 48 regarding "
        "sentencing objectives—where missing target *Article 51* fell outside Top-5—the model cited two retrieved clauses (*Articles 3 and 75*) "
        "alongside three extratextual clauses (*Articles 51, 54, and 70*), yielding a 40.00% citation precision score under Equation (7) and "
        "**100%** ungrounded-citation detection across live evaluation logs and synthetic *Article 999* trap probes. Practically, an interactive web "
        "prototype deploys the structured response formatter to render three standardized legal pillars—conclusion, statutory reasoning, and "
        "verbatim statutory text paired with Authentic Elucidation, verification badges, and Top-5 source inspection cards—maintaining a retry-free "
        "mean generation latency of 1.77 s. Automated regression testing confirms zero functional defects across all five core pipeline layers "
        "(28/28 unit assertions passed), while legal expert **Kristianus Jimy Pratama, S.H., M.H.** (Sarjana Hukum, Universitas Sriwijaya and "
        "Magister Hukum, Universitas Gadjah Mada; Legal & Regulatory PT Bank Mandiri) formally attests all 76 test scenarios."
    )
    add_body_paragraph(doc, track("results", h34_p2))

    # =========================================================================
    # 4. CONCLUSION (MIN 200 WORDS - STRICTLY COHESIVE PARAGRAPHS, ZERO BULLETS)
    # =========================================================================
    add_section_heading(doc, "4. CONCLUSION")

    concl_p1 = (
        "This study has successfully optimized a reliable *Retrieval-Augmented Generation* (*RAG*) pipeline for the Indonesian Criminal Code "
        "(Law No. 1 of 2023) integrating two-tier spatial cleaning, schema-validated *Hierarchical Semantic Chunking* (Tri-Block), dual BM25 and "
        "IndoBERT-FAISS *IndexFlatL2* indexing, calibrated *Weighted RRF* with a *Lexical Primacy Guardrail*, and a post-generation *Strict "
        "Grounding Guardrail*. Document ingestion extracted all 624 statutory articles across 345 JDIH pages with 0.00% header or footer noise "
        "leakage, while Tri-Block segmentation generated 643 Pydantic-validated chunks with 0.00% verse truncation. Feature extraction built an "
        "un-stemmed BM25 index in 0.11 s retaining discriminative terms (`gaib` = 6.0599) and unit-normalized 768-dimensional IndoBERT vectors in "
        "FAISS. Across 50 Golden Dataset queries, Tri-Block paired with calibrated *Weighted RRF* (*w*_{BM25} = 2.0, *w*_{Dense} = 0.3, *k* = 60) "
        "attained 60.00% `Hit@1`, 80.00% `Hit@3`, 88.00% `Hit@5`, and 0.7057 `MRR` at 43.14 ms latency—consistently surpassing all fixed-size "
        "windows (plateauing at 78.00% `Hit@5`), Pure Dense (34.00%), and 1:1 Hybrid RRF (66.00%). Candidate threshold analysis confirmed Top-5 "
        "truncation as the optimal cut-off pruning 54.63% noise with zero empty retrievals, while generation achieved 94.80% *Answer Relevance*, "
        "83.10% mean *Faithfulness* (85.00% median), 93.57% *Citation Accuracy* with 100% ungrounded-citation detection, 28/28 passing unit tests, "
        "and legal expert validation across all 76 test scenarios."
    )
    add_body_paragraph(doc, track("conclusion", concl_p1))

    concl_p2 = (
        "While demonstrating strong resilience on formal statutory phrasing (100% in Scenario A) and 4 out of 5 everyday legal misconception tests "
        "(80.00% Rank 1 in Scenario B), this work exhibits clear boundaries: knowledge indexing is scoped exclusively to a single statute (Law No. 1 "
        "of 2023), and retrieval accuracy declines when colloquial expressions diverge sharply from codified legal nomenclature—exemplified by armed "
        "mugger necessary self-defense (`Pasal 34` and `Pasal 43`) and black-magic slang (`Pasal 252`). Future research should integrate a "
        "domain-specific *legal query expansion* layer mapping lay idioms to statutory terminology, conduct *contrastive fine-tuning* of Indonesian "
        "legal encoders paired with lightweight cross-encoder reranking, and expand the indexed corpus toward multi-statute *cross-regulation RAG* "
        "encompassing KUHAP, the Electronic Information and Transactions (ITE) Law, and the Anti-Corruption Law."
    )
    add_body_paragraph(doc, track("conclusion", concl_p2))

    # =========================================================================
    # ACKNOWLEDGMENT & REFERENCES (TNR 9 PT, IEEE)
    # =========================================================================
    add_section_heading(doc, "ACKNOWLEDGMENT")
    add_body_paragraph(
        doc,
        "The authors gratefully acknowledge the Informatics Study Program, Faculty of Industrial Technology, Institut Teknologi Nasional (Itenas) "
        "Bandung for supporting undergraduate thesis research facilities, and extend sincere appreciation to **Kristianus Jimy Pratama, S.H., M.H.** "
        "(Sarjana Hukum, Universitas Sriwijaya and Magister Hukum, Universitas Gadjah Mada; Legal & Regulatory PT Bank Mandiri) for thoroughly "
        "reviewing and validating the Indonesian Criminal Code *ground truth* dataset and 26 additional test scenarios used in this study.",
    )

    add_section_heading(doc, "REFERENCES", align_center=False, before_pt=6.0)
    for idx, ref in enumerate(REFERENCES_IEEE_EN, start=1):
        p_ref = doc.add_paragraph()
        p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p_ref.paragraph_format
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.65)
        pf.first_line_indent = Cm(-0.65)
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        add_run(p_ref, f"[{idx}]\t", size_pt=9.0)
        add_rich_runs(p_ref, ref, size_pt=9.0)

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))

    for key, texts in section_texts.items():
        word_counts[key] = sum(count_words(t) for t in texts)

    unique_cited = sorted(set(cited_numbers))
    missing_from_text = [i for i in range(1, len(REFERENCES_IEEE_EN) + 1) if i not in unique_cited]
    out_of_range = [i for i in unique_cited if i < 1 or i > len(REFERENCES_IEEE_EN)]

    all_rendered_texts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                all_rendered_texts.append(cell.text)
    markup_leaks = [
        t[:80]
        for t in all_rendered_texts
        if ("`" in t or " *" in t or "* " in t or "**" in t or ("*," in t and "1,*" not in t))
    ]
    raw_flag_pat = re.compile(
        r"is_complete|missing_articles|has_penjelasan|header_footer_noise_rate|extra\s*=|FRESIDEN|l2l Hukum|"
        r"bm25_index\.pkl|faiss_index_kuhp|kuhp_pasal_|kuhp_konsiderans|A_459|B_01_NOODWEER|"
        r"STRICTLY_GROUNDED|WARNING_UNGROUNDED|RagasGroqJudge|LegalResponseFormatter|app\.py|scripts/",
        re.I,
    )
    raw_flag_leaks = [t[:80] for t in all_rendered_texts if raw_flag_pat.search(t)]

    return {
        "output_docx": str(output_docx),
        "title_text": title_text,
        "word_counts": word_counts,
        "unique_cited_count": len(unique_cited),
        "missing_from_text": missing_from_text,
        "out_of_range_citations": out_of_range,
        "markup_leaks": markup_leaks,
        "raw_flag_leaks": raw_flag_leaks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate English MIB 2023 Journal Manuscript DOCX")
    parser.add_argument("--out", default=str(OUTPUT_EN_DOCX), help="Target DOCX output path")
    args = parser.parse_args()

    out_path = Path(args.out).resolve()
    report = build_article_en(out_path)
    n_pages = convert_to_pdf_and_count_pages(out_path)

    wc = report["word_counts"]
    print("=" * 78)
    print("ENGLISH MIB (SINTA 3) AUTOMATED MANUSCRIPT COMPLIANCE AUDIT")
    print("=" * 78)
    print(f"Output File : {report['output_docx']}")
    print(f"Title ({wc['title']} words): {report['title_text']}")
    print("-" * 78)
    checks = [
        ("Title", wc["title"], "<= 14 words", wc["title"] <= 14 and "design" not in report["title_text"].lower()),
        ("Abstract (EN)", wc["abstract_en"], "170-230 words", 170 <= wc["abstract_en"] <= 230),
        ("1. INTRODUCTION", wc["introduction"], "min. 700 words", wc["introduction"] >= 700),
        ("2. METHODOLOGY", wc["methodology"], "min. 500 words", wc["methodology"] >= 500),
        ("3. RESULT & DISCUSSION", wc["results"], "min. 1,800 words", wc["results"] >= 1800),
        ("4. CONCLUSION", wc["conclusion"], "min. 200 words", wc["conclusion"] >= 200),
        ("IEEE References", len(REFERENCES_IEEE_EN), "min. 20 refs", len(REFERENCES_IEEE_EN) >= 20),
    ]
    for label, val, req, ok in checks:
        status = "PASS" if ok else "ADJUST"
        print(f"  {label:<24}: {val:>5} | Req: {req:<16} | [{status}]")
    print("-" * 78)
    body_total = wc["introduction"] + wc["methodology"] + wc["results"] + wc["conclusion"]
    print(f"  Total Body Words (Sec 1-4): {body_total} words")
    print(f"  Unique Citations Used     : {report['unique_cited_count']} / {len(REFERENCES_IEEE_EN)} (Missing: {report['missing_from_text']})")
    print(f"  Raw Markup Leaks          : {len(report['markup_leaks'])} {report['markup_leaks'][:2] if report['markup_leaks'] else ''}")
    print(f"  Raw Code Flag Leaks (R3)  : {len(report['raw_flag_leaks'])} {report['raw_flag_leaks'][:2] if report['raw_flag_leaks'] else ''}")
    if n_pages is not None:
        pg_ok = "PASS" if 10 <= n_pages <= 13 else "CHECK"
        print(f"  Estimated PDF Pages       : {n_pages} pages (Target: 11-13 pages, max 13) [{pg_ok}]")
    print("=" * 78)

    all_ok = (
        all(ok for _, _, _, ok in checks)
        and not report["missing_from_text"]
        and not report["out_of_range_citations"]
        and not report["markup_leaks"]
        and not report["raw_flag_leaks"]
    )
    if not all_ok or (n_pages is not None and not (10 <= n_pages <= 13)):
        sys.exit(1)


if __name__ == "__main__":
    main()
