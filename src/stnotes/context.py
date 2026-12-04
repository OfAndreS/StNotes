"""Gerador de contexto estruturado em Markdown para consumo por LLMs via harness."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from stnotes.assets import (
    DEFAULT_AUDIO_EXTENSIONS,
    DEFAULT_IMAGE_EXTENSIONS,
    AssetKind,
    list_editorial_assets,
)
from stnotes.components.data import HighlightLevel
from stnotes.config import PresentationTheme

DEFAULT_CONTEXT_DIR = ".stnotes"
DEFAULT_CONTEXT_FILENAME = "CONTEXT.md"

ThemePreset = Literal["editorial", "compact", "classic"]
ProjectLayout = Literal["modular", "simple"]

_ASSET_DESCRIPTIONS: dict[str, str] = {
    # PNG (11)
    "access_desk": "Mesa de atendimento / controle de acesso e governança",
    "ai_pipeline": "Pipeline de IA / processamento inteligente de dados",
    "classification_network": "Rede de classificação e taxonomia de dados",
    "cloud_architecture": "Arquitetura em nuvem e infraestrutura distribuída",
    "coverage_laptop": "Notebook com cobertura / monitoramento de ambiente",
    "discovery_cover": "Capa editorial para Data Discovery / análise exploratória",
    "performance_growth": "Crescimento de performance, escala e métricas de negócio",
    "remediation_analytics": "Analytics e remediação de riscos / incidentes",
    "roadmap_planning": "Planejamento estratégico e roadmap de produto",
    "security_audit": "Auditoria de segurança, conformidade e proteção de dados",
    "team_collaboration": "Colaboração entre times de engenharia e produto",
    # SVG (25 temas, cada um com versão estática e `_animated.svg`)
    "ab_testing": "Experimentos A/B e comparação controlada de variantes",
    "access_governance": "Governança de acesso, permissões e papéis (RBAC)",
    "ai_shield": "Segurança para IA, guardrails e proteção contra vazamento",
    "alert_incident": "Alertas operacionais, detecção e resposta a incidentes",
    "api_gateway": "API Gateway, roteamento de borda e microsserviços",
    "cache_speed": "Camada de cache, baixa latência e aceleração",
    "ci_cd_pipeline": "Pipeline de CI/CD, build, testes e deploy contínuo",
    "classification_nodes": "Classificação de nós, entidades e rótulos",
    "cloud_nodes": "Nós distribuídos em nuvem e topologia multi-região",
    "code_review": "Revisão de código, pull requests e qualidade de software",
    "container_pods": "Containers, pods e orquestração (Kubernetes)",
    "coverage_workspace": "Cobertura de workspace, inventário e escopo",
    "database_cluster": "Cluster de banco de dados, replicação e persistência",
    "discovery_analytics": "Descoberta de dados e painel analítico editorial",
    "event_bus": "Barramento de eventos, mensageria assíncrona e pub/sub",
    "interactive_quiz": "Quiz interativo, verificação de aprendizado e engajamento",
    "lock_verification": "Verificação criptográfica, autenticação e cadeado de segurança",
    "metrics_dashboard": "Dashboard de KPIs, telemetria e indicadores",
    "ml_training": "Treinamento de modelos de Machine Learning e avaliação",
    "observability_traces": "Observabilidade, logs, métricas e traces distribuídos",
    "rag_search": "Busca semântica, vetores e arquitetura RAG (Retrieval-Augmented Generation)",
    "remediation_automation": "Automação de remediação, playbooks e correção automática",
    "stepper_journey": "Jornada passo a passo, onboarding e fluxo em etapas",
    "timeline_milestones": "Linha do tempo, marcos de entrega e evolução",
    "workflow_sync": "Sincronização de fluxos de trabalho e orquestração",
}


def _describe_asset(filename: str) -> str:
    stem = Path(filename).stem
    is_animated = stem.endswith("_animated")
    base_stem = stem[: -len("_animated")] if is_animated else stem
    base_desc = _ASSET_DESCRIPTIONS.get(
        base_stem,
        base_stem.replace("_", " ").replace("-", " ").strip().capitalize(),
    )
    if is_animated:
        return f"{base_desc} (versão SVG animada)"
    return base_desc


def _format_asset_lines(kind: AssetKind) -> str:
    assets = list_editorial_assets(kind=kind)
    if not assets:
        return "- *(nenhum asset encontrado)*"
    return "\n".join(f"- `{path.name}` — {_describe_asset(path.name)}" for path in assets)


def _render_project_section(
    *,
    project_name: str | None,
    title: str | None,
    brand_label: str | None,
    author: str,
    theme: ThemePreset,
    paginated: bool,
    auto_number: bool,
    layout: ProjectLayout,
    with_assets: bool,
    assets_format: AssetKind,
) -> str:
    if not title and not project_name:
        return ""

    entry_file = "app.py" if layout == "simple" else "src/app.py"
    assets_mode = (
        f"Pasta local `./assets/` (assets editoriais exportados no formato `{assets_format}`)"
        if with_assets
        else "Direto do pacote via `get_editorial_assets_dir()` (pasta `./assets/` reservada para mídia própria)"
    )
    sections_note = (
        "Arquivo único (`app.py`)."
        if layout == "simple"
        else "Modular (`src/app.py` + classes `SlideSection` em `src/sections/`)."
    )
    author_display = author or "*(não definido)*"

    return f"""## 1. Contexto Deste Projeto

