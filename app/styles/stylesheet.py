import sys

from ..config import app_root
from ..core.theme import DARK, LIGHT


def palette_for(theme_name):
    return DARK if theme_name == "dark" else LIGHT


def scaled(value, scale):
    return max(1, int(round(value * scale)))


def speaker_icon_url(theme_name):
    name = "speaker_dark.png" if theme_name == "dark" else "speaker_light.png"
    return (app_root() / "app" / "ui" / "qml" / "assets" / name).as_uri()


def build_ui_palette(theme_name, scale):
    """Keep tools usable at minimum window size, even at 300% reading zoom."""
    controls = max(0.85, min(1.25, scale))
    metrics = {
        "fontSmall": 12, "fontBase": 14, "fontHeading": 17,
        "buttonPadX": 10, "buttonPadY": 6,
        "inputPadX": 8, "inputPadY": 6,
        "contentMargin": 16, "panelSpacing": 6, "editorPad": 10,
        "radius": 6, "iconSize": 17, "toolSize": 34,
        "rangeWidth": 14, "rangeHandle": 7, "rangeSpan": 1,
        "rangeTrack": 2, "rangeGap": 5, "scrollBarWidth": 7,
        "splitHandle": 5, "dialogPad": 18, "dialogWidth": 480,
        "dialogMinHeight": 150, "popupWidth": 640, "popupHeight": 480,
        "infoWidth": 560, "infoHeight": 660,
    }
    return {
        **palette_for(theme_name),
        **{key: scaled(value, controls) for key, value in metrics.items()},
        "scale": scale,
        "dark": theme_name == "dark",
        "speakerIcon": speaker_icon_url(theme_name),
        "readerFont": "Georgia" if sys.platform in ("darwin", "win32") else "serif",
        "fontEditor": scaled(18, scale),
        "fontTitle": scaled(34, controls),
        "fontWord": max(10, scaled(15, scale)),
        "fontDialog": max(10, scaled(15, scale)),
        "fontEntry": max(14, scaled(25, scale)),
        "rowHeight": max(32, scaled(39, scale)),
    }
