import os
from typing import Dict, List, Tuple
from urllib.parse import urlparse
from tavily import TavilyClient
from config import TAVILY_API_KEY


def get_tavily_client() -> TavilyClient:
    api_key = TAVILY_API_KEY or os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("Tavily API key not found. Please set TAVILY_API_KEY in your .env file.")
    return TavilyClient(api_key=api_key)


def _normalize_url(url: str) -> str:
    """Normalize URL for reliable deduplication."""
    if not url:
        return ""
    parsed = urlparse(url.strip())
    path = parsed.path.rstrip("/")
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}"


def _extract_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().replace("www.", "")
    except Exception:
        return "web"


def _run_tavily_query(client: TavilyClient, query: str, max_results: int, search_depth: str = "advanced") -> List[dict]:
    """Execute a Tavily search with automatic fallback from advanced to basic depth."""
    try:
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth=search_depth,
        )
        return response.get("results", []) or []
    except Exception:
        if search_depth != "basic":
            response = client.search(
                query=query,
                max_results=max_results,
                search_depth="basic",
            )
            return response.get("results", []) or []
        raise


def search_web_tool(
    query: str,
    max_results: int = 6,
    deep: bool = True,
    return_stats: bool = False,
):
    """
    Retrieve scholarly papers, empirical studies, and technical reports via multi-angle
    Tavily search with URL deduplication and rich content extraction.
    """
    client = get_tavily_client()
    target_count = max(3, int(max_results))

    if deep:
        angles = [
            ("Literature & Foundations", f"{query} academic research paper systematic review survey"),
            ("Methodology & Benchmarks", f"{query} methodology experimental results benchmark dataset accuracy"),
            ("Limitations & Comparative Analysis", f"{query} empirical evaluation limitations challenges comparative study"),
        ]
        per_query = max(3, min(6, (target_count + 2) // 2))
    else:
        angles = [("General Research", f"{query} research paper study analysis")]
        per_query = target_count

    raw_items: List[Tuple[str, dict]] = []
    for angle_name, q in angles:
        try:
            items = _run_tavily_query(client, q, max_results=per_query, search_depth="advanced" if deep else "basic")
            for item in items:
                raw_items.append((angle_name, item))
        except Exception:
            continue

    if not raw_items:
        # Direct fallback query
        fallback_items = _run_tavily_query(client, query, max_results=target_count, search_depth="basic")
        raw_items = [("Direct Search", item) for item in fallback_items]

    total_raw = len(raw_items)
    seen_urls = set()
    deduped: List[Tuple[str, dict]] = []
    duplicates_removed = 0

    for angle_name, item in raw_items:
        url = item.get("url", "")
        norm = _normalize_url(url)
        if not norm or norm in seen_urls:
            duplicates_removed += 1
            continue
        seen_urls.add(norm)
        deduped.append((angle_name, item))

    # Sort by Tavily relevance score descending and keep top target_count
    deduped.sort(key=lambda pair: float(pair[1].get("score", 0.0) or 0.0), reverse=True)
    selected = deduped[:target_count]
    excluded_after_screen = max(0, len(deduped) - len(selected))

    if not selected:
        empty_stats = {
            "total_raw": total_raw,
            "duplicates_removed": duplicates_removed,
            "screened_unique": len(deduped),
            "excluded_after_screen": excluded_after_screen,
            "final_included": 0,
            "queries_executed": len(angles),
        }
        if return_stats:
            return [], "No research papers or sources found for this topic.", empty_stats
        return [], "No research papers or sources found for this topic."

    formatted_text = ""
    clean_results: List[Dict[str, str]] = []

    for index, (angle_name, item) in enumerate(selected, start=1):
        title = (item.get("title") or f"Research Source {index}").strip()
        content = (item.get("content") or "").strip()[:3500]
        url = (item.get("url") or "").strip()
        published_date = (item.get("published_date") or "").strip()
        domain = _extract_domain(url)
        score = round(float(item.get("score", 0.0) or 0.0), 3)

        clean_results.append({
            "index": index,
            "title": title,
            "content": content,
            "url": url,
            "domain": domain,
            "published_date": published_date,
            "query_angle": angle_name,
            "relevance_score": score,
        })

        date_line = f"Published Date: {published_date}\n" if published_date else ""
        formatted_text += (
            f"\n=== SOURCE [{index}] ===\n"
            f"Title: {title}\n"
            f"Domain: {domain}\n"
            f"Query Angle: {angle_name}\n"
            f"Relevance Score: {score}\n"
            f"{date_line}"
            f"URL: {url}\n"
            f"Content Excerpt:\n{content}\n"
        )

    stats = {
        "total_raw": total_raw,
        "duplicates_removed": duplicates_removed,
        "screened_unique": len(deduped),
        "excluded_after_screen": excluded_after_screen,
        "final_included": len(clean_results),
        "queries_executed": len(angles),
    }

    if return_stats:
        return clean_results, formatted_text, stats
    return clean_results, formatted_text
