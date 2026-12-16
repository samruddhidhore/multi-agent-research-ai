import json
import re
from typing import Any, Dict, List
from config import DEFAULT_AFFILIATION, DEFAULT_AUTHORS
from agents.gemini_client import call_gemini


def _extract_tag(text: str, tag: str, default: str = "") -> str:
    match = re.search(rf"<{tag}>\s*(.*?)\s*</{tag}>", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else default


def _parse_json_safe(raw: str, fallback: Any) -> Any:
    if not raw:
        return fallback
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw).strip()
    try:
        return json.loads(cleaned)
    except Exception:
        return fallback


def run_writer_agent(
    topic: str,
    verified_facts: str,
    analysis_data: Dict[str, Any],
    sources: List[Dict[str, Any]],
    retrieval_stats: Dict[str, Any] = None,
    verification_stats: Dict[str, Any] = None,
    authors: str = DEFAULT_AUTHORS,
    affiliation: str = DEFAULT_AFFILIATION,
) -> Dict[str, Any]:
    """
    Agent 5: Academic Paper Drafting Agent (Gemini API).
    Drafts a deep, publication-grade research paper using XML-delimited section tags
    for 100% parse reliability, strict proportions, and APA 7th citations.
    """
    retrieval_stats = retrieval_stats or {}
    verification_stats = verification_stats or {}

    sources_block = "\n".join(
        f"[{s.get('index')}] Title: {s.get('title')} | Year: {s.get('year', 'n.d.')} | "
        f"Domain: {s.get('domain', 'web')} | URL: {s.get('url')}"
        for s in sources
    )

    analysis_json = json.dumps(analysis_data, indent=2, ensure_ascii=False)

    prompt = f"""
You are a Senior Academic Researcher and Journal Manuscript Author.
Write a deeply detailed, publication-grade systematic research paper on: "{topic}"

AUTHORS: {authors}
AFFILIATION: {affiliation}

PRIMARY SOURCES REGISTRY (Cite ONLY these sources using APA 7th style):
{sources_block}

RETRIEVAL & VERIFICATION METRICS:
Retrieval: {json.dumps(retrieval_stats)}
Verification: {json.dumps(verification_stats)}

VERIFIED EVIDENCE DOSSIER:
{verified_facts}

THEMATIC & METHODOLOGICAL SYNTHESIS:
{analysis_json}

STRICT STRUCTURAL & PROPORTIONAL REQUIREMENTS (TARGET TOTAL PROSE: ~2,950 WORDS FOR A 5-6 PAGE PDF):
- TITLE: Concise scholarly label strictly between 10 and 15 words.
- KEYWORDS: 5 to 7 comma-separated academic keywords.
- ABSTRACT: STRICTLY ONE SINGLE PARAGRAPH (170-230 words) summarizing purpose, method, findings, and conclusions.
- INTRODUCTION (~10%, ~290-330 words): Background, explicit problem statement, explicit research questions (RQ1, RQ2, RQ3), and why the study matters. Separate paragraphs with blank lines.
- LITERATURE_REVIEW (15-20%, ~480-560 words): Organize prior work by theme using clean subheadings (e.g., "2.1 <Theme Name>" on its own line). Synthesize consensus/conflicts with APA in-text citations like (Author/Org, Year), and identify the exact gap this study fills.
- LITERATURE_TABLE_JSON: Valid JSON object: {{"caption": "Table 1. Thematic Overview of Reviewed Literature and Identified Gaps", "headers": ["Study (APA)", "Thematic Focus", "Method / Scope", "Key Contribution / Gap"], "rows": [[...], ...]}} (4 to 6 rows).
- METHODOLOGY (15-20%, ~480-560 words): Replicable design, corpus/participants and multi-angle search queries, inclusion/exclusion screening (cite retrieval_stats and Figure 1), multi-agent pipeline instruments, extraction & fact-verification procedure (cite verified/flagged counts), and analytical procedure.
- RESULTS (20-25%, ~600-680 words): STRICTLY FACTUAL, OBJECTIVE FINDINGS ONLY. Report verified metrics, frequencies, percentages, sample sizes, and cross-study comparisons referencing Table 2 and Figure 2. ZERO interpretation, ZERO speculation, ZERO "suggests/implies/should" statements!
- RESULTS_TABLE_JSON: Valid JSON object: {{"caption": "Table 2. Verified Empirical Metrics and Findings Across Included Studies", "headers": ["Study (APA)", "Method / System", "Dataset / Context", "Reported Metric / Finding", "Status"], "rows": [[...], ...]}} (4 to 6 rows).
- DISCUSSION (20-25%, ~600-680 words): Meaning of results, comparison with prior studies, limitations (hardware, simulation reliance, excerpt scope, bias), and theoretical/practical implications.
- CONCLUSION (1-3 paragraphs, ~200-260 words): Main contribution and concrete future research directions.
- REFERENCES_JSON: Valid JSON array of complete APA 7th edition reference strings for EVERY source cited in the paper, sorted alphabetically, including exact URLs from the registry.

FORMATTING RULES:
- Plain academic prose ONLY. NO markdown symbols (#, ##, **, *, `), NO LaTeX math ($...$, \\epsilon), NO emojis, NO bullet dumps in prose. Use Unicode symbols (e.g., ε) if needed.
- APA DISAMBIGUATION: If two or more sources share the same corporate/publisher author and year (e.g., two works by Nature.com with 2026 or n.d.), disambiguate them consistently as (Nature.com, 2026a) / (Nature.com, 2026b) or (Nature.com, n.d.-a) / (Nature.com, n.d.-b) in both prose, tables, and REFERENCES_JSON.
- Output ONLY using these exact XML tags (no extra commentary outside tags):

<TITLE>...</TITLE>
<KEYWORDS>...</KEYWORDS>
<ABSTRACT>...</ABSTRACT>
<INTRODUCTION>...</INTRODUCTION>
<LITERATURE_REVIEW>...</LITERATURE_REVIEW>
<LITERATURE_TABLE_JSON>...</LITERATURE_TABLE_JSON>
<METHODOLOGY>...</METHODOLOGY>
<FIGURE_1_CAPTION>...</FIGURE_1_CAPTION>
<RESULTS>...</RESULTS>
<RESULTS_TABLE_JSON>...</RESULTS_TABLE_JSON>
<FIGURE_2_CAPTION>...</FIGURE_2_CAPTION>
<DISCUSSION>...</DISCUSSION>
<CONCLUSION>...</CONCLUSION>
<REFERENCES_JSON>...</REFERENCES_JSON>
"""
    raw = call_gemini(prompt)

    fallback_refs = [
        f"{s.get('domain', 'Source')}. ({s.get('year', 'n.d.')}). {s.get('title', 'Research Study')}. {s.get('url', '')}"
        for s in sources
    ]

    paper = {
        "title": _extract_tag(raw, "TITLE", f"Systematic Review and Empirical Analysis of {topic}"),
        "authors": authors,
        "affiliation": affiliation,
        "keywords": _extract_tag(raw, "KEYWORDS", topic),
        "abstract": _extract_tag(raw, "ABSTRACT", ""),
        "introduction": _extract_tag(raw, "INTRODUCTION", ""),
        "literature_review": _extract_tag(raw, "LITERATURE_REVIEW", ""),
        "literature_table": _parse_json_safe(_extract_tag(raw, "LITERATURE_TABLE_JSON"), {}),
        "methodology": _extract_tag(raw, "METHODOLOGY", ""),
        "figure_1_caption": _extract_tag(
            raw,
            "FIGURE_1_CAPTION",
            "Figure 1. Systematic study identification, deduplication, verification, and synthesis pipeline.",
        ),
        "results": _extract_tag(raw, "RESULTS", ""),
        "results_table": _parse_json_safe(_extract_tag(raw, "RESULTS_TABLE_JSON"), {}),
        "figure_2_caption": _extract_tag(
            raw,
            "FIGURE_2_CAPTION",
            "Figure 2. Cross-study empirical comparison and verified thematic coverage.",
        ),
        "discussion": _extract_tag(raw, "DISCUSSION", ""),
        "conclusion": _extract_tag(raw, "CONCLUSION", ""),
        "references": _parse_json_safe(_extract_tag(raw, "REFERENCES_JSON"), fallback_refs),
    }

    if not paper["introduction"] or not paper["results"]:
        raise ValueError("Writer Agent failed to produce required manuscript sections.")

    return paper


def write_final_report(topic: str, analysis: str, sources: List[Dict[str, str]]) -> str:
    """Legacy compatibility wrapper: synthesizes text from analysis if called standalone."""
    sources_text = "\n".join(
        f"- {s.get('title', 'Source')}: {s.get('url', '')}" for s in sources
    )
    prompt = (
        f"Write a structured academic summary on '{topic}' based on:\n{analysis}\n\nSources:\n{sources_text}"
    )
    return call_gemini(prompt)
