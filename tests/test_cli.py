"""Testes unitários da CLI unificada (`stnotes init` e `stnotes assets`)."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from stnotes.cli import init_project, main
from stnotes.context import DEFAULT_CONTEXT_DIR, DEFAULT_CONTEXT_FILENAME


class TestStNotesCli(unittest.TestCase):
    def test_init_modular_project_creates_expected_files_and_valid_python(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "minha-palestra"
            created = init_project(
                project_dir,
                author="André",
                theme="compact",
                paginated=True,
                auto_number=True,
            )

            expected = [
                project_dir / ".streamlit" / "config.toml",
                project_dir / ".gitignore",
                project_dir / "requirements.txt",
                project_dir / "README.md",
                project_dir / "src" / "app.py",
                project_dir / "src" / "sections" / "__init__.py",
                project_dir / "src" / "sections" / "overview.py",
                project_dir / "assets" / ".gitkeep",
                project_dir / DEFAULT_CONTEXT_DIR / DEFAULT_CONTEXT_FILENAME,
            ]
            for path in expected:
                self.assertTrue(path.exists(), f"Esperava arquivo: {path}")
            self.assertEqual(len(created), len(expected))

            gitignore_content = (project_dir / ".gitignore").read_text(encoding="utf-8")
            self.assertIn(f"{DEFAULT_CONTEXT_DIR}/", gitignore_content)

            context_content = (
                project_dir / DEFAULT_CONTEXT_DIR / DEFAULT_CONTEXT_FILENAME
            ).read_text(encoding="utf-8")
            self.assertIn("Minha Palestra", context_content)
            self.assertIn("André", context_content)
            self.assertIn("PresentationTheme.compact()", context_content)
            self.assertIn("discovery_analytics.svg", context_content)

            app_src = (project_dir / "src" / "app.py").read_text(encoding="utf-8")
            section_src = (project_dir / "src" / "sections" / "overview.py").read_text(
                encoding="utf-8"
            )
            compile(app_src, str(project_dir / "src" / "app.py"), "exec")
            compile(section_src, str(project_dir / "src" / "sections" / "overview.py"), "exec")

            self.assertIn("title='Minha Palestra'", app_src)
            self.assertIn("author='André'", app_src)
            self.assertIn("paginated=True", app_src)
            self.assertIn("auto_number=True", app_src)
            self.assertIn("PresentationTheme.compact()", app_src)

    def test_init_simple_project_with_assets_and_overwrite_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "demo_rapida"
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(
                    [
                        "init",
                        str(project_dir),
                        "--title",
                        "Pitch Produto",
                        "--brand",
                        "Produto",
                        "--theme",
                        "classic",
                        "--simple",
                        "--with-assets",
                        "--assets-format",
                        "png",
                    ]
                )

            self.assertEqual(code, 0)
            self.assertIn("Projeto StNotes criado em:", out.getvalue())
            self.assertIn("Contexto LLM (ignorado pelo Git):", out.getvalue())

            app_path = project_dir / "app.py"
            self.assertTrue(app_path.exists())
            self.assertFalse((project_dir / "src").exists())
            app_src = app_path.read_text(encoding="utf-8")
            compile(app_src, str(app_path), "exec")
            self.assertIn("title='Pitch Produto'", app_src)
            self.assertIn("brand_label='Produto'", app_src)
            self.assertIn("PresentationTheme.classic()", app_src)
            self.assertIn('image="discovery_cover.png"', app_src)

            exported_pngs = list((project_dir / "assets").glob("*.png"))
            self.assertEqual(len(exported_pngs), 11)

            # Não sobrescreve arquivos existentes sem --overwrite/--force
            app_path.write_text("# customizado\n", encoding="utf-8")
            init_project(project_dir, title="Outro", layout="simple", overwrite=False)
            self.assertEqual(app_path.read_text(encoding="utf-8"), "# customizado\n")

            # Com overwrite=True, substitui o arquivo
            init_project(project_dir, title="Novo Título", layout="simple", overwrite=True)
            self.assertIn("Novo Título", app_path.read_text(encoding="utf-8"))

    def test_cli_assets_subcommand_exports_assets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            assets_out = Path(tmp) / "exported"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["assets", str(assets_out), "--format", "svg_static"])
            self.assertEqual(code, 0)
            self.assertEqual(len(list(assets_out.glob("*.svg"))), 25)

    def test_init_project_validates_theme_and_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                init_project(tmp, theme="invalid")  # type: ignore[arg-type]
            with self.assertRaises(ValueError):
                init_project(tmp, layout="invalid")  # type: ignore[arg-type]

    def test_init_no_context_flag_skips_context_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "sem-contexto"
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["init", str(project_dir), "--no-context"])
            self.assertEqual(code, 0)
            context_path = project_dir / DEFAULT_CONTEXT_DIR / DEFAULT_CONTEXT_FILENAME
            self.assertFalse(context_path.exists())
            self.assertNotIn("Contexto LLM (ignorado pelo Git):", out.getvalue())

    def test_cli_context_subcommand_writes_and_prints_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "existente"
            project_dir.mkdir()
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["context", str(project_dir)])
            self.assertEqual(code, 0)
            context_path = project_dir / DEFAULT_CONTEXT_DIR / DEFAULT_CONTEXT_FILENAME
            self.assertTrue(context_path.exists())
            self.assertIn("Contexto LLM atualizado em:", out.getvalue())

            stdout_buf = io.StringIO()
            with redirect_stdout(stdout_buf):
                code_stdout = main(["context", "--stdout"])
            self.assertEqual(code_stdout, 0)
            self.assertIn("# StNotes — Contexto Técnico para Agentes / LLMs", stdout_buf.getvalue())

    def test_init_modular_selects_matching_overview_asset_and_uses_html_code_tags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            png_dir = Path(tmp) / "proj-png"
            init_project(png_dir, with_assets=True, assets_format="png")
            app_png = (png_dir / "src" / "app.py").read_text(encoding="utf-8")
            overview_src = (png_dir / "src" / "sections" / "overview.py").read_text(encoding="utf-8")
            self.assertIn("'coverage_laptop.png'", app_png)
            self.assertIn("<code>SlideSection</code>", overview_src)
            self.assertIn("<code>PresentationTheme</code>", overview_src)
            self.assertNotIn("`PresentationTheme`", overview_src)

            anim_dir = Path(tmp) / "proj-anim"
            init_project(anim_dir, with_assets=True, assets_format="svg_animated")
            app_anim = (anim_dir / "src" / "app.py").read_text(encoding="utf-8")
            self.assertIn("'coverage_workspace_animated.svg'", app_anim)


if __name__ == "__main__":
    unittest.main()
