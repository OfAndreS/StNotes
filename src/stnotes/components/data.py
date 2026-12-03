"""Componentes visuais de dados: destaques em texto e tabelas HTML estilizadas."""

from __future__ import annotations

import html
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Sequence

from stnotes.components.base import BaseComponent, resolve_border_style
from stnotes.config import BorderStyle


class HighlightLevel(Enum):
    """Níveis semânticos de destaque alinhados à paleta editorial do StNotes."""

    LOW = ("#fdf0ef", "#8c2623", "#d9534f")
    MEDIUM = ("#fdf6ec", "#734612", "#e19b4d")
    HIGH = ("#eef6f0", "#1c4529", "#579568")
    INFO = ("#eef4fd", "#1a3668", "#3f7bde")
    ACCENT = ("#f3f0fe", "#4c2da6", "#8461f0")
    NEUTRAL = ("#f4f4f5", "#18181b", "#71717a")

    @property
    def bg_color(self) -> str:
        return self.value[0]

    @property
    def text_color(self) -> str:
        return self.value[1]

    @property
    def accent_color(self) -> str:
        return self.value[2]


@dataclass(frozen=True)
class HighlightSpan:
    """Representa um intervalo de texto a ser destacado com etiqueta e cor."""

    start: int
    end: int
    label: str = ""
    score: float | None = None
    level: HighlightLevel | None = None
    bg_color: str | None = None
    text_color: str | None = None

    @classmethod
    def from_score(
        cls,
        start: int,
        end: int,
        label: str,
        score: float,
        *,
        low_threshold: float = 0.50,
        high_threshold: float = 0.75,
    ) -> HighlightSpan:
        """Cria um `HighlightSpan` mapeando automaticamente uma pontuação para cores."""
        if score < low_threshold:
            level = HighlightLevel.LOW
        elif score <= high_threshold:
            level = HighlightLevel.MEDIUM
        else:
            level = HighlightLevel.HIGH

        return cls(start=start, end=end, label=label, score=score, level=level)

    def resolve_colors(self) -> tuple[str, str]:
        """Determina o par `(cor_de_fundo, cor_do_texto)` para o destaque."""
        if self.bg_color and self.text_color:
            return self.bg_color, self.text_color
        level = self.level or HighlightLevel.INFO
        return self.bg_color or level.bg_color, self.text_color or level.text_color

    def resolve_accent_color(self) -> str:
        """Retorna a cor de acento para a linha inferior editorial do destaque."""
        if self.text_color:
            return self.text_color
        level = self.level or HighlightLevel.INFO
        return level.accent_color

    def format_badge(self) -> str:
        """Formata o sufixo de etiqueta/pontuação exibido ao lado do trecho marcado."""
        if self.label and self.score is not None:
            return f"{self.label} · {self.score:.2f}"
        if self.label:
            return self.label
        if self.score is not None:
            return f"{self.score:.2f}"
        return ""


def apply_highlights(text: str, spans: Sequence[HighlightSpan]) -> str:
    """Aplica tags `<mark>` a um texto removendo sobreposições e escapando HTML."""
    valid_spans = [s for s in spans if 0 <= s.start < s.end <= len(text)]
    if not valid_spans:
        return html.escape(text)

    ordered = sorted(valid_spans, key=lambda s: (s.start, -(s.end - s.start)))
    non_overlapping: list[HighlightSpan] = []
    last_end = 0
    for span in ordered:
        if span.start >= last_end:
            non_overlapping.append(span)
            last_end = span.end

    chunks: list[str] = []
    cursor = 0
    for span in non_overlapping:
        if span.start > cursor:
            chunks.append(html.escape(text[cursor : span.start]))

        bg, fg = span.resolve_colors()
        accent = span.resolve_accent_color()
        snippet = html.escape(text[span.start : span.end])
        badge_text = html.escape(span.format_badge().strip())
        badge_html = f'<span class="stnotes-mark-badge">{badge_text}</span>' if badge_text else ""
        chunks.append(
            f'<mark class="stnotes-mark" style="background-color: {bg}; color: {fg}; '
            f'border-bottom: 2px solid {accent};">'
            f"{snippet}{badge_html}</mark>"
        )
        cursor = span.end

    if cursor < len(text):
        chunks.append(html.escape(text[cursor:]))

    return "".join(chunks)


