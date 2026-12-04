"""Componentes de mídia: imagens, galerias e diagramas Mermaid."""

from __future__ import annotations

import html
import json
import re
import textwrap
from pathlib import Path
from typing import Any, Sequence

from stnotes.assets import AssetManager
from stnotes.components.base import (
    BaseComponent,
    create_bordered_container,
    resolve_border_style,
)
from stnotes.config import BorderStyle, PresentationConfig


ImageItem = str | Path | tuple[str | Path | Any, str] | Any
_VERTICAL_MERMAID_RE = re.compile(
    r"(?:^|\n)\s*(?:graph|flowchart)\s+(?:TD|TB|BT)\b"
    r"|\bdirection\s+(?:TD|TB|BT)\b"
    r"|(?:^|\n)\s*(?:sequenceDiagram|stateDiagram(?:-v2)?|classDiagram|erDiagram|gantt|timeline|journey|mindmap)\b",
    re.IGNORECASE,
)
_FLOWCHART_VERTICAL_RE = re.compile(
    r"(?:^|\n)\s*(?:graph|flowchart)\s+(?:TD|TB|BT)\b|\bdirection\s+(?:TD|TB|BT)\b",
    re.IGNORECASE,
)
_EDGE_SOURCE_RE = re.compile(
    r"^\s*([A-Za-z0-9_.-]+)(?:\s*[\[\(\{\<].*?[\]\)\}\>])?\s*(?:--+>?|-\.|==+>?|~~~|<--+>)",
)


