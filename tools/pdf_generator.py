import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from PIL import Image as PILImage

from config import ARIAL_FONT_PATHS, PDF_TARGET_MAX_PAGES, PDF_TARGET_MIN_PAGES


_FONTS_REGISTERED = False
_FONT_FAMILY = {
    "regular": "Helvetica",
    "bold": "Helvetica-Bold",
    "italic": "Helvetica-Oblique",
    "bold_italic": "Helvetica-BoldOblique",
}


def register_arial_fonts() -> Dict[str, str]:
    """Register Windows Arial TrueType fonts with ReportLab."""
    global _FONTS_REGISTERED, _FONT_FAMILY
    if _FONTS_REGISTERED:
        return _FONT_FAMILY

    reg = ARIAL_FONT_PATHS.get("regular", "")
    bold = ARIAL_FONT_PATHS.get("bold", "")
    ital = ARIAL_FONT_PATHS.get("italic", "")
    bital = ARIAL_FONT_PATHS.get("bold_italic", "")

    if reg and os.path.exists(reg):
        pdfmetrics.registerFont(TTFont("Arial", reg))
        pdfmetrics.registerFont(TTFont("Arial-Bold", bold if os.path.exists(bold) else reg))
        pdfmetrics.registerFont(TTFont("Arial-Italic", ital if os.path.exists(ital) else reg))
        pdfmetrics.registerFont(TTFont("Arial-BoldItalic", bital if os.path.exists(bital) else reg))
        pdfmetrics.registerFontFamily(
            "Arial",
            normal="Arial",
            bold="Arial-Bold",
            italic="Arial-Italic",
            boldItalic="Arial-BoldItalic",
        )
        _FONT_FAMILY = {
            "regular": "Arial",
            "bold": "Arial-Bold",
            "italic": "Arial-Italic",
            "bold_italic": "Arial-BoldItalic",
        }

    _FONTS_REGISTERED = True
    return _FONT_FAMILY


class _NumberedCanvas(canvas.Canvas):
    """Canvas that renders running headers and 'Page X of Y' footers."""

    def __init__(self, *args, running_title: str = "", font_name: str = "Arial", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []
        self._running_title = running_title
        self._font_name = font_name

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_header_footer(total_pages)
            super().showPage()
        super().save()

    def _draw_header_footer(self, total_pages: int):
        page_num = self._pageNumber
        width, height = LETTER
        self.saveState()
        self.setFont(self._font_name, 7.8)
        self.setFillColor(colors.HexColor("#64748B"))

        # Subtle running header on pages 2+
        if page_num > 1 and self._running_title:
            short_title = self._running_title[:85] + ("..." if len(self._running_title) > 85 else "")
            self.drawString(0.55 * inch, height - 0.38 * inch, short_title)
            self.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.setLineWidth(0.5)
            self.line(0.55 * inch, height - 0.43 * inch, width - 0.55 * inch, height - 0.43 * inch)

        # Running footer on every page
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.5)
        self.line(0.55 * inch, 0.43 * inch, width - 0.55 * inch, 0.43 * inch)
        self.drawString(0.55 * inch, 0.28 * inch, "ResearchMate Multi-Agent Academic Synthesis")
        self.drawRightString(width - 0.55 * inch, 0.28 * inch, f"Page {page_num} of {total_pages}")
        self.restoreState()


def _safe_text(text: str) -> str:
    """Escape text for ReportLab Paragraph XML parser."""
    if not text:
        return ""
    cleaned = str(text).replace("\r\n", "\n").replace("\r", "\n").strip()
    return escape(cleaned)


def _split_paragraphs(text: str) -> List[str]:
    """Split multi-paragraph text cleanly while preserving non-empty blocks."""
    if not text:
        return []
    blocks = [b.strip() for b in str(text).replace("\r\n", "\n").split("\n\n") if b.strip()]
    if len(blocks) == 1 and "\n" in blocks[0]:
        # Handle single-newline separated paragraphs when no blank lines exist
        lines = [ln.strip() for ln in blocks[0].split("\n") if ln.strip()]
        if len(lines) > 1:
            return lines
    return blocks