- **Projeto**: `{project_name or title}`
- **Título da apresentação**: `{title or project_name}`
- **Brand label (kicker padrão)**: `{brand_label or title or project_name}`
- **Autor**: `{author_display}`
- **Estrutura**: {sections_note}
- **Ponto de entrada**: `{entry_file}`
- **Tema inicial**: `PresentationTheme.{theme}()`
- **Modo paginado (`paginated`)**: `{paginated}`
- **Numeração automática (`auto_number`)**: `{auto_number}`
- **Origem dos assets**: {assets_mode}
- **Comando de execução**:

```bash
streamlit run {entry_file}
```

"""


def render_llm_context(
    *,
    project_name: str | None = None,
    title: str | None = None,
    brand_label: str | None = None,
    author: str = "",
    theme: ThemePreset = "editorial",
    paginated: bool = False,
    auto_number: bool = False,
    layout: ProjectLayout = "modular",
    with_assets: bool = False,
    assets_format: AssetKind = "svg_static",
) -> str:
    """Gera um documento Markdown completo sobre o StNotes otimizado para LLMs/harnesses."""
    from stnotes import __all__ as public_exports
    from stnotes import __version__

    editorial_theme = PresentationTheme.editorial()
    compact_theme = PresentationTheme.compact()
    classic_theme = PresentationTheme.classic()

    png_assets = list_editorial_assets(kind="png")
    svg_static_assets = list_editorial_assets(kind="svg_static")
    svg_animated_assets = list_editorial_assets(kind="svg_animated")
    total_assets = len(png_assets) + len(svg_static_assets) + len(svg_animated_assets)

    project_block = _render_project_section(
        project_name=project_name,
        title=title,
        brand_label=brand_label,
        author=author,
        theme=theme,
        paginated=paginated,
        auto_number=auto_number,
        layout=layout,
        with_assets=with_assets,
        assets_format=assets_format,
    )

    highlight_levels = ", ".join(f"`HighlightLevel.{lvl.name}`" for lvl in HighlightLevel)
    image_exts = ", ".join(f"`{ext}`" for ext in DEFAULT_IMAGE_EXTENSIONS)
    audio_exts = ", ".join(f"`{ext}`" for ext in DEFAULT_AUDIO_EXTENSIONS)
    exports_inline = ", ".join(f"`{name}`" for name in public_exports)

    sec_offset = 1 if project_block else 0

    return f"""# StNotes — Contexto Técnico para Agentes / LLMs

