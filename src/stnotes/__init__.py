"""StNotes: pacote orientado a objetos sobre Streamlit para apresentações em código."""

from stnotes.assets import (
    DEFAULT_AUDIO_EXTENSIONS,
    DEFAULT_IMAGE_EXTENSIONS,
    AssetManager,
    export_editorial_assets,
    get_editorial_assets_dir,
    is_animated_svg,
    list_editorial_assets,
)
from stnotes.cli import ProjectTemplateConfig, init_project
from stnotes.components.audio import AudioRenderer, AudioTrack, detect_audio_mime
from stnotes.components.data import HighlightLevel, HighlightSpan, apply_highlights
from stnotes.config import BorderStyle, PresentationConfig, PresentationTheme
from stnotes.context import (
    DEFAULT_CONTEXT_DIR,
    DEFAULT_CONTEXT_FILENAME,
    render_llm_context,
    write_llm_context,
)
from stnotes.exceptions import AssetNotFoundError, InvalidSectionLevelError, StNotesError
from stnotes.numbering import SectionEntry, SectionTracker
from stnotes.presentation import Presentation
from stnotes.section import SlideSection
from stnotes.styles import StyleInjector

__version__ = "2.0.0"

__all__ = [
    "AssetManager",
    "AssetNotFoundError",
    "AudioRenderer",
    "AudioTrack",
    "BorderStyle",
    "DEFAULT_AUDIO_EXTENSIONS",
    "DEFAULT_CONTEXT_DIR",
    "DEFAULT_CONTEXT_FILENAME",
    "DEFAULT_IMAGE_EXTENSIONS",
    "HighlightLevel",
    "HighlightSpan",
    "InvalidSectionLevelError",
    "Presentation",
    "PresentationConfig",
    "PresentationTheme",
    "ProjectTemplateConfig",
    "StNotesError",
    "SectionEntry",
    "SectionTracker",
    "SlideSection",
    "StyleInjector",
    "__version__",
    "apply_highlights",
    "detect_audio_mime",
    "export_editorial_assets",
    "get_editorial_assets_dir",
    "init_project",
    "is_animated_svg",
    "list_editorial_assets",
    "render_llm_context",
    "write_llm_context",
]
