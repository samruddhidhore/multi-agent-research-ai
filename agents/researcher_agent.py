import re
from typing import Any, Dict, List, Tuple
from tools.search_tool import search_web_tool


def _infer_year(source: Dict[str, Any]) -> str:
    """Infer publication year from Tavily metadata, title, URL, or content."""
    for field in (
        source.get("published_date", ""),
        source.get("title", ""),
        source.get("url", ""),
        source.get("content", "")[:500],
    ):
        match = re.search(r"\b(20(?:1[5-9]|2[0-6]))\b", str(field))
        if match:
            return match.group(1)
    # Handle Springer/Nature DOI URL patterns like s41598-026-...
    nature_match = re.search(r"s\d{5}-0(1[5-9]|2[0-6])-", str(source.get("url", "")))
    if nature_match:
        return f"20{nature_match.group(1)}"
    return "n.d."


def run_researcher_agent(
    topic: str,
    max_results: int = 6,
) -> Tuple[List[Dict[str, Any]], str, Dict[str, Any]]:
    """
    Agent 1: Literature & Web Researcher Agent (Tavily API).
    Runs multi-angle academic queries, deduplicates sources, enriches metadata
    for APA citation consistency, and records retrieval statistics.
    """
    sources, research_data, stats = search_web_tool(
        query=topic,
        max_results=max_results,
        deep=True,
        return_stats=True,
    )

    if not sources:
        return [], research_data, stats

    # Enrich each source with inferred year and structured citation tag
    registry_lines = ["SOURCE REGISTRY (Use these exact IDs and URLs):"]
    for src in sources:
        year = _infer_year(src)
        src["year"] = year
        registry_lines.append(
            f"[{src['index']}] Title: {src['title']} | Domain: {src.get('domain', 'web')} | "
            f"Year: {year} | URL: {src['url']}"
        )

    enriched_data = "\n".join(registry_lines) + "\n\n" + research_data
    return sources, enriched_data, stats
