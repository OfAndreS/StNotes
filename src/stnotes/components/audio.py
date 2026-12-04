"""Componentes de áudio no estilo editorial do StNotes (player único e playlist)."""

from __future__ import annotations

import base64
import html
import json
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from stnotes.assets import AssetManager
from stnotes.components.base import (
    BaseComponent,
    create_bordered_container,
    resolve_border_style,
)
from stnotes.components.typography import _build_asterisk_svg
from stnotes.config import BorderStyle, PresentationConfig
from stnotes.exceptions import AssetNotFoundError

AudioSource = str | Path | bytes | bytearray | Any

_AUDIO_MIME_BY_EXT: dict[str, str] = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".flac": "audio/flac",
    ".aac": "audio/aac",
    ".webm": "audio/webm",
}


@dataclass(frozen=True)
class AudioTrack:
    """Representa uma faixa de áudio com metadados editoriais opcionais."""

    source: AudioSource
    title: str | None = None
    subtitle: str | None = None
    caption: str | None = None
    transcript: str | None = None
    mime_type: str | None = None
    start_time: float = 0.0
    accent_color: str | None = None


def detect_audio_mime(
    *,
    source_path: Path | None = None,
    raw_bytes: bytes | None = None,
    explicit: str | None = None,
) -> str:
    """Identifica o MIME type de um áudio via parâmetro explícito, extensão ou assinatura binária."""
    if explicit:
        return explicit.strip()

    if source_path is not None:
        ext = source_path.suffix.lower()
        if ext in _AUDIO_MIME_BY_EXT:
            return _AUDIO_MIME_BY_EXT[ext]
        guessed, _ = mimetypes.guess_type(str(source_path))
        if guessed and guessed.startswith("audio/"):
            return guessed

    if raw_bytes:
        head = raw_bytes[:16]
        if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WAVE":
            return "audio/wav"
        if head.startswith(b"OggS"):
            return "audio/ogg"
        if head.startswith(b"fLaC"):
            return "audio/flac"
        if head.startswith(b"ID3") or (
            len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0
        ):
            return "audio/mpeg"
        if len(head) >= 8 and head[4:8] == b"ftyp":
            return "audio/mp4"

    return "audio/mpeg"


def _safe_json(payload: Any) -> str:
    """Serializa JSON de forma segura para injeção dentro de tags `<script>`."""
    return json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")


def _default_title_from_name(name: str) -> str:
    stem = Path(name).stem
    cleaned = stem.replace("_", " ").replace("-", " ").strip()
    if not cleaned:
        return "Áudio"
    return cleaned[0].upper() + cleaned[1:]


