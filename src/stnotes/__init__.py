"""StNotes: pacote orientado a objetos sobre Streamlit para apresentações em código."""

from stnotes.assets import (
    AssetManager,
    export_editorial_assets,
    get_editorial_assets_dir,
    is_animated_svg,
    list_editorial_assets,
)
from stnotes.components.data import HighlightLevel, HighlightSpan, apply_highlights
from stnotes.config import BorderStyle, PresentationConfig, PresentationTheme
from stnotes.exceptions import AssetNotFoundError, InvalidSectionLevelError, StNotesError
from stnotes.numbering import SectionEntry, SectionTracker
from stnotes.presentation import Presentation
from stnotes.section import SlideSection
from stnotes.styles import StyleInjector

__version__ = "2.0.0"

__all__ = [
    "AssetManager",
    "AssetNotFoundError",
    "BorderStyle",
    "HighlightLevel",
    "HighlightSpan",
    "InvalidSectionLevelError",
    "Presentation",
    "PresentationConfig",
    "PresentationTheme",
    "StNotesError",
    "SectionEntry",
    "SectionTracker",
    "SlideSection",
    "StyleInjector",
    "__version__",
    "apply_highlights",
    "export_editorial_assets",
    "get_editorial_assets_dir",
    "is_animated_svg",
    "list_editorial_assets",
]