class MediaRenderer(BaseComponent):
    """Renderiza imagens únicas, sequências/grades de imagens e diagramas Mermaid."""

    def __init__(
        self,
        st_module: Any,
        config: PresentationConfig,
        asset_manager: AssetManager | None = None,
    ) -> None:
        super().__init__(st_module, config)
        self._assets = asset_manager

    def _resolve_source(self, source: Any) -> Any:
        if isinstance(source, str) and source.startswith(("http://", "https://")):
            return source
        if isinstance(source, (str, Path)):
            if self._assets is not None:
                return str(self._assets.resolve(source))
            return str(Path(source))
        return source

    def image(
        self,
        source: Any,
        *,
        caption: str = "",
        width: int | None = None,
        bordered: bool = False,
        center: bool = True,
        border: BorderStyle | None = None,
    ) -> None:
        """Exibe uma imagem resolvendo seu caminho automaticamente via `AssetManager`."""
        resolved = self._resolve_source(source)
        kwargs: dict[str, Any] = {"caption": caption}
        if width is not None:
            kwargs["width"] = width

        border_style = resolve_border_style(border, theme=self.theme, bordered=bordered)
        if border_style != "none":
            with create_bordered_container(
                self._st,
                border_style=border_style,
                center=center,
            ):
                self._st.image(resolved, **kwargs)
        else:
            self._st.image(resolved, **kwargs)

    def image_gallery(
        self,
        sources: Sequence[ImageItem],
        *,
        columns: int = 1,
        bordered: bool = False,
        width: int | None = None,
        border: BorderStyle | None = None,
    ) -> None:
        """Renderiza uma sequência vertical ou grade em colunas de imagens.

        Cada item pode ser um nome de arquivo/`Path` ou uma tupla `(fonte, caption)`.
        """
        if columns < 1:
            raise ValueError("O número de colunas da galeria deve ser maior ou igual a 1.")

        normalized: list[tuple[Any, str]] = []
        for item in sources:
            if isinstance(item, tuple) and len(item) == 2:
                normalized.append((item[0], str(item[1])))
            else:
                normalized.append((item, ""))

        if columns == 1:
            for src, cap in normalized:
                self.image(src, caption=cap, width=width, bordered=bordered, border=border)
            return

        for start in range(0, len(normalized), columns):
            row_items = normalized[start : start + columns]
            cols = self._st.columns(columns)
            for col, (src, cap) in zip(cols, row_items):
                with col:
                    self.image(src, caption=cap, width=width, bordered=bordered, border=border)

    @staticmethod
    def _extract_mermaid_source(diagram: str) -> str:
        cleaned = textwrap.dedent(diagram).strip()
        fenced_match = re.match(r"^```mermaid\s*\n(.*?)\n```$", cleaned, flags=re.DOTALL)
        if fenced_match:
            cleaned = textwrap.dedent(fenced_match.group(1)).strip()
        return cleaned

    @classmethod
    def format_mermaid(cls, diagram: str) -> str:
        """Normaliza a indentação de um diagrama Mermaid e o envolve em bloco Markdown."""
        return f"```mermaid\n{cls._extract_mermaid_source(diagram)}\n```"

    @staticmethod
    def _is_vertical_mermaid(source: str) -> bool:
        """Detecta diagramas Mermaid verticais (TD, TB ou BT) ignorando rótulos e estilos."""
        non_comment = "\n".join(
            ln for ln in source.splitlines() if not ln.lstrip().startswith("%%")
        )
        return bool(_VERTICAL_MERMAID_RE.search(non_comment))

    @classmethod
    def _estimate_mermaid_height(cls, source: str) -> int:
        """Estima a altura inicial do iframe conforme tipo, orientação e ramificação."""
        logic_lines = [
            ln
            for ln in source.splitlines()
            if ln.strip()
            and not ln.lstrip().startswith(("%%", "style ", "classDef ", "linkStyle "))
        ]
        non_comment = "\n".join(logic_lines)
        if _FLOWCHART_VERTICAL_RE.search(non_comment):
            return max(240, min(1400, len(logic_lines) * 108 + 44))
        if cls._is_vertical_mermaid(source):
            return max(240, min(1400, len(logic_lines) * 56 + 110))

        # Diagramas horizontais (LR/RL): estima número de faixas paralelas e subgraphs
        source_counts: dict[str, int] = {}
        subgraph_count = 0
        for ln in logic_lines:
            stripped = ln.strip()
            if stripped.lower().startswith("subgraph "):
                subgraph_count += 1
                continue
            match = _EDGE_SOURCE_RE.match(stripped)
            if match:
                node_id = match.group(1)
                source_counts[node_id] = source_counts.get(node_id, 0) + 1

        max_fanout = max(source_counts.values(), default=1)
        extra_lanes = max(max_fanout - 1, 0)
        estimated = 108 + extra_lanes * 68 + subgraph_count * 52
        return max(104, min(520, estimated))

    def _build_mermaid_html(self, source: str, *, auto_height: bool = True) -> str:
        t = self.theme
        bg = t.background_color
        font = t.font_family
        font_stack = f"'{font}', -apple-system, BlinkMacSystemFont, sans-serif"
        font_link = (
            f'<link rel="stylesheet" href="{html.escape(t.google_font_url)}">'
            if t.google_font_url
            else ""
        )
        escaped_src = html.escape(source)
        src_json = json.dumps(source)
        theme_vars_json = json.dumps(
            {
                "background": bg,
                "primaryColor": "#fafafa",
                "primaryTextColor": t.text_color,
                "primaryBorderColor": t.card_border_color,
                "lineColor": t.text_color,
                "secondaryColor": "#f4f7fe",
                "secondaryTextColor": t.text_color,
                "secondaryBorderColor": t.primary_color,
                "tertiaryColor": "#f3f9f5",
                "tertiaryTextColor": t.text_color,
                "edgeLabelBackground": bg,
                "clusterBkg": "#fafafa",
                "clusterBorder": t.grey_border_color,
                "fontFamily": font_stack,
                "fontSize": "15px",
            }
        )
        auto_height_js = "true" if auto_height else "false"
        fixed_svg_css = (
            ""
            if auto_height
            else "\n    max-height: calc(100vh - 24px) !important;\n    width: auto !important;"
        )
        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
{font_link}
<style>
  html, body {{
    margin: 0;
    padding: 0;
    width: 100%;
    min-height: 100vh;
    background: {bg};
    font-family: {font_stack};
    overflow: hidden;
  }}
  body {{
    display: flex;
    justify-content: center;
    align-items: center;
  }}
  #stnotes-mermaid-wrap {{
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    padding: 12px 8px;
    width: 100%;
    box-sizing: border-box;
  }}
  #stnotes-mermaid-wrap svg {{
    display: block;
    margin: 0 auto;
    max-width: 100%;
    height: auto !important;{fixed_svg_css}
  }}
  .stnotes-mermaid-error {{
    width: 100%;
    box-sizing: border-box;
    margin: 0 0 8px 0;
    padding: 8px 12px;
    border-radius: 8px;
    background: #fdf3f2;
    color: #872421;
    border-left: 3px solid #d9534f;
    font-size: 13px;
    line-height: 1.4;
  }}
  pre.fallback {{
    margin: 0;
    padding: 16px;
    background: #fafafa;
    border-radius: 8px;
    font-size: 14px;
    color: #18181b;
    overflow-x: auto;
    width: 100%;
    box-sizing: border-box;
  }}