def _build_scaled_image(img_path: Path, max_width: float, max_height: float) -> Optional[Image]:
    """Create a ReportLab Image preserving aspect ratio within bounds."""
    if not img_path or not Path(img_path).exists():
        return None
    with PILImage.open(img_path) as im:
        px_w, px_h = im.size
    if px_w <= 0 or px_h <= 0:
        return None

    aspect = px_h / float(px_w)
    draw_w = max_width
    draw_h = draw_w * aspect
    if draw_h > max_height:
        draw_h = max_height
        draw_w = draw_h / aspect

    img = Image(str(img_path), width=draw_w, height=draw_h)
    img.hAlign = "CENTER"
    return img


def _build_academic_table(
    table_data: Dict[str, Any],
    avail_width: float,
    fonts: Dict[str, str],
    font_size: float = 8.4,
) -> Optional[List[Any]]:
    """Build a crisp academic table with caption and wrapped cells."""
    if not table_data or not isinstance(table_data, dict):
        return None

    headers = table_data.get("headers") or []
    rows = table_data.get("rows") or []
    caption = (table_data.get("caption") or "").strip()

    if not headers or not rows:
        return None

    num_cols = len(headers)
    col_width = avail_width / max(1, num_cols)

    hdr_style = ParagraphStyle(
        "TblHeader",
        fontName=fonts["bold"],
        fontSize=font_size,
        leading=font_size * 1.25,
        textColor=colors.white,
        alignment=TA_LEFT,
    )
    cell_style = ParagraphStyle(
        "TblCell",
        fontName=fonts["regular"],
        fontSize=font_size,
        leading=font_size * 1.25,
        textColor=colors.HexColor("#1E293B"),
        alignment=TA_LEFT,
    )
    cap_style = ParagraphStyle(
        "TblCaption",
        fontName=fonts["bold"],
        fontSize=font_size + 0.3,
        leading=(font_size + 0.3) * 1.3,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=4,
        spaceAfter=3,
    )

    formatted_rows = [[Paragraph(_safe_text(str(h)), hdr_style) for h in headers]]
    for r in rows:
        row_list = list(r) if isinstance(r, (list, tuple)) else [str(r)]
        # Pad or trim row to match header columns
        padded = (row_list + [""] * num_cols)[:num_cols]
        formatted_rows.append([Paragraph(_safe_text(str(c)), cell_style) for c in padded])

    tbl = Table(formatted_rows, colWidths=[col_width] * num_cols, repeatRows=1)
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
            ("LINEBELOW", (0, 0), (-1, 0), 1.0, colors.HexColor("#0F172A")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ])
    )

    elements: List[Any] = []
    if caption:
        elements.append(Paragraph(_safe_text(caption), cap_style))
    elements.append(tbl)
    elements.append(Spacer(1, 6))
    return elements