class AudioRenderer(BaseComponent):
    """Renderiza players de áudio e playlists seguindo o tema editorial do StNotes."""

    def __init__(
        self,
        st_module: Any,
        config: PresentationConfig,
        asset_manager: AssetManager | None = None,
    ) -> None:
        super().__init__(st_module, config)
        self._assets = asset_manager

    def _is_slide_active(self) -> bool:
        is_active_fn = getattr(self._st, "is_active", None)
        return is_active_fn() if callable(is_active_fn) else True

    def _resolve_audio_source(
        self,
        source: AudioSource,
        *,
        mime_type: str | None = None,
        read_content: bool = True,
    ) -> tuple[str, Any, str, str]:
        """Resolve a fonte em `(html_src, fallback_src, mime_type, default_title)`."""
        if isinstance(source, str) and source.startswith(("http://", "https://")):
            clean_url = source.split("?", 1)[0].split("#", 1)[0]
            url_path = Path(clean_url)
            resolved_mime = detect_audio_mime(source_path=url_path, explicit=mime_type)
            return source, source, resolved_mime, _default_title_from_name(url_path.name)

        if isinstance(source, str) and source.startswith("data:"):
            header, _, payload = source.partition(",")
            detected = mime_type
            if not detected and ";" in header:
                detected = header[5:].split(";", 1)[0] or None
            resolved_mime = detect_audio_mime(explicit=detected)
            fallback_src: Any = source
            if read_content and ";base64" in header and payload:
                try:
                    fallback_src = base64.b64decode(payload)
                except Exception:
                    fallback_src = source
            return (source if read_content else ""), fallback_src, resolved_mime, "Áudio"

        if isinstance(source, (bytes, bytearray)):
            raw = bytes(source)
            resolved_mime = detect_audio_mime(raw_bytes=raw, explicit=mime_type)
            if not read_content:
                return "", raw, resolved_mime, "Áudio"
            b64 = base64.b64encode(raw).decode("ascii")
            return f"data:{resolved_mime};base64,{b64}", raw, resolved_mime, "Áudio"

        read_fn = getattr(source, "read", None)
        if callable(read_fn):
            name = getattr(source, "name", "")
            path_hint = Path(name) if isinstance(name, (str, Path)) and str(name) else None
            title_hint = _default_title_from_name(path_hint.name) if path_hint else "Áudio"
            if not read_content:
                resolved_mime = detect_audio_mime(source_path=path_hint, explicit=mime_type)
                return "", b"", resolved_mime, title_hint
            raw = bytes(read_fn())
            if not raw and callable(getattr(source, "seek", None)):
                try:
                    source.seek(0)
                    raw = bytes(read_fn())
                except Exception:
                    pass
            resolved_mime = detect_audio_mime(
                source_path=path_hint,
                raw_bytes=raw,
                explicit=mime_type,
            )
            b64 = base64.b64encode(raw).decode("ascii")
            return f"data:{resolved_mime};base64,{b64}", raw, resolved_mime, title_hint

        if isinstance(source, (str, Path)):
            if self._assets is not None:
                resolved_path = self._assets.resolve(source)
            else:
                candidate = Path(source).expanduser()
                resolved_path = candidate.resolve()
                if not resolved_path.exists():
                    raise AssetNotFoundError(
                        filename=source,
                        resolved_path=resolved_path,
                        base_dir=candidate.parent.resolve(),
                    )
            if not read_content:
                resolved_mime = detect_audio_mime(source_path=resolved_path, explicit=mime_type)
                return (
                    "",
                    str(resolved_path),
                    resolved_mime,
                    _default_title_from_name(resolved_path.name),
                )
            raw = resolved_path.read_bytes()
            resolved_mime = detect_audio_mime(
                source_path=resolved_path,
                raw_bytes=raw,
                explicit=mime_type,
            )
            b64 = base64.b64encode(raw).decode("ascii")
            return (
                f"data:{resolved_mime};base64,{b64}",
                str(resolved_path),
                resolved_mime,
                _default_title_from_name(resolved_path.name),
            )

        raise TypeError(
            "Fonte de áudio não suportada. Use caminho de arquivo, URL, bytes ou objeto com .read()."
        )

    @staticmethod
    def _estimate_height(
        *,
        has_kicker: bool,
        has_subtitle: bool,
        has_transcript: bool,
        track_count: int,
    ) -> int:
        _ = has_kicker
        base = 122
        if has_subtitle:
            base += 28
        if has_transcript:
            base += 40
        if track_count > 1:
            base += min(track_count, 6) * 62 + 26
        return base

    def _build_player_html(
        self,
        *,
        tracks_payload: list[dict[str, Any]],
        kicker: str | None,
        playlist_title: str | None,
        accent_color: str,
        loop: bool,
        autoplay: bool,
        auto_height: bool = True,
    ) -> str:
        t = self.theme
        font = t.font_family
        font_link = (
            f'<link rel="stylesheet" href="{html.escape(t.google_font_url)}">'
            if t.google_font_url
            else ""
        )
        font_stack = f"'{font}', -apple-system, BlinkMacSystemFont, sans-serif"
        is_playlist = len(tracks_payload) > 1
        initial_accent = tracks_payload[0].get("accent_color") or accent_color
        asterisk_svg = _build_asterisk_svg(initial_accent, size=15)
        kicker_badge = (
            f'<span class="stnotes-audio-kicker">{html.escape(kicker)}</span>'
            if kicker
            else ""
        )
        initial_title = playlist_title if (is_playlist and playlist_title) else tracks_payload[0]["title"]
        if is_playlist and playlist_title:
            first_sub = tracks_payload[0]["subtitle"]
            initial_subtitle = (
                f"{tracks_payload[0]['title']} — {first_sub}"
                if first_sub
                else tracks_payload[0]["title"]
            )
        else:
            initial_subtitle = tracks_payload[0]["subtitle"]
        initial_transcript = tracks_payload[0]["transcript"]
        initial_caption = tracks_payload[0].get("caption", "") if is_playlist else ""

        tracks_json = _safe_json(tracks_payload)
        auto_height_js = "true" if auto_height else "false"
        loop_js = "true" if loop else "false"
        autoplay_js = "true" if autoplay else "false"
        playlist_title_json = _safe_json(playlist_title or "")

        return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{font_link}
