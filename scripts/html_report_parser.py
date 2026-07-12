"""
Parse executed notebook HTML (runcell export under notebooks/final_report_HR_RAG.html)
to drive business-report generation. Falls back gracefully if structure differs.
"""

from __future__ import annotations

import html as html_module
import re
from pathlib import Path
from typing import Any

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None  # type: ignore


def _clean(t: str) -> str:
    t = html_module.unescape(t)
    t = re.sub(r"\r\n?", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def _strip_progress_noise(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if re.search(r"0%\||B/s\]|it/s\]|Loading weights:|tokenizer_config|config\.json|\.safetensors|UserWarning:|HF_TOKEN|huggingface", line):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def parse_runcell_html(path: Path) -> dict[str, Any]:
    if BeautifulSoup is None:
        raise ImportError("beautifulsoup4 is required to parse HTML; pip install beautifulsoup4")
    raw = path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(raw, "html.parser")
    container = soup.select_one(".notebook-container")
    if not container:
        raise ValueError("No .notebook-container found; expected runcell-style HTML")

    code_payloads: list[dict[str, str]] = []
    markdown_blocks: list[str] = []
    for cell in container.select(":scope > .cell"):
        classes = cell.get("class") or []
        if "cell-markdown" in classes:
            mc = cell.select_one(".markdown-cell")
            if mc:
                # preserve table row structure roughly
                markdown_blocks.append(_clean(mc.get_text("\n")))
        elif "cell-code" in classes:
            inp_el = cell.select_one(".input-area pre")
            inp = _clean(inp_el.get_text()) if inp_el else ""
            out_chunks: list[str] = []
            for ow in cell.select(".output-wrapper .output-content"):
                for stream in ow.select(".output-stream"):
                    out_chunks.append(_clean(stream.get_text()))
                for res in ow.select(".output-result pre"):
                    out_chunks.append(_clean(res.get_text()))
            full_out = "\n".join(x for x in out_chunks if x)
            code_payloads.append({"input": inp, "output": _strip_progress_noise(full_out)})

    combined_out = "\n".join(p["output"] for p in code_payloads)

    def first_output_containing(sub: str) -> str:
        for p in code_payloads:
            if sub in p["output"]:
                return p["output"]
        return ""

    baseline = first_output_containing("=== 1. Baseline LLM")
    engineered = first_output_containing("=== 2. Prompt-engineered")
    rag_default = first_output_containing("=== 4. RAG answers")
    tuning_blob = first_output_containing("Running") or combined_out
    if "C1_small_chunks" not in tuning_blob:
        tuning_blob = combined_out

    scores = re.findall(
        r"===\s*(C\d+[^\n|]+)\s*\|\s*chunks=(\d+)\s*\|\s*mean keyword proxy=([\d.]+)\s*===",
        tuning_blob,
    )
    config_scores: list[dict[str, Any]] = []
    for name, chunks, score in scores:
        config_scores.append(
            {
                "name": name.strip(),
                "chunks": int(chunks),
                "score": float(score),
            }
        )

    return {
        "html_path": str(path.resolve()),
        "format": "runcell",
        "markdown_blocks": markdown_blocks,
        "code_cells": code_payloads,
        "outputs": {
            "baseline_llm": baseline,
            "prompt_engineered": engineered,
            "rag_default": rag_default,
            "tuning_combined": tuning_blob[:120_000],
        },
        "config_scores": config_scores,
    }


def load_notebook_html(
    preferred: Path | None = None,
    *,
    root: Path | None = None,
) -> dict[str, Any] | None:
    """
    Load notebooks/final_report_HR_RAG.html first, then reports/ fallback.
    Returns None if no file or parse error.
    """
    root = root or Path(__file__).resolve().parent.parent
    candidates = []
    if preferred and preferred.is_file():
        candidates.append(preferred)
    candidates.extend(
        [
            root / "notebooks" / "final_report_HR_RAG.html",
            root / "reports" / "final_report_HR_RAG.html",
        ]
    )
    seen: set[Path] = set()
    for p in candidates:
        rp = p.resolve()
        if rp in seen or not p.is_file():
            continue
        seen.add(rp)
        try:
            return parse_runcell_html(p)
        except (ValueError, ImportError):
            continue
    return None
