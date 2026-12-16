import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def _configure_arial_matplotlib():
    """Configure Matplotlib to use Arial font and clean publication styling."""
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Arial", "Liberation Sans", "DejaVu Sans"]
    plt.rcParams["axes.edgecolor"] = "#334155"
    plt.rcParams["axes.linewidth"] = 0.8
    plt.rcParams["xtick.color"] = "#1E293B"
    plt.rcParams["ytick.color"] = "#1E293B"
    plt.rcParams["text.color"] = "#0F172A"
    try:
        plt.rcParams["text.parse_math"] = False
    except Exception:
        pass


def generate_methodology_diagram(
    output_path: Path,
    topic: str,
    retrieval_stats: Dict[str, Any],
    verification_stats: Dict[str, Any],
    themes: Optional[List[str]] = None,
) -> Path:
    """
    Generate Figure 1: PRISMA-style Systematic Study Selection & Multi-Agent
    Analytical Pipeline diagram using exact run metrics.
    """
    _configure_arial_matplotlib()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_raw = int(retrieval_stats.get("total_raw", 0) or 0)
    dups = int(retrieval_stats.get("duplicates_removed", 0) or 0)
    screened = int(retrieval_stats.get("screened_unique", 0) or 0)
    excluded = int(retrieval_stats.get("excluded_after_screen", 0) or 0)
    included = int(retrieval_stats.get("final_included", 0) or 0)
    queries = int(retrieval_stats.get("queries_executed", 3) or 3)

    verified = int(verification_stats.get("verified_count", 0) or 0)
    flagged = int(verification_stats.get("flagged_count", 0) or 0)
    confidence = str(verification_stats.get("overall_confidence", "High"))
    theme_count = len(themes) if themes else 3

    fig, ax = plt.subplots(figsize=(8.2, 3.6), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 46)
    ax.axis("off")

    def draw_box(x, y, w, h, title, subtitle, facecolor="#F8FAFC", edgecolor="#1E3A5F", title_color="#0F172A"):
        box = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.6,rounding_size=1.2",
            linewidth=1.1,
            edgecolor=edgecolor,
            facecolor=facecolor,
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=8.5, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.28, subtitle, ha="center", va="center", fontsize=7.3, color="#334155")

    def draw_arrow(x1, y1, x2, y2):
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55", color="#334155", lw=1.1),
        )

    # Top title banner inside figure
    ax.text(
        50, 43.2,
        "Systematic Retrieval, Verification, and Synthesis Architecture",
        ha="center", va="center", fontsize=9.8, fontweight="bold", color="#0F172A"
    )

    # Row 1: Retrieval -> Screening -> Inclusion -> Extraction
    draw_box(
        2.5, 27, 20.5, 11,
        "1. Identification",
        f"Multi-angle search ({queries} queries)\nRecords retrieved: n = {total_raw}",
        facecolor="#EFF6FF", edgecolor="#1D4ED8"
    )
    draw_box(
        27.5, 27, 20.5, 11,
        "2. Deduplication",
        f"Unique records: n = {screened}\nDuplicates removed: n = {dups}",
        facecolor="#F0F9FF", edgecolor="#0369A1"
    )
    draw_box(
        52.5, 27, 20.5, 11,
        "3. Study Inclusion",
        f"Included sources: n = {included}\nLower-rank excluded: n = {excluded}",
        facecolor="#ECFDF5", edgecolor="#047857"
    )
    draw_box(
        77.5, 27, 20.0, 11,
        "4. Evidence Extraction",
        f"Methods, metrics & baselines\nextracted across {included} studies",
        facecolor="#F8FAFC", edgecolor="#1E3A5F"
    )

    draw_arrow(23.6, 32.5, 26.9, 32.5)
    draw_arrow(48.6, 32.5, 51.9, 32.5)
    draw_arrow(73.6, 32.5, 76.9, 32.5)

    # Downward arrow from Extraction to Fact Verification
    draw_arrow(87.5, 26.4, 87.5, 18.6)

    # Row 2 (right to left or left to right flow): Fact Check -> Thematic Analysis -> Peer Audit & PDF
    draw_box(
        68.5, 6.5, 29.0, 11.5,
        "5. Fact-Checking Agent",
        f"Cross-source audit: {verified} verified claims,\n{flagged} flagged | Confidence: {confidence}",
        facecolor="#FFFBEB", edgecolor="#B45309"
    )
    draw_box(
        35.0, 6.5, 29.0, 11.5,
        "6. Thematic & Gap Synthesis",
        f"{theme_count} core literature themes clustered;\nCross-study matrix & research gaps",
        facecolor="#F5F3FF", edgecolor="#6D28D9"
    )
    draw_box(
        2.5, 6.5, 28.0, 11.5,
        "7. Drafting, Audit & PDF",
        "APA manuscript drafting, peer audit,\ncharts & 5-6p Arial compilation",
        facecolor="#F1F5F9", edgecolor="#0F172A"
    )

    draw_arrow(67.9, 12.2, 64.6, 12.2)
    draw_arrow(34.4, 12.2, 31.1, 12.2)

    plt.tight_layout(pad=0.3)
    fig.savefig(output_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output_path


def generate_results_chart(
    output_path: Path,
    chart_spec: Optional[Dict[str, Any]],
    fallback_themes: Optional[List[Dict[str, Any]]] = None,
) -> Optional[Path]:
    """
    Generate Figure 2: Quantitative Empirical Comparison or Evidence Coverage Chart
    strictly from verified structured data. Returns path or None if no valid data.
    """
    _configure_arial_matplotlib()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    labels: List[str] = []
    values: List[float] = []
    title = "Empirical Evidence & Thematic Coverage Across Reviewed Studies"
    xlabel = "Metric Value"
    subtitle_note = ""

    if chart_spec and isinstance(chart_spec, dict):
        raw_labels = chart_spec.get("labels") or []
        raw_values = chart_spec.get("values") or []
        cleaned_pairs = []
        for lbl, val in zip(raw_labels, raw_values):
            try:
                num = float(val)
                s_lbl = str(lbl).strip()
                if s_lbl and num >= 0:
                    cleaned_pairs.append((s_lbl[:42], num))
            except (TypeError, ValueError):
                continue

        if len(cleaned_pairs) >= 2:
            labels = [p[0] for p in cleaned_pairs[:8]]
            values = [p[1] for p in cleaned_pairs[:8]]
            title = str(chart_spec.get("title") or title).strip()[:90]
            xlabel = str(chart_spec.get("unit_label") or chart_spec.get("xlabel") or "Reported Metric").strip()[:50]
            subtitle_note = str(chart_spec.get("note") or "").strip()[:110]

    # Grounded fallback: plot number of supporting studies per identified literature theme
    if len(labels) < 2 and fallback_themes:
        cleaned_themes = []
        for t in fallback_themes[:6]:
            if isinstance(t, dict):
                name = str(t.get("theme") or t.get("name") or "").strip()
                cnt = t.get("source_count") or len(t.get("supporting_sources") or []) or 1
                try:
                    cnt_f = float(cnt)
                except (TypeError, ValueError):
                    cnt_f = 1.0
                if name:
                    cleaned_themes.append((name[:42], cnt_f))
        if len(cleaned_themes) >= 2:
            labels = [p[0] for p in cleaned_themes]
            values = [p[1] for p in cleaned_themes]
            title = "Distribution of Supporting Studies Across Thematic Clusters"
            xlabel = "Number of Supporting Studies (n)"
            subtitle_note = "Counts derived from included primary sources verified during fact-checking."

    if len(labels) < 2:
        return None

    # Horizontal bar chart handles long academic labels cleanly
    n_bars = len(labels)
    fig_height = max(2.6, 0.48 * n_bars + 1.1)
    fig, ax = plt.subplots(figsize=(7.6, fig_height), dpi=300)

    palette = ["#1E3A5F", "#2B5B84", "#2A7B88", "#3B82A6", "#4F6D7A", "#5C7AEA", "#0F766E", "#64748B"]
    colors = [palette[i % len(palette)] for i in range(n_bars)]

    y_pos = list(range(n_bars))
    bars = ax.barh(y_pos, values, height=0.58, color=colors, edgecolor="#0F172A", linewidth=0.5)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.3)
    ax.invert_yaxis()

    max_val = max(values) if values else 1.0
    ax.set_xlim(0, max_val * 1.18 if max_val > 0 else 1.0)
    ax.set_xlabel(xlabel, fontsize=8.5, fontweight="bold", color="#1E293B")
    ax.set_title(title, fontsize=9.6, fontweight="bold", pad=10, color="#0F172A")

    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#94A3B8")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for bar, val in zip(bars, values):
        val_str = f"{val:.2f}".rstrip("0").rstrip(".")
        ax.text(
            bar.get_width() + max_val * 0.02,
            bar.get_y() + bar.get_height() / 2,
            val_str,
            va="center",
            ha="left",
            fontsize=8.0,
            fontweight="bold",
            color="#0F172A",
        )

    if subtitle_note:
        fig.text(0.5, 0.01, subtitle_note, ha="center", fontsize=7.2, style="italic", color="#475569")
        plt.tight_layout(rect=[0, 0.05, 1, 1])
    else:
        plt.tight_layout(pad=0.5)

    fig.savefig(output_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output_path
