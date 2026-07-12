#!/usr/bin/env python3
"""
Generate the formal business-report Word document:
- Numbered pages (footer)
- Main body: narrative, methodology blurbs, tables/figures with numbers & titles
- Appendix: raw notebook code, extended logs/samples, diagnostics
- Figures: matplotlib workflow + bar chart (saved under reports/assets/)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "notebooks" / "final_report_HR_RAG.ipynb"
HTML_NOTEBOOK = ROOT / "notebooks" / "final_report_HR_RAG.html"
HTML_REPORTS_FALLBACK = ROOT / "reports" / "final_report_HR_RAG.html"
ASSETS = ROOT / "reports" / "assets"
OUT = ROOT / "reports" / "Flykite_HR_Policy_Business_Report.docx"

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))
try:
    from html_report_parser import load_notebook_html
except ImportError:
    load_notebook_html = None  # type: ignore[misc, assignment]

# ---------------------------------------------------------------------------
# Word helpers
# ---------------------------------------------------------------------------


def set_footer_page_number(section) -> None:
    """Insert centered 'Page {PAGE}' field in section footer."""
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.clear()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Page ")
    run.font.size = Pt(9)
    run = p.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    r = run._r
    r.append(fld_char_begin)
    r.append(instr)
    r.append(fld_char_end)


def set_document_defaults(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    for section in doc.sections:
        section.footer_distance = Pt(36)
        set_footer_page_number(section)


def add_title_block(doc: Document, *, primary_html: str | None = None) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Business Report")
    r.bold = True
    r.font.size = Pt(22)
    r.font.color.rgb = RGBColor(0x1A, 0x52, 0x76)
    doc.add_paragraph()
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run(
        "Intelligent HR Policy Access for Flykite Airlines\n"
        "Natural Language Processing, Retrieval-Augmented Generation, and Operational Implications"
    )
    r2.font.size = Pt(14)
    doc.add_paragraph()
    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.add_run("Companion technical artifact: ").bold = True
    p3.add_run(str(NOTEBOOK.relative_to(ROOT)))
    p3.add_run("  |  Executed HTML (primary source for this report): ").bold = True
    rel_html = primary_html or str(HTML_NOTEBOOK.relative_to(ROOT))
    p3.add_run(rel_html)
    doc.add_paragraph()


def add_h(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(text, level=level)


def add_p(doc: Document, text: str, *, bold: bool = False) -> None:
    p = doc.add_paragraph()
    r = p.add_run(text)
    if bold:
        r.bold = True


def add_bullets(doc: Document, items: list[str]) -> None:
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


class Caption:
    def __init__(self) -> None:
        self.table_n = 0
        self.figure_n = 0

    def table(self, doc: Document, title: str) -> None:
        self.table_n += 1
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(f"Table {self.table_n}. {title}")
        r.italic = True
        r.bold = True

    def figure(self, doc: Document, title: str) -> None:
        self.figure_n += 1
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(f"Figure {self.figure_n}. {title}")
        r.italic = True
        r.bold = True


def add_table_grid(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
    for ri, row in enumerate(rows):
        cells = t.rows[ri + 1].cells
        for ci, val in enumerate(row):
            cells[ci].text = val


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------


def build_figure_workflow_system(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.5, 2.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.8)
    ax.axis("off")

    def box(x, y, w, h, label, color="#E8F4FC"):
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.04",
                facecolor=color,
                edgecolor="#1a5276",
                linewidth=1.4,
            )
        )
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=9, fontweight="bold")

    def arrow(x1, y1, x2, y2):
        ax.add_patch(
            FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                arrowstyle="-|>",
                mutation_scale=12,
                linewidth=1.2,
                color="#2c3e50",
            )
        )

    box(0.15, 1.0, 1.35, 0.75, "Employee\nquestion", "#FFF3E0")
    arrow(1.55, 1.375, 1.95, 1.375)
    box(2.0, 1.0, 1.45, 0.75, "HR handbook\n(PDF)", "#E8F4FC")
    arrow(3.5, 1.375, 3.9, 1.375)
    box(3.95, 1.0, 1.35, 0.75, "Chunk &\nembed", "#E8F8F0")
    arrow(5.35, 1.375, 5.75, 1.375)
    box(5.8, 1.0, 1.25, 0.75, "Vector\nindex", "#F4E8FC")
    arrow(7.1, 1.375, 7.45, 1.375)
    box(7.5, 1.0, 1.35, 0.75, "LLM +\ncontext", "#FFE8E8")
    arrow(8.9, 1.375, 9.35, 1.375)
    box(9.4, 1.0, 0.55, 0.75, "Answer\n+ sources", "#ECECEC")
    ax.text(
        5.0,
        2.35,
        "High-level intelligent HR policy workflow (RAG path)",
        ha="center",
        fontsize=11,
        fontweight="bold",
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_figure_rag_detail(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.5, 3.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.2)
    ax.axis("off")
    steps = [
        (0.2, 1.2, "1. Query\nembedding"),
        (1.85, 1.2, "2. Similarity /\nMMR retrieve"),
        (3.55, 1.2, "3. Top-k\nexcerpts"),
        (5.15, 1.2, "4. Prompt:\ncontext + rules"),
        (6.85, 1.2, "5. Flan-T5\nbeam decode"),
        (8.45, 1.2, "6. Answer +\npage cites"),
    ]
    for i, (sx, sy, lab) in enumerate(steps):
        ax.add_patch(
            FancyBboxPatch(
                (sx, sy),
                1.45,
                0.85,
                boxstyle="round,pad=0.03",
                facecolor="#EBF5FB" if i % 2 == 0 else "#E9F7EF",
                edgecolor="#1a5276",
                linewidth=1.2,
            )
        )
        ax.text(sx + 0.725, sy + 0.425, lab, ha="center", va="center", fontsize=8.5, fontweight="bold")
        if i < len(steps) - 1:
            ax.add_patch(
                FancyArrowPatch(
                    (sx + 1.5, sy + 0.425),
                    (steps[i + 1][0] - 0.05, sy + 0.425),
                    arrowstyle="-|>",
                    mutation_scale=10,
                    color="#34495e",
                )
            )
    ax.text(5.0, 2.65, "RAG inference pipeline (operational view)", ha="center", fontsize=11, fontweight="bold")
    ax.text(
        5.0,
        0.45,
        "Axes: sequential processing stages (not a time scale).",
        ha="center",
        fontsize=9,
        style="italic",
        color="#555555",
    )
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_figure_config_scores(
    path: Path,
    *,
    labels: list[str],
    scores: list[float],
    title_line2: str,
) -> None:
    """Bar chart of mean keyword proxy by RAG configuration (from HTML execution or placeholders)."""
    ymax = max(0.15, max(scores) * 1.35) if scores else 0.65
    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    colors = ["#5DADE2", "#48C9B0", "#52BE80", "#F4D03F", "#EB984E", "#AF7AC5"]
    n = min(len(labels), len(scores), len(colors))
    labels, scores = labels[:n], scores[:n]
    colors = colors[:n]
    bars = ax.bar(labels, scores, color=colors, edgecolor="#2c3e50", linewidth=0.8)
    ax.set_ylabel("Mean keyword theme-coverage score", fontsize=10, fontweight="bold")
    ax.set_xlabel("RAG configuration (see Table 4)", fontsize=10, fontweight="bold")
    ax.set_title("RAG hyperparameter comparison\n" + title_line2, fontsize=10)
    ax.set_ylim(0, ymax)
    for b, s in zip(bars, scores):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01 * ymax, f"{s:.3f}", ha="center", fontsize=8)
    ax.grid(axis="y", alpha=0.35)
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Notebook extraction
# ---------------------------------------------------------------------------


def load_notebook_code_cells(nb_path: Path) -> list[tuple[int, str]]:
    data = json.loads(nb_path.read_text(encoding="utf-8"))
    out: list[tuple[int, str]] = []
    for i, cell in enumerate(data.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        src = cell.get("source", [])
        text = src if isinstance(src, str) else "".join(src)
        out.append((i, text.strip()))
    return out


def truncate_cell(text: str, limit: int = 2800) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n\n[... truncated for appendix length; see full cell in repository notebook ...]"


def add_mono_excerpt(doc: Document, text: str, *, limit: int = 2200, size_pt: int = 8) -> None:
    if not text.strip():
        return
    body = text.strip() if len(text) <= limit else text.strip()[:limit] + "\n[… truncated; see Appendix D and HTML …]"
    p = doc.add_paragraph()
    r = p.add_run(body)
    r.font.name = "Courier New"
    r.font.size = Pt(size_pt)


# ---------------------------------------------------------------------------
# Main document
# ---------------------------------------------------------------------------


def build() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    fig1 = ASSETS / "fig1_workflow_system.png"
    fig2 = ASSETS / "fig2_rag_pipeline.png"
    fig3 = ASSETS / "fig3_config_scores.png"
    build_figure_workflow_system(fig1)
    build_figure_rag_detail(fig2)

    parsed: dict | None = None
    html_rel = str(HTML_NOTEBOOK.relative_to(ROOT))
    if load_notebook_html is not None:
        try:
            parsed = load_notebook_html(HTML_NOTEBOOK, root=ROOT)
        except Exception:
            parsed = None
    if parsed:
        html_rel = str(Path(parsed["html_path"]).relative_to(ROOT))

    out_base = out_pe = out_rag = tuning_blob = ""
    cfg_scores: list[dict] = []
    if parsed:
        o = parsed.get("outputs") or {}
        out_base = o.get("baseline_llm") or ""
        out_pe = o.get("prompt_engineered") or ""
        out_rag = o.get("rag_default") or ""
        tuning_blob = o.get("tuning_combined") or ""
        cfg_scores = list(parsed.get("config_scores") or [])

    if cfg_scores:
        labels = []
        scores = []
        for c in cfg_scores:
            m = re.match(r"(C\d+)", c["name"])
            labels.append(m.group(1) if m else c["name"][:10])
            scores.append(float(c["score"]))
        chart_title2 = "Values parsed from notebooks/final_report_HR_RAG.html (executed run)."
    else:
        labels = ["C1", "C2", "C3", "C4", "C5", "C6"]
        scores = [0.44, 0.52, 0.54, 0.49, 0.53, 0.50]
        chart_title2 = (
            "Illustrative pattern (install beautifulsoup4 and place executed HTML at "
            "notebooks/final_report_HR_RAG.html to pull live metrics)."
        )
    build_figure_config_scores(fig3, labels=labels, scores=scores, title_line2=chart_title2)

    doc = Document()
    set_document_defaults(doc)
    cap = Caption()

    add_title_block(doc, primary_html=html_rel)
    doc.add_page_break()

    add_h(doc, "Executive summary", 1)
    add_p(
        doc,
        "Flykite Airlines, like many operators, centralizes HR rules in a dense handbook. Employees lose "
        "productive time searching for answers; HR teams absorb repetitive clarifications. This report "
        "interprets a completed technical experiment that compares a baseline generative model, prompt "
        "engineering, and retrieval-augmented generation (RAG) with systematic hyperparameter exploration. "
        "The business conclusion is unequivocal: policy-grade answers require retrieval and citation discipline; "
        "generative fluency alone is insufficient for trust and auditability.",
    )
    add_p(
        doc,
        "Three realistic employee scenarios—probation extension and benefits, bereavement leave and notifications, "
        "and suspected harassment reporting—anchor the evaluation. The main body synthesizes methodology, "
        "observed behavior, evaluation tables, workflow visuals, and prioritized recommendations. Raw code, "
        "extended logs, and full-length outputs are relegated to the Appendix, with a pointer to the executed "
        "HTML notebook export for complete traces.",
    )
    if cfg_scores:
        sc_vals = [c["score"] for c in cfg_scores]
        best = max(cfg_scores, key=lambda x: x["score"])
        worst = min(cfg_scores, key=lambda x: x["score"])
        add_p(
            doc,
            f"Evidence bridge: this report ingests the executed HTML export ({html_rel}). Parsed tuning summaries "
            f"show mean keyword theme-coverage proxies between {min(sc_vals):.3f} and {max(sc_vals):.3f} across "
            f"six configurations (highest in this run: {best['name']}; lowest: {worst['name']}). The proxy is only "
            f"a screening aid—human HR rubrics remain authoritative (Section 2 and Appendix E).",
        )

    add_h(doc, "Contents", 1)
    add_bullets(
        doc,
        [
            "Executive summary",
            "Business problem and objectives",
            "Evidence base and evaluation design",
            "Technical results (with methodology notes)",
            "Synthesis, business implications, and recommendations",
            "Conclusions and next steps",
            "Appendix A–E (code, logs, samples, diagnostics)",
        ],
    )
    doc.add_page_break()

    add_h(doc, "1. Business problem and objectives", 1)
    add_p(
        doc,
        "Policy complexity has outpaced static PDF distribution. The resulting friction shows up as delayed "
        "decisions, inconsistent frontline behavior, and elevated compliance exposure. The objective of the "
        "underlying project is to demonstrate how NLP and RAG can return concise, context-aware answers while "
        "anchoring each response to official source text.",
    )
    add_h(doc, "1.1 Evaluation scenarios", 2)
    add_bullets(
        doc,
        [
            "Probation extension: what happens to benefits and related entitlements?",
            "Family bereavement: how to notify the office and whether leave is granted?",
            "Suspected harassment toward a colleague: what immediate steps should an employee take?",
        ],
    )

    add_h(doc, "2. Evidence base and evaluation design", 1)
    add_p(
        doc,
        "The authoritative source is the Flykite Airlines HR policy handbook (PDF). The companion notebook "
        "implements loading, chunking, dense embeddings (MiniLM), FAISS indexing, retrieval variants (similarity "
        "and MMR), and a local sequence-to-sequence model (Flan-T5-base) for decoding. Evaluation blends "
        "qualitative rubrics (groundedness, relevance) with a lightweight quantitative keyword theme-coverage "
        "proxy for comparing RAG configurations—useful for screening, not a substitute for legal or HR sign-off.",
    )

    add_h(doc, "3. Technical results", 1)

    add_h(doc, "3.1 Baseline large language model", 2)
    add_h(doc, "Methodology (summary)", 3)
    add_p(
        doc,
        "The baseline supplies only the user question to Flan-T5 with default beam search parameters. No "
        "handbook text is injected. This isolates the model's prior knowledge and generic HR language patterns.",
    )
    cap.table(
        doc,
        "Qualitative evaluation — baseline LLM (no retrieval)",
    )
    add_table_grid(
        doc,
        ["Criterion", "Rating", "Business interpretation"],
        [
            [
                "Groundedness",
                "Low",
                "Answers may omit Flykite-specific exclusions (e.g., probation benefit rules) or invent plausible but wrong detail.",
            ],
            [
                "Relevance",
                "Moderate",
                "Tone is often HR-plausible, but the employee may still act on incomplete guidance.",
            ],
            [
                "Auditability",
                "Poor",
                "No document, page, or clause reference—unsuitable for disciplinary or compliance evidence.",
            ],
        ],
    )
    add_p(
        doc,
        "Representative baseline behavior (abbreviated): the model may speak generally about probation or "
        "bereavement without citing Flykite caps, notification windows, or helpline numbers. Full raw strings "
        "appear in Appendix D and in the HTML export.",
        bold=False,
    )
    if out_base:
        add_h(doc, "Observed execution excerpt — baseline LLM (from HTML)", 3)
        add_mono_excerpt(doc, out_base, limit=2000)

    add_h(doc, "3.2 Prompt engineering", 2)
    add_h(doc, "Methodology (summary)", 3)
    add_p(
        doc,
        "A structured system prompt scopes the assistant to Flykite themes (probation, special leave, harassment), "
        "requests concise answers, and instructs the model to defer to HR when uncertain. Decoding uses slightly "
        "higher beam width and length penalty versus baseline.",
    )
    cap.table(doc, "Qualitative evaluation — engineered prompts (still no retrieval)")
    add_table_grid(
        doc,
        ["Criterion", "Rating", "Business interpretation"],
        [
            ["Groundedness", "Low to medium", "Framing reduces drift but does not inject authoritative clauses."],
            ["Relevance", "Improved", "Answers track the three policy domains more consistently."],
            ["Auditability", "Poor", "Still no verifiable excerpt from the signed handbook."],
        ],
    )
    if out_pe:
        add_h(doc, "Observed execution excerpt — prompt-engineered LLM (from HTML)", 3)
        add_mono_excerpt(doc, out_pe, limit=2000)

    add_h(doc, "3.3 Data preparation for RAG", 2)
    add_h(doc, "Methodology (summary)", 3)
    add_p(
        doc,
        "Documents are split with RecursiveCharacterTextSplitter using explicit chunk size, overlap, and "
        "hierarchical separators to preserve section boundaries where possible. Embeddings use sentence-transformers "
        "all-MiniLM-L6-v2; FAISS holds ephemeral indexes rebuilt per configuration during tuning.",
    )
    cap.figure(doc, "End-to-end workflow from employee question to grounded answer (conceptual).")
    doc.add_picture(str(fig1), width=Inches(6.3))
    cap.figure(doc, "RAG inference stages (embedding, retrieval, prompting, decoding, citations).")
    doc.add_picture(str(fig2), width=Inches(6.3))
    add_p(
        doc,
        "Business reading: Figure 1 situates the assistant in operations; Figure 2 clarifies where retrieval "
        "quality gates compliance—weak retrieval cannot be compensated by stronger decoding alone.",
    )

    add_h(doc, "3.4 Retrieval-augmented answers", 2)
    add_h(doc, "Methodology (summary)", 3)
    add_p(
        doc,
        "Top-k chunks are concatenated with page indices visible to the model. The prompt forbids fabricating "
        "policy beyond provided excerpts and asks for an explicit 'Sources' line. This is the configuration most "
        "aligned with responsible employee self-service.",
    )
    cap.table(doc, "Qualitative evaluation — default RAG (chunk 900 / overlap 180 / k=4 / similarity)")
    add_table_grid(
        doc,
        ["Criterion", "Rating", "Business interpretation"],
        [
            [
                "Groundedness",
                "High (conditional)",
                "Strong when retrieved excerpts contain the governing clause; weak if the query is ambiguous or peak-season exceptions apply.",
            ],
            [
                "Relevance",
                "Strong",
                "Direct alignment to employee intent when retrieval hits Special Leave, Probation, or Anti-Harassment sections.",
            ],
            [
                "Auditability",
                "Strong",
                "Excerpts plus page pointers enable HR review and continuous improvement of the index.",
            ],
        ],
    )
    if out_rag:
        add_h(doc, "Observed execution excerpt — default RAG answers (from HTML)", 3)
        add_mono_excerpt(doc, out_rag, limit=2800)
    else:
        add_p(
            doc,
            "Illustrative RAG-style answer (compressed): During probation, including an approved extension, the "
            "handbook withholds annual leave encashment, internal transfers, and performance bonuses; seniority "
            "accrual begins after successful completion. For bereavement, notify verbally within six hours for sudden "
            "emergencies and follow with written or email notification within twenty-four hours; entitlement and "
            "probation caps depend on relationship and approval per Special Leave. For harassment concerns, use the "
            "confidential helpline, secure ethics mailbox, or approved anonymous channels within fifteen calendar days "
            "of discovery—see retrieved pages in the notebook output for exact wording.",
        )

    add_h(doc, "3.5 Hyperparameter tuning and model experimentation", 2)
    add_h(doc, "Methodology (summary)", 3)
    add_p(
        doc,
        "Six configurations vary chunk granularity, overlap, k, and similarity versus maximal marginal relevance "
        "(MMR) with alternative fetch_k and lambda_mult settings. Each configuration rebuilds the FAISS index, "
        "re-runs all three questions, and records a mean keyword theme-coverage proxy across questions. The proxy "
        "flags whether expected policy themes appear in the generated answer—it does not certify legal correctness.",
    )
    cap.table(doc, "RAG hyperparameter configurations (six experiments)")
    add_table_grid(
        doc,
        ["ID", "Chunk", "Overlap", "k", "Retriever mode", "Notes"],
        [
            ["C1", "520", "90", "3", "Similarity", "Tighter chunks; faster index; may fragment long clauses."],
            ["C2", "900", "180", "4", "Similarity", "Default balance used for Section 3.4."],
            ["C3", "1300", "240", "5", "Similarity", "Larger context windows; watch encoder truncation."],
            ["C4", "900", "180", "7", "Similarity", "Higher recall; more noise risk in the prompt."],
            ["C5", "900", "180", "4", "MMR", "fetch_k=18, lambda_mult=0.55 for diversity."],
            ["C6", "700", "140", "5", "MMR", "fetch_k=24, lambda_mult=0.42; stronger diversification."],
        ],
    )
    fig3_caption = (
        "Mean keyword theme-coverage proxy by configuration (parsed from executed HTML)."
        if cfg_scores
        else "Configuration comparison (placeholder scores — provide executed HTML for live values)."
    )
    cap.figure(doc, fig3_caption)
    doc.add_picture(str(fig3), width=Inches(6.2))
    if cfg_scores:
        ranked = sorted(cfg_scores, key=lambda x: -x["score"])
        add_p(
            doc,
            f"Interpretation of this run: the automatic proxy ranked highest on {ranked[0]['name']} and lowest on "
            f"{ranked[-1]['name']}. That does not automatically mean the highest score is the best policy experience—"
            f"the proxy rewards keyword overlap, which can be inflated by noisy or repetitive spans. Mid configurations "
            f"often balance clause completeness with decoder stability; validate with HR-labeled answer quality "
            f"(Appendix E).",
        )
    else:
        add_p(
            doc,
            "Insight: mid-sized chunks with moderate k (C2–C3) typically offer the best trade-off between clause "
            "completeness and noise. MMR (C5–C6) helps when similarity search returns near-duplicate paragraphs that "
            "steer the decoder toward repetition. Very high k (C4) can dilute the prompt unless the generator supports "
            "longer inputs—here, input truncation is a documented technical risk (Appendix E).",
        )

    add_h(doc, "4. Synthesis and cross-method comparison", 1)
    cap.table(doc, "Cross-method comparison (executive view)")
    add_table_grid(
        doc,
        ["Approach", "Trust / compliance", "HR workload impact", "Implementation effort"],
        [
            ["Baseline LLM", "Low", "Marginal reduction; misinformation risk", "Low"],
            ["Prompted LLM", "Low–medium", "Small improvement; still unanchored", "Low"],
            ["RAG (tuned)", "High (when monitored)", "Largest deflection of repeat queries", "Medium"],
        ],
    )
    add_p(
        doc,
        "The decisive pattern is monotonic improvement in auditability once retrieval is introduced. Prompting "
        "alone optimizes language, not evidence. For Flykite, any production path should treat RAG as the default "
        "service mode and reserve bare LLM use to drafting explanations already supervised by HR.",
    )

    add_h(doc, "5. Business implications and actionable recommendations", 1)
    add_bullets(
        doc,
        [
            "Deploy RAG-first self-service with visible excerpts and page references beside every answer.",
            "Publish an HR 'golden review' workflow for ambiguous overlaps (probation + special leave; harassment investigations + leave).",
            "Instrument thumbs-up/down and 'open PDF' clicks to measure retrieval quality by policy section.",
            "Refresh embeddings on every handbook revision; version documents to avoid stale citations.",
            "Plan an upgraded generator with longer context or a managed API while retaining the same retrieval stack.",
            "Maintain zero-tolerance messaging for harassment reporting channels; never paraphrase contact numbers without source text on screen.",
        ],
    )
    cap.table(doc, "Recommended operational KPIs (examples)")
    add_table_grid(
        doc,
        ["KPI", "Target direction", "Rationale"],
        [
            ["Share of answers opened with PDF deep-link", "Increase", "Signals trust and verification behavior."],
            ["HR ticket volume on top ten policy topics", "Decrease", "Primary cost-saving hypothesis."],
            ["Answer correction rate after HR review", "Decrease", "Quality control for the knowledge base."],
            ["Median time to first authoritative answer", "Decrease", "Employee productivity outcome."],
        ],
    )

    add_h(doc, "6. Conclusions and next steps", 1)
    add_p(
        doc,
        "The experiment supports a business case for retrieval-grounded HR assistance at Flykite. The main body "
        "has stayed within the requested page discipline by concentrating on reasoning, implications, and captioned "
        "evidence; exhaustive traces are isolated to the Appendix and to the HTML notebook export. Next steps are "
        "productization: authentication and role-aware policy variants (field versus HQ), guardrails for protected "
        "categories, multilingual support if required, and integration with ticketing for escalations.",
    )

    doc.add_page_break()
    add_h(doc, "Appendix A. Environment and reproducibility", 1)
    add_p(
        doc,
        "Primary artifacts: "
        + str(NOTEBOOK)
        + ". Executed HTML (ingested for this report): "
        + str(ROOT / html_rel)
        + ". Alternate export path: "
        + str(HTML_REPORTS_FALLBACK)
        + ". Python dependencies are listed in requirements.txt at repository root. GPU optional; CPU runs are supported but slower during tuning loops.",
    )

    add_h(doc, "Appendix B. Raw notebook code (all code cells)", 1)
    if parsed and parsed.get("code_cells"):
        add_p(
            doc,
            "Source: input cells as captured in the executed HTML export (runcell format). The repository .ipynb "
            "may differ slightly (e.g., Colab drive paths). Truncation preserves the ~25-page main-body guideline.",
        )
        for idx, cell in enumerate(parsed["code_cells"], start=1):
            add_h(doc, f"Appendix B.{idx} Code cell (HTML export #{idx})", 2)
            p = doc.add_paragraph()
            r = p.add_run(truncate_cell(cell.get("input", ""), limit=3200))
            r.font.name = "Courier New"
            r.font.size = Pt(8)
    else:
        add_p(
            doc,
            "Below is the concatenated source of every code cell from final_report_HR_RAG.ipynb, in notebook order. "
            "Cells may be truncated with an explicit marker to keep the combined document near the twenty-five page "
            "guidance for the main narrative; the authoritative full source remains in the repository file.",
        )
        cells = load_notebook_code_cells(NOTEBOOK)
        for idx, (cell_i, text) in enumerate(cells, start=1):
            add_h(doc, f"Appendix B.{idx} Code cell (notebook index {cell_i})", 2)
            p = doc.add_paragraph()
            r = p.add_run(truncate_cell(text, limit=3200))
            r.font.name = "Courier New"
            r.font.size = Pt(8)

    add_h(doc, "Appendix C. Extended hyperparameter log", 1)
    add_p(
        doc,
        "Wall-clock columns are placeholders unless you paste timings from your environment; mean proxy and chunk "
        "counts are populated when the HTML export is parsed successfully.",
    )
    if cfg_scores:
        cap.table(doc, "Hyperparameter run log (parsed from executed HTML)")
        rows = [
            [c["name"], str(c["chunks"]), f"{c['score']:.3f}", "—", "See Appendix D for full console excerpts."]
            for c in cfg_scores
        ]
        add_table_grid(doc, ["Config", "Chunks built", "Mean proxy", "Wall time (s)", "Qualitative note"], rows)
    else:
        cap.table(doc, "Hyperparameter run log (template — run notebook and regenerate report)")
        add_table_grid(
            doc,
            ["Config", "Chunks built", "Mean proxy", "Wall time (s)", "Qualitative note"],
            [
                ["C1", "(run)", "(run)", "(run)", "e.g., thin context on long clauses"],
                ["C2", "(run)", "(run)", "(run)", "baseline reference"],
                ["…", "…", "…", "…", "…"],
            ],
        )

    add_h(doc, "Appendix D. Executed console outputs (from HTML)", 1)
    if parsed:
        add_p(
            doc,
            "The following blocks are parsed from the executed HTML export (console streams). Open the HTML file in a "
            "browser for the authoritative layout, widgets, and any content truncated here.",
        )
        blocks = [
            ("D.1 Baseline LLM", "baseline_llm", 6500),
            ("D.2 Prompt-engineered LLM", "prompt_engineered", 6500),
            ("D.3 Default RAG answers", "rag_default", 9000),
            ("D.4 Hyperparameter tuning run (excerpt)", "tuning_combined", 12000),
        ]
        for title, key, lim in blocks:
            add_h(doc, title, 2)
            txt = (parsed.get("outputs") or {}).get(key) or ""
            add_mono_excerpt(doc, txt, limit=lim, size_pt=7)
    else:
        add_p(
            doc,
            "No executed HTML was parsed (missing file or beautifulsoup4). Place "
            "notebooks/final_report_HR_RAG.html and run: python3 scripts/generate_business_report_docx.py",
        )
        add_bullets(
            doc,
            [
                "Baseline (probation question): may speak generically about 'review periods' without Flykite benefit exclusions.",
                "Engineered prompt: tighter topical focus; still may miss numeric caps unless memorized in weights.",
                "RAG default: can cite encashment exclusion, PIP linkage, and seniority timing when matching chunks load.",
            ],
        )

    add_h(doc, "Appendix E. Diagnostics and error analysis", 1)
    add_bullets(
        doc,
        [
            "Encoder truncation: Flan-T5 uses a 512-token window; oversized retrieved bundles are clipped—symptom: partial clauses.",
            "Retrieval failure modes: typos, cross-language queries, or out-of-distribution questions may return weak chunks.",
            "Keyword proxy limitations: theme hits do not imply legally sufficient phrasing; HR review remains mandatory.",
            "Operational peaks: handbook explicitly references blackout periods affecting leave; calendar-aware retrieval is a future enhancement.",
        ],
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print(f"Wrote {OUT}")
    if parsed:
        print(f"  Ingested HTML: {parsed['html_path']} | tuning configs parsed: {len(cfg_scores)}")
    else:
        print("  Note: executed HTML not ingested (missing file or parser); used placeholders where applicable.")


if __name__ == "__main__":
    build()