</style>
</head>
<body>
  <div id="stnotes-mermaid-wrap"><pre class="fallback">{escaped_src}</pre></div>
  <script type="module">
    const source = {src_json};
    const themeVariables = {theme_vars_json};
    const autoHeight = {auto_height_js};
    const wrap = document.getElementById('stnotes-mermaid-wrap');
    let applyingResize = false;
    let lastAppliedHeight = 0;
    let mo = null;

    function measureHeight() {{
      const svg = wrap.querySelector('svg');
      if (svg) {{
        const rectH = svg.getBoundingClientRect().height;
        const vb = svg.viewBox && svg.viewBox.baseVal ? svg.viewBox.baseVal.height : 0;
        const svgH = Math.max(rectH, vb > 0 && rectH === 0 ? vb : 0);
        return Math.max(Math.ceil(svgH + 28), 72);
      }}
      return Math.max(Math.ceil(wrap.getBoundingClientRect().height) + 2, 72);
    }}

    function scaleSvgToViewportIfClipped() {{
      const svg = wrap.querySelector('svg');
      if (!svg || !window.innerHeight) return;
      const svgRect = svg.getBoundingClientRect();
      const maxH = Math.max(120, window.innerHeight - 24);
      if (svgRect.height > maxH + 4) {{
        svg.style.setProperty('max-height', maxH + 'px', 'important');
        svg.style.setProperty('width', 'auto', 'important');
      }}
    }}

    function isElementContainer(el) {{
      if (!el || !el.getAttribute) return false;
      const testId = el.getAttribute('data-testid');
      if (testId === 'stElementContainer' || testId === 'element-container') return true;
      return Boolean(
        el.classList &&
        (el.classList.contains('stElementContainer') || el.classList.contains('element-container'))
      );
    }}

    function isLayoutBoundary(el) {{
      if (!el) return true;
      const tag = el.tagName ? el.tagName.toUpperCase() : '';
      if (tag === 'SECTION' || tag === 'MAIN' || tag === 'BODY' || tag === 'HTML') return true;
      const testId = el.getAttribute ? el.getAttribute('data-testid') : '';
      return (
        testId === 'stVerticalBlock' ||
        testId === 'stVerticalBlockBorderWrapper' ||
        testId === 'stHorizontalBlock' ||
        testId === 'stColumn' ||
        testId === 'column' ||
        testId === 'stMain' ||
        testId === 'stMainBlockContainer' ||
        testId === 'stAppViewContainer'
      );
    }}

    function findInnerWrappersAndContainer(frame) {{
      const wrappers = [];
      let container = null;
      let parent = frame.parentElement;
      for (let i = 0; i < 6 && parent; i++) {{
        if (isElementContainer(parent)) {{
          container = parent;
          break;
        }}
        if (isLayoutBoundary(parent)) {{
          return {{ wrappers: [], container: null }};
        }}
        wrappers.push(parent);
        parent = parent.parentElement;
      }}
      return container ? {{ wrappers, container }} : {{ wrappers: [], container: null }};
    }}

    function observeFrame() {{
      if (mo && window.frameElement) {{
        mo.observe(window.frameElement, {{ attributes: true, attributeFilter: ['height', 'style'] }});
      }}
    }}

    function fitFrame() {{
      if (!autoHeight) {{
        scaleSvgToViewportIfClipped();
        return;
      }}
      if (applyingResize) return;
      applyingResize = true;
      if (mo) mo.disconnect();
      try {{
        const svg = wrap.querySelector('svg');
        if (svg) {{
          svg.style.removeProperty('max-height');
          svg.style.removeProperty('width');
        }}
        const h = measureHeight();
        const targetPx = h + 'px';
        const targetAttr = String(h);
        let resized = false;
        const frame = window.frameElement;
        if (frame) {{
          const {{ wrappers, container }} = findInnerWrappersAndContainer(frame);
          for (const wrapper of wrappers) {{
            if (wrapper.style) {{
              wrapper.style.setProperty('flex', '0 0 auto', 'important');
              wrapper.style.setProperty('height', 'auto', 'important');
              wrapper.style.setProperty('min-height', '0px', 'important');
              wrapper.style.setProperty('max-height', 'none', 'important');
            }}
          }}
          if (container && container.style) {{
            container.style.setProperty('flex', '0 0 auto', 'important');
            container.style.setProperty('height', 'auto', 'important');
            container.style.setProperty('min-height', '0px', 'important');
            container.style.setProperty('max-height', 'none', 'important');
          }}
          if (
            frame.style.height !== targetPx ||
            frame.style.minHeight !== '0px' ||
            frame.getAttribute('height') !== targetAttr ||
            lastAppliedHeight !== h
          ) {{
            frame.style.setProperty('height', targetPx, 'important');
            frame.style.setProperty('min-height', '0px', 'important');
            frame.style.setProperty('max-height', 'none', 'important');
            frame.height = targetAttr;
            lastAppliedHeight = h;
          }}
          resized = true;
        }}
        if (!resized) {{
          scaleSvgToViewportIfClipped();
        }}
      }} catch (_) {{
        scaleSvgToViewportIfClipped();
      }} finally {{
        if (mo) {{
          mo.takeRecords();
          observeFrame();
        }}
        applyingResize = false;
      }}
    }}

    async function loadMermaid() {{
      const cdns = [
        'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs',
        'https://unpkg.com/mermaid@11/dist/mermaid.esm.min.mjs'
      ];
      let lastErr = null;
      for (const url of cdns) {{
        try {{
          const mod = await import(url);
          if (mod && mod.default) return mod.default;
        }} catch (err) {{
          lastErr = err;
        }}
      }}
      throw lastErr || new Error('Não foi possível carregar o Mermaid.');
    }}

    function showErrorFallback(err) {{
      const notice = document.createElement('div');
      notice.className = 'stnotes-mermaid-error';
      const detail = err && err.message ? ' (' + err.message + ')' : '';
      notice.textContent = 'Não foi possível renderizar o diagrama Mermaid' + detail;
      wrap.prepend(notice);
      fitFrame();
    }}

    try {{
      const mermaid = await loadMermaid();
      mermaid.initialize({{
        startOnLoad: false,
        theme: 'base',
        themeVariables,
        securityLevel: 'loose',
        flowchart: {{ useMaxWidth: true }},
        fontFamily: {json.dumps(font_stack)}
      }});
      const id = 'stnotes_m_' + Math.random().toString(36).slice(2, 10);
      const {{ svg }} = await mermaid.render(id, source);
      wrap.innerHTML = svg;

      if (typeof ResizeObserver !== 'undefined') {{
        const ro = new ResizeObserver(() => fitFrame());
        ro.observe(wrap);
      }}
      if (autoHeight && window.frameElement && typeof MutationObserver !== 'undefined') {{
        mo = new MutationObserver(() => {{
          if (!applyingResize) fitFrame();
        }});
        observeFrame();
      }}
      window.addEventListener('resize', fitFrame);
      if (document.fonts && document.fonts.ready) {{
        document.fonts.ready.then(() => fitFrame());
      }}
      requestAnimationFrame(() => {{
        fitFrame();
        setTimeout(fitFrame, 80);
        setTimeout(fitFrame, 250);
      }});
    }} catch (err) {{
      showErrorFallback(err);
    }}
  </script>
