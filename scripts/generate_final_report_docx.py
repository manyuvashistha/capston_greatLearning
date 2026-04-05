#!/usr/bin/env python3
"""Generate Final Report Word document aligned with course rubric."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = Path(__file__).resolve().parent.parent / "reports" / "Final_Report_HR_RAG.docx"


def add_title(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(18)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()


def add_h(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(text, level=level)


def add_p(doc: Document, text: str) -> None:
    doc.add_paragraph(text)


def add_bullets(doc: Document, items: list[str]) -> None:
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def build() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()

    add_title(doc, "Final Report: NLP & RAG for Flykite Airlines HR Policy Assistant")
    add_p(
        doc,
        "This document summarizes the capstone work: answering employee HR policy questions using "
        "a local LLM (Flan-T5-base), prompt engineering, retrieval-augmented generation (RAG) over "
        "the official handbook PDF, and systematic RAG hyperparameter comparisons. The companion "
        "notebook implements all sections: notebooks/final_report_HR_RAG.ipynb.",
    )

    add_h(doc, "Business context and objective", 1)
    add_p(
        doc,
        "Organizations maintain complex HR policies in long PDF handbooks. Employees struggle to "
        "find accurate answers; HR faces repetitive queries. The objective is to prototype NLP/RAG "
        "so answers are grounded in Flykite Airlines policy text and support citations (page/excerpt).",
    )
    add_bullets(
        doc,
        [
            "Q1: Effects on benefits if probation is extended?",
            "Q2: Family demise / last rites — how to inform the office and leave?",
            "Q3: Suspected harassment involving a colleague — what to do?",
        ],
    )

    add_h(doc, "1. Question answering using an LLM", 1)
    add_p(
        doc,
        "Approach: Hugging Face Transformers loads google/flan-t5-base. A generate_response function "
        "controls max_new_tokens, num_beams, length_penalty, and no_repeat_ngram_size. The three "
        "questions are answered without handbook text in the prompt.",
    )
    add_p(
        doc,
        "Evaluation: Groundedness is low because the model cannot see Flykite-specific clauses. "
        "Relevance is moderate (generic HR tone) but facts may be wrong or incomplete.",
    )

    add_h(doc, "2. Question answering using LLM and prompt engineering", 1)
    add_p(
        doc,
        "Approach: A structured system-style prompt scopes the assistant to Flykite themes "
        "(probation, benefits, special leave, harassment) and asks for concise answers with an "
        "HR confirmation disclaimer when uncertain.",
    )
    add_p(
        doc,
        "Evaluation: Focus and relevance improve versus a bare question. Groundedness remains "
        "limited without retrieval; exact numbers, channels, and timelines are not guaranteed.",
    )

    add_h(doc, "3. Data preparation for RAG", 1)
    add_bullets(
        doc,
        [
            "Load PDF: LangChain PyPDFLoader.",
            "Split: RecursiveCharacterTextSplitter with chunk_size, chunk_overlap, hierarchical separators.",
            "Embeddings: sentence-transformers/all-MiniLM-L6-v2.",
            "Vector store: FAISS (in-memory indexes for experiments).",
            "Retriever: similarity search with k (and MMR variants in tuning with fetch_k, lambda_mult).",
            "Smoke test: retrieve top chunks for each evaluation question and verify section alignment.",
        ],
    )

    add_h(doc, "4. Question answering using RAG", 1)
    add_p(
        doc,
        "Approach: Retrieve k chunks, format excerpts with page metadata, and prompt the LLM to answer "
        "only from context and list source pages. This raises groundedness when retrieval hits the "
        "correct handbook sections (probation benefits, special leave, anti-harassment policy).",
    )
    add_p(
        doc,
        "Evaluation: Groundedness and relevance are strongest in this stage relative to Sections 1–2. "
        "Residual risks: encoder input length limits, small model paraphrase errors, and retrieval misses.",
    )

    add_h(doc, "5. RAG hyperparameter tuning (at least five combinations)", 1)
    add_p(
        doc,
        "The notebook defines six configurations varying chunk size, overlap, k, and similarity vs MMR:",
    )
    add_bullets(
        doc,
        [
            "C1: smaller chunks, k=3, similarity.",
            "C2: baseline chunk/overlap, k=4, similarity.",
            "C3: larger chunks, k=5, similarity.",
            "C4: higher k for recall, similarity.",
            "C5: MMR balanced (fetch_k, lambda_mult).",
            "C6: MMR with smaller chunks and higher fetch_k.",
        ],
    )
    add_p(
        doc,
        "For each configuration, the notebook rebuilds the index, answers all three questions, and "
        "reports a simple keyword-overlap proxy plus qualitative notes. Human review remains the "
        "gold standard for compliance use.",
    )

    add_h(doc, "6. Actionable insights and recommendations", 1)
    add_bullets(
        doc,
        [
            "Prefer RAG over raw LLM for policy Q&A; display retrieved excerpts and page references in the product.",
            "Refresh embeddings when HR updates the handbook; version the PDF.",
            "Add HR feedback loops (helpful/not helpful) tied to retrieval logs.",
            "Escalate sensitive matters (harassment) with explicit reporting channels from policy text.",
            "Plan for a longer-context generator or API model while keeping the same retrieval pipeline.",
        ],
    )

    add_h(doc, "7. Business report quality", 1)
    add_p(
        doc,
        "This report and the notebook include context, objectives, methodology, evaluations, limitations, "
        "and recommendations. Limitations noted in the notebook include Flan-T5 input truncation, "
        "CPU latency for multiple indexes, and the simplicity of automated scoring.",
    )

    doc.save(str(OUT))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