def _render_pdf_once(
    pdf_path: Path,
    paper: Dict[str, Any],
    figure_1_path: Optional[Path],
    figure_2_path: Optional[Path],
    preset: Dict[str, float],
) -> int:
    """Render the PDF using a given layout preset and return the resulting page count."""
    fonts = register_arial_fonts()
    pdf_path = Path(pdf_path)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    margin = preset["margin"] * inch
    body_size = preset["body_size"]
    leading = preset["leading"]
    space_after = preset["space_after"]
    fig_max_w = preset["fig_width"] * inch
    fig_max_h = preset["fig_height"] * inch

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=LETTER,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=0.58 * inch,
        bottomMargin=0.56 * inch,
        title=str(paper.get("title", "Academic Research Paper")),
        author=str(paper.get("authors", "ResearchMate")),
    )
    avail_width = LETTER[0] - 2 * margin

    # Styles (strictly Arial, body size 9.0-10.0 pt)
    label_style = ParagraphStyle(
        "DocLabel",
        fontName=fonts["bold"],
        fontSize=8.0,
        leading=10.0,
        textColor=colors.HexColor("#1E3A5F"),
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    title_style = ParagraphStyle(
        "PaperTitle",
        fontName=fonts["bold"],
        fontSize=14.0,
        leading=17.5,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_CENTER,
        spaceAfter=5,
    )
    author_style = ParagraphStyle(
        "Authors",
        fontName=fonts["bold"],
        fontSize=9.5,
        leading=12.0,
        textColor=colors.HexColor("#1E293B"),
        alignment=TA_CENTER,
        spaceAfter=2,
    )
    affil_style = ParagraphStyle(
        "Affiliation",
        fontName=fonts["italic"],
        fontSize=8.8,
        leading=11.5,
        textColor=colors.HexColor("#475569"),
        alignment=TA_CENTER,
        spaceAfter=8,
    )
    abstract_title_style = ParagraphStyle(
        "AbstractHeading",
        fontName=fonts["bold"],
        fontSize=9.5,
        leading=12.0,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=3,
    )
    abstract_body_style = ParagraphStyle(
        "AbstractBody",
        fontName=fonts["regular"],
        fontSize=max(9.0, body_size - 0.3),
        leading=max(11.4, leading - 0.8),
        textColor=colors.HexColor("#1E293B"),
        alignment=TA_JUSTIFY,
        spaceAfter=4,
    )
    h1_style = ParagraphStyle(
        "SectionH1",
        fontName=fonts["bold"],
        fontSize=11.0,
        leading=14.0,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=9,
        spaceAfter=4,
        keepWithNext=True,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        fontName=fonts["bold"],
        fontSize=9.8,
        leading=12.5,
        textColor=colors.HexColor("#1E3A5F"),
        spaceBefore=6,
        spaceAfter=2.5,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName=fonts["regular"],
        fontSize=body_size,
        leading=leading,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_JUSTIFY,
        spaceAfter=space_after,
    )
    caption_style = ParagraphStyle(
        "FigCaption",
        fontName=fonts["italic"],
        fontSize=8.4,
        leading=10.8,
        textColor=colors.HexColor("#334155"),
        alignment=TA_CENTER,
        spaceBefore=3,
        spaceAfter=7,
    )
    ref_style = ParagraphStyle(
        "ReferenceItem",
        fontName=fonts["regular"],
        fontSize=max(8.5, body_size - 0.7),
        leading=max(10.8, leading - 1.5),
        textColor=colors.HexColor("#1E293B"),
        alignment=TA_LEFT,
        leftIndent=18,
        firstLineIndent=-18,
        spaceAfter=3.5,
    )

    story: List[Any] = []

    # --- Header Block ---
    title = str(paper.get("title", "Systematic Research Study")).strip()
    authors = str(paper.get("authors", "ResearchMate Autonomous Research Collective")).strip()
    affiliation = str(paper.get("affiliation", "Center for Automated Scientific Synthesis")).strip()
    keywords = str(paper.get("keywords", "")).strip()

    story.append(Paragraph("SYSTEMATIC RESEARCH PAPER", label_style))
    story.append(Paragraph(_safe_text(title), title_style))
    story.append(Paragraph(_safe_text(authors), author_style))
    story.append(Paragraph(_safe_text(affiliation), affil_style))
    story.append(HRFlowable(width="100%", thickness=1.0, color=colors.HexColor("#1E3A5F"), spaceAfter=7))

    # --- Abstract Box (One paragraph, 150-250 words) ---
    abstract_text = str(paper.get("abstract", "")).strip().replace("\n", " ")
    abstract_flow: List[Any] = [
        Paragraph("ABSTRACT", abstract_title_style),
        Paragraph(_safe_text(abstract_text), abstract_body_style),
    ]
    if keywords:
        abstract_flow.append(
            Paragraph(f"<b>Keywords:</b> {_safe_text(keywords)}", abstract_body_style)
        )

    abs_tbl = Table([[abstract_flow]], colWidths=[avail_width])
    abs_tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("LINEBEFORE", (0, 0), (0, -1), 2.5, colors.HexColor("#1E3A5F")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ])
    )
    story.append(abs_tbl)
    story.append(Spacer(1, 6))

    def add_section(heading: str, content: str):
        story.append(Paragraph(_safe_text(heading), h1_style))
        story.append(HRFlowable(width="100%", thickness=0.45, color=colors.HexColor("#CBD5E1"), spaceAfter=4))
        for block in _split_paragraphs(content):
            # Support optional subheadings like "2.1 Theme Name: ..." or lines ending without punctuation <= 85 chars
            if len(block) <= 95 and not block.endswith((".", "!", "?", ")")) and (
                block[0].isdigit() or block.endswith(":")
            ):
                story.append(Paragraph(_safe_text(block.rstrip(":")), h2_style))
            else:
                story.append(Paragraph(_safe_text(block), body_style))

    # --- 1. Introduction (~10%) ---
    add_section("1. Introduction", paper.get("introduction", ""))

    # --- 2. Literature Review (15-20%) ---
    add_section("2. Literature Review", paper.get("literature_review", ""))
    lit_table = _build_academic_table(
        paper.get("literature_table"), avail_width, fonts, font_size=max(8.0, body_size - 1.1)
    )
    if lit_table:
        story.extend(lit_table)

    # --- 3. Methodology (15-20%) ---
    add_section("3. Methodology", paper.get("methodology", ""))
    if figure_1_path and Path(figure_1_path).exists():
        img1 = _build_scaled_image(figure_1_path, max_width=fig_max_w, max_height=fig_max_h)
        if img1:
            fig1_cap = str(
                paper.get(
                    "figure_1_caption",
                    "Figure 1. Systematic literature identification, deduplication, verification, and multi-agent synthesis pipeline.",
                )
            )
            story.append(KeepTogether([img1, Paragraph(_safe_text(fig1_cap), caption_style)]))

    # --- 4. Results (20-25%, factual findings + tables & figures, no interpretation) ---
    add_section("4. Results", paper.get("results", ""))
    res_table = _build_academic_table(
        paper.get("results_table"), avail_width, fonts, font_size=max(8.0, body_size - 1.1)
    )
    if res_table:
        story.extend(res_table)

    if figure_2_path and Path(figure_2_path).exists():
        img2 = _build_scaled_image(figure_2_path, max_width=fig_max_w, max_height=fig_max_h)
        if img2:
            fig2_cap = str(
                paper.get(
                    "figure_2_caption",
                    "Figure 2. Quantitative cross-study benchmark metrics and verified evidence distribution.",
                )
            )
            story.append(KeepTogether([img2, Paragraph(_safe_text(fig2_cap), caption_style)]))

    # --- 5. Discussion (20-25%) ---
    add_section("5. Discussion", paper.get("discussion", ""))

    # --- 6. Conclusion (1-3 paragraphs) ---
    add_section("6. Conclusion", paper.get("conclusion", ""))

    # --- References (APA 7th style) ---
    refs = paper.get("references") or []
    if refs:
        story.append(Paragraph("References", h1_style))
        story.append(HRFlowable(width="100%", thickness=0.45, color=colors.HexColor("#CBD5E1"), spaceAfter=4))
        for ref_line in refs:
            txt = str(ref_line).strip()
            if txt:
                story.append(Paragraph(_safe_text(txt), ref_style))

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(
            *args, running_title=title, font_name=fonts["regular"], **kwargs
        ),
    )

    reader = PdfReader(str(pdf_path))
    return len(reader.pages)