> **Versão da biblioteca**: `stnotes {__version__}` (Python `>=3.10`, Streamlit `>=1.32.0`)
> **Propósito deste arquivo**: referência local auto-gerada (ignorada pelo Git em `{DEFAULT_CONTEXT_DIR}/`) contendo a API completa, comandos CLI, catálogo exato de assets e convenções do **StNotes** para que modelos de linguagem e harnesses criem ou editem apresentações sem alucinar métodos, parâmetros ou nomes de arquivos.

{project_block}## {1 + sec_offset}. O Que É o StNotes

O **StNotes** é uma biblioteca Python orientada a objetos sobre o **Streamlit** para criar apresentações técnicas em código com identidade editorial limpa (tipografia `DM Sans`, fundo branco `#ffffff`, alto contraste `#000000` e acentos geométricos).

Princípios essenciais:
- Toda apresentação roda dentro do context manager `with Presentation(...) as deck:`.
- `Presentation` configura `st.set_page_config`, força o tema claro nativo, injeta o CSS global uma única vez, centraliza o conteúdo em colunas e monta o sumário clicável na barra lateral (`show_toc=True`).
- Apresentações maiores são divididas em subclasses de `SlideSection` e registradas via `deck.add_section(...)` / `deck.add_sections([...])`.

---

## {2 + sec_offset}. Comandos CLI e Fluxo de Trabalho

A CLI oficial é `stnotes` (também disponível como `python -m stnotes` e o atalho `stnotes-assets`):

```bash
# 1) Criar novo projeto modular (src/app.py + src/sections/ + .stnotes/CONTEXT.md)
stnotes init minha-apresentacao --title "Minha Apresentação" --author "Nome"

# Flags suportadas por `stnotes init`:
#   destination              Diretório destino (padrão: .)
#   --title TEXT             Título da apresentação (padrão: derivado do nome da pasta)
#   --brand TEXT             Rótulo de marca exibido nos kickers
#   --author TEXT            Autor exibido na capa
#   --theme PRESET           editorial (padrão) | compact | classic
#   --paginated              Ativa modo paginado (um slide por vez com botões Anterior/Próximo)
#   --auto-number            Ativa numeração hierárquica automática (01 ) -, 1.1 ), 1.1.1 ))
#   --simple                 Estrutura enxuta em arquivo único (app.py em vez de src/)
#   --with-assets            Copia ilustrações editoriais do pacote para ./assets/
#   --assets-format FMT      all | png | svg | svg_static (padrão) | svg_animated
#   --no-context             Não gera .stnotes/CONTEXT.md
#   --force / --overwrite    Sobrescreve arquivos existentes

# 2) Exportar ilustrações editoriais embutidas para uma pasta local
stnotes assets ./assets --format all            # all | png | svg | svg_static | svg_animated
stnotes assets ./assets --format svg_animated --overwrite
stnotes-assets ./assets                         # atalho equivalente

# 3) Regenerar/atualizar este arquivo de contexto após atualizar o StNotes
stnotes context                                 # cria/atualiza ./.stnotes/CONTEXT.md
stnotes context ./meu-projeto                   # cria/atualiza em outro diretório
stnotes context --stdout                        # imprime o Markdown no terminal

# 4) Executar e validar a apresentação
streamlit run src/app.py                        # modo modular
streamlit run app.py                            # modo --simple
python -m py_compile src/app.py                 # validação rápida de sintaxe

# 5) Atualizar a biblioteca StNotes no ambiente
pip install --upgrade --force-reinstall --no-deps git+https://github.com/OfAndreS/StNotes.git
python -c "import stnotes; print(stnotes.__file__, stnotes.__version__)"
```

---

## {3 + sec_offset}. API Pública Exportada (`from stnotes import ...`)

Símbolos disponíveis diretamente em `stnotes`:
{exports_inline}

Imports mais comuns em apresentações:
```python
from stnotes import (
    AssetManager,
    AudioTrack,
    HighlightLevel,
    HighlightSpan,
    Presentation,
    PresentationConfig,
    PresentationTheme,
    SlideSection,
    export_editorial_assets,
    get_editorial_assets_dir,
)
```

---

## {4 + sec_offset}. Configuração (`Presentation`, `PresentationConfig`, `PresentationTheme`)

### Construtor `Presentation(...)`

