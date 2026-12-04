"""Geração e injeção única de folhas de estilo CSS no Streamlit."""

from __future__ import annotations

from typing import Any

from stnotes.config import BorderStyle, PresentationTheme


class StyleInjector:
    """Compila o tema da apresentação em CSS e injeta uma única vez por execução."""

    def __init__(self, theme: PresentationTheme) -> None:
        self._theme = theme
        self._injected = False

    @property
    def injected(self) -> bool:
        """Indica se o CSS global já foi injetado."""
        return self._injected

    def _border_tokens(self, style: BorderStyle) -> tuple[str, str]:
        """Retorna `(border_css, border_radius_css)` para `black`, `grey` ou `none`."""
        t = self._theme
        if style == "black":
            return f"{t.card_border_width} solid {t.card_border_color}", t.card_border_radius
        if style == "grey":
            return f"{t.grey_border_width} solid {t.grey_border_color}", t.card_border_radius
        return "none", "0"

    def _table_border_override_css(self, style: BorderStyle) -> str:
        """Gera regras de sobrescrita de borda para `.stnotes-table.stnotes-border-<style>`."""
        t = self._theme
        cls = f".stnotes-border-{style}"
        border_val, radius_val = self._border_tokens(style)
        if t.table_rounded:
            if style == "black":
                th_bottom = f"{t.card_border_width} solid {t.table_rule_color}"
            elif style == "grey":
                th_bottom = f"{t.grey_border_width} solid {t.grey_border_color}"
            else:
                th_bottom = f"1px solid {t.table_border_color}"
            return f"""
.stMarkdown table.stnotes-table{cls},
table.stnotes-table{cls} {{
    border: {border_val} !important;
    border-radius: {radius_val} !important;
}}

.stMarkdown table.stnotes-table{cls} th,
table.stnotes-table{cls} th {{
    border-bottom: {th_bottom} !important;
}}"""
        if style == "black":
            return f"""
.stMarkdown table.stnotes-table{cls},
table.stnotes-table{cls} {{
    border: none !important;
}}

.stMarkdown table.stnotes-table{cls} th,
table.stnotes-table{cls} th {{
    border-top: 1.5px solid {t.table_rule_color} !important;
    border-bottom: 1.5px solid {t.table_rule_color} !important;
}}

.stMarkdown table.stnotes-table{cls} tr:last-child td,
table.stnotes-table{cls} tr:last-child td {{
    border-bottom: 1.5px solid {t.table_rule_color} !important;
}}"""
        if style == "grey":
            return f"""
.stMarkdown table.stnotes-table{cls},
table.stnotes-table{cls} {{
    border: {border_val} !important;
}}

.stMarkdown table.stnotes-table{cls} th,
table.stnotes-table{cls} th {{
    border-top: 1px solid {t.grey_border_color} !important;
    border-bottom: 1px solid {t.grey_border_color} !important;
}}

.stMarkdown table.stnotes-table{cls} tr:last-child td,
table.stnotes-table{cls} tr:last-child td {{
    border-bottom: 1px solid {t.grey_border_color} !important;
}}"""
        return f"""
.stMarkdown table.stnotes-table{cls},
table.stnotes-table{cls} {{
    border: none !important;
}}

.stMarkdown table.stnotes-table{cls} th,
table.stnotes-table{cls} th {{
    border-top: none !important;
    border-bottom: 1px solid {t.table_border_color} !important;
}}

.stMarkdown table.stnotes-table{cls} tr:last-child td,
table.stnotes-table{cls} tr:last-child td {{
    border-bottom: none !important;
}}"""

    def build_css(self) -> str:
        """Gera o bloco `<style>` completo baseado no `PresentationTheme`."""
        t = self._theme
        font_import = f"@import url('{t.google_font_url}');\n" if t.google_font_url else ""
        card_font_size = t.card_font_size or t.paragraph_font_size
        font_stack = f"'{t.font_family}', -apple-system, BlinkMacSystemFont, sans-serif"
        default_border_val, default_radius_val = self._border_tokens(t.default_border)
        black_border_val, black_radius_val = self._border_tokens("black")
        grey_border_val, grey_radius_val = self._border_tokens("grey")
        default_table_th_bottom = (
            f"{t.card_border_width} solid {t.table_rule_color}"
            if t.default_border == "black"
            else (
                f"{t.grey_border_width} solid {t.grey_border_color}"
                if t.default_border == "grey"
                else f"1px solid {t.table_border_color}"
            )
        )
        chrome_css = (
            """
#MainMenu,
[data-testid="stToolbar"],
[data-testid="stDeployButton"],
[data-testid="stDecoration"],
footer {
    display: none !important;
}
"""
            if t.clean_chrome
            else ""
        )
        table_css = (
            f"""
.stMarkdown table.stnotes-table,
table.stnotes-table {{
    width: 100% !important;
    border-collapse: separate !important;
    border-spacing: 0 !important;
    font-family: {font_stack} !important;
    font-size: {t.table_font_size} !important;
    line-height: 1.5 !important;
    letter-spacing: {t.paragraph_letter_spacing} !important;
    text-align: left !important;
    background-color: {t.card_background} !important;
    border: {default_border_val} !important;
    border-radius: {default_radius_val} !important;
    margin: 0 0 24px 0 !important;
    overflow: hidden;
}}

.stMarkdown table.stnotes-table tr,
table.stnotes-table tr {{
    border: none !important;
    background-color: transparent !important;
}}

.stMarkdown table.stnotes-table th,
table.stnotes-table th {{
    background-color: {t.table_header_bg} !important;
    color: {t.table_header_color} !important;
    padding: 15px 16px !important;
    border: none !important;
    border-bottom: {default_table_th_bottom} !important;
    font-weight: 500 !important;
    text-align: left !important;
}}

.stMarkdown table.stnotes-table th:first-child,
table.stnotes-table th:first-child {{
    border-top-left-radius: 10px;
}}

.stMarkdown table.stnotes-table th:last-child,
table.stnotes-table th:last-child {{
    border-top-right-radius: 10px;
}}

.stMarkdown table.stnotes-table td,
table.stnotes-table td {{
    padding: 16px !important;
    border: none !important;
    border-bottom: 1px solid {t.table_border_color} !important;
    color: {t.text_color} !important;
    vertical-align: middle !important;
}}

.stMarkdown table.stnotes-table tr:last-child td,
table.stnotes-table tr:last-child td {{
    border-bottom: none !important;
}}

.stMarkdown table.stnotes-table tr:last-child td:first-child,
table.stnotes-table tr:last-child td:first-child {{
    border-bottom-left-radius: 10px;
}}

.stMarkdown table.stnotes-table tr:last-child td:last-child,
table.stnotes-table tr:last-child td:last-child {{
    border-bottom-right-radius: 10px;
}}

.stMarkdown table.stnotes-table tr:hover td,
table.stnotes-table tr:hover td {{
    background-color: {t.table_hover_bg} !important;
}}"""
            if t.table_rounded
            else f"""
.stMarkdown table.stnotes-table,
table.stnotes-table {{
    width: 100% !important;
    border-collapse: collapse !important;
    font-family: {font_stack} !important;
    font-size: {t.table_font_size} !important;
    line-height: 1.5 !important;
    letter-spacing: {t.paragraph_letter_spacing} !important;
    text-align: left !important;
    background-color: {t.card_background} !important;
    border: {default_border_val if t.default_border == "grey" else "none"} !important;
    margin: 0 0 24px 0 !important;
}}

.stMarkdown table.stnotes-table tr,
table.stnotes-table tr {{
    border: none !important;
    background-color: transparent !important;
}}

.stMarkdown table.stnotes-table th,
table.stnotes-table th {{
    background-color: {t.table_header_bg} !important;
    color: {t.table_header_color} !important;
    padding: 14px 16px !important;
    border: none !important;
    border-top: {"none" if t.default_border == "none" else (f"1px solid {t.grey_border_color}" if t.default_border == "grey" else f"1.5px solid {t.table_rule_color}")} !important;
    border-bottom: {f"1px solid {t.table_border_color}" if t.default_border == "none" else (f"1px solid {t.grey_border_color}" if t.default_border == "grey" else f"1.5px solid {t.table_rule_color}")} !important;
    font-weight: 500 !important;
    text-align: left !important;
}}

.stMarkdown table.stnotes-table td,
table.stnotes-table td {{
    padding: 16px !important;
    border: none !important;
    border-bottom: 1px solid {t.table_border_color} !important;
    color: {t.text_color} !important;
    vertical-align: middle !important;
}}

.stMarkdown table.stnotes-table tr:last-child td,
table.stnotes-table tr:last-child td {{
    border-bottom: {"none" if t.default_border == "none" else (f"1px solid {t.grey_border_color}" if t.default_border == "grey" else f"1.5px solid {t.table_rule_color}")} !important;
}}

.stMarkdown table.stnotes-table tr:hover td,
table.stnotes-table tr:hover td {{
    background-color: {t.table_hover_bg} !important;
}}"""
        )
        table_border_overrides = "".join(
            self._table_border_override_css(style) for style in ("black", "grey", "none")
        )

        return f"""<style>
{font_import}:root, html, body, .stApp, [data-testid="stAppViewContainer"] {{
    color-scheme: light !important;
    background-color: {t.background_color} !important;
    color: {t.text_color} !important;
}}

[data-testid="stHeader"],
[data-testid="stAppViewContainer"] > section {{
    background-color: {t.background_color} !important;
    color: {t.text_color} !important;
}}
{chrome_css}
html, body, [class^="st-"], [class*=" st-"], h1, h2, h3, h4, p, li {{
    font-family: {font_stack} !important;
}}

[data-testid="stSidebar"] {{
    background-color: #fafafa !important;
    border-right: 1px solid #e5e7eb !important;
}}

[data-testid="stSidebar"] a {{
    color: {t.muted_text_color} !important;
    text-decoration: none !important;
    font-size: 14px !important;
    line-height: 1.5 !important;
}}

[data-testid="stSidebar"] a:hover {{
    color: {t.text_color} !important;
}}

.stMarkdown h1,
.stMarkdown h2,
.stMarkdown h3 {{
    color: {t.text_color} !important;
    font-weight: {t.topic_font_weight} !important;
    letter-spacing: {t.topic_letter_spacing} !important;
}}

.stnotes-kicker {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    font-size: {t.kicker_font_size};
    font-weight: 400;
    color: {t.text_color};
    letter-spacing: -0.01em;
    margin-bottom: 1.75rem;
}}

.stnotes-kicker-icon {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}

.stMarkdown hr.stnotes-divider,
hr.stnotes-divider {{
    border: none !important;
    border-top: {t.divider_thickness} solid {t.divider_color} !important;
    height: 0 !important;
    opacity: 1 !important;
    margin: 1rem 0 !important;
}}

.stMarkdown p.stnotes-paragraph,
p.stnotes-paragraph {{
    font-size: {t.paragraph_font_size} !important;
    font-weight: 400 !important;
    line-height: {t.paragraph_line_height} !important;
    letter-spacing: {t.paragraph_letter_spacing} !important;
    text-align: {t.paragraph_align} !important;
    color: {t.text_color} !important;
    max-width: {t.paragraph_max_width} !important;
    margin-bottom: 1.25rem !important;
}}

.stnotes-cover {{
    text-align: left;
    padding: 2.5rem 0 1.5rem 0;
}}

.stMarkdown h1.stnotes-cover-title,
h1.stnotes-cover-title,
.stnotes-cover-title {{
    font-size: {t.cover_title_font_size} !important;
    font-weight: {t.cover_title_font_weight} !important;
    line-height: {t.cover_title_line_height} !important;
    letter-spacing: {t.cover_title_letter_spacing} !important;
    color: {t.text_color} !important;
    margin: 0 0 1.25rem 0 !important;
    overflow-wrap: normal !important;
    word-break: normal !important;
}}

[data-testid="stHorizontalBlock"] .stMarkdown h1.stnotes-cover-title,
[data-testid="stHorizontalBlock"] h1.stnotes-cover-title {{
    font-size: clamp(44px, 4.3vw, 64px) !important;
}}

.stnotes-cover-subtitle {{
    font-size: {t.cover_subtitle_font_size};
    font-weight: 400;
    line-height: 1.45;
    letter-spacing: -0.015em;
    color: {t.muted_text_color};
    margin-bottom: 1rem;
}}

.stnotes-cover-meta {{
    font-size: {t.cover_meta_font_size};
    font-weight: 400;
    color: {t.muted_text_color};
    margin-top: 1.5rem;
}}

.stMarkdown h1.stnotes-topic-title,
h1.stnotes-topic-title {{
    font-size: {t.topic_font_size} !important;
    font-weight: {t.topic_font_weight} !important;
    line-height: {t.topic_line_height} !important;
    letter-spacing: {t.topic_letter_spacing} !important;
    color: {t.text_color} !important;
    text-align: left !important;
    margin: 0 0 1.5rem 0 !important;
    padding: 0 !important;
}}

.stMarkdown .stnotes-subtopic-title,
.stnotes-subtopic-title {{
    font-size: {t.subtopic_font_size} !important;
    font-weight: {t.subtopic_font_weight} !important;
    line-height: 1.15 !important;
    letter-spacing: {t.subtopic_letter_spacing} !important;
    color: {t.text_color} !important;
    text-align: left !important;
    margin: 0 0 1rem 0 !important;
    padding: 0 !important;
}}

.stMarkdown .stnotes-subtopic-level-3,
.stnotes-subtopic-level-3 {{
    font-size: 28px !important;
}}

.stMarkdown .stnotes-subtopic-level-4,
.stnotes-subtopic-level-4,
.stMarkdown .stnotes-subtopic-level-5,
.stnotes-subtopic-level-5,
.stMarkdown .stnotes-subtopic-level-6,
.stnotes-subtopic-level-6 {{
    font-size: 24px !important;
}}

.stMarkdown .stnotes-card,
.stnotes-card {{
    font-size: {card_font_size} !important;
    line-height: 1.85 !important;
    letter-spacing: {t.paragraph_letter_spacing} !important;
    padding: 24px 26px;
    background-color: {t.card_background};
    color: {t.card_text_color};
    border: {default_border_val};
    border-radius: {default_radius_val};
    white-space: pre-wrap;
    margin-bottom: 22px;
}}

.stMarkdown .stnotes-card.stnotes-border-black,
.stnotes-card.stnotes-border-black {{
    border: {black_border_val} !important;
    border-radius: {black_radius_val} !important;
}}

.stMarkdown .stnotes-card.stnotes-border-grey,
.stnotes-card.stnotes-border-grey {{
    border: {grey_border_val} !important;
    border-radius: {grey_radius_val} !important;
}}

.stMarkdown .stnotes-card.stnotes-border-none,
.stnotes-card.stnotes-border-none {{
    border: none !important;
}}

[data-testid="stCode"],
.stCode {{
    border: {default_border_val} !important;
    border-radius: {default_radius_val if t.default_border != "none" else "0.5rem"} !important;
    overflow: hidden !important;
}}

[data-testid="stCode"] > pre,
.stCode > pre {{
    border: none !important;
    margin: 0 !important;
    border-radius: 0 !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-code-marker.stnotes-border-black) [data-testid="stCode"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-code-marker.stnotes-border-black) .stCode {{
    border: {black_border_val} !important;
    border-radius: {black_radius_val} !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-code-marker.stnotes-border-grey) [data-testid="stCode"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-code-marker.stnotes-border-grey) .stCode {{
    border: {grey_border_val} !important;
    border-radius: {grey_radius_val} !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-code-marker.stnotes-border-none) [data-testid="stCode"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-code-marker.stnotes-border-none) .stCode {{
    border: none !important;
    border-radius: 0.5rem !important;
}}

[data-testid="stCode"] pre,
[data-testid="stCode"] code,
.stCode pre,
.stCode code {{
    font-size: {t.code_font_size} !important;
    line-height: {t.code_line_height} !important;
}}

.stnotes-callout {{
    padding: 20px 24px;
    border-radius: {default_radius_val};
    border: {default_border_val};
    background-color: {t.card_background};
    color: {t.text_color};
    margin: 22px 0;
    font-size: 18px;
    font-weight: 400;
    line-height: 1.55;
    letter-spacing: {t.paragraph_letter_spacing};
    max-width: {t.paragraph_max_width};
}}

.stnotes-callout.stnotes-border-black {{
    border: {black_border_val} !important;
    border-radius: {black_radius_val} !important;
}}

.stnotes-callout.stnotes-border-grey {{
    border: {grey_border_val} !important;
    border-radius: {grey_radius_val} !important;
}}

.stnotes-callout.stnotes-border-none {{
    border: none !important;
}}

.stnotes-callout-header {{
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 15px;
    font-weight: 500;
    letter-spacing: -0.01em;
    color: {t.text_color};
    margin-bottom: 8px;
}}

.stnotes-callout-icon {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}

.stnotes-mark {{
    display: inline;
    padding: 2px 8px;
    border-radius: 6px;
    text-decoration: none;
    box-decoration-break: clone;
    -webkit-box-decoration-break: clone;
}}

.stnotes-mark-badge {{
    font-size: 0.56em;
    font-weight: 500;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    opacity: 0.82;
    margin-left: 6px;
    vertical-align: middle;
    white-space: nowrap;
}}

.stnotes-nav-indicator {{
    text-align: center;
    font-size: 14px;
    color: {t.muted_text_color};
    padding-top: 6px;
}}
{table_css}
{table_border_overrides}
.stnotes-table td .stnotes-mark {{
    font-size: 0.88em;
    padding: 1px 6px;
    line-height: 1.75;
    white-space: nowrap;
}}

.stnotes-reveal-marker,
.stnotes-quiz-marker,
.stnotes-stepper-marker,
.stnotes-compare-marker,
.stnotes-checklist-marker,
.stnotes-audio-marker,
.stnotes-latex-marker,
.stnotes-code-marker,
.stnotes-container-marker {{
    display: none;
}}

[data-testid="stElementContainer"]:not(:has([data-testid="stVerticalBlock"])):has(> [data-testid="stMarkdown"] :is(.stnotes-code-marker, .stnotes-container-marker, .stnotes-audio-marker, .stnotes-latex-marker)),
[data-testid="stElementContainer"]:not(:has([data-testid="stVerticalBlock"])):has(> div > [data-testid="stMarkdown"] :is(.stnotes-code-marker, .stnotes-container-marker, .stnotes-audio-marker, .stnotes-latex-marker)),
[data-testid="stElementContainer"]:not(:has([data-testid="stVerticalBlock"])):has(> .stMarkdown :is(.stnotes-code-marker, .stnotes-container-marker, .stnotes-audio-marker, .stnotes-latex-marker)) {{
    display: none !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-audio-marker)) iframe,
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-audio-marker)) iframe {{
    display: block !important;
    width: 100% !important;
    margin: 0 !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-audio-marker)) [data-testid="stElementContainer"]:has(iframe),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-audio-marker)) [data-testid="stElementContainer"]:has(iframe) div:has(iframe),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-audio-marker)) [data-testid="stElementContainer"]:has(iframe),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-audio-marker)) [data-testid="stElementContainer"]:has(iframe) div:has(iframe) {{
    flex: 0 0 auto !important;
    flex-basis: auto !important;
    height: auto !important;
    min-height: 0 !important;
    max-height: none !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-container-marker.stnotes-border-black),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .stnotes-container-marker.stnotes-border-black) {{
    border: {black_border_val} !important;
    border-radius: {black_radius_val} !important;
    height: auto !important;
    overflow: hidden !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-container-marker.stnotes-border-grey),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .stnotes-container-marker.stnotes-border-grey) {{
    border: {grey_border_val} !important;
    border-radius: {grey_radius_val} !important;
    height: auto !important;
    overflow: hidden !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker)),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker)) {{
    background-color: {t.card_background} !important;
    border: {default_border_val} !important;
    border-radius: {default_radius_val} !important;
    padding: 22px 24px !important;
    margin: 20px 0 24px 0 !important;
    height: auto !important;
    overflow: hidden !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker).stnotes-border-black),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker).stnotes-border-black) {{
    border: {black_border_val} !important;
    border-radius: {black_radius_val} !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker).stnotes-border-grey),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker).stnotes-border-grey) {{
    border: {grey_border_val} !important;
    border-radius: {grey_radius_val} !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker).stnotes-border-none),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker).stnotes-border-none) {{
    border: none !important;
}}

/* Evita borda/padding/margem duplicados quando o Streamlit envolve o bloco com stVerticalBlockBorderWrapper */
[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker)),
[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-container-marker, .stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker, .stnotes-audio-marker, .stnotes-latex-marker):is(.stnotes-border-black, .stnotes-border-grey, .stnotes-border-none)) {{
    border: none !important;
    border-radius: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
    background-color: transparent !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-latex-marker) :is([data-testid="stLatex"], [data-testid="stMarkdownContainer"]:has(.katex-display)),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .stnotes-latex-marker) :is([data-testid="stLatex"], [data-testid="stMarkdownContainer"]:has(.katex-display)) {{
    margin: 0 !important;
    padding: 4px 0 !important;
    overflow-x: auto !important;
}}

:is([data-testid="stLatex"], [data-testid="stMarkdownContainer"]) .katex-display {{
    margin: 0.25em 0 !important;
    color: {t.text_color} !important;
    font-size: 1.18em !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker)) [data-testid="stButton"] button,
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker)) [data-testid="stButton"] button {{
    background-color: #ffffff !important;
    color: #000000 !important;
    border: 1.5px solid #000000 !important;
    border-radius: 999px !important;
    padding: 6px 18px !important;
    font-family: {font_stack} !important;
    font-size: 15px !important;
    font-weight: 500 !important;
    letter-spacing: -0.01em !important;
    transition: background-color 0.15s ease, color 0.15s ease !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker)) [data-testid="stButton"] button:hover,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] :is(.stnotes-stepper-marker, .stnotes-compare-marker)) [data-testid="stButton"] button[data-testid="stBaseButton-primary"],
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] :is(.stnotes-reveal-marker, .stnotes-quiz-marker, .stnotes-stepper-marker, .stnotes-compare-marker, .stnotes-checklist-marker)) [data-testid="stButton"] button:hover {{
    background-color: #000000 !important;
    color: #ffffff !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-quiz-marker) [data-testid="stRadio"] label p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-checklist-marker) [data-testid="stCheckbox"] label p {{
    font-size: 18px !important;
    font-weight: 400 !important;
    line-height: 1.5 !important;
    color: {t.text_color} !important;
}}

.stnotes-quiz-feedback {{
    border-left: 4px solid #579568;
    border-radius: 0 10px 10px 0;
    padding: 14px 18px;
    margin-top: 10px;
    font-size: 17px;
    line-height: 1.5;
}}

.stnotes-quiz-feedback-title {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 500;
    font-size: 15px;
}}

.stnotes-quiz-explanation {{
    margin-top: 6px;
    font-size: 16px;
    opacity: 0.92;
}}

.stnotes-summary-score {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    font-size: 20px;
    color: {t.text_color};
    margin: 6px 0 10px 0;
}}

.stnotes-summary-answered {{
    font-size: 14px;
    color: {t.muted_text_color};
}}

.stnotes-progress-track {{
    width: 100%;
    height: 8px;
    background-color: #e5e7eb;
    border-radius: 999px;
    overflow: hidden;
    margin: 8px 0 14px 0;
}}

.stnotes-progress-fill {{
    height: 100%;
    border-radius: 999px;
    transition: width 0.25s ease;
}}

.stnotes-summary-list {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 6px;
}}

.stnotes-summary-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 8px 0;
    border-bottom: 1px solid #e5e7eb;
    font-size: 16px;
}}

.stnotes-summary-row:last-child {{
    border-bottom: none;
}}

.stnotes-summary-q {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    color: {t.text_color};
}}

.stnotes-summary-badge {{
    font-size: 13px;
    font-weight: 500;
    white-space: nowrap;
}}

.stnotes-interactive-body {{
    font-size: 19px;
    line-height: 1.55;
    color: {t.text_color};
    padding: 4px 0;
}}

.stnotes-interactive-body p {{
    font-size: 19px !important;
    line-height: 1.55 !important;
    margin: 0 0 10px 0 !important;
}}

.stnotes-checklist-footer {{
    margin-top: 10px;
    font-size: 15px;
    color: {t.muted_text_color};
}}

.stnotes-reveal-header {{
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 15px;
    font-weight: 500;
    letter-spacing: -0.01em;
    color: {t.text_color};
    margin-bottom: 10px;
}}

.stnotes-reveal-kicker {{
    font-size: 13px;
    font-weight: 400;
    color: {t.muted_text_color};
    margin-left: auto;
}}

.stMarkdown p.stnotes-reveal-prompt,
p.stnotes-reveal-prompt {{
    font-size: 22px !important;
    font-weight: 400 !important;
    line-height: 1.48 !important;
    letter-spacing: -0.015em !important;
    color: {t.text_color} !important;
    max-width: {t.paragraph_max_width} !important;
    margin: 0 0 12px 0 !important;
}}

.stnotes-reveal-answer {{
    font-size: 19px;
    font-weight: 400;
    line-height: 1.55;
    letter-spacing: -0.01em;
    color: {t.text_color};
    background-color: #fafafa;
    border-left: 3px solid {t.primary_color};
    border-radius: 0 10px 10px 0;
    padding: 14px 18px;
    margin-top: 6px;
}}

.stnotes-reveal-answer p {{
    font-size: 19px !important;
    line-height: 1.55 !important;
    margin: 0 0 10px 0 !important;
}}

.stnotes-reveal-answer p:last-child {{
    margin-bottom: 0 !important;
}}

.stMarkdown ul.stnotes-bullets,
ul.stnotes-bullets {{
    list-style: none !important;
    padding: 0 !important;
    margin: 0 0 1.4rem 0 !important;
    max-width: {t.paragraph_max_width} !important;
    font-size: {t.paragraph_font_size} !important;
    line-height: {t.paragraph_line_height} !important;
    letter-spacing: {t.paragraph_letter_spacing} !important;
    color: {t.text_color} !important;
}}

.stnotes-bullet-item {{
    display: flex;
    align-items: flex-start;
    gap: 14px;
    margin-bottom: 0.75rem;
}}

.stnotes-bullet-item:last-child {{
    margin-bottom: 0;
}}

.stnotes-bullet-marker {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 0.34em;
    min-width: 16px;
}}

.stnotes-bullet-dot {{
    width: 8px;
    height: 8px;
    border-radius: 999px;
    display: inline-block;
}}

.stnotes-bullet-dash {{
    width: 14px;
    height: 2.5px;
    border-radius: 2px;
    display: inline-block;
}}

.stnotes-metrics-grid {{
    display: grid;
    gap: 16px;
    margin: 16px 0 24px 0;
}}

.stnotes-metric-card {{
    background-color: {t.card_background};
    border: {default_border_val};
    border-radius: {default_radius_val};
    padding: 18px 20px;
}}

.stnotes-metric-card.stnotes-border-black {{
    border: {black_border_val} !important;
    border-radius: {black_radius_val} !important;
}}

.stnotes-metric-card.stnotes-border-grey {{
    border: {grey_border_val} !important;
    border-radius: {grey_radius_val} !important;
}}

.stnotes-metric-card.stnotes-border-none {{
    border: none !important;
}}

.stnotes-metric-accent {{
    width: 28px;
    height: 3.5px;
    border-radius: 999px;
    margin-bottom: 12px;
}}

.stnotes-metric-label {{
    font-size: 14px;
    font-weight: 500;
    color: {t.muted_text_color};
    letter-spacing: -0.01em;
    margin-bottom: 6px;
}}

.stnotes-metric-value {{
    font-size: 36px;
    font-weight: 400;
    line-height: 1.1;
    letter-spacing: -0.03em;
    color: {t.text_color};
}}

.stnotes-metric-note {{
    font-size: 14px;
    color: {t.muted_text_color};
    margin-top: 8px;
}}

.stnotes-pagination-marker,
.stnotes-toc-nav-marker {{
    display: none;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-pagination-marker) [data-testid="stButton"] button,
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .stnotes-pagination-marker) [data-testid="stButton"] button {{
    background-color: #ffffff !important;
    color: #000000 !important;
    border: 1.5px solid #000000 !important;
    border-radius: 999px !important;
    font-family: {font_stack} !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    letter-spacing: -0.01em !important;
    transition: background-color 0.15s ease, color 0.15s ease !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-pagination-marker) [data-testid="stButton"] button:hover:not(:disabled),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .stnotes-pagination-marker) [data-testid="stButton"] button:hover:not(:disabled) {{
    background-color: #000000 !important;
    color: #ffffff !important;
}}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .stnotes-pagination-marker) [data-testid="stButton"] button:disabled {{
    border-color: #d4d4d8 !important;
    color: #a1a1aa !important;
}}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:has(.stnotes-toc-nav-marker) [data-testid="stButton"] button {{
    background: transparent !important;
    border: none !important;
    color: {t.muted_text_color} !important;
    justify-content: flex-start !important;
    text-align: left !important;
    padding: 4px 6px !important;
    font-size: 14px !important;
    font-weight: 400 !important;
    min-height: 0 !important;
}}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:has(.stnotes-toc-nav-marker) [data-testid="stButton"] button:hover {{
    color: {t.text_color} !important;
    background-color: #f4f4f5 !important;
}}
</style>"""

    def inject(self, st_module: Any, *, force: bool = False) -> bool:
        """Injeta o CSS no Streamlit caso ainda não tenha sido aplicado."""
        if self._injected and not force:
            return False
        st_module.markdown(self.build_css(), unsafe_allow_html=True)
        self._injected = True
        return True
