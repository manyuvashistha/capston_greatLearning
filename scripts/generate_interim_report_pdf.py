#!/usr/bin/env python3
"""Generate interim business report PDF (mirrors notebook narrative; run after notebook or standalone)."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

OUT = Path(__file__).resolve().parent.parent / "reports" / "Interim_Report_HR_RAG.pdf"


class ReportPDF(FPDF):
    def __init__(self) -> None:
        super().__init__()
        self.set_margins(18, 18, 18)
        self.set_auto_page_break(auto=True, margin=18)

    def header(self) -> None:
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, "Interim Report: NLP & RAG for Flykite Airlines HR Policies", new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(2)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Helvetica", "I", 9)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def section(self, title: str) -> None:
        self.ln(4)
        self.set_font("Helvetica", "B", 12)
        self.set_x(self.l_margin)
        w = self.w - self.l_margin - self.r_margin
        self.multi_cell(w, 7, title)
        self.set_font("Helvetica", "", 10)

    def body(self, text: str) -> None:
        self.set_x(self.l_margin)
        w = self.w - self.l_margin - self.r_margin
        self.multi_cell(w, 5, text)


def build() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pdf = ReportPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 14)
    pdf.set_x(pdf.l_margin)
    tw = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.multi_cell(tw, 8, "Flykite Airlines HR Policy Assistant (Prototype Path)")
    pdf.set_font("Helvetica", "", 10)
    pdf.body(
        "Executive summary. Organizations rely on long static HR handbooks; employees "
        "cannot find answers quickly and HR answers repeat questions. This interim "
        "work demonstrates: (1) baseline LLM answers, (2) improved prompting, and "
        "(3) retrieval-oriented data preparation (chunking, embeddings, vector store, "
        "similarity retriever with k=4) over the official PDF handbook. Full RAG answer "
        "generation and hyperparameter tuning are out of scope for the interim rubric."
    )

    pdf.section("1. Business context and objective")
    pdf.body(
        "Objective: show how NLP and (next) RAG can help staff query policies with "
        "clear, attributable guidance. Dataset: Flykite Airlines Human Resources Policy "
        "Handbook (PDF). Evaluation questions: (A) effects on benefits if probation is "
        "extended; (B) family demise / last rites - how to inform office and leave; "
        "(C) suspected harassment involving a colleague - what to do."
    )

    pdf.section("2. Question answering using an LLM (rubric 1)")
    pdf.body(
        "Approach: Hugging Face Transformers with google/flan-t5-base; beam search; "
        "function generate_response(prompt, max_new_tokens, num_beams, length_penalty, "
        "no_repeat_ngram_size). The notebook runs this on all three questions."
    )
    pdf.body(
        "Groundedness / relevance (expected): Without the handbook in context, the LLM "
        "is often not grounded in Flykite-specific rules (e.g. exact benefit exclusions "
        "during probation extension, bereavement days and notification windows, "
        "helpline and email for ethics reports). Relevance may be moderate because "
        "the model stays on-topic for HR, but facts can be generic or incorrect."
    )

    pdf.section("3. LLM + prompt engineering (rubric 2)")
    pdf.body(
        "Approach: role prompt (HR assistant for Flykite), scope hints (probation, "
        "leave, harassment), short structured answer, explicit uncertainty instruction. "
        "Same generate_response; tuned decoding slightly (more beams, length penalty)."
    )
    pdf.body(
        "Evaluation: Prompting usually improves focus and tone versus a one-line user "
        "question, but does not guarantee policy fidelity. Specific channels, numbers, "
        "and timelines from the PDF still require retrieval."
    )

    pdf.section("4. Data preparation for RAG (rubric 3)")
    pdf.body(
        "Load PDF via LangChain PyPDFLoader. Split with RecursiveCharacterTextSplitter "
        "(chunk_size=900, chunk_overlap=180, hierarchical separators). Embeddings: "
        "sentence-transformers/all-MiniLM-L6-v2. Vector DB: Chroma with persist "
        "directory chroma_hr_handbook. Retriever: similarity search with k=4. Notebook "
        "prints top chunks per question to validate that probation/benefits, special "
        "leave/bereavement, and anti-harassment sections surface."
    )

    pdf.section("5. Key handbook facts (ground-truth checks)")
    pdf.body(
        "- Probation (including extension): no annual leave encashment, no internal "
        "transfers, no performance bonuses; seniority accrues after successful completion. "
        "Extension at most once, up to 90 extra days with approved PIP (HR Director)."
    )
    pdf.body(
        "- Bereavement: up to 5 consecutive working days for defined family; "
        "documentation required. Sudden emergency: verbal within 6 hours, written/email "
        "within 24 hours. On probation: special leave for bereavement/emergency family "
        "care capped at 2 consecutive working days; Supervisor and HR Manager sign-off."
    )
    pdf.body(
        "- Harassment: report within 15 calendar days. Channels: Confidential HR "
        "Helpline +91-8000-456-789 (Mon-Sat 9-8 IST), hr.ethics@flykiteair.com, "
        "anonymous drop-boxes. Preliminary HR review within 3 working days; formal "
        "investigation starts within 7 working days. Retaliation is prohibited."
    )

    pdf.section("6. Business report quality (interim checklist)")
    pdf.body(
        "Problem, objective, method, limitations (interim vs final rubric), and "
        "next steps (RAG generation, citations, hyperparameter study, recommendations) "
        "are documented in the companion Jupyter notebook notebooks/interim_report_HR_RAG.ipynb."
    )

    pdf.output(str(OUT))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