```python
Presentation(
    title: str = "Apresentação",
    *,
    page_icon: str | None = None,
    layout: Literal["centered", "wide"] = "wide",
    assets_dir: str | Path | None = None,
    auto_number: bool = True,
    brand_label: str | None = None,
    repeat_brand_kicker: bool = False,
    paginated: bool = False,
    show_toc: bool = False,
    toc_title: str = "Sumário",
    force_light_theme: bool = True,
    configure_page: bool = True,
    theme: PresentationTheme | None = None,
    config: PresentationConfig | None = None,
    st_module: Any | None = None,
)
```

Propriedades somente-leitura disponíveis na instância `deck`:
- `deck.config -> PresentationConfig`
- `deck.theme -> PresentationTheme`
- `deck.assets -> AssetManager | None`
- `deck.tracker -> SectionTracker`
- `deck.sections -> tuple[SectionEntry, ...]`
- `deck.setup(configure_page: bool = True) -> Presentation` (chamado automaticamente no `with`)

### Presets e Campos de `PresentationTheme`

| Preset | Descrição | Tamanhos chave |
|---|---|---|
| `PresentationTheme.editorial()` | Padrão: `DM Sans`, fundo `#ffffff`, bordas `#000000`, sem divisores em tópicos, callout minimalista, tabelas arredondadas. | Capa `{editorial_theme.cover_title_font_size}`, Tópico `{editorial_theme.topic_font_size}`, Subtópico `{editorial_theme.subtopic_font_size}`, Parágrafo `{editorial_theme.paragraph_font_size}` |
| `PresentationTheme.compact()` | Mais compacto para telas menores ou conteúdo denso. | Capa `{compact_theme.cover_title_font_size}`, Tópico `{compact_theme.topic_font_size}`, Subtópico `{compact_theme.subtopic_font_size}`, Parágrafo `{compact_theme.paragraph_font_size}` |
| `PresentationTheme.classic()` | Tópicos com divisores (`topic_dividers=True`), callouts com barra lateral colorida (`callout_minimal=False`), tabela reta (`table_rounded=False`), divisor `{classic_theme.divider_color}`. | Mesma escala tipográfica do `editorial()` |

Principais campos customizáveis em `PresentationTheme(...)`:
- Tipografia: `font_family`, `google_font_url`, `cover_title_font_size`, `cover_subtitle_font_size`, `topic_font_size`, `subtopic_font_size`, `paragraph_font_size`, `paragraph_align`, `paragraph_max_width`, `code_font_size`, `card_font_size`, `table_font_size`.
- Cores: `background_color` (`#ffffff`), `text_color` (`#000000`), `muted_text_color` (`#52525b`), `primary_color` (`#3f7bde`), `accent_colors` (`("#3f7bde", "#579568", "#e19b4d", "#8461f0")`).
- Bordas e layout: `default_border` (`"black"` | `"grey"` | `"none"`), `card_border_color`, `card_border_width`, `card_border_radius`, `grey_border_color`, `grey_border_width`, `default_media_vertical_align` (`"top"` | `"center"` | `"bottom"`), `default_subtopic_spacing_px`, `column_ratios` (`(0.75, 8.5, 0.75)`), `clean_chrome` (`True`).

### Tipos Literais Aceitos

- `BorderStyle`: `"black"`, `"grey"` (também aceita `"gray"`), `"none"`
- `TextAlign`: `"left"`, `"center"`, `"right"`, `"justify"`
- `PageLayout`: `"centered"`, `"wide"`
- `VerticalAlign`: `"top"`, `"center"`, `"bottom"`
- `BulletMarker`: `"asterisk"`, `"dot"`, `"dash"`
- `CalloutVariant`: `"info"`, `"success"`, `"warning"`, `"danger"`, `"neutral"`
- `TocLocation`: `"sidebar"`, `"main"`
- `ContentBlock`: `str | Sequence[str] | Callable[[], None]`

---

## {5 + sec_offset}. Referência Completa de Métodos do `deck` (`Presentation`)

### 5.1 Estrutura, Capa, Slides e Navegação

