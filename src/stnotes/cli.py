"""Interface de linha de comando (CLI) e gerador de projetos base do StNotes."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Sequence

from stnotes.assets import AssetKind, export_editorial_assets
from stnotes.context import (
    DEFAULT_CONTEXT_DIR,
    DEFAULT_CONTEXT_FILENAME,
    render_llm_context,
    write_llm_context,
)

ThemePreset = Literal["editorial", "compact", "classic"]
ProjectLayout = Literal["modular", "simple"]


@dataclass(frozen=True)
class ProjectTemplateConfig:
    """Parâmetros de geração para um novo projeto de apresentação StNotes."""

    destination: Path
    title: str
    brand_label: str
    author: str = ""
    theme: ThemePreset = "editorial"
    paginated: bool = False
    auto_number: bool = False
    layout: ProjectLayout = "modular"
    with_assets: bool = False
    assets_format: AssetKind = "svg_static"
    include_context: bool = True
    overwrite: bool = False


def _humanize_project_name(name: str) -> str:
    """Converte o nome de pasta/slug em um título legível."""
    cleaned = re.sub(r"[-_]+", " ", name).strip()
    if not cleaned:
        return "Minha Apresentação"
    return " ".join(part.capitalize() for part in cleaned.split())


def _theme_expression(theme: ThemePreset) -> str:
    if theme == "compact":
        return "PresentationTheme.compact()"
    if theme == "classic":
        return "PresentationTheme.classic()"
    return "PresentationTheme.editorial()"


def _render_streamlit_config() -> str:
    return (
        "[theme]\n"
        'base = "light"\n'
        'backgroundColor = "#ffffff"\n'
        'secondaryBackgroundColor = "#fafafa"\n'
        'textColor = "#000000"\n'
        'primaryColor = "#3f7bde"\n'
    )


def _render_gitignore() -> str:
    return (
        ".venv/\n"
        "__pycache__/\n"
        "*.py[cod]\n"
        ".pytest_cache/\n"
        ".DS_Store\n"
        "\n"
        "# Contexto local da biblioteca para agentes/LLMs (não versionado)\n"
        f"{DEFAULT_CONTEXT_DIR}/\n"
    )


def _render_requirements() -> str:
    return (
        "streamlit>=1.32.0\n"
        "git+https://github.com/OfAndreS/StNotes.git\n"
    )


def _render_readme(cfg: ProjectTemplateConfig) -> str:
    entry_cmd = "streamlit run app.py" if cfg.layout == "simple" else "streamlit run src/app.py"
    tree = (
        f"{cfg.destination.name}/\n"
        "├── .streamlit/\n"
        "│   └── config.toml\n"
        "├── assets/\n"
        "├── app.py\n"
        "├── requirements.txt\n"
        "└── README.md"
        if cfg.layout == "simple"
        else f"{cfg.destination.name}/\n"
        "├── .streamlit/\n"
        "│   └── config.toml\n"
        "├── assets/\n"
        "├── src/\n"
        "│   ├── app.py\n"
        "│   └── sections/\n"
        "│       ├── __init__.py\n"
        "│       └── overview.py\n"
        "├── requirements.txt\n"
        "└── README.md"
    )
    return f"""# {cfg.title}

Apresentação criada com **StNotes** sobre Streamlit.

