import sys
import time
from typing import Any, Dict

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from config import DEFAULT_AFFILIATION, DEFAULT_AUTHORS
from graph import run_graph_research


def run_multi_agent_research(
    topic: str,
    max_sources: int = 6,
    authors: str = DEFAULT_AUTHORS,
    affiliation: str = DEFAULT_AFFILIATION,
) -> Dict[str, Any]:
    """
    Unified Academic Research Paper Engine powered by the 7-Agent LangGraph Orchestrator.
    Executes all 7 specialized agents and compiles a 5-6 page Arial PDF with diagrams.
    """
    t0 = time.time()
    state = run_graph_research(
        topic=topic,
        max_sources=max_sources,
        authors=authors,
        affiliation=affiliation,
    )
    duration = time.time() - t0

    if state.get("error"):
        return {
            "success": False,
            "topic": topic,
            "error": state["error"],
            "report": "",
            "paper": {},
            "sources": state.get("raw_sources", []),
            "report_path": None,
            "pdf_path": None,
            "page_count": 0,
            "body_font_size": 9.5,
            "figure_paths": [],
            "agent_logs": state.get("agent_logs", []),
            "retrieval_stats": state.get("retrieval_stats", {}),
            "verification_stats": state.get("verification_stats", {}),
            "peer_audit_notes": state.get("peer_audit_notes", []),
            "duration": duration,
        }

    return {
        "success": True,
        "topic": topic,
        "report": state.get("final_report", ""),
        "paper": state.get("final_paper", {}),
        "sources": state.get("raw_sources", []),
        "report_path": state.get("report_path"),
        "pdf_path": state.get("pdf_path"),
        "page_count": state.get("page_count", 0),
        "body_font_size": state.get("body_font_size", 9.5),
        "figure_paths": state.get("figure_paths", []),
        "agent_logs": state.get("agent_logs", []),
        "retrieval_stats": state.get("retrieval_stats", {}),
        "verification_stats": state.get("verification_stats", {}),
        "peer_audit_notes": state.get("peer_audit_notes", []),
        "duration": duration,
        "error": None,
    }


# Backwards-compatible alias so all callers use the unified multi-agent pipeline
fast_research = run_multi_agent_research


def run_research():
    """CLI Runner for the unified 7-agent research pipeline."""
    print("=================================================================")
    print("RESEARCHMATE - 7-AGENT ACADEMIC RESEARCH PAPER ENGINE")
    print("=================================================================")

    topic = input("\nEnter research topic: ").strip()
    if not topic:
        print("Please enter a valid research topic.")
        return

    print(f"\n[Initiating 7-Agent Systematic Review] Topic: '{topic}'...")
    res = run_multi_agent_research(topic, max_sources=6)

    if not res["success"]:
        print(f"\n[ERROR] {res['error']}")
        return

    word_count = len(res["report"].split())
    print(f"\n[SUCCESS] Completed in {res['duration']:.2f} seconds.")
    print(
        f"Volume: {word_count} words | PDF Pages: {res['page_count']} pages "
        f"(Arial {res['body_font_size']}pt) | Sources: {len(res['sources'])}"
    )
    print("\nAgent Execution Trace:")
    for log in res.get("agent_logs", []):
        print(f"  - [{log.get('status', '').upper()}] {log.get('agent')}: {log.get('message')}")
    print(f"\nPDF saved to: {res['pdf_path']}")
    print(f"TXT saved to: {res['report_path']}")


if __name__ == "__main__":
    run_research()