- **`deck.cover(*, title=None, subtitle=None, author=None, date=None, image=None, caption="", image_width=None, image_position="below", image_vertical_align=None, kicker=None) -> None`**
  - Renderiza o slide de capa. `image_position` aceita `"below"` ou `"right"`. Avança o slide no modo paginado.
- **`deck.topic(title, *, numbered=None, spacing_after_px=0, kicker=None) -> SectionEntry`**
  - Renderiza um tópico principal (`H1`), registra âncora no sumário e avança o slide no modo paginado.
- **`deck.subtopic(title, *, level=2, spacing_px=None, numbered=None) -> SectionEntry`**
  - Renderiza subtópico hierárquico (`level >= 2`, ex.: `1.1 )`, `1.1.1 )`). Permanece no mesmo slide no modo paginado. Levanta `InvalidSectionLevelError` se `level < 2`.
- **`deck.split_slide(title=None, body=None, *, media=None, media_position="right", media_vertical_align=None, title_bottom=False, numbered=None, kicker=None, ratio=(1.15, 0.85), media_caption="", media_width=None) -> SectionEntry | None`**
  - Slide editorial de duas colunas (texto + mídia). `body` aceita `str`, `Sequence[str]` ou `Callable[[], None]`. `media` aceita nome de asset/`Path`/URL/PIL ou `Callable[[], None]`. `media_position` aceita `"left"` ou `"right"`. Avança o slide no modo paginado.
- **`deck.new_slide(*, divider=False) -> None`**
  - Inicia explicitamente um novo slide no modo paginado (ou desenha divisor horizontal se `divider=True` no modo contínuo).
- **`deck.kicker(label, *, accent_color=None) -> None`**
  - Renderiza o cabeçalho discreto com ícone asterisco colorido rotacionando `theme.accent_colors`.
- **`deck.render_toc(*, title=None, location="sidebar") -> str`**
  - Renderiza o sumário clicável (`location="sidebar"` ou `"main"`). Quando `show_toc=True`, é renderizado automaticamente ao sair do bloco `with Presentation(...)`.
- **`deck.add_section(section: SlideSection) -> None`** / **`deck.add_sections(sections: Iterable[SlideSection]) -> None`**
  - Executa uma ou mais instâncias de `SlideSection`.

### 5.2 Tipografia e Espaçamento

- **`deck.paragraph(text, *, font_size=None, align=None, escape_html=False) -> None`**
  - Renderiza parágrafo estilizado (`<p class="stnotes-paragraph">`). Aceita HTML inline por padrão (`escape_html=False`).
- **`deck.bullets(items, *, marker="asterisk", accent_color=None, font_size=None, escape_html=False) -> None`**
  - Lista editorial com marcadores `"asterisk"`, `"dot"` ou `"dash"`. Aceita HTML inline por padrão.
- **`deck.callout(message, *, title=None, variant="info", escape_html=True, border=None) -> None`**
  - Caixa de destaque (`variant`: `"info"`, `"success"`, `"warning"`, `"danger"`, `"neutral"`). **Atenção**: `escape_html=True` por padrão! Passe `escape_html=False` se usar `<strong>`/`<code>` no texto.
- **`deck.latex(body, *, title=None, kicker=None, caption=None, help=None, bordered=True, border=None, accent_color=None) -> str`**
  - Card editorial de fórmula LaTeX (via KaTeX nativo do Streamlit). Dedenta e remove cercas externas `$$...$$` / `\\[...\\]` automaticamente; retorna a expressão limpa.
- **`deck.divider(*, color=None, thickness=None) -> None`**
  - Linha divisória horizontal.
- **`deck.spacer(height_px=40) -> None`**
  - Espaçamento vertical em pixels.

### 5.3 Mídia e Diagramas

- **`deck.image(source, *, caption="", width=None, bordered=False, center=True, border=None) -> None`**
  - Exibe imagem resolvida pelo `AssetManager` (ou URL `http(s)://`, `Path` absoluto ou objeto PIL). Suporta extensões {image_exts}.
