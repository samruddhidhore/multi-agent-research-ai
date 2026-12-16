from typing import Any, Dict
from agents.gemini_client import call_gemini_json


def run_analysis_agent(
    topic: str,
    verified_facts: str,
    retrieval_stats: Dict[str, Any] = None,
    verification_stats: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """
    Agent 4: Thematic Synthesis, Research Gap & Quantitative Analysis Agent.
    Clusters prior literature into themes, identifies the explicit research gap
    and research questions, structures replicable methodology details, and
    builds verified table/chart data specifications.
    """
    retrieval_stats = retrieval_stats or {}
    verification_stats = verification_stats or {}

    prompt = f"""
You are a Principal Research Methodologist and Comparative Synthesis Agent.
Topic: {topic}

RETRIEVAL METRICS:
{retrieval_stats}

VERIFICATION METRICS:
{verification_stats}

VERIFIED EVIDENCE DOSSIER:
{verified_facts}

TASK:
Perform deep academic synthesis across all verified sources and output a single valid JSON object with this exact schema:
{{
  "research_questions": [
    "RQ1: ...",
    "RQ2: ...",
    "RQ3: ..."
  ],
  "problem_statement": "Detailed academic problem statement explaining why this inquiry matters.",
  "thematic_clusters": [
    {{
      "theme": "Short clear theme title (3-7 words)",
      "supporting_sources": [1, 2],
      "source_count": 2,
      "synthesis": "Deep thematic analysis of prior work, consensus, and methodological approaches in this cluster.",
      "divergences": "Where studies in this cluster disagree or show conflicting outcomes."
    }}
  ],
  "research_gap": "Explicitly articulate the gap across existing literature that this systematic study fills.",
  "methodology_details": {{
    "study_design": "Systematic multi-stage literature review and comparative synthesis design.",
    "search_and_corpus": "Exact multi-angle retrieval queries, inclusion/exclusion rules, deduplication, and corpus size.",
    "instruments_and_pipeline": "Multi-agent extraction, cross-source verification, thematic clustering, and peer-audit tools.",
    "analytical_procedure": "Replicable step-by-step scoring, coding, and synthesis procedure."
  }},
  "empirical_comparisons": [
    "Detailed factual comparative finding grounded strictly in verified sources with exact numbers and citations."
  ],
  "discussion_points": {{
    "meaning_of_results": "What the empirical patterns reveal scientifically/operationally.",
    "comparison_with_prior_work": "How synthesized evidence aligns or contrasts with foundational theories and surveys.",
    "limitations": "Methodological, hardware, sample-size, publication-bias, and search-excerpt limitations.",
    "implications": "Concrete theoretical, engineering, and policy/practitioner implications."
  }},
  "future_directions": [
    "Concrete future research direction 1",
    "Concrete future research direction 2",
    "Concrete future research direction 3"
  ],
  "chart_spec": {{
    "has_comparable_numeric_data": true,
    "title": "Descriptive academic chart title (max 12 words)",
    "unit_label": "Unit / Metric (e.g., Accuracy (%) or Memory Reduction Order)",
    "labels": ["Method/Study A", "Method/Study B"],
    "values": [85.2, 62.0],
    "note": "Values strictly extracted from Sources [x, y]; no synthetic extrapolation."
  }}
}}

CRITICAL GROUNDING RULES:
- For "chart_spec": ONLY set "has_comparable_numeric_data": true and populate "labels"/"values" if at least 3 genuine numeric values on a comparable scale exist in the VERIFIED EVIDENCE DOSSIER. Otherwise set "has_comparable_numeric_data": false and leave "labels": [] and "values": [] (the diagram engine will automatically plot verified study coverage per thematic cluster instead).
- NEVER fabricate statistics, benchmarks, or citations.
"""
    return call_gemini_json(prompt)