</body>
</html>"""

    def mermaid(
        self,
        diagram: str,
        *,
        bordered: bool = True,
        caption: str | None = None,
        height: int | None = None,
        border: BorderStyle | None = None,
    ) -> str:
        """Renderiza um diagrama Mermaid em SVG interativo (com fallback Markdown para testes)."""
        source = self._extract_mermaid_source(diagram)
        markdown_block = f"```mermaid\n{source}\n```"
        border_style = resolve_border_style(border, theme=self.theme, bordered=bordered)
        is_active_fn = getattr(self._st, "is_active", None)
        is_active = is_active_fn() if callable(is_active_fn) else True

        base_st = getattr(self._st, "_st", self._st)
        components_html = getattr(
            getattr(getattr(base_st, "components", None), "v1", None),
            "html",
            None,
        )

        if callable(components_html) and is_active:
            default_height = height or self._estimate_mermaid_height(source)
            html_doc = self._build_mermaid_html(source, auto_height=(height is None))
            if border_style != "none":
                with create_bordered_container(self._st, border_style=border_style):
                    components_html(html_doc, height=default_height, scrolling=False)
            else:
                components_html(html_doc, height=default_height, scrolling=False)
        else:
            if border_style != "none":
                with create_bordered_container(self._st, border_style=border_style):
                    self._st.markdown(markdown_block)
            else:
                self._st.markdown(markdown_block)

        if caption:
            self._st.caption(caption)

        return markdown_block
