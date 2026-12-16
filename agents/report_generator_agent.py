import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import PDF_TARGET_MAX_PAGES, REPORTS_DIR
from agents.gemini_client import call_gemini_json
from tools.diagram_generator import generate_methodology_diagram, generate_results_chart
from tools.pdf_generator import generate_academic_pdf


def strip_markdown(text: str) -> str:
    """Safely strip any markdown syntax and emojis to ensure pure clean plain text."""
    if not text:
        return ""
    cleaned = re.sub(r"[\U00010000-\U0010ffff]", "", str(text))
    cleaned = re.sub(r"\[(.*?)\]\((.*?)\)", r"\1 (\2)", cleaned)
    cleaned = re.sub(r"^#{1,6}\s*", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"\*(.*?)\*", r"\1", cleaned)
    cleaned = re.sub(r"__(.*?)__", r"\1", cleaned)
    cleaned = re.sub(r"_(.*?)_", r"\1", cleaned)
    cleaned = re.sub(r"`(.*?)`", r"\1", cleaned)
    latex_map = {
        r"\epsilon": "ε",
        r"\varepsilon": "ε",
        r"\alpha": "α",
        r"\beta": "β",
        r"\gamma": "γ",
        r"\delta": "δ",
        r"\lambda": "λ",
        r"\mu": "μ",
        r"\sigma": "σ",
        r"\theta": "θ",
        r"\leq": "≤",
        r"\geq": "≥",
        r"\approx": "≈",
        r"\times": "×",
    }
    cleaned = re.sub(r"\$([^$\n]{1,40})\$", r"\1", cleaned)
    for k, v in latex_map.items():
        cleaned = cleaned.replace(k, v)
    return cleaned.strip()


def _sanitize_paper_dict(paper: Dict[str, Any]) -> Dict[str, Any]:
    """Strip stray markdown/emojis from all string fields in the structured paper."""
    text_fields = [
        "title",
        "authors",
        "affiliation",
        "keywords",
        "abstract",
        "introduction",
        "literature_review",
        "methodology",
        "figure_1_caption",
        "results",
        "figure_2_caption",
        "discussion",
        "conclusion",
    ]
    clean = dict(paper)
    for k in text_fields:
        if k in clean and clean[k] is not None:
            clean[k] = strip_markdown(str(clean[k]))

    # Ensure abstract is strictly one single paragraph
    if clean.get("abstract"):
        clean["abstract"] = re.sub(r"\s*\n+\s*", " ", clean["abstract"]).strip()

    # Clean references list
    refs = clean.get("references") or []
    clean["references"] = [strip_markdown(str(r)) for r in refs if str(r).strip()]

    # Clean table cells
    for tbl_key in ("literature_table", "results_table"):
        tbl = clean.get(tbl_key)
        if isinstance(tbl, dict):
            tbl["caption"] = strip_markdown(str(tbl.get("caption", "")))
            tbl["headers"] = [strip_markdown(str(h)) for h in (tbl.get("headers") or [])]
            clean_rows = []
            for row in tbl.get("rows") or []:
                if isinstance(row, (list, tuple)):
                    clean_rows.append([strip_markdown(str(c)) for c in row])
            tbl["rows"] = clean_rows
            clean[tbl_key] = tbl

    return clean


def _format_plain_text_paper(paper: Dict[str, Any]) -> str:
    """Render structured paper into clean academic plain text for UI preview & .txt archive."""
    lines: List[str] = []
    lines.append("=" * 80)
    lines.append(paper.get("title", "ACADEMIC RESEARCH PAPER").upper())
    lines.append("=" * 80)
    lines.append(f"Authors: {paper.get('authors', '')}")
    lines.append(f"Affiliation: {paper.get('affiliation', '')}")
    if paper.get("keywords"):
        lines.append(f"Keywords: {paper.get('keywords')}")
    lines.append("=" * 80)
    lines.append("")
    lines.append("ABSTRACT")
    lines.append(paper.get("abstract", ""))
    lines.append("")

    sections = [
        ("1. INTRODUCTION", paper.get("introduction", "")),
        ("2. LITERATURE REVIEW", paper.get("literature_review", "")),
        ("3. METHODOLOGY", paper.get("methodology", "")),
        ("4. RESULTS", paper.get("results", "")),
        ("5. DISCUSSION", paper.get("discussion", "")),
        ("6. CONCLUSION", paper.get("conclusion", "")),
    ]

    for heading, body in sections:
        lines.append("-" * 80)
        lines.append(heading)
        lines.append("-" * 80)
        lines.append(body)
        lines.append("")

        if heading.startswith("2.") and isinstance(paper.get("literature_table"), dict):
            tbl = paper["literature_table"]
            if tbl.get("rows"):
                lines.append(tbl.get("caption", "Table 1."))
                lines.append(" | ".join(tbl.get("headers", [])))
                for r in tbl.get("rows", []):
                    lines.append(" | ".join(str(x) for x in r))
                lines.append("")

        if heading.startswith("4.") and isinstance(paper.get("results_table"), dict):
            tbl = paper["results_table"]
            if tbl.get("rows"):
                lines.append(tbl.get("caption", "Table 2."))
                lines.append(" | ".join(tbl.get("headers", [])))
                for r in tbl.get("rows", []):
                    lines.append(" | ".join(str(x) for x in r))
                lines.append("")

    refs = paper.get("references") or []
    if refs:
        lines.append("-" * 80)
        lines.append("REFERENCES (APA)")
        lines.append("-" * 80)
        for ref in refs:
            lines.append(ref)

    return "\n".join(lines).strip()


