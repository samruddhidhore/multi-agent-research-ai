from typing import Any, Dict, List
from agents.gemini_client import call_gemini


def run_extractor_agent(
    topic: str,
    research_data: str,
    sources: List[Dict[str, Any]] = None,
) -> str:
    """
    Agent 2: Evidence & Quantitative Extraction Agent (Gemini API).
    Performs exhaustive per-study extraction of bibliographic metadata,
    research objectives, methodologies, sample sizes, and exact metrics.
    """
    source_count = len(sources) if sources else "all provided"
    prompt = f"""
You are a Senior Systematic Review Data Extraction Specialist.
Topic: {topic}

Retrieved Primary Sources ({source_count} sources):
{research_data}

TASK:
Perform a deep, structured, study-by-study evidence extraction across EVERY source [1] through [N].
Do NOT summarize superficially. Preserve exact quantitative metrics, sample sizes, dataset names,
algorithms/frameworks, experimental baselines, publication years, author/organization names, and URLs.

For EACH source [k], output a structured block with these exact fields:
SOURCE [k]:
- Bibliographic Metadata: Author(s) or Organization, Year, Exact Title, Venue/Domain, URL, Suggested APA In-Text Citation (e.g., (Author/Org, Year))
- Primary Research Objective & Hypotheses: (2-3 detailed sentences)
- Study Design, Sample/Corpus, Tools & Methodology: (exact architectures, datasets, sample sizes, evaluation protocols, baselines)
- Exact Quantitative Findings & Empirical Metrics: (all percentages, accuracy/F1/latency/speedup/memory numbers, p-values, error rates, dates, or qualitative observations if non-numeric; explicitly state "No quantitative metrics reported in excerpt" if absent)
- Author-Identified Limitations & Constraints: (hardware limits, dataset biases, simulation dependencies, scope gaps)

STRICT RULES:
- Base every single detail strictly on the retrieved source text above.
- Never invent numbers, sample sizes, or author names not present in the source text (if no personal author is named, use the publishing organization/domain as corporate author per APA 7th rules).
- Keep all source index tags [1], [2], ... intact.
"""
    return call_gemini(prompt)
