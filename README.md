# ResearchMate - Unified 7-Agent Academic Paper Engine

ResearchMate is an autonomous multi-agent academic research system coordinated by a **LangGraph Orchestrator** (`graph.py`). Every execution runs through all 7 specialized agents, generating diagrams and compiling a publication-grade **5–6 page Arial (9–10 pt) PDF** with strict APA 7th edition citations.

## Unified 7-Agent Architecture

1. **Researcher Agent** (`agents/researcher_agent.py`): Multi-angle Tavily advanced web search, URL deduplication, PRISMA-style retrieval stats, and bibliographic metadata enrichment.
2. **Extraction Agent** (`agents/extractor_agent.py`): Deep per-study extraction of research objectives, study designs, sample sizes, tools, exact quantitative metrics, and limitations.
3. **Fact Checker Agent** (`agents/fact_checker_agent.py`): Cross-audits extracted claims and numbers against primary source excerpts, stripping unsupported claims.
4. **Analysis Agent** (`agents/analysis_agent.py`): Clusters prior literature by theme, articulates explicit research gaps and research questions, builds a replicable methodology blueprint, and prepares verified chart specifications.
5. **Academic Writer Agent** (`agents/writer_agent.py`): Drafts the structured manuscript (`Title` 10–15 words with authors/affiliations, single-paragraph `Abstract` 150–250 words, `Introduction` ~10%, `Literature Review` 15–20% + Table 1, `Methodology` 15–20% + Figure 1, `Results` 20–25% + Table 2 + Figure 2 with no interpretation, `Discussion` 20–25%, `Conclusion` 1–3 paragraphs, and `References` in APA 7th style).
6. **Peer-Review Auditor Agent** (`agents/research_agent.py`): Audits word proportions, verifies strict separation of factual `Results` from `Discussion`, and verifies 1-to-1 APA citation consistency.
7. **PDF & Diagram Compiler Agent** (`agents/report_generator_agent.py`): Renders 300 DPI Arial diagrams via `matplotlib` (`tools/diagram_generator.py`) and compiles a calibrated 5–6 page Arial (9–10 pt) PDF (`tools/pdf_generator.py`).

## Run Commands

```powershell
# Test API connectivity
python test_apis.py

# Launch Streamlit UI
streamlit run app.py

# Run via CLI (both use the unified 7-agent pipeline)
python research_pipeline.py
python graph.py
```

## Output Artifacts

All generated papers are saved in `reports/`:
- Timestamped PDF: `reports/YYYYMMDD_HHMMSS_<topic>.pdf`
- Timestamped Text: `reports/YYYYMMDD_HHMMSS_<topic>.txt`
- Latest copies: `reports/research_report.pdf` and `reports/research_report.txt`
- Diagrams: `reports/diagrams/`
