import sys
from typing import Any, Dict, List, Optional, TypedDict

# Ensure UTF-8 output on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from langgraph.graph import END, START, StateGraph
from config import DEFAULT_AFFILIATION, DEFAULT_AUTHORS
from agents import (
    run_analysis_agent,
    run_extractor_agent,
    run_fact_checker_agent,
    run_peer_reviewer_agent,
    run_report_generator_agent,
    run_researcher_agent,
    run_writer_agent,
)


class ResearchState(TypedDict):
    topic: str
    max_sources: int
    authors: str
    affiliation: str
    raw_sources: List[Dict[str, Any]]
    retrieval_stats: Dict[str, Any]
    research_data: str
    extracted_facts: str
    fact_check_results: str
    verification_stats: Dict[str, Any]
    analysis_data: Dict[str, Any]
    draft_paper: Dict[str, Any]
    peer_audit_notes: List[str]
    final_paper: Dict[str, Any]
    final_report: str
    report_path: Optional[str]
    pdf_path: Optional[str]
    page_count: int
    body_font_size: float
    figure_paths: List[str]
    agent_logs: List[Dict[str, str]]
    error: Optional[str]


# ============================================================================
# AGENT NODES (ALL 7 SPECIALIZED AGENTS)
# ============================================================================

def researcher_node(state: ResearchState) -> Dict[str, Any]:
    """Agent 1: Literature & Web Researcher Agent (Tavily API)."""
    topic = state.get("topic", "").strip()
    max_sources = int(state.get("max_sources", 6) or 6)
    logs = list(state.get("agent_logs", []))

    print(f"\n[Agent 1: Researcher Agent] Running multi-angle search for: '{topic}'...")
    try:
        sources, research_data, stats = run_researcher_agent(topic, max_results=max_sources)
        if not sources:
            msg = "No research papers or scholarly sources could be retrieved for this topic."
            logs.append({"agent": "1. Researcher Agent", "status": "warning", "message": msg})
            return {
                "raw_sources": [],
                "retrieval_stats": stats,
                "research_data": "",
                "error": msg,
                "agent_logs": logs,
            }

        logs.append({
            "agent": "1. Researcher Agent",
            "status": "success",
            "message": (
                f"Retrieved {stats.get('total_raw', len(sources))} records across "
                f"{stats.get('queries_executed', 3)} academic queries; included {len(sources)} unique sources."
            ),
        })
        return {
            "raw_sources": sources,
            "retrieval_stats": stats,
            "research_data": research_data,
            "error": None,
            "agent_logs": logs,
        }
    except Exception as e:
        msg = f"Search failed: {e}"
        print(f"[Error in Researcher Agent]: {msg}")
        logs.append({"agent": "1. Researcher Agent", "status": "error", "message": msg})
        return {"raw_sources": [], "research_data": "", "error": msg, "agent_logs": logs}


def extractor_node(state: ResearchState) -> Dict[str, Any]:
    """Agent 2: Evidence & Quantitative Extraction Agent."""
    if state.get("error"):
        return {}

    topic = state.get("topic", "")
    research_data = state.get("research_data", "")
    sources = state.get("raw_sources", [])
    logs = list(state.get("agent_logs", []))

    print("\n[Agent 2: Extraction Agent] Extracting bibliographic metadata, methods, and exact metrics...")
    try:
        extracted = run_extractor_agent(topic, research_data, sources=sources)
        logs.append({
            "agent": "2. Extraction Agent",
            "status": "success",
            "message": f"Extracted structured study designs, metrics, and APA metadata across {len(sources)} sources.",
        })
        return {"extracted_facts": extracted, "agent_logs": logs}
    except Exception as e:
        msg = f"Extraction failed: {e}"
        print(f"[Error in Extraction Agent]: {msg}")
        logs.append({"agent": "2. Extraction Agent", "status": "error", "message": msg})
        return {"error": msg, "agent_logs": logs}