- **`deck.image_gallery(sources, *, columns=1, bordered=False, width=None, border=None) -> None`**
  - Pilha vertical (`columns=1`) ou grade de imagens (`columns >= 2`). Cada item de `sources` pode ser `source` ou tupla `(source, caption)`.
- **`deck.mermaid(diagram, *, bordered=True, caption=None, height=None, border=None) -> str`**
  - Renderiza diagrama Mermaid em SVG com auto-ajuste de altura (suporta `graph LR`, `graph TD`, `sequenceDiagram`, `flowchart`, etc.). Dedenta automaticamente e remove cercas ```` ```mermaid ```` se presentes.

### 5.4 Áudio Editorial

- **`deck.audio(source, *, title=None, subtitle=None, kicker="Áudio", caption=None, transcript=None, mime_type=None, start_time=0.0, loop=False, autoplay=False, accent_color=None, bordered=True, border=None, height=None) -> str`**
  - Player de áudio customizado no estilo editorial do `PresentationTheme` (play/pause, barra de progresso, `±10s`, velocidade `1x`–`2x`, volume e transcrição colapsável).
  - `source` aceita nome de asset no `assets_dir`, `Path`, URL `http(s)://`, `bytes`/`bytearray` ou objeto file-like (`.read()`).
  - Extensões suportadas: {audio_exts}.
- **`deck.audio_playlist(tracks, *, title=None, kicker="Playlist de Áudio", caption=None, loop=False, autoplay=False, accent_color=None, bordered=True, border=None, height=None) -> str`**
  - Player multi-faixa com troca de faixa e transcrição por item. Cada elemento de `tracks` pode ser `AudioTrack(...)`, `source` ou tupla `(source, titulo)`.
- **`AudioTrack(source, title=None, subtitle=None, caption=None, transcript=None, mime_type=None, start_time=0.0, accent_color=None)`**
- **`detect_audio_mime(*, source_path=None, raw_bytes=None, explicit=None) -> str`**

### 5.5 Código e Demonstrações

- **`deck.code_block(code, *, language="python", output=None, bordered_output=True, output_as_markdown=False, line_numbers=False, border=None, output_border=None) -> str`**
  - Dedenta e exibe código com syntax highlighting. Se `output` for passado (valor, string ou `Callable[[], None]`), exibe o resultado logo abaixo em um container padronizado.
- **`deck.output_box(*items, bordered=True, as_markdown=False, border=None) -> None`**
  - Exibe um ou mais itens dentro de um container estilizado.
- **`deck.output_container(*, bordered=True, center=False, border=None) -> Iterator[Any]`**
  - Context manager para compor saídas Streamlit customizadas dentro de um card com borda do tema.
- **`deck.live_code(code_location="above") -> Any`**
  - Wrapper direto de `st.echo` para exibir e executar código ao vivo (`with deck.live_code(): ...`).

### 5.6 Dados, Destaques e Métricas

- **`deck.highlighted_text(text, spans=(), *, font_size=None, border=None) -> str`**
  - Card de texto com trechos anotados via `HighlightSpan`.
- **`deck.styled_table(data, *, highlights=None, border=None) -> str`**
  - Tabela HTML estilizada. `data` aceita `dict[str, Sequence]`, `Sequence[dict]` ou `DataFrame` (qualquer objeto com `.to_dict(orient="list")`). `highlights` mapeia `(nome_coluna, indice_linha) -> Sequence[HighlightSpan]`.
- **`deck.metrics(items, *, columns=None, border=None) -> str`**
  - Grade de KPIs. Cada item é `(label, value)` ou `(label, value, note)`.
- **`HighlightSpan(start, end, label="", score=None, level=None, bg_color=None, text_color=None)`**
  - Construtor auxiliar por confiança: `HighlightSpan.from_score(start, end, label, score, *, low_threshold=0.50, high_threshold=0.75)`.
  - Níveis semânticos (`HighlightLevel`): {highlight_levels}.

### 5.7 Componentes Interativos

Todos mantêm estado em `st.session_state` e aceitam `key: str | None = None`, `accent_color`, `border` e `ContentBlock = str | Sequence[str] | Callable[[], None]`:

