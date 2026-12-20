from ..config import app_root
from ..core.theme import DARK, LIGHT


def palette_for(theme_name):
    return DARK if theme_name == "dark" else LIGHT


def scaled(value, scale):
    return max(1, int(round(value * scale)))


def speaker_icon_url(theme_name):
    name = "speaker_dark.png" if theme_name == "dark" else "speaker_light.png"
    path = (app_root() / "app" / "ui" / "qml" / "assets" / name).as_posix()
    return f"file:///{path}"


def build_ui_palette(theme_name, scale):
    """Return colors and scaled QML metrics for the given theme and zoom."""
    colors = palette_for(theme_name)
    palette = {key: value for key, value in colors.items()}
    palette.update({
        "scale": scale,
        "speakerIcon": speaker_icon_url(theme_name),
        "fontSmall": scaled(9, scale),
        "fontBase": scaled(10, scale),
        "fontHeading": scaled(10, scale),
        "fontEditor": scaled(11, scale),
        "fontDialog": scaled(11, scale),
        "rowHeight": scaled(30, scale),
        "headerHeight": scaled(28, scale),
        "buttonPadX": scaled(9, scale),
        "buttonPadY": scaled(5, scale),
        "inputPadX": scaled(7, scale),
        "inputPadY": scaled(5, scale),
        "contentMargin": scaled(12, scale),
        "panelSpacing": scaled(6, scale),
        "editorPad": scaled(8, scale),
        "radius": scaled(4, scale),
        "iconSize": scaled(16, scale),
        "speakerWidth": scaled(40, scale),
        "countWidth": scaled(95, scale),
        "actionWidth": scaled(125, scale),
        "rangeWidth": scaled(16, scale),
        "rangeHandle": scaled(8, scale),
        "rangeSpan": scaled(3, scale),
        "rangeTrack": scaled(2, scale),
        "rangeGap": scaled(6, scale),
        "scrollBarWidth": scaled(10, scale),
        "splitHandle": scaled(5, scale),
        "dialogPad": scaled(12, scale),
        "dialogWidth": scaled(480, scale),
        "dialogMinHeight": scaled(150, scale),
        "popupWidth": scaled(640, scale),
        "popupHeight": scaled(480, scale),
        "infoWidth": scaled(560, scale),
        "infoHeight": scaled(660, scale),
    })
    return palette