<style>
  *, *::before, *::after {{
    box-sizing: border-box;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    background: {t.card_background};
    color: {t.card_text_color};
    font-family: {font_stack};
    -webkit-font-smoothing: antialiased;
    overflow: hidden;
  }}
  .stnotes-audio-shell {{
    --stnotes-accent: {initial_accent};
    width: 100%;
    padding: 2px 2px 4px 2px;
    background: {t.card_background};
    color: {t.card_text_color};
  }}
  .stnotes-audio-header {{
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 15px;
    font-weight: 500;
    letter-spacing: -0.01em;
    color: {t.card_text_color};
    margin-bottom: 10px;
  }}
  .stnotes-audio-icon {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}
  .stnotes-audio-title {{
    margin: 0;
    font-size: 15px;
    font-weight: 500;
    line-height: 1.3;
    letter-spacing: -0.01em;
    color: {t.card_text_color};
    word-break: break-word;
  }}
  .stnotes-audio-kicker {{
    font-size: 13px;
    font-weight: 400;
    color: {t.muted_text_color};
    margin-left: auto;
    white-space: nowrap;
  }}
  .stnotes-audio-subrow {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 14px;
  }}
  .stnotes-audio-subtitle {{
    margin: 0;
    font-size: 15px;
    font-weight: 400;
    line-height: 1.45;
    color: {t.muted_text_color};
    letter-spacing: -0.01em;
  }}
  .stnotes-audio-subtitle:empty {{
    display: none;
  }}
  .stnotes-audio-utils {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    margin-left: auto;
    flex-shrink: 0;
  }}
  .stnotes-pill-btn {{
    appearance: none;
    background: #ffffff;
    color: {t.card_text_color};
    border: 1.5px solid {t.card_border_color};
    border-radius: 999px;
    padding: 4px 12px;
    font-family: {font_stack};
    font-size: 13px;
    font-weight: 500;
    line-height: 1.3;
    letter-spacing: -0.01em;
    cursor: pointer;
    transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
  }}
  .stnotes-pill-btn:hover {{
    background: {t.card_text_color};
    color: #ffffff;
  }}
  .stnotes-pill-btn:focus-visible,
  .stnotes-icon-btn:focus-visible,
  .stnotes-play-btn:focus-visible {{
    outline: 2px solid var(--stnotes-accent);
    outline-offset: 2px;
  }}
  .stnotes-controls {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}
  .stnotes-play-btn {{
    appearance: none;
    width: 44px;
    height: 44px;
    border-radius: 999px;
    border: 1.5px solid {t.card_border_color};
    background: {t.card_text_color};
    color: #ffffff;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
    transition: background-color 0.15s ease, border-color 0.15s ease, transform 0.1s ease;
  }}
  .stnotes-play-btn:hover {{
    background: var(--stnotes-accent);
    border-color: var(--stnotes-accent);
  }}
  .stnotes-play-btn:active {{
    transform: scale(0.96);
  }}
  .stnotes-play-btn.is-playing {{
    background: var(--stnotes-accent);
    border-color: var(--stnotes-accent);
  }}
  .stnotes-icon-btn {{
    appearance: none;
    width: 32px;
    height: 32px;
    border-radius: 999px;
    border: 1px solid transparent;
    background: transparent;
    color: {t.muted_text_color};
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
    font-family: {font_stack};
    font-size: 12px;
    font-weight: 500;
    transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
  }}
  .stnotes-icon-btn:hover {{
    color: {t.card_text_color};
    background: #f4f4f5;
    border-color: {t.divider_color};
  }}
  .stnotes-timeline {{
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .stnotes-time {{
    font-size: 13px;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
    color: {t.muted_text_color};
    min-width: 38px;
    text-align: center;
    user-select: none;
  }}
  .stnotes-seek-wrap {{
    position: relative;
    flex: 1;
    height: 24px;
    display: flex;
    align-items: center;
    cursor: pointer;
  }}
  .stnotes-seek-rail {{
    position: relative;
    width: 100%;
    height: 5px;
    background: {t.divider_color};
    border-radius: 999px;
    overflow: hidden;
  }}
  .stnotes-seek-fill {{
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    width: 0%;
    background: var(--stnotes-accent);
    border-radius: 999px;
    transition: width 0.05s linear;
  }}
  .stnotes-seek-thumb {{
    position: absolute;
    left: 0%;
    top: 50%;
    width: 13px;
    height: 13px;
    border-radius: 999px;
    background: {t.card_text_color};
    border: 2px solid #ffffff;
    box-shadow: 0 0 0 1.5px {t.card_text_color};
    transform: translate(-50%, -50%) scale(0.85);
    transition: transform 0.12s ease;
    pointer-events: none;
  }}
  .stnotes-seek-wrap:hover .stnotes-seek-thumb,
  .stnotes-seek-wrap:focus-within .stnotes-seek-thumb {{
    transform: translate(-50%, -50%) scale(1);
  }}
  .stnotes-seek-input {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    margin: 0;
    opacity: 0;
    cursor: pointer;
  }}
  .stnotes-volume-group {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}
  .stnotes-volume-slider {{
    width: 64px;
    accent-color: {t.card_text_color};
    cursor: pointer;
  }}
  .stnotes-playlist {{
    margin-top: 16px;
    border-top: 1px solid {t.divider_color};
    padding-top: 8px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }}
  .stnotes-track-row {{
    appearance: none;
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 9px 10px;
    border: 1px solid transparent;
    border-radius: 8px;
    background: transparent;
    color: {t.card_text_color};
    font-family: {font_stack};
    text-align: left;
    cursor: pointer;
    transition: background-color 0.14s ease, border-color 0.14s ease;
  }}
  .stnotes-track-row:hover {{
    background: {t.table_hover_bg};
  }}
  .stnotes-track-row.is-active {{
    background: {t.table_hover_bg};
    border-color: {t.divider_color};
  }}
  .stnotes-track-left {{
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
    flex: 1;
  }}
  .stnotes-track-index {{
    font-size: 12px;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
    color: {t.muted_text_color};
    min-width: 20px;
  }}
  .stnotes-track-row.is-active .stnotes-track-index {{
    color: var(--stnotes-accent);
    font-weight: 700;
  }}
  .stnotes-track-meta {{
    min-width: 0;
    flex: 1;
  }}
  .stnotes-track-name {{
    font-size: 15px;
    font-weight: 400;
    color: {t.card_text_color};
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .stnotes-track-row.is-active .stnotes-track-name {{
    font-weight: 500;
  }}
  .stnotes-track-sub {{
    font-size: 12px;
    color: {t.muted_text_color};
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .stnotes-track-badge {{
    font-size: 11px;
    font-weight: 500;
    color: var(--stnotes-accent);
    border: 1px solid var(--stnotes-accent);
    border-radius: 999px;
    padding: 2px 8px;
    flex-shrink: 0;
    display: none;
  }}
  .stnotes-track-row.is-active .stnotes-track-badge {{
    display: inline-block;
  }}
  .stnotes-transcript {{
    margin-top: 14px;
    border-top: 1px solid {t.divider_color};
    padding-top: 10px;
  }}
  .stnotes-transcript[hidden] {{
    display: none;
  }}
  .stnotes-transcript summary {{
    list-style: none;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 13px;
    font-weight: 500;
    color: {t.muted_text_color};
    cursor: pointer;
    user-select: none;
  }}
  .stnotes-transcript summary::-webkit-details-marker {{
    display: none;
  }}
  .stnotes-transcript summary:hover {{
    color: {t.card_text_color};
  }}
  .stnotes-transcript-chevron {{
    display: inline-block;
    transition: transform 0.15s ease;
  }}
  .stnotes-transcript[open] .stnotes-transcript-chevron {{
    transform: rotate(90deg);
  }}
  .stnotes-transcript-body {{
    margin-top: 10px;
    font-size: 15px;
    line-height: 1.6;
    color: {t.card_text_color};
    white-space: pre-wrap;
  }}
  .stnotes-audio-caption {{
    margin: 10px 0 0 0;
    font-size: 13px;
    line-height: 1.45;
    color: {t.muted_text_color};
  }}
  .stnotes-audio-caption:empty {{
    display: none;
  }}
  .stnotes-audio-error {{
    margin-top: 10px;
    font-size: 13px;
    color: #dc2626;
    display: none;
  }}
  @media (max-width: 560px) {{
    .stnotes-volume-slider {{
      display: none;
    }}
  }}
</style>
</head>
<body>
  <div id="stnotes-audio-root" class="stnotes-audio-shell">
    <div class="stnotes-audio-header">
      <span class="stnotes-audio-icon">{asterisk_svg}</span>
      <span id="stnotes-title" class="stnotes-audio-title">{html.escape(initial_title)}</span>
      {kicker_badge}
    </div>
    <div class="stnotes-audio-subrow">
      <p id="stnotes-subtitle" class="stnotes-audio-subtitle">{html.escape(initial_subtitle)}</p>
      <div class="stnotes-audio-utils">
        <div class="stnotes-volume-group">
          <button id="stnotes-mute-btn" class="stnotes-icon-btn" type="button" title="Silenciar / ativar som" aria-label="Silenciar ou ativar som"></button>
          <input id="stnotes-volume" class="stnotes-volume-slider" type="range" min="0" max="1" step="0.05" value="1" aria-label="Volume" />
        </div>
        <button id="stnotes-speed-btn" class="stnotes-pill-btn" type="button" title="Alterar velocidade de reprodução">1x</button>
      </div>
    </div>

    <div class="stnotes-controls">
      <button id="stnotes-prev-btn" class="stnotes-icon-btn" type="button" title="Faixa anterior" aria-label="Faixa anterior" style="display:{'inline-flex' if is_playlist else 'none'};">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 6h2v12H6zm3.5 6 8.5 6V6z"/></svg>
      </button>
      <button id="stnotes-play-btn" class="stnotes-play-btn" type="button" title="Reproduzir / pausar" aria-label="Reproduzir ou pausar"></button>
      <button id="stnotes-next-btn" class="stnotes-icon-btn" type="button" title="Próxima faixa" aria-label="Próxima faixa" style="display:{'inline-flex' if is_playlist else 'none'};">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 18l8.5-6L6 6v12zm10-12h2v12h-2z"/></svg>
      </button>
      <button id="stnotes-back10-btn" class="stnotes-icon-btn" type="button" title="Voltar 10 segundos" aria-label="Voltar 10 segundos">-10</button>
      <div class="stnotes-timeline">
        <span id="stnotes-current-time" class="stnotes-time">0:00</span>
        <div class="stnotes-seek-wrap">
          <div class="stnotes-seek-rail">
            <div id="stnotes-seek-fill" class="stnotes-seek-fill"></div>
          </div>
          <div id="stnotes-seek-thumb" class="stnotes-seek-thumb"></div>
          <input id="stnotes-seek-input" class="stnotes-seek-input" type="range" min="0" max="100" step="0.1" value="0" aria-label="Posição do áudio" />
        </div>
        <span id="stnotes-duration" class="stnotes-time">0:00</span>
      </div>
      <button id="stnotes-fwd10-btn" class="stnotes-icon-btn" type="button" title="Avançar 10 segundos" aria-label="Avançar 10 segundos">+10</button>
    </div>

    <div id="stnotes-error" class="stnotes-audio-error"></div>
    <p id="stnotes-track-caption" class="stnotes-audio-caption">{html.escape(initial_caption)}</p>
    <div id="stnotes-playlist" class="stnotes-playlist" style="display:{'flex' if is_playlist else 'none'};"></div>

    <details id="stnotes-transcript" class="stnotes-transcript"{'' if initial_transcript else ' hidden'}>
      <summary><span class="stnotes-transcript-chevron">&#9656;</span> Transcrição</summary>
      <div id="stnotes-transcript-body" class="stnotes-transcript-body">{html.escape(initial_transcript)}</div>
    </details>

    <audio id="stnotes-audio-el" preload="metadata"></audio>
  </div>

  <script>
  (() => {{
    const tracks = {tracks_json};
    const autoHeight = {auto_height_js};
    const loopEnabled = {loop_js};
    const autoplayEnabled = {autoplay_js};
    const playlistTitle = {playlist_title_json};
    const speeds = [1, 1.25, 1.5, 2, 0.75];

    const root = document.getElementById('stnotes-audio-root');
    const audio = document.getElementById('stnotes-audio-el');
    const titleEl = document.getElementById('stnotes-title');
    const subtitleEl = document.getElementById('stnotes-subtitle');
    const playBtn = document.getElementById('stnotes-play-btn');
    const prevBtn = document.getElementById('stnotes-prev-btn');
    const nextBtn = document.getElementById('stnotes-next-btn');
    const back10Btn = document.getElementById('stnotes-back10-btn');
    const fwd10Btn = document.getElementById('stnotes-fwd10-btn');
    const speedBtn = document.getElementById('stnotes-speed-btn');
    const muteBtn = document.getElementById('stnotes-mute-btn');
    const volumeSlider = document.getElementById('stnotes-volume');
    const seekInput = document.getElementById('stnotes-seek-input');
    const seekFill = document.getElementById('stnotes-seek-fill');
    const seekThumb = document.getElementById('stnotes-seek-thumb');
    const currentTimeEl = document.getElementById('stnotes-current-time');
    const durationEl = document.getElementById('stnotes-duration');
    const playlistEl = document.getElementById('stnotes-playlist');
    const transcriptDetails = document.getElementById('stnotes-transcript');
    const transcriptBody = document.getElementById('stnotes-transcript-body');
    const trackCaptionEl = document.getElementById('stnotes-track-caption');
    const iconGroup = root.querySelector('.stnotes-audio-icon g');
    const errorEl = document.getElementById('stnotes-error');

    const PLAY_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.14v13.72L19 12 8 5.14z"/></svg>';
    const PAUSE_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 5h3.5v14H7zm6.5 0H17v14h-3.5z"/></svg>';
    const VOL_ON_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>';
    const VOL_OFF_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>';

    let activeIndex = 0;
    let speedIndex = 0;
    let pendingStartTime = 0;
    let applyingResize = false;
    let lastAppliedHeight = 0;
    const mo = typeof MutationObserver !== 'undefined'
      ? new MutationObserver(() => {{
          if (!applyingResize) fitFrame();
        }})
      : null;

    function formatTime(sec) {{
      if (!Number.isFinite(sec) || sec < 0) return '0:00';
      const total = Math.floor(sec);
      const mins = Math.floor(total / 60);
      const secs = total % 60;
      return mins + ':' + String(secs).padStart(2, '0');
    }}

    function updateProgressUI() {{
      const dur = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 0;
      const cur = Number.isFinite(audio.currentTime) ? audio.currentTime : 0;
      const pct = dur > 0 ? Math.min(100, Math.max(0, (cur / dur) * 100)) : 0;
      seekInput.value = String(pct);
      seekFill.style.width = pct + '%';
      seekThumb.style.left = pct + '%';
      currentTimeEl.textContent = formatTime(cur);
      durationEl.textContent = formatTime(dur);
    }}

    function updatePlayUI() {{
      const playing = !audio.paused && !audio.ended;
      playBtn.innerHTML = playing ? PAUSE_SVG : PLAY_SVG;
      playBtn.classList.toggle('is-playing', playing);
    }}

    function updateMuteUI() {{
      const muted = audio.muted || audio.volume === 0;
      muteBtn.innerHTML = muted ? VOL_OFF_SVG : VOL_ON_SVG;
    }}

    function renderPlaylistRows() {{
      if (tracks.length <= 1) return;
      playlistEl.innerHTML = '';
      tracks.forEach((track, idx) => {{
        const row = document.createElement('button');
        row.type = 'button';
        row.className = 'stnotes-track-row' + (idx === activeIndex ? ' is-active' : '');

        const left = document.createElement('div');
        left.className = 'stnotes-track-left';

        const num = document.createElement('span');
        num.className = 'stnotes-track-index';
        num.textContent = String(idx + 1).padStart(2, '0');

        const meta = document.createElement('div');
        meta.className = 'stnotes-track-meta';

        const name = document.createElement('div');
        name.className = 'stnotes-track-name';
        name.textContent = track.title;
        meta.appendChild(name);

        if (track.subtitle) {{
          const sub = document.createElement('div');
          sub.className = 'stnotes-track-sub';
          sub.textContent = track.subtitle;
          meta.appendChild(sub);
        }}

        left.appendChild(num);
        left.appendChild(meta);

        const badge = document.createElement('span');
        badge.className = 'stnotes-track-badge';
        badge.textContent = 'Ativa';

        row.appendChild(left);
        row.appendChild(badge);
        row.addEventListener('click', () => loadTrack(idx, true));
        playlistEl.appendChild(row);
      }});
    }}

    function loadTrack(idx, shouldPlay) {{
      activeIndex = (idx + tracks.length) % tracks.length;
      const track = tracks[activeIndex];
      errorEl.style.display = 'none';
      errorEl.textContent = '';

      if (tracks.length > 1 && playlistTitle) {{
        titleEl.textContent = playlistTitle;
        subtitleEl.textContent = track.subtitle ? (track.title + ' — ' + track.subtitle) : track.title;
      }} else {{
        titleEl.textContent = track.title;
        subtitleEl.textContent = track.subtitle || '';
      }}

      if (track.accent_color) {{
        root.style.setProperty('--stnotes-accent', track.accent_color);
        if (iconGroup) {{
          iconGroup.setAttribute('stroke', track.accent_color);
        }}
      }}

      if (trackCaptionEl) {{
        trackCaptionEl.textContent = tracks.length > 1 ? (track.caption || '') : '';
      }}

      if (track.transcript) {{
        transcriptBody.textContent = track.transcript;
        transcriptDetails.hidden = false;
      }} else {{
        transcriptBody.textContent = '';
        transcriptDetails.open = false;
        transcriptDetails.hidden = true;
      }}

      pendingStartTime = Number(track.start_time || 0);
      const rate = speeds[speedIndex];
      audio.src = track.src;
      audio.loop = loopEnabled && tracks.length === 1;
      audio.defaultPlaybackRate = rate;
      audio.load();
      audio.playbackRate = rate;
      renderPlaylistRows();
      updateProgressUI();
      updatePlayUI();
      fitFrame();

      if (shouldPlay) {{
        const p = audio.play();
        if (p && typeof p.catch === 'function') {{
          p.catch(() => updatePlayUI());
        }}
      }}
    }}

    playBtn.addEventListener('click', () => {{
      if (audio.paused) {{
        const p = audio.play();
        if (p && typeof p.catch === 'function') {{
          p.catch(() => updatePlayUI());
        }}
      }} else {{
        audio.pause();
      }}
    }});

    prevBtn.addEventListener('click', () => loadTrack(activeIndex - 1, !audio.paused));
    nextBtn.addEventListener('click', () => loadTrack(activeIndex + 1, !audio.paused));
    back10Btn.addEventListener('click', () => {{
      audio.currentTime = Math.max(0, (audio.currentTime || 0) - 10);
      updateProgressUI();
    }});
    fwd10Btn.addEventListener('click', () => {{
      const dur = Number.isFinite(audio.duration) ? audio.duration : (audio.currentTime || 0) + 10;
      audio.currentTime = Math.min(dur, (audio.currentTime || 0) + 10);
      updateProgressUI();
    }});

    speedBtn.addEventListener('click', () => {{
      speedIndex = (speedIndex + 1) % speeds.length;
      const rate = speeds[speedIndex];
      audio.defaultPlaybackRate = rate;
      audio.playbackRate = rate;
      speedBtn.textContent = rate + 'x';
    }});

    muteBtn.addEventListener('click', () => {{
      audio.muted = !audio.muted;
      updateMuteUI();
    }});

    volumeSlider.addEventListener('input', () => {{
      const val = Number(volumeSlider.value);
      audio.volume = val;
      audio.muted = val === 0;
      updateMuteUI();
    }});

    seekInput.addEventListener('input', () => {{
      const dur = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 0;
      if (dur > 0) {{
        audio.currentTime = (Number(seekInput.value) / 100) * dur;
        updateProgressUI();
      }}
    }});

    audio.addEventListener('loadedmetadata', () => {{
      audio.playbackRate = speeds[speedIndex];
      if (pendingStartTime > 0 && Number.isFinite(audio.duration)) {{
        audio.currentTime = Math.min(pendingStartTime, Math.max(0, audio.duration - 0.1));
        pendingStartTime = 0;
      }}
      updateProgressUI();
    }});
    audio.addEventListener('timeupdate', updateProgressUI);
    audio.addEventListener('play', updatePlayUI);
    audio.addEventListener('pause', updatePlayUI);
    audio.addEventListener('ended', () => {{
      if (tracks.length > 1) {{
        if (activeIndex + 1 < tracks.length) {{
          loadTrack(activeIndex + 1, true);
          return;
        }}
        if (loopEnabled) {{
          loadTrack(0, true);
          return;
        }}
      }}
      updatePlayUI();
    }});
    audio.addEventListener('error', () => {{
      errorEl.textContent = 'Não foi possível reproduzir este arquivo de áudio.';
      errorEl.style.display = 'block';
      fitFrame();
    }});

    function findContainerWrappers(frame) {{
      const wrappers = [];
      let container = null;
      let parent = frame.parentElement;
      for (let i = 0; i < 6 && parent; i++) {{
        const tid = parent.getAttribute ? parent.getAttribute('data-testid') : '';
        if (tid === 'stElementContainer' || tid === 'element-container') {{
          container = parent;
          break;
        }}
        if (tid === 'stVerticalBlock' || tid === 'stVerticalBlockBorderWrapper' || tid === 'stColumn') {{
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
      if (!autoHeight || applyingResize) return;
      applyingResize = true;
      if (mo) mo.disconnect();
      try {{
        const h = Math.max(Math.ceil(root.getBoundingClientRect().height) + 6, 88);
        const frame = window.frameElement;
        if (frame) {{
          const px = h + 'px';
          const attr = String(h);
          const {{ wrappers, container }} = findContainerWrappers(frame);
          for (const w of wrappers) {{
            if (w.style) {{
              w.style.setProperty('flex', '0 0 auto', 'important');
              w.style.setProperty('height', 'auto', 'important');
              w.style.setProperty('min-height', '0px', 'important');
              w.style.setProperty('max-height', 'none', 'important');
            }}
          }}
          if (container && container.style) {{
            container.style.setProperty('flex', '0 0 auto', 'important');
            container.style.setProperty('height', 'auto', 'important');
            container.style.setProperty('min-height', '0px', 'important');
            container.style.setProperty('max-height', 'none', 'important');
          }}
          if (
            frame.style.height !== px ||
            frame.style.minHeight !== '0px' ||
            frame.getAttribute('height') !== attr ||
            lastAppliedHeight !== h
          ) {{
            frame.style.setProperty('height', px, 'important');
            frame.style.setProperty('min-height', '0px', 'important');
            frame.style.setProperty('max-height', 'none', 'important');
            frame.height = attr;
            lastAppliedHeight = h;
          }}
        }}
      }} catch (_) {{
      }} finally {{
        if (mo) {{
          mo.takeRecords();
          observeFrame();
        }}
        applyingResize = false;
      }}
    }}

    observeFrame();

    transcriptDetails.addEventListener('toggle', () => {{
      requestAnimationFrame(fitFrame);
      setTimeout(fitFrame, 60);
    }});
    if (typeof ResizeObserver !== 'undefined') {{
      new ResizeObserver(fitFrame).observe(root);
    }}
    window.addEventListener('resize', fitFrame);
    if (document.fonts && document.fonts.ready) {{
      document.fonts.ready.then(fitFrame);
    }}

    updateMuteUI();
    loadTrack(0, autoplayEnabled);
    requestAnimationFrame(() => {{
      fitFrame();
      setTimeout(fitFrame, 80);
    }});
  }})();
  </script>
</body>
</html>"""

    def _render_player(
        self,
        *,
        tracks: list[tuple[AudioTrack, str, Any, str, str]],
        kicker: str | None,
        playlist_title: str | None,
        caption: str | None,
        loop: bool,
        autoplay: bool,
        accent_color: str | None,
        bordered: bool,
        border: BorderStyle | None,
        height: int | None,
    ) -> str:
        resolved_accent = accent_color or self._next_accent_color()
        border_style = resolve_border_style(border, theme=self.theme, bordered=bordered)

        tracks_payload = [
            {
                "src": html_src,
                "mime_type": resolved_mime,
                "title": track.title or default_title,
                "subtitle": track.subtitle or "",
                "caption": track.caption or "",
                "transcript": track.transcript or "",
                "start_time": float(track.start_time or 0.0),
                "accent_color": track.accent_color or resolved_accent,
            }
            for track, html_src, _, resolved_mime, default_title in tracks
        ]

        html_doc = self._build_player_html(
            tracks_payload=tracks_payload,
            kicker=kicker,
            playlist_title=playlist_title,
            accent_color=resolved_accent,
            loop=loop,
            autoplay=autoplay,
            auto_height=(height is None),
        )

        is_active = self._is_slide_active()
        base_st = getattr(self._st, "_st", self._st)
        components_html = getattr(
            getattr(getattr(base_st, "components", None), "v1", None),
            "html",
            None,
        )

        def _render_body() -> None:
            if not is_active:
                return
            if callable(components_html):
                default_height = height or self._estimate_height(
                    has_kicker=bool(kicker),
                    has_subtitle=bool(
                        (len(tracks_payload) > 1 and playlist_title)
                        or any(bool(item["subtitle"]) for item in tracks_payload)
                    ),
                    has_transcript=any(bool(item["transcript"]) for item in tracks_payload),
                    track_count=len(tracks_payload),
                )
                components_html(html_doc, height=default_height, scrolling=False)
                return

            if playlist_title:
                self._st.markdown(f"**{html.escape(playlist_title)}**")
            for track, _, fallback_src, resolved_mime, default_title in tracks:
                label = track.title or default_title
                if label:
                    self._st.markdown(f"**{html.escape(label)}**")
                if track.subtitle:
                    self._st.caption(track.subtitle)
                self._st.audio(
                    fallback_src,
                    format=resolved_mime,
                    start_time=int(track.start_time or 0),
                )
                if len(tracks) > 1 and track.caption:
                    self._st.caption(track.caption)
                if track.transcript:
                    self._st.markdown(track.transcript)

        if border_style != "none":
            with create_bordered_container(
                self._st,
                border_style=border_style,
                marker_class="stnotes-audio-marker",
            ):
                _render_body()
        else:
            _render_body()

        if caption:
            self._st.caption(caption)

        return html_doc

    def audio(
        self,
        source: AudioSource,
        *,
        title: str | None = None,
        subtitle: str | None = None,
        kicker: str | None = "Áudio",
        caption: str | None = None,
        transcript: str | None = None,
        mime_type: str | None = None,
        start_time: float = 0.0,
        loop: bool = False,
        autoplay: bool = False,
        accent_color: str | None = None,
        bordered: bool = True,
        border: BorderStyle | None = None,
        height: int | None = None,
    ) -> str:
        """Renderiza um player de áudio editorial estilizado pelo tema ativo."""
        is_active = self._is_slide_active()
        html_src, fallback_src, resolved_mime, default_title = self._resolve_audio_source(
            source,
            mime_type=mime_type,
            read_content=is_active,
        )
        track = AudioTrack(
            source=source,
            title=title,
            subtitle=subtitle,
            caption=caption,
            transcript=transcript,
            mime_type=resolved_mime,
            start_time=start_time,
            accent_color=accent_color,
        )
        return self._render_player(
            tracks=[(track, html_src, fallback_src, resolved_mime, default_title)],
            kicker=kicker,
            playlist_title=None,
            caption=caption,
            loop=loop,
            autoplay=autoplay,
            accent_color=accent_color,
            bordered=bordered,
            border=border,
            height=height,
        )

    def audio_playlist(
        self,
        tracks: Sequence[AudioTrack | AudioSource | tuple[AudioSource, str]],
        *,
        title: str | None = None,
        kicker: str | None = "Playlist de Áudio",
        caption: str | None = None,
        loop: bool = False,
        autoplay: bool = False,
        accent_color: str | None = None,
        bordered: bool = True,
        border: BorderStyle | None = None,
        height: int | None = None,
    ) -> str:
        """Renderiza um player editorial com múltiplas faixas selecionáveis."""
        if not tracks:
            raise ValueError("A playlist de áudio deve conter ao menos uma faixa.")

        is_active = self._is_slide_active()
        resolved_tracks: list[tuple[AudioTrack, str, Any, str, str]] = []
        for item in tracks:
            if isinstance(item, AudioTrack):
                track = item
            elif isinstance(item, tuple) and len(item) == 2:
                track = AudioTrack(source=item[0], title=str(item[1]))
            else:
                track = AudioTrack(source=item)

            html_src, fallback_src, resolved_mime, default_title = self._resolve_audio_source(
                track.source,
                mime_type=track.mime_type,
                read_content=is_active,
            )
            resolved_tracks.append((track, html_src, fallback_src, resolved_mime, default_title))

        return self._render_player(
            tracks=resolved_tracks,
            kicker=kicker,
            playlist_title=title,
            caption=caption,
            loop=loop,
            autoplay=autoplay,
            accent_color=accent_color,
            bordered=bordered,
            border=border,
            height=height,
        )