- **`deck.reveal_card(prompt=None, answer="", *, title=None, kicker=None, reveal_label="Revelar resposta", hide_label="Ocultar resposta", initially_revealed=False, accent_color=None, key=None, escape_html=False, border=None) -> bool`**
  - Flashcard com botão de revelar/ocultar; retorna `True` quando revelado.
- **`deck.quiz(question, options, *, answer_index=0, explanation=None, title=None, kicker="Quiz", submit_label="Verificar resposta", accent_color=None, key=None, escape_html=False, border=None) -> bool | None`**
  - Múltipla escolha com verificação imediata; retorna `None` antes do envio, `True` se correto, `False` se incorreto.
- **`deck.quiz_summary(*, title="Resumo dos Questionários", kicker="Desempenho", empty_message=..., accent_color=None, border=None) -> tuple[int, int]`**
  - Exibe placar consolidado de todos os quizzes anteriores; retorna `(acertos, total_respondidos)`.
- **`deck.step_tabs(steps, *, title=None, kicker=None, accent_color=None, key=None, escape_html=False, border=None) -> int`**
  - Stepper horizontal interativo. `steps` é uma sequência de `(rotulo_etapa, ContentBlock)`; retorna o índice ativo (`0`-based).
- **`deck.compare_toggle(left_label, left_content, right_label, right_content, *, title=None, kicker="Comparativo", default_side="left", accent_color=None, key=None, escape_html=False, border=None) -> Literal["left", "right"]`**
  - Alternador A/B de dois cenários no mesmo card; retorna `"left"` ou `"right"`.
- **`deck.checklist(items, *, title="Checklist de Prontidão", kicker="Autoavaliação", default_checked=None, accent_color=None, key=None, border=None) -> list[bool]`**
  - Lista de checkboxes com barra de progresso; retorna lista de booleanos marcados.

---

## {6 + sec_offset}. Modularização com `SlideSection`

Padrão recomendado para dividir apresentações grandes em `src/sections/`:

```python
from stnotes import Presentation, SlideSection


class MinhaSecao(SlideSection):
    title = "Arquitetura do Sistema"   # usado automaticamente se auto_topic=True
    auto_topic = True                  # defina False se a seção começar com deck.split_slide(...)

    def render(self, presentation: Presentation) -> None:
        presentation.paragraph("Texto introdutório da seção.")
        presentation.bullets(["Ponto 1", "Ponto 2"])
```

No `src/app.py`:
```python
from sections.minha_secao import MinhaSecao

deck.add_section(MinhaSecao())
# ou: deck.add_sections([SecaoUm(), SecaoDois()])
```

---

## {7 + sec_offset}. Gerenciamento de Assets e Catálogo Editorial Completo ({total_assets} arquivos)

### Como Resolver Assets

- `AssetManager(base_dir)` resolve nomes relativos ao `assets_dir` da `Presentation` e levanta `AssetNotFoundError` se o arquivo não existir.
- Para usar as ilustrações embutidas sem copiá-las, configure `assets_dir=get_editorial_assets_dir()` ou passe `get_editorial_assets_dir() / "nome.svg"` diretamente para `deck.image(...)` / `deck.cover(image=...)` / `deck.split_slide(media=...)`.
- Se o projeto usa `assets_dir=Path(...) / "assets"` local e você quiser usar uma ilustração editorial embutida, **verifique se o arquivo existe em `./assets/`**; caso não exista, exporte com `stnotes assets ./assets` ou passe o caminho absoluto via `get_editorial_assets_dir() / "<arquivo>"`.
- Helpers úteis: `get_editorial_assets_dir()`, `list_editorial_assets(kind="all")`, `export_editorial_assets(dest, kind="all", overwrite=False)`, `is_animated_svg(path)`.

### Catálogo PNG ({len(png_assets)} itens)

{_format_asset_lines("png")}

### Catálogo SVG Estático ({len(svg_static_assets)} itens)

{_format_asset_lines("svg_static")}

### Catálogo SVG Animado ({len(svg_animated_assets)} itens)

