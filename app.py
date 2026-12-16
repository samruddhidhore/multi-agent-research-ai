import html
import sys
import time
from pathlib import Path
import streamlit as st

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from config import DEFAULT_AFFILIATION, DEFAULT_AUTHORS, REPORTS_DIR, validate_environment
from graph import stream_graph_research

st.set_page_config(
    page_title="ResearchMate - Multi-Agent Academic Paper Engine",
    layout="centered",
)

# Formal Academic Document Styling (Arial Typography, Zero Emojis)
st.markdown("""
<style>
    .paper-sheet {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 4px;
        padding: 32px 36px;
        font-family: Arial, Helvetica, sans-serif;
        font-size: 9.8pt;
        line-height: 1.55;
        color: #0f172a;
        white-space: pre-wrap;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.08), 0 2px 4px -2px rgba(0, 0, 0, 0.05);
        margin-top: 15px;
        margin-bottom: 20px;
    }
    .metrics-bar {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 12px 16px;
        margin-bottom: 14px;
        font-family: Arial, Helvetica, sans-serif;
        font-size: 0.92rem;
        color: #1e293b;
    }
    .stButton button {
        font-weight: 600;
        border-radius: 4px;
        height: 46px;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.subheader("System Status")
    env_status = validate_environment()
    if env_status["gemini"] and env_status["tavily"]:
        st.success("APIs Connected and Active (7-Agent Mode)")
    else:
        st.error("API Keys Missing in .env")

    st.markdown("---")
    st.subheader("Research Scope")
    papers_count = st.slider(
        "Number of Sources to Synthesize:",
        min_value=4,
        max_value=10,
        value=6,
        step=1,
        help="Unique primary sources retrieved across multi-angle academic queries.",
    )
    author_input = st.text_input("Author Name(s):", value=DEFAULT_AUTHORS)
    affiliation_input = st.text_input("Affiliation:", value=DEFAULT_AFFILIATION)
    st.caption("Output: 5-6 Page Publication PDF (Arial 9-10 pt, APA Style, Diagrams)")

    st.markdown("---")
    st.subheader("Archived Papers")
    saved_pdfs = sorted(
        [f for f in REPORTS_DIR.glob("*.pdf") if f.name != "research_report.pdf"],
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    saved_texts = sorted(
        [f for f in REPORTS_DIR.glob("*.txt") if f.name != "research_report.txt"],
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    archived_items = saved_pdfs if saved_pdfs else saved_texts
    if archived_items:
        selected_report = st.selectbox(
            "Open archived paper:",
            options=["None"] + [p.name for p in archived_items],
            index=0,
        )
    else:
        st.caption("No archived papers.")
        selected_report = "None"


# Header
st.title("ResearchMate")
st.caption("Unified 7-Agent LangGraph Academic Literature Review and PDF Paper Engine")

# View previous paper if selected
if selected_report != "None":
    report_file = REPORTS_DIR / selected_report
    if report_file.exists():
        st.info(f"Viewing Archived Paper: {selected_report}")
        if report_file.suffix.lower() == ".pdf":
            pdf_bytes = report_file.read_bytes()
            st.download_button(
                label="Download Archived PDF",
                data=pdf_bytes,
                file_name=selected_report,
                mime="application/pdf",
                use_container_width=True,
            )
            txt_partner = report_file.with_suffix(".txt")
            if txt_partner.exists():
                saved_text = txt_partner.read_text(encoding="utf-8")
                words = len(saved_text.split())
                st.markdown(
                    f'<div class="metrics-bar"><b>Archived PDF:</b> {selected_report} | <b>Words:</b> {words}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(f'<div class="paper-sheet">{html.escape(saved_text)}</div>', unsafe_allow_html=True)
        else:
            saved_text = report_file.read_text(encoding="utf-8")
            words = len(saved_text.split())
            st.markdown(
                f'<div class="metrics-bar"><b>Document Length:</b> {words} words | <b>Source:</b> {selected_report}</div>',
                unsafe_allow_html=True,
            )
            st.markdown(f'<div class="paper-sheet">{html.escape(saved_text)}</div>', unsafe_allow_html=True)
            st.download_button(
                label="Download Archived Text (.txt)",
                data=saved_text,
                file_name=selected_report,
                mime="text/plain",
                use_container_width=True,
            )
        st.markdown("---")

# Topic Input
topic = st.text_input(
    "Research Topic / Inquiry:",
    placeholder="e.g. Federated Learning Privacy Preservation in Healthcare IoT, Post-Quantum Cryptography...",
    label_visibility="visible",
)

start_clicked = st.button("Generate 7-Agent Academic Paper (PDF)", type="primary", use_container_width=True)

NODE_LABELS = {
    "researcher_agent": "Agent 1/7 (Researcher): Multi-angle academic search & deduplication",
    "extractor_agent": "Agent 2/7 (Extractor): Extracting designs, metrics, and APA metadata",
    "fact_checker_agent": "Agent 3/7 (Fact Checker): Cross-verifying claims against source excerpts",
    "analysis_agent": "Agent 4/7 (Analysis): Clustering themes, research gaps & chart specs",
    "writer_agent": "Agent 5/7 (Writer): Drafting full manuscript (Title to APA References)",
    "peer_reviewer_agent": "Agent 6/7 (Peer Reviewer): Auditing proportions, Results purity & APA",
    "report_generator_agent": "Agent 7/7 (Compiler): Rendering diagrams & Arial 5-6 page PDF",
}

if start_clicked:
    if not topic.strip():
        st.warning("Please enter a research topic.")
    elif not env_status["gemini"] or not env_status["tavily"]:
        st.error("API keys missing. Please verify GEMINI_API_KEY and TAVILY_API_KEY in .env.")
    else:
        search_topic = topic.strip()
        t0 = time.time()

        status_box = st.status(
            f"Running 7-Agent Research Pipeline across {papers_count} sources (may take 1-4 minutes for deep synthesis)...",
            expanded=True,
        )

        merged_state = {}
        try:
            for chunk in stream_graph_research(
                topic=search_topic,
                max_sources=papers_count,
                authors=author_input.strip() or DEFAULT_AUTHORS,
                affiliation=affiliation_input.strip() or DEFAULT_AFFILIATION,
            ):
                for node_name, node_update in chunk.items():
                    if isinstance(node_update, dict):
                        merged_state.update(node_update)
                    label = NODE_LABELS.get(node_name, node_name)
                    logs = (node_update or {}).get("agent_logs", [])
                    latest_msg = logs[-1]["message"] if logs else "Completed."
                    status_box.write(f"**{label}** — {latest_msg}")

            elapsed = time.time() - t0
            if merged_state.get("error"):
                status_box.update(label="Multi-Agent Pipeline Halted", state="error", expanded=True)
                st.error(merged_state["error"])
            else:
                sources = merged_state.get("raw_sources", [])
                report_text = merged_state.get("final_report", "")
                pdf_path_str = merged_state.get("pdf_path")
                page_count = merged_state.get("page_count", 0)
                font_size = merged_state.get("body_font_size", 9.5)
                figure_paths = merged_state.get("figure_paths", [])
                audit_notes = merged_state.get("peer_audit_notes", [])
                words = len(report_text.split())

                status_box.update(
                    label=f"7-Agent Synthesis Complete: {page_count}-page Arial PDF built in {elapsed:.1f}s",
                    state="complete",
                    expanded=False,
                )

                st.markdown(
                    f'<div class="metrics-bar">'
                    f'<b>PDF Pages:</b> {page_count} pages (Arial {font_size}pt) | '
                    f'<b>Word Count:</b> {words} words | '
                    f'<b>Sources:</b> {len(sources)} | '
                    f'<b>Diagrams:</b> {len(figure_paths)} | '
                    f'<b>Time:</b> {elapsed:.1f}s'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                col1, col2 = st.columns(2)
                with col1:
                    if pdf_path_str and Path(pdf_path_str).exists():
                        pdf_bytes = Path(pdf_path_str).read_bytes()
                        st.download_button(
                            label="Download Academic Research Paper (.pdf)",
                            data=pdf_bytes,
                            file_name=Path(pdf_path_str).name,
                            mime="application/pdf",
                            use_container_width=True,
                        )
                with col2:
                    st.download_button(
                        label="Download Plain Text Copy (.txt)",
                        data=report_text,
                        file_name=f"academic_paper_{int(time.time())}.txt",
                        mime="text/plain",
                        use_container_width=True,
                    )

                if figure_paths:
                    with st.expander(f"Generated Diagrams & Figures ({len(figure_paths)})", expanded=True):
                        for fig_p in figure_paths:
                            if Path(fig_p).exists():
                                st.image(fig_p, use_container_width=True)

                st.subheader("Academic Research Paper Preview")
                st.markdown(f'<div class="paper-sheet">{html.escape(report_text)}</div>', unsafe_allow_html=True)

                if audit_notes or merged_state.get("agent_logs"):
                    with st.expander("Multi-Agent Execution Trace & Peer-Review Audit"):
                        for log in merged_state.get("agent_logs", []):
                            st.write(f"- **{log.get('agent')}** [{log.get('status')}]: {log.get('message')}")
                        if audit_notes:
                            st.write("**Peer-Review Audit Notes:**")
                            for note in audit_notes:
                                st.write(f"  - {note}")

                if sources:
                    with st.expander(f"Bibliographic Sources ({len(sources)} Studies)"):
                        for s in sources:
                            idx = s.get("index", 1)
                            st.write(f"**Study [{idx}]: {s.get('title', 'Research Study')}** ({s.get('year', 'n.d.')})")
                            st.write(f"URL: {s.get('url', '#')}")
                            st.caption(s.get("content", "")[:450] + "...")
                            st.write("---")

        except Exception as e:
            status_box.update(label="System Error", state="error", expanded=True)
            st.error(f"Error during multi-agent execution: {e}")