def generate_academic_pdf(
    pdf_path: Path,
    paper: Dict[str, Any],
    figure_1_path: Optional[Path] = None,
    figure_2_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Generate a clean, Arial-font (9-10 pt body) academic PDF calibrated to fit
    within 5 to 6 pages whenever content volume permits.
    """
    presets = [
        # 0: Standard 9.5 pt Arial
        {"body_size": 9.5, "leading": 12.8, "margin": 0.58, "fig_width": 6.3, "fig_height": 2.45, "space_after": 5.0},
        # 1: Slightly airy 10.0 pt (if < 5 pages)
        {"body_size": 10.0, "leading": 13.8, "margin": 0.68, "fig_width": 6.5, "fig_height": 2.75, "space_after": 6.5},
        # 2: Compact 9.2 pt (if > 6 pages)
        {"body_size": 9.2, "leading": 12.0, "margin": 0.52, "fig_width": 5.8, "fig_height": 2.15, "space_after": 4.0},
        # 3: Tight 9.0 pt (strictly within 9-10 pt limit)
        {"body_size": 9.0, "leading": 11.4, "margin": 0.48, "fig_width": 5.4, "fig_height": 1.95, "space_after": 3.2},
    ]

    pages = _render_pdf_once(pdf_path, paper, figure_1_path, figure_2_path, presets[0])
    chosen_preset = presets[0]

    if pages < PDF_TARGET_MIN_PAGES:
        pages_airy = _render_pdf_once(pdf_path, paper, figure_1_path, figure_2_path, presets[1])
        if pages_airy <= PDF_TARGET_MAX_PAGES:
            pages = pages_airy
            chosen_preset = presets[1]
        else:
            pages = _render_pdf_once(pdf_path, paper, figure_1_path, figure_2_path, presets[0])
            chosen_preset = presets[0]
    elif pages > PDF_TARGET_MAX_PAGES:
        for p in presets[2:]:
            pages = _render_pdf_once(pdf_path, paper, figure_1_path, figure_2_path, p)
            chosen_preset = p
            if pages <= PDF_TARGET_MAX_PAGES:
                break

    return {
        "pdf_path": str(pdf_path),
        "page_count": pages,
        "body_font_size": chosen_preset["body_size"],
        "font_family": register_arial_fonts()["regular"],
    }
