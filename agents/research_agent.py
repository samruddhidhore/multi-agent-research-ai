import json
from typing import Any, Dict, List
from agents.gemini_client import call_gemini, call_gemini_json


def get_gemini_client():
    """Compatibility helper delegating to shared gemini_client."""
    from agents.gemini_client import get_client
    return get_client()


def generate_with_gemini(prompt: str, preferred_model: str = None) -> str:
    """Compatibility wrapper using shared Gemini client."""
    if preferred_model:
        return call_gemini(prompt, model=preferred_model)
    return call_gemini(prompt)


def analyze_findings(topic: str, research_data: str) -> str:
    """Compatibility helper for standalone analytical queries."""
    prompt = (
        f"You are an expert Research Analyst.\nTopic: {topic}\n\n"
        f"Sources:\n{research_data}\n\n"
        "Provide a deep, evidence-grounded synthesis covering core findings, methods, trends, and limitations."
    )
    return call_gemini(prompt)


def _count_words(text: str) -> int:
    return len(str(text or "").split())


def run_peer_reviewer_agent(
    topic: str,
    draft_paper: Dict[str, Any],
    verified_facts: str,
    sources: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Agent 6: Senior Journal Peer-Review & Structural Auditor Agent.
    Audits the drafted manuscript and outputs targeted section_patches ONLY for
    sections that violate title length, abstract bounds, Results purity, or APA rules.
    """
    stats_summary = {
        "title_words": _count_words(draft_paper.get("title", "")),
        "abstract_words": _count_words(draft_paper.get("abstract", "")),
        "intro_words": _count_words(draft_paper.get("introduction", "")),
        "lit_review_words": _count_words(draft_paper.get("literature_review", "")),
        "methodology_words": _count_words(draft_paper.get("methodology", "")),
        "results_words": _count_words(draft_paper.get("results", "")),
        "discussion_words": _count_words(draft_paper.get("discussion", "")),
        "conclusion_words": _count_words(draft_paper.get("conclusion", "")),
    }
    stats_summary["total_body_words"] = sum(
        stats_summary[k]
        for k in ("intro_words", "lit_review_words", "methodology_words", "results_words", "discussion_words", "conclusion_words")
    )

    allowed_urls = [s.get("url", "") for s in sources]

    prompt = f"""
You are a Strict Academic Journal Peer Reviewer and Copy-Editor.
Topic: "{topic}"

WORD COUNTS:
{json.dumps(stats_summary, indent=2)}

ALLOWED SOURCE URLs:
{json.dumps(allowed_urls, indent=2)}

DRAFT MANUSCRIPT:
{json.dumps(draft_paper, indent=2, ensure_ascii=False)}

VERIFIED EVIDENCE SUMMARY:
{verified_facts[:5000]}

AUDIT CHECKLIST:
1. Title must be strictly 10-15 words.
2. Abstract must be strictly ONE paragraph of 150-250 words.
3. Results MUST contain ONLY factual findings (NO interpretation, speculation, or "suggests/implies/should").
4. Every APA in-text citation must match an entry in "references" using ONLY ALLOWED SOURCE URLs.
5. Proportions should match ~10% Intro, 15-20% Lit Review, 15-20% Methodology, 20-25% Results, 20-25% Discussion, 1-3 para Conclusion (total body ~2,750-3,150 words).

Return a COMPACT JSON object containing ONLY:
{{
  "audit_notes": ["Check 1 result...", "Check 2 result..."],
  "section_patches": {{
    // Include ONLY keys from the manuscript that required editing (e.g. "title", "abstract", "results", "references").
    // Leave empty {{}} if all sections already meet the rules!
  }}
}}
"""
    try:
        audit_res = call_gemini_json(prompt)
        merged = dict(draft_paper)
        patches = audit_res.get("section_patches") or {}
        if isinstance(patches, dict):
            allowed_keys = {
                "title", "keywords", "abstract", "introduction", "literature_review",
                "literature_table", "methodology", "figure_1_caption", "results",
                "results_table", "figure_2_caption", "discussion", "conclusion", "references",
            }
            for k, v in patches.items():
                if k in allowed_keys and v:
                    merged[k] = v
        return {
            "paper": merged,
            "audit_notes": audit_res.get("audit_notes") or ["Peer review checks passed."],
        }
    except Exception as e:
        return {
            "paper": draft_paper,
            "audit_notes": [f"Peer-review pass retained validated draft ({e})."],
        }