def fact_checker_node(state: ResearchState) -> Dict[str, Any]:
    """Agent 3: Rigorous Fact Checker Agent."""
    if state.get("error"):
        return {}

    topic = state.get("topic", "")
    extracted_facts = state.get("extracted_facts", "")
    research_data = state.get("research_data", "")
    logs = list(state.get("agent_logs", []))

    print("\n[Agent 3: Fact Checker Agent] Cross-auditing claims and statistics against source excerpts...")
    try:
        verified_dossier, ver_stats = run_fact_checker_agent(topic, extracted_facts, research_data)
        logs.append({
            "agent": "3. Fact Checker Agent",
            "status": "success",
            "message": (
                f"Verified {ver_stats.get('verified_count', 0)} claims "
                f"({ver_stats.get('flagged_count', 0)} flagged) | Confidence: {ver_stats.get('overall_confidence', 'High')}."
            ),
        })
        return {
            "fact_check_results": verified_dossier,
            "verification_stats": ver_stats,
            "agent_logs": logs,
        }
    except Exception as e:
        msg = f"Fact checking failed: {e}"
        print(f"[Error in Fact Checker Agent]: {msg}")
        logs.append({"agent": "3. Fact Checker Agent", "status": "error", "message": msg})
        return {"error": msg, "agent_logs": logs}


def analysis_node(state: ResearchState) -> Dict[str, Any]:
    """Agent 4: Thematic Synthesis & Comparative Analysis Agent."""
    if state.get("error"):
        return {}

    topic = state.get("topic", "")
    verified_facts = state.get("fact_check_results") or state.get("extracted_facts", "")
    retrieval_stats = state.get("retrieval_stats", {})
    verification_stats = state.get("verification_stats", {})
    logs = list(state.get("agent_logs", []))

    print("\n[Agent 4: Analysis Agent] Clustering literature themes, identifying gaps, and structuring chart specs...")
    try:
        analysis_data = run_analysis_agent(
            topic=topic,
            verified_facts=verified_facts,
            retrieval_stats=retrieval_stats,
            verification_stats=verification_stats,
        )
        theme_count = len(analysis_data.get("thematic_clusters") or [])
        logs.append({
            "agent": "4. Analysis Agent",
            "status": "success",
            "message": f"Synthesized {theme_count} thematic clusters, research questions, replicable protocol, and figure metrics.",
        })
        return {"analysis_data": analysis_data, "agent_logs": logs}
    except Exception as e:
        msg = f"Analysis failed: {e}"
        print(f"[Error in Analysis Agent]: {msg}")
        logs.append({"agent": "4. Analysis Agent", "status": "error", "message": msg})
        return {"error": msg, "agent_logs": logs}


def writer_node(state: ResearchState) -> Dict[str, Any]:
    """Agent 5: Academic Paper Drafting Agent."""
    if state.get("error"):
        return {}

    topic = state.get("topic", "")
    verified_facts = state.get("fact_check_results") or state.get("extracted_facts", "")
    analysis_data = state.get("analysis_data", {})
    sources = state.get("raw_sources", [])
    retrieval_stats = state.get("retrieval_stats", {})
    verification_stats = state.get("verification_stats", {})
    authors = state.get("authors") or DEFAULT_AUTHORS
    affiliation = state.get("affiliation") or DEFAULT_AFFILIATION
    logs = list(state.get("agent_logs", []))

    print("\n[Agent 5: Academic Writer Agent] Drafting structured manuscript (Title through APA References)...")
    try:
        draft = run_writer_agent(
            topic=topic,
            verified_facts=verified_facts,
            analysis_data=analysis_data,
            sources=sources,
            retrieval_stats=retrieval_stats,
            verification_stats=verification_stats,
            authors=authors,
            affiliation=affiliation,
        )
        logs.append({
            "agent": "5. Academic Writer Agent",
            "status": "success",
            "message": f"Drafted full structured manuscript: '{draft.get('title', topic)}'.",
        })
        return {"draft_paper": draft, "agent_logs": logs}
    except Exception as e:
        msg = f"Manuscript drafting failed: {e}"
        print(f"[Error in Writer Agent]: {msg}")
        logs.append({"agent": "5. Academic Writer Agent", "status": "error", "message": msg})
        return {"error": msg, "agent_logs": logs}