def _normalize_table_data(data: Any) -> tuple[list[str], list[list[Any]]]:
    """Converte DataFrame, dict de colunas ou lista de dicts em `(colunas, linhas)`."""
    if hasattr(data, "to_dict"):
        data = data.to_dict(orient="list")

    if isinstance(data, Mapping):
        columns = [str(col) for col in data.keys()]
        if not columns:
            return [], []
        column_values = [list(data[col]) for col in data.keys()]
        num_rows = max((len(col_vals) for col_vals in column_values), default=0)
        rows = [
            [col_vals[row_idx] if row_idx < len(col_vals) else "" for col_vals in column_values]
            for row_idx in range(num_rows)
        ]
        return columns, rows

    if isinstance(data, Sequence) and not isinstance(data, (str, bytes)):
        if not data:
            return [], []
        first = data[0]
        if isinstance(first, Mapping):
            columns = [str(k) for k in first.keys()]
            rows = [[row.get(col, "") for col in first.keys()] for row in data]
            return columns, rows

    raise TypeError(
        "Formato de tabela não suportado. Forneça um dict de colunas, "
        "uma lista de dicts ou um DataFrame."
    )


class DataRenderer(BaseComponent):
    """Renderiza cards de texto destacado e tabelas HTML estilizadas."""

    def highlighted_text(
        self,
        text: str,
        spans: Sequence[HighlightSpan] = (),
        *,
        font_size: str | None = None,
        border: BorderStyle | None = None,
    ) -> str:
        """Renderiza um texto com trechos destacados dentro de um card estilizado."""
        rendered_inner = apply_highlights(text, spans)
        border_cls = (
            f" stnotes-border-{resolve_border_style(border, theme=self.theme)}"
            if border is not None
            else ""
        )
        style_attr = f' style="font-size: {font_size} !important;"' if font_size else ""
        card_html = f'<div class="stnotes-card{border_cls}"{style_attr}>{rendered_inner}</div>'
        self._st.markdown(card_html, unsafe_allow_html=True)
        return card_html

    def styled_table(
        self,
        data: Mapping[str, Sequence[Any]] | Sequence[Mapping[str, Any]] | Any,
        *,
        highlights: Mapping[tuple[str, int], Sequence[HighlightSpan]] | None = None,
        border: BorderStyle | None = None,
    ) -> str:
        """Renderiza uma tabela HTML com bordas arredondadas, hover e destaques opcionais."""
        columns, rows = _normalize_table_data(data)
        highlight_map = highlights or {}
        border_cls = (
            f" stnotes-border-{resolve_border_style(border, theme=self.theme)}"
            if border is not None
            else ""
        )

        header_cells = "".join(f"<th>{html.escape(col)}</th>" for col in columns)
        body_rows: list[str] = []

        for row_idx, row in enumerate(rows):
            cells_html: list[str] = []
            for col_name, value in zip(columns, row):
                cell_text = "" if value is None else str(value)
                cell_spans = highlight_map.get((col_name, row_idx), ())
                cells_html.append(f"<td>{apply_highlights(cell_text, cell_spans)}</td>")
            body_rows.append(f"<tr>{''.join(cells_html)}</tr>")

        table_html = (
            f'<table class="stnotes-table{border_cls}">'
            f"<thead><tr>{header_cells}</tr></thead>"
            f"<tbody>{''.join(body_rows)}</tbody>"
            "</table>"
        )
        self._st.markdown(table_html, unsafe_allow_html=True)
        return table_html

    def metrics(
        self,
        items: Sequence[tuple[str, str] | tuple[str, str, str]],
        *,
        columns: int | None = None,
        border: BorderStyle | None = None,
    ) -> str:
        """Renderiza uma grade editorial de cartões de métricas/KPIs."""
        if not items:
            return ""
        col_count = max(1, columns or min(len(items), 3))
        palette = self.theme.accent_colors or (self.theme.primary_color,)
        border_cls = (
            f" stnotes-border-{resolve_border_style(border, theme=self.theme)}"
            if border is not None
            else ""
        )
        cards_html: list[str] = []
        for idx, item in enumerate(items):
            label = str(item[0])
            value = str(item[1])
            note = str(item[2]) if len(item) >= 3 else ""
            accent = palette[idx % len(palette)]
            note_html = f'<div class="stnotes-metric-note">{html.escape(note)}</div>' if note else ""
            cards_html.append(
                f'<div class="stnotes-metric-card{border_cls}">'
                f'<div class="stnotes-metric-accent" style="background-color: {accent};"></div>'
                f'<div class="stnotes-metric-label">{html.escape(label)}</div>'
                f'<div class="stnotes-metric-value">{html.escape(value)}</div>'
                f"{note_html}"
                "</div>"
            )
        grid_html = (
            f'<div class="stnotes-metrics-grid" '
            f'style="grid-template-columns: repeat({col_count}, minmax(0, 1fr));">'
            f"{''.join(cards_html)}</div>"
        )
        self._st.markdown(grid_html, unsafe_allow_html=True)
        return grid_html
