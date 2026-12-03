"""Testes unitários e integrados do módulo de áudio editorial do StNotes."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from stnotes import (
    AssetManager,
    AssetNotFoundError,
    AudioRenderer,
    AudioTrack,
    Presentation,
    PresentationConfig,
    PresentationTheme,
    detect_audio_mime,
)
from tests.fakes import FakeStreamlit


def _minimal_wav_bytes() -> bytes:
    """Retorna um cabeçalho WAV mínimo válido para testes sem dependências externas."""
    return (
        b"RIFF"
        + (36).to_bytes(4, "little")
        + b"WAVE"
        + b"fmt "
        + (16).to_bytes(4, "little")
        + (1).to_bytes(2, "little")
        + (1).to_bytes(2, "little")
        + (8000).to_bytes(4, "little")
        + (8000).to_bytes(4, "little")
        + (1).to_bytes(2, "little")
        + (8).to_bytes(2, "little")
        + b"data"
        + (0).to_bytes(4, "little")
    )


class TestAudioModule(unittest.TestCase):
    def test_detect_audio_mime_by_explicit_extension_and_magic_bytes(self) -> None:
        self.assertEqual(detect_audio_mime(explicit="audio/custom"), "audio/custom")
        self.assertEqual(detect_audio_mime(source_path=Path("clip.mp3")), "audio/mpeg")
        self.assertEqual(detect_audio_mime(source_path=Path("clip.wav")), "audio/wav")
        self.assertEqual(detect_audio_mime(source_path=Path("clip.ogg")), "audio/ogg")
        self.assertEqual(detect_audio_mime(source_path=Path("clip.m4a")), "audio/mp4")
        self.assertEqual(detect_audio_mime(raw_bytes=_minimal_wav_bytes()), "audio/wav")
        self.assertEqual(detect_audio_mime(raw_bytes=b"OggS\x00\x02"), "audio/ogg")
        self.assertEqual(detect_audio_mime(raw_bytes=b"fLaC\x00\x00"), "audio/flac")
        self.assertEqual(detect_audio_mime(raw_bytes=b"ID3\x03\x00"), "audio/mpeg")

    def test_asset_manager_list_audio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "02_demo.wav").write_bytes(_minimal_wav_bytes())
            (root / "01_intro.mp3").write_bytes(b"ID3\x03\x00")
            (root / "ignore.png").write_bytes(b"png")

            manager = AssetManager(root)
            found = manager.list_audio()
            self.assertEqual([p.name for p in found], ["01_intro.mp3", "02_demo.wav"])

    def test_audio_renderer_resolves_local_file_bytes_filelike_and_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wav_file = root / "abertura_talk.wav"
            wav_file.write_bytes(_minimal_wav_bytes())

            st = FakeStreamlit()
            cfg = PresentationConfig(
                assets_dir=root,
                theme=PresentationTheme(primary_color="#3f7bde", font_family="DM Sans"),
            )
            renderer = AudioRenderer(st, cfg, AssetManager(root))

            html_local = renderer.audio(
                "abertura_talk.wav",
                title="Abertura <ao vivo>",
                subtitle="Narração principal",
                transcript="Olá </script> mundo",
                caption="Gravado em estúdio",
                border="grey",
            )
            self.assertIn("data:audio/wav;base64,", html_local)
            self.assertIn("Abertura &lt;ao vivo&gt;", html_local)
            self.assertIn("DM Sans", html_local)
            self.assertIn("#3f7bde", html_local)
            self.assertNotIn("Olá </script>", html_local)
            self.assertIn("Olá <\\/script>", html_local)

            # Fallback via FakeStreamlit grava st.audio, borda e caption
            audio_calls = st.calls_named("audio")
            self.assertEqual(len(audio_calls), 1)
            self.assertEqual(audio_calls[0].args[0], str(wav_file.resolve()))
            self.assertEqual(audio_calls[0].kwargs["format"], "audio/wav")

            markdown_bodies = [c.args[0] for c in st.calls_named("markdown")]
            self.assertTrue(any("stnotes-border-grey" in body for body in markdown_bodies))
            self.assertEqual(st.calls_named("caption")[-1].args[0], "Gravado em estúdio")

            # Bytes e file-like
            html_bytes = renderer.audio(_minimal_wav_bytes(), title="Em memória", border="none")
            self.assertIn("data:audio/wav;base64,", html_bytes)

            stream = io.BytesIO(b"OggS\x00\x02")
            stream.name = "efeito.ogg"
            html_stream = renderer.audio(stream)
            self.assertIn("data:audio/ogg;base64,", html_stream)

            # URL remota
            html_url = renderer.audio("https://cdn.exemplo.com/episodio.mp3")
            self.assertIn("https://cdn.exemplo.com/episodio.mp3", html_url)

            # Arquivo inexistente levanta AssetNotFoundError
            with self.assertRaises(AssetNotFoundError):
                renderer.audio("nao_existe.mp3")

    def test_audio_uses_components_html_when_available(self) -> None:
        st = FakeStreamlit()
        iframe_calls: list[tuple[str, dict]] = []

        def fake_html(doc: str, **kwargs: object) -> None:
            iframe_calls.append((doc, dict(kwargs)))

        st.components = SimpleNamespace(v1=SimpleNamespace(html=fake_html))  # type: ignore[attr-defined]
        renderer = AudioRenderer(st, PresentationConfig())
        html_doc = renderer.audio(_minimal_wav_bytes(), title="Player Customizado")

        self.assertEqual(len(iframe_calls), 1)
        self.assertEqual(iframe_calls[0][0], html_doc)
        self.assertFalse(iframe_calls[0][1]["scrolling"])
        self.assertEqual(len(st.calls_named("audio")), 0)

    def test_audio_playlist_and_presentation_facade_paginated_mode(self) -> None:
        st = FakeStreamlit()
        with Presentation(title="Demo Áudio", paginated=True, st_module=st) as deck:
            deck.topic("Slide 1")
            deck.audio(
                _minimal_wav_bytes(),
                title="Faixa do Slide 1",
                border="black",
            )

            deck.topic("Slide 2")
            playlist_html = deck.audio_playlist(
                [
                    AudioTrack(
                        source=_minimal_wav_bytes(),
                        title="Parte 1",
                        subtitle="Introdução",
                        transcript="Texto da parte 1",
                    ),
                    (_minimal_wav_bytes(), "Parte 2"),
                ],
                title="Série Completa",
                caption="2 faixas",
            )

        self.assertIn("Série Completa", playlist_html)
        self.assertIn("Parte 1", playlist_html)
        self.assertIn("Parte 2", playlist_html)
        # Apenas o slide 1 está ativo inicialmente -> apenas 1 chamada st.audio executada
        self.assertEqual(len(st.calls_named("audio")), 1)

        # Playlist vazia levanta ValueError
        st2 = FakeStreamlit()
        with Presentation(title="Erro Playlist", st_module=st2) as deck2:
            with self.assertRaises(ValueError):
                deck2.audio_playlist([])


if __name__ == "__main__":
    unittest.main()