{_format_asset_lines("svg_animated")}

---

## {8 + sec_offset}. Convenções e Pegadinhas Importantes (Checklist para LLMs)

1. **Nunca invente nomes de assets**: use apenas nomes exatos do catálogo acima ou arquivos realmente presentes na pasta `assets/` do projeto. Um nome inexistente gera `AssetNotFoundError`.
2. **HTML inline vs Markdown em texto**:
   - `paragraph()`, `bullets()`, `reveal_card()`, `quiz()`, `step_tabs()` e `compare_toggle()` renderizam dentro de tags HTML (`<p>`, `<li>`, `<div>`) com `escape_html=False` por padrão — prefira `<strong>negrito</strong>`, `<em>itálico</em>` e `<code>codigo</code>` em vez de sintaxe Markdown crua.
   - `callout()` tem `escape_html=True` por padrão — passe `escape_html=False` se incluir tags HTML no `message`.
3. **Modo paginado (`paginated=True`)**:
   - `cover()`, `topic()`, `split_slide()` e `new_slide()` criam um novo slide automaticamente.
   - `subtopic()` **não** cria um novo slide; permanece dentro do slide atual.
   - Em `SlideSection`, se o primeiro elemento da seção for um `split_slide(...)`, defina `auto_topic = False` na classe para evitar um slide vazio com apenas o título.
4. **Ordem de `quiz_summary()`**: chame `deck.quiz_summary()` **após** todos os `deck.quiz(...)` para que todos os questionários sejam contabilizados.
5. **Chaves estáveis (`key`) em componentes interativos**: os componentes geram chaves sequenciais automáticas, mas passe `key="..."` explícito se renderizar componentes interativos condicionalmente (ex.: dentro de `if`/`else`).
6. **Composição em `split_slide`**: tanto `body` quanto `media` aceitam funções/lambdas (`Callable[[], None]`) — use isso para combinar `paragraph` + `bullets` na coluna de texto ou `mermaid`/`metrics`/`audio` na coluna de mídia. Use `media_vertical_align="center"` quando quiser centralizar verticalmente a ilustração.
7. **Estilos de borda**: use apenas `"black"`, `"grey"` (ou `"gray"`) ou `"none"`. Quando `border=None`, cards/tabelas/código/mermaid/áudio herdam `theme.default_border` (`"black"` por padrão), enquanto `image(..., bordered=False)` fica sem borda.
8. **Imports em projetos modulares**: ao executar `streamlit run src/app.py`, o diretório `src/` entra no `sys.path`, portanto importe seções como `from sections.nome import MinhaSecao`.
9. **Validação rápida após edições**: rode `python -m py_compile src/app.py` (e nos arquivos alterados em `src/sections/`) para garantir ausência de erros de sintaxe antes de encerrar.
"""


def write_llm_context(
    destination: str | Path,
    *,
    filename: str = DEFAULT_CONTEXT_FILENAME,
    subdir: str | None = DEFAULT_CONTEXT_DIR,
    overwrite: bool = True,
    project_name: str | None = None,
    title: str | None = None,
    brand_label: str | None = None,
    author: str = "",
    theme: ThemePreset = "editorial",
    paginated: bool = False,
    auto_number: bool = False,
    layout: ProjectLayout = "modular",
    with_assets: bool = False,
    assets_format: AssetKind = "svg_static",
) -> Path | None:
    """Grava o arquivo de contexto LLM em `<destination>/<subdir>/<filename>`.

    Retorna o `Path` criado/atualizado, ou `None` quando o arquivo já existe e `overwrite=False`.
    """
    base_dir = Path(destination).expanduser().resolve()
    target_path = (base_dir / subdir / filename) if subdir else (base_dir / filename)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists() and not overwrite:
        return None

    content = render_llm_context(
        project_name=project_name,
        title=title,
        brand_label=brand_label,
        author=author,
        theme=theme,
        paginated=paginated,
        auto_number=auto_number,
        layout=layout,
        with_assets=with_assets,
        assets_format=assets_format,
    )
    target_path.write_text(content, encoding="utf-8")
    return target_path