def _condense_paper_for_page_limit(paper: Dict[str, Any], current_pages: int) -> Dict[str, Any]:
    """Tighten prose proportionally if compiled PDF exceeds 6 pages."""
    prompt = f"""
The compiled academic PDF is currently {current_pages} pages, exceeding the strict maximum of {PDF_TARGET_MAX_PAGES} pages.
Tighten the prose across the body sections by approximately 18% while preserving:
- Every section's exact proportions (~10% Intro, 15-20% Lit Review, 15-20% Methodology, 20-25% Results with NO interpretation, 20-25% Discussion, 1-3 para Conclusion)
- All exact quantitative numbers, APA in-text citations, and References
- Title (10-15 words) and single-paragraph Abstract (150-250 words).

Return ONLY the updated manuscript JSON object with the exact same keys:
{json.dumps(paper, indent=2, ensure_ascii=False)}
"""
    try:
        condensed = call_gemini_json(prompt)
        if isinstance(condensed, dict) and condensed.get("introduction") and condensed.get("results"):
            return _sanitize_paper_dict(condensed)
    except Exception:
        pass
    return paper


def run_report_generator_agent(
    topic: str,
    paper_dict: Dict[str, Any],
    analysis_data: Dict[str, Any] = None,
    retrieval_stats: Dict[str, Any] = None,
    verification_stats: Dict[str, Any] = None,
    sources: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """
    Agent 7: Final Compilation, Diagram & PDF Generator Agent.
    - Sanitizes structured paper
    - Generates Figure 1 (PRISMA/Multi-Agent Pipeline) & Figure 2 (Empirical/Thematic Chart)
    - Compiles Arial 9-10pt PDF calibrated to 5-6 pages
    - Saves timestamped + latest PDF and TXT copies in reports/
    """
    analysis_data = analysis_data or {}
    retrieval_stats = retrieval_stats or {}
    verification_stats = verification_stats or {}

    paper = _sanitize_paper_dict(paper_dict)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    diagrams_dir = REPORTS_DIR / "diagrams"
    diagrams_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^\w\-]", "_", topic)[:30].strip("_") or "research_paper"

    fig1_path = diagrams_dir / f"{timestamp}_{slug}_fig1_methodology.png"
    fig2_path = diagrams_dir / f"{timestamp}_{slug}_fig2_results.png"

    themes = [
        t.get("theme", "")
        for t in (analysis_data.get("thematic_clusters") or [])
        if isinstance(t, dict) and t.get("theme")
    ]

    generate_methodology_diagram(
        output_path=fig1_path,
        topic=topic,
        retrieval_stats=retrieval_stats,
        verification_stats=verification_stats,
        themes=themes,
    )

    chart_spec = analysis_data.get("chart_spec")
    if not (isinstance(chart_spec, dict) and chart_spec.get("has_comparable_numeric_data")):
        chart_spec = None

    fig2_generated = generate_results_chart(
        output_path=fig2_path,
        chart_spec=chart_spec,
        fallback_themes=analysis_data.get("thematic_clusters"),
    )

    dated_pdf = REPORTS_DIR / f"{timestamp}_{slug}.pdf"
    latest_pdf = REPORTS_DIR / "research_report.pdf"

    pdf_meta = generate_academic_pdf(
        pdf_path=dated_pdf,
        paper=paper,
        figure_1_path=fig1_path,
        figure_2_path=fig2_generated,
    )

    # If still > 6 pages, run one targeted condensation pass and re-render
    if pdf_meta["page_count"] > PDF_TARGET_MAX_PAGES:
        paper = _condense_paper_for_page_limit(paper, pdf_meta["page_count"])
        pdf_meta = generate_academic_pdf(
            pdf_path=dated_pdf,
            paper=paper,
            figure_1_path=fig1_path,
            figure_2_path=fig2_generated,
        )

    # Write latest PDF copy
    latest_pdf.write_bytes(dated_pdf.read_bytes())

    plain_text = _format_plain_text_paper(paper)
    dated_txt = REPORTS_DIR / f"{timestamp}_{slug}.txt"
    latest_txt = REPORTS_DIR / "research_report.txt"
    dated_txt.write_text(plain_text, encoding="utf-8")
    latest_txt.write_text(plain_text, encoding="utf-8")

    return {
        "paper": paper,
        "plain_text": plain_text,
        "pdf_path": str(dated_pdf),
        "latest_pdf_path": str(latest_pdf),
        "txt_path": str(dated_txt),
        "page_count": pdf_meta["page_count"],
        "body_font_size": pdf_meta["body_font_size"],
        "font_family": pdf_meta["font_family"],
        "figure_paths": [str(p) for p in (fig1_path, fig2_generated) if p],
    }