def peer_reviewer_node(state: ResearchState) -> Dict[str, Any]:
    """Agent 6: Peer-Review & Structural Auditor Agent."""
    if state.get("error"):
        return {}

    topic = state.get("topic", "")
    draft = state.get("draft_paper", {})
    verified_facts = state.get("fact_check_results") or state.get("extracted_facts", "")
    sources = state.get("raw_sources", [])
    logs = list(state.get("agent_logs", []))

    print("\n[Agent 6: Peer-Review Auditor Agent] Auditing section proportions, Results purity, and APA consistency...")
    try:
        audit_result = run_peer_reviewer_agent(
            topic=topic,
            draft_paper=draft,
            verified_facts=verified_facts,
            sources=sources,
        )
        revised_paper = audit_result.get("paper", draft)
        notes = audit_result.get("audit_notes", [])
        logs.append({
            "agent": "6. Peer-Review Auditor Agent",
            "status": "success",
            "message": f"Completed structural, Results-purity, and APA citation audit ({len(notes)} checks logged).",
        })
        return {
            "draft_paper": revised_paper,
            "peer_audit_notes": notes,
            "agent_logs": logs,
        }
    except Exception as e:
        msg = f"Peer review failed: {e}"
        print(f"[Error in Peer-Review Agent]: {msg}")
        logs.append({"agent": "6. Peer-Review Auditor Agent", "status": "error", "message": msg})
        return {"error": msg, "agent_logs": logs}


def report_generator_node(state: ResearchState) -> Dict[str, Any]:
    """Agent 7: Diagram Generation & Arial 5-6 Page PDF Compiler Agent."""
    if state.get("error"):
        return {}

    topic = state.get("topic", "")
    paper = state.get("draft_paper", {})
    analysis_data = state.get("analysis_data", {})
    retrieval_stats = state.get("retrieval_stats", {})
    verification_stats = state.get("verification_stats", {})
    sources = state.get("raw_sources", [])
    logs = list(state.get("agent_logs", []))

    print("\n[Agent 7: PDF & Diagram Compiler Agent] Generating figures and compiling Arial 5-6 page PDF...")
    try:
        compiled = run_report_generator_agent(
            topic=topic,
            paper_dict=paper,
            analysis_data=analysis_data,
            retrieval_stats=retrieval_stats,
            verification_stats=verification_stats,
            sources=sources,
        )
        logs.append({
            "agent": "7. PDF & Diagram Compiler Agent",
            "status": "success",
            "message": (
                f"Compiled {compiled['page_count']}-page Arial ({compiled['body_font_size']}pt) PDF "
                f"with {len(compiled['figure_paths'])} academic diagrams."
            ),
        })
        return {
            "final_paper": compiled["paper"],
            "final_report": compiled["plain_text"],
            "report_path": compiled["txt_path"],
            "pdf_path": compiled["pdf_path"],
            "page_count": compiled["page_count"],
            "body_font_size": compiled["body_font_size"],
            "figure_paths": compiled["figure_paths"],
            "agent_logs": logs,
        }
    except Exception as e:
        msg = f"PDF compilation failed: {e}"
        print(f"[Error in Report Generator Agent]: {msg}")
        logs.append({"agent": "7. PDF & Diagram Compiler Agent", "status": "error", "message": msg})
        return {"error": msg, "agent_logs": logs}


# ============================================================================
# ORCHESTRATOR ROUTING LOGIC
# ============================================================================

def orchestrator_search_router(state: ResearchState) -> str:
    """Abort workflow immediately if search produced no usable sources."""
    if state.get("error") or not state.get("raw_sources"):
        print("[Orchestrator] Halting workflow: Search returned no usable sources.")
        return END
    return "continue"


def orchestrator_pipeline_router(state: ResearchState) -> str:
    """Check for errors at every inter-agent transition."""
    if state.get("error"):
        print(f"[Orchestrator] Halting workflow due to error: {state.get('error')}")
        return END
    return "continue"


# ============================================================================
# LANGGRAPH WORKFLOW DEFINITION
# ============================================================================

