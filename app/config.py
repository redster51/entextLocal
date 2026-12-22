import sys
from pathlib import Path

APP_NAME = "EnText"
STATE_FILE = "state.json"
MACOS_BUNDLE = sys.platform == "darwin" and getattr(sys, "frozen", False)
if MACOS_BUNDLE:
    STATE_FILE = str(Path.home() / "Library" / "Application Support" / APP_NAME / STATE_FILE)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_VERSION = (PROJECT_ROOT / "VERSION").read_text(encoding="ascii").strip()


def app_root():
    """Directory containing application resources (bundle or project root)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return PROJECT_ROOT


def resource_path(relative_path):
    return str(app_root() / "resources" / relative_path)


def qml_dir():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "app" / "ui" / "qml"
    return PROJECT_ROOT / "app" / "ui" / "qml"