## Como executar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
{entry_cmd}
```

## Estrutura do projeto

```text
{tree}
```
"""


def _render_overview_section() -> str:
    return '''"""Seção inicial modularizada usando `SlideSection`."""

from __future__ import annotations

from stnotes import Presentation, SlideSection


class OverviewSection(SlideSection):
    """Exemplo de seção reutilizável para organizar tópicos da apresentação."""

    title = "Estrutura e Componentes"

    def render(self, presentation: Presentation) -> None:
        presentation.paragraph(
            "Separe cada grande tópico em sua própria classe <code>SlideSection</code> para manter "
            "a apresentação organizada e fácil de evoluir."
        )
        presentation.bullets(
            [
                "Tipografia editorial e tema claro padronizados via <code>PresentationTheme</code>.",
                "Diagramas Mermaid, blocos de código, tabelas e componentes interativos.",
                "Player de áudio editorial integrado com <code>deck.audio(...)</code>.",
            ]
        )
        presentation.mermaid(
            """
            graph LR
                A[app.py] --> B[Presentation]
                B --> C[SlideSection]
                C --> D[Slides no Streamlit]
            """,
            caption="Fluxo base de uma apresentação modular com StNotes",
        )
        presentation.callout(
            "Edite <code>src/sections/overview.py</code> ou crie novas classes em <code>src/sections/</code>.",
            title="Próximo passo",
            variant="info",
            escape_html=False,
        )
'''


def _render_app_py(cfg: ProjectTemplateConfig) -> str:
    is_simple = cfg.layout == "simple"
    assets_import = "" if cfg.with_assets else ", get_editorial_assets_dir"
    section_import = "" if is_simple else "from sections.overview import OverviewSection\n\n"
    assets_expr = (
        'Path(__file__).resolve().parent / "assets"'
        if (cfg.with_assets and is_simple)
        else (
            'Path(__file__).resolve().parent.parent / "assets"'
            if cfg.with_assets
            else "get_editorial_assets_dir()"
        )
    )
    path_import = "from pathlib import Path\n" if cfg.with_assets else ""
    cover_image = (
        '            image="discovery_analytics.svg",\n'
        '            image_position="right",\n'
        if (not cfg.with_assets or cfg.assets_format in ("all", "svg", "svg_static"))
        else (
            '            image="discovery_analytics_animated.svg",\n'
            '            image_position="right",\n'
            if cfg.assets_format == "svg_animated"
            else '            image="discovery_cover.png",\n            image_position="right",\n'
        )
    )
    author_line = f"            author={cfg.author!r},\n" if cfg.author else ""
    theme_expr = _theme_expression(cfg.theme)

    if is_simple:
        body_tail = '''
        deck.topic("Contexto e Objetivo", kicker="Introdução")
        deck.paragraph(
            "Use este arquivo único para prototipar rapidamente seus slides com o visual "
            "editorial do StNotes."
        )
        deck.bullets(
            [
                "Adicione novos tópicos com <code>deck.topic(...)</code> e <code>deck.split_slide(...)</code>.",
                "Inclua narrações ou trechos sonoros com <code>deck.audio(...)</code>.",
                "Alterne para o modo paginado ajustando <code>paginated=True</code>.",
            ]
        )
        deck.callout(
            "Consulte o TUTORIAL.md do StNotes para ver todos os componentes disponíveis.",
            title="Dica",
            variant="info",
        )
'''
    else:
        overview_media = (
            "coverage_workspace.svg"
            if (not cfg.with_assets or cfg.assets_format in ("all", "svg", "svg_static"))
            else (
                "coverage_workspace_animated.svg"
                if cfg.assets_format == "svg_animated"
                else "coverage_laptop.png"
            )
        )
        body_tail = f"""
        deck.split_slide(
            "Visão Geral",
            "Este projeto já vem configurado com tema claro nativo, sumário lateral "
            "e estrutura modular pronta para crescer.",
            media={overview_media!r} if (ASSETS_DIR / {overview_media!r}).exists() else None,
            media_position="right",
            kicker="Introdução",
        )

        deck.add_section(OverviewSection())
"""

    return f'''"""Ponto de entrada da apresentação {cfg.title}."""

from __future__ import annotations

{path_import}{section_import}from stnotes import Presentation, PresentationTheme{assets_import}

ASSETS_DIR = {assets_expr}


def main() -> None:
    with Presentation(
        title={cfg.title!r},
        assets_dir=ASSETS_DIR,
        auto_number={cfg.auto_number!r},
        brand_label={cfg.brand_label!r},
        paginated={cfg.paginated!r},
        show_toc=True,
        theme={theme_expr},
    ) as deck:
        deck.cover(
            title={cfg.title!r},
            subtitle="Apresentação técnica construída em Python com StNotes",
{author_line}{cover_image}        )
{body_tail}

if __name__ == "__main__":
    main()
'''


def _write_text_file(path: Path, content: str, *, overwrite: bool) -> bool:
    """Grava um arquivo texto, retornando `True` se foi escrito e `False` se preservado."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def init_project(
    destination: str | Path,
    *,
    title: str | None = None,
    brand_label: str | None = None,
    author: str = "",
    theme: ThemePreset = "editorial",
    paginated: bool = False,
    auto_number: bool = False,
    layout: ProjectLayout = "modular",
    with_assets: bool = False,
    assets_format: AssetKind = "svg_static",
    include_context: bool = True,
    overwrite: bool = False,
) -> list[Path]:
    """Cria a estrutura base de uma nova apresentação StNotes no diretório informado."""
    if theme not in ("editorial", "compact", "classic"):
        raise ValueError(
            f"Tema inválido: {theme!r}. Use 'editorial', 'compact' ou 'classic'."
        )
    if layout not in ("modular", "simple"):
        raise ValueError(f"Layout inválido: {layout!r}. Use 'modular' ou 'simple'.")

    target_dir = Path(destination).expanduser().resolve()
    resolved_title = (title or "").strip() or _humanize_project_name(target_dir.name)
    resolved_brand = (brand_label or "").strip() or resolved_title

    cfg = ProjectTemplateConfig(
        destination=target_dir,
        title=resolved_title,
        brand_label=resolved_brand,
        author=author.strip(),
        theme=theme,
        paginated=paginated,
        auto_number=auto_number,
        layout=layout,
        with_assets=with_assets,
        assets_format=assets_format,
        include_context=include_context,
        overwrite=overwrite,
    )

    target_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = target_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    files_to_create: list[tuple[Path, str]] = [
        (target_dir / ".streamlit" / "config.toml", _render_streamlit_config()),
        (target_dir / ".gitignore", _render_gitignore()),
        (target_dir / "requirements.txt", _render_requirements()),
        (target_dir / "README.md", _render_readme(cfg)),
    ]

    if layout == "simple":
        files_to_create.append((target_dir / "app.py", _render_app_py(cfg)))
    else:
        files_to_create.extend(
            [
                (target_dir / "src" / "app.py", _render_app_py(cfg)),
                (target_dir / "src" / "sections" / "__init__.py", ""),
                (target_dir / "src" / "sections" / "overview.py", _render_overview_section()),
            ]
        )

    created: list[Path] = []
    for file_path, content in files_to_create:
        if _write_text_file(file_path, content, overwrite=overwrite):
            created.append(file_path)

    if with_assets:
        exported = export_editorial_assets(
            assets_dir,
            kind=assets_format,
            overwrite=overwrite,
        )
        created.extend(exported)
    else:
        gitkeep = assets_dir / ".gitkeep"
        if _write_text_file(gitkeep, "", overwrite=overwrite):
            created.append(gitkeep)

    if include_context:
        context_path = write_llm_context(
            target_dir,
            overwrite=overwrite,
            project_name=target_dir.name,
            title=cfg.title,
            brand_label=cfg.brand_label,
            author=cfg.author,
            theme=cfg.theme,
            paginated=cfg.paginated,
            auto_number=cfg.auto_number,
            layout=cfg.layout,
            with_assets=cfg.with_assets,
            assets_format=cfg.assets_format,
        )
        if context_path is not None:
            created.append(context_path)

    return created


def _build_parser() -> argparse.ArgumentParser:
    from stnotes import __version__

    parser = argparse.ArgumentParser(
        prog="stnotes",
        description="CLI oficial do StNotes para criar apresentações e gerenciar assets.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser(
        "init",
        help="Cria um novo projeto de apresentação StNotes com configuração base.",
    )
    init_parser.add_argument(
        "destination",
        nargs="?",
        default=".",
        help="Diretório do novo projeto (padrão: diretório atual).",
    )
    init_parser.add_argument(
        "--title",
        default=None,
        help="Título principal da apresentação (padrão: derivado do nome da pasta).",
    )
    init_parser.add_argument(
        "--brand",
        dest="brand_label",
        default=None,
        help="Rótulo de marca exibido nos kickers/cabeçalho.",
    )
    init_parser.add_argument(
        "--author",
        default="",
        help="Nome do autor exibido na capa.",
    )
    init_parser.add_argument(
        "--theme",
        choices=("editorial", "compact", "classic"),
        default="editorial",
        help="Preset visual inicial (padrão: editorial).",
    )
    init_parser.add_argument(
        "--paginated",
        action="store_true",
        help="Ativa o modo paginado por padrão no projeto gerado.",
    )
    init_parser.add_argument(
        "--auto-number",
        action="store_true",
        help="Ativa numeração hierárquica automática nos tópicos.",
    )
    init_parser.add_argument(
        "--simple",
        action="store_true",
        help="Gera um projeto enxuto em arquivo único (`app.py`) em vez de `src/` modular.",
    )
    init_parser.add_argument(
        "--with-assets",
        action="store_true",
        help="Copia ilustrações editoriais do StNotes para a pasta `assets/` do projeto.",
    )
    init_parser.add_argument(
        "--assets-format",
        choices=("all", "png", "svg", "svg_static", "svg_animated"),
        default="svg_static",
        help="Formato de assets exportados quando `--with-assets` está ativo (padrão: svg_static).",
    )
    init_parser.add_argument(
        "--no-context",
        action="store_true",
        help=(
            f"Não gera o arquivo de contexto para LLMs "
            f"(`{DEFAULT_CONTEXT_DIR}/{DEFAULT_CONTEXT_FILENAME}`)."
        ),
    )
    init_parser.add_argument(
        "--force",
        "--overwrite",
        dest="overwrite",
        action="store_true",
        help="Sobrescreve arquivos existentes no diretório de destino.",
    )

    assets_parser = subparsers.add_parser(
        "assets",
        help="Exporta os assets editoriais embutidos no StNotes para uma pasta.",
    )
    assets_parser.add_argument(
        "destination",
        nargs="?",
        default="assets",
        help="Diretório de destino para os assets (padrão: ./assets).",
    )
    assets_parser.add_argument(
        "--format",
        dest="kind",
        choices=("all", "png", "svg", "svg_static", "svg_animated"),
        default="all",
        help="Filtra o formato exportado (padrão: all).",
    )
    assets_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Sobrescreve arquivos existentes no destino.",
    )

    context_parser = subparsers.add_parser(
        "context",
        help=(
            f"Gera ou atualiza o arquivo Markdown de contexto para LLMs "
            f"(`{DEFAULT_CONTEXT_DIR}/{DEFAULT_CONTEXT_FILENAME}`)."
        ),
    )
    context_parser.add_argument(
        "destination",
        nargs="?",
        default=".",
        help="Diretório raiz do projeto (padrão: diretório atual).",
    )
    context_parser.add_argument(
        "--stdout",
        action="store_true",
        help="Imprime o contexto Markdown na saída padrão em vez de gravar em disco.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada principal da CLI unificada `stnotes`."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "init":
        layout: ProjectLayout = "simple" if args.simple else "modular"
        target_dir = Path(args.destination).expanduser().resolve()
        created = init_project(
            target_dir,
            title=args.title,
            brand_label=args.brand_label,
            author=args.author,
            theme=args.theme,
            paginated=args.paginated,
            auto_number=args.auto_number,
            layout=layout,
            with_assets=args.with_assets,
            assets_format=args.assets_format,
            include_context=not args.no_context,
            overwrite=args.overwrite,
        )
        entry_file = "app.py" if layout == "simple" else "src/app.py"
        print(f"Projeto StNotes criado em: {target_dir}")
        print(f"Arquivos gerados: {len(created)}")
        if not args.no_context:
            print(
                f"Contexto LLM (ignorado pelo Git): "
                f"{target_dir / DEFAULT_CONTEXT_DIR / DEFAULT_CONTEXT_FILENAME}"
            )
        print(f"Execute com: streamlit run {target_dir / entry_file}")
        return 0

    if args.command == "assets":
        files = export_editorial_assets(
            args.destination,
            kind=args.kind,
            overwrite=args.overwrite,
        )
        print(
            f"{len(files)} assets disponíveis em: "
            f"{Path(args.destination).expanduser().resolve()}"
        )
        return 0

    if args.command == "context":
        if args.stdout:
            print(render_llm_context(), end="")
            return 0
        target_dir = Path(args.destination).expanduser().resolve()
        context_path = write_llm_context(target_dir, overwrite=True)
        print(f"Contexto LLM atualizado em: {context_path}")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