def build_orchestrator_graph():
    """Build and compile the unified 7-Agent LangGraph Research Workflow."""
    workflow = StateGraph(ResearchState)

    workflow.add_node("researcher_agent", researcher_node)
    workflow.add_node("extractor_agent", extractor_node)
    workflow.add_node("fact_checker_agent", fact_checker_node)
    workflow.add_node("analysis_agent", analysis_node)
    workflow.add_node("writer_agent", writer_node)
    workflow.add_node("peer_reviewer_agent", peer_reviewer_node)
    workflow.add_node("report_generator_agent", report_generator_node)

    workflow.add_edge(START, "researcher_agent")

    workflow.add_conditional_edges(
        "researcher_agent",
        orchestrator_search_router,
        {"continue": "extractor_agent", END: END},
    )
    workflow.add_conditional_edges(
        "extractor_agent",
        orchestrator_pipeline_router,
        {"continue": "fact_checker_agent", END: END},
    )
    workflow.add_conditional_edges(
        "fact_checker_agent",
        orchestrator_pipeline_router,
        {"continue": "analysis_agent", END: END},
    )
    workflow.add_conditional_edges(
        "analysis_agent",
        orchestrator_pipeline_router,
        {"continue": "writer_agent", END: END},
    )
    workflow.add_conditional_edges(
        "writer_agent",
        orchestrator_pipeline_router,
        {"continue": "peer_reviewer_agent", END: END},
    )
    workflow.add_conditional_edges(
        "peer_reviewer_agent",
        orchestrator_pipeline_router,
        {"continue": "report_generator_agent", END: END},
    )
    workflow.add_edge("report_generator_agent", END)

    return workflow.compile()


def _create_initial_state(
    topic: str,
    max_sources: int = 6,
    authors: str = DEFAULT_AUTHORS,
    affiliation: str = DEFAULT_AFFILIATION,
) -> ResearchState:
    return {
        "topic": topic,
        "max_sources": max_sources,
        "authors": authors or DEFAULT_AUTHORS,
        "affiliation": affiliation or DEFAULT_AFFILIATION,
        "raw_sources": [],
        "retrieval_stats": {},
        "research_data": "",
        "extracted_facts": "",
        "fact_check_results": "",
        "verification_stats": {},
        "analysis_data": {},
        "draft_paper": {},
        "peer_audit_notes": [],
        "final_paper": {},
        "final_report": "",
        "report_path": None,
        "pdf_path": None,
        "page_count": 0,
        "body_font_size": 9.5,
        "figure_paths": [],
        "agent_logs": [],
        "error": None,
    }


def run_graph_research(
    topic: str,
    max_sources: int = 6,
    authors: str = DEFAULT_AUTHORS,
    affiliation: str = DEFAULT_AFFILIATION,
) -> ResearchState:
    """Run the complete 7-agent LangGraph workflow synchronously."""
    compiled_graph = build_orchestrator_graph()
    initial_state = _create_initial_state(topic, max_sources=max_sources, authors=authors, affiliation=affiliation)
    return compiled_graph.invoke(initial_state)


def stream_graph_research(
    topic: str,
    max_sources: int = 6,
    authors: str = DEFAULT_AUTHORS,
    affiliation: str = DEFAULT_AFFILIATION,
):
    """Stream updates from each of the 7 agent nodes in real time."""
    compiled_graph = build_orchestrator_graph()
    initial_state = _create_initial_state(topic, max_sources=max_sources, authors=authors, affiliation=affiliation)
    for chunk in compiled_graph.stream(initial_state):
        yield chunk


if __name__ == "__main__":
    print("=" * 70)
    print("ResearchMate - Unified 7-Agent Academic Paper Orchestrator")
    print("=" * 70)

    user_topic = input("Enter your research topic: ").strip()
    if not user_topic:
        print("Please enter a valid research topic.")
        sys.exit(0)

    print(f"\n[Orchestrator] Starting 7-agent research workflow for: '{user_topic}'...")
    result = run_graph_research(user_topic, max_sources=6)

    if result.get("error"):
        print(f"\n[ORCHESTRATOR ERROR]: {result['error']}")
    else:
        print("\n" + "=" * 70)
        print(f"PDF GENERATED: {result.get('pdf_path')} ({result.get('page_count')} pages, Arial {result.get('body_font_size')}pt)")
        print(f"TXT ARCHIVE:   {result.get('report_path')}")
        print("Latest copies: reports/research_report.pdf & reports/research_report.txt")
        print("=" * 70)
