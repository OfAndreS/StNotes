"""Testes unitários do gerador de contexto Markdown para LLMs (`stnotes.context`)."""

from __future__ import annotations

import inspect
import tempfile
import unittest
from pathlib import Path

import stnotes
from stnotes import (
    DEFAULT_CONTEXT_DIR,
    DEFAULT_CONTEXT_FILENAME,
    Presentation,
    list_editorial_assets,
    render_llm_context,
    write_llm_context,
)


class TestLlmContextGenerator(unittest.TestCase):
    def test_context_lists_all_editorial_assets_dynamically(self) -> None:
        content = render_llm_context()
        all_assets = list_editorial_assets(kind="all")
        self.assertGreaterEqual(len(all_assets), 61)
        for asset_path in all_assets:
            self.assertIn(
                f"`{asset_path.name}`",
                content,
                f"Asset editorial ausente no contexto LLM: {asset_path.name}",
            )

    def test_context_documents_every_public_presentation_method_and_export(self) -> None:
        content = render_llm_context()

        # Garante que todos os métodos e propriedades públicas de Presentation aparecem no contexto
        for name, member in inspect.getmembers(Presentation):
            if name.startswith("_"):
                continue
            if callable(member) or isinstance(member, property):
                self.assertIn(
                    f"deck.{name}",
                    content,
                    f"Membro público `Presentation.{name}` não documentado no contexto LLM.",
                )

        # Garante que os símbolos de __all__ estão listados
        for export_name in stnotes.__all__:
            self.assertIn(f"`{export_name}`", content)

        # Garante presença dos presets de tema e subcomandos CLI
        for token in (
            "PresentationTheme.editorial()",
            "PresentationTheme.compact()",
            "PresentationTheme.classic()",
            "stnotes init",
            "stnotes assets",
            "stnotes context",
            "SlideSection",
        ):
            self.assertIn(token, content)

    def test_context_includes_or_omits_project_metadata(self) -> None:
        standalone = render_llm_context()
        self.assertNotIn("## 1. Contexto Deste Projeto", standalone)
        self.assertIn("## 1. O Que É o StNotes", standalone)

        scoped = render_llm_context(
            project_name="demo-pitch",
            title="Pitch Executivo",
            brand_label="Acme",
            author="Maria",
            theme="classic",
            paginated=True,
            auto_number=True,
            layout="simple",
            with_assets=True,
            assets_format="png",
        )
        self.assertIn("## 1. Contexto Deste Projeto", scoped)
        self.assertIn("## 2. O Que É o StNotes", scoped)
        self.assertIn("Pitch Executivo", scoped)
        self.assertIn("Maria", scoped)
        self.assertIn("PresentationTheme.classic()", scoped)
        self.assertIn("streamlit run app.py", scoped)
        self.assertIn("formato `png`", scoped)

    def test_write_llm_context_respects_overwrite_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = write_llm_context(tmp, title="Inicial", overwrite=False)
            self.assertIsNotNone(first)
            expected = Path(tmp).resolve() / DEFAULT_CONTEXT_DIR / DEFAULT_CONTEXT_FILENAME
            self.assertEqual(first, expected)
            self.assertIn("Inicial", expected.read_text(encoding="utf-8"))

            expected.write_text("# manual\n", encoding="utf-8")
            skipped = write_llm_context(tmp, title="Novo", overwrite=False)
            self.assertIsNone(skipped)
            self.assertEqual(expected.read_text(encoding="utf-8"), "# manual\n")

            updated = write_llm_context(tmp, title="Atualizado", overwrite=True)
            self.assertEqual(updated, expected)
            self.assertIn("Atualizado", expected.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
