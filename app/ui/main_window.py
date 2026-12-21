"""QML application window host and window-level bridge."""
import re
import sys

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtQml import QQmlApplicationEngine

from ..config import qml_dir
from ..core import localization
from ..core.windowing import set_titlebar_color
from ..styles.stylesheet import build_ui_palette
from .dialogs import DialogsBridge
from .source_panel import SourcePanelBridge
from .vocabulary_panel import VocabularyPanelBridge


_GEOMETRY_RE = re.compile(r"^(\d+)x(\d+)(?:([+-]\d+)([+-]\d+))?$")


def parse_geometry(geometry):
    match = _GEOMETRY_RE.match(geometry or "")
    if not match:
        return 1280, 760, None, None
    width, height = int(match.group(1)), int(match.group(2))
    x = int(match.group(3)) if match.group(3) is not None else None
    y = int(match.group(4)) if match.group(4) is not None else None
    return width, height, x, y


class MainWindow(QObject):
    """Hosts the QQmlApplicationEngine and window-level UI intents."""

    escapeRequested = Signal()
    zoomInRequested = Signal()
    zoomOutRequested = Signal()
    zoomResetRequested = Signal()
    zoomWheelRequested = Signal(int)
    closeRequested = Signal()

    paletteChanged = Signal()
    textsChanged = Signal()
    windowTitleChanged = Signal()
    allowCloseChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.source = SourcePanelBridge(self)
        self.vocabulary = VocabularyPanelBridge(self)
        self.dialogs = DialogsBridge(self)

        self._palette = build_ui_palette("light", 1.0)
        self._texts = localization.texts_map("en")
        self._theme_name = "light"
        self._window_title = "EnText"
        self._allow_close = False
        self._root = None

        self.dialogs.set_busy(True, self._texts["Restoring session…"])

        self._engine = QQmlApplicationEngine(self)
        context = self._engine.rootContext()
        context.setContextProperty("app", self)
        context.setContextProperty("source", self.source)
        context.setContextProperty("vocabulary", self.vocabulary)
        context.setContextProperty("dialogs", self.dialogs)
        self._engine.load(QUrl.fromLocalFile(str(qml_dir() / "Main.qml")))
        roots = self._engine.rootObjects()
        if not roots:
            raise RuntimeError("Failed to load QML interface")
        self._root = roots[0]

    # ------------------------------------------------------------------
    # QML-callable slots
    # ------------------------------------------------------------------
    @Slot()
    def escapePressed(self):
        self.escapeRequested.emit()

    @Slot()
    def zoomIn(self):
        self.zoomInRequested.emit()

    @Slot()
    def zoomOut(self):
        self.zoomOutRequested.emit()

    @Slot()
    def zoomReset(self):
        self.zoomResetRequested.emit()

    @Slot(int)
    def zoomWheel(self, delta):
        self.zoomWheelRequested.emit(delta)

    @Slot()
    def windowClosing(self):
        if not self._allow_close:
            self.closeRequested.emit()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @Property("QVariantMap", notify=paletteChanged)
    def palette(self):
        return self._palette

    @Property("QVariantMap", notify=textsChanged)
    def texts(self):
        return self._texts

    @Property(str, notify=windowTitleChanged)
    def windowTitle(self):
        return self._window_title

    @Property(bool, notify=allowCloseChanged)
    def allowClose(self):
        return self._allow_close

    # ------------------------------------------------------------------
    # Controller-facing setters and window helpers
    # ------------------------------------------------------------------
    def set_palette(self, theme_name, scale):
        self._theme_name = theme_name
        self._palette = build_ui_palette(theme_name, scale)
        self.paletteChanged.emit()

    def set_texts(self, language):
        self._texts = localization.texts_map(language)
        self._window_title = self._texts.get("EnText", "EnText")
        self.textsChanged.emit()
        self.windowTitleChanged.emit()

    def show(self):
        if self._root is not None:
            self._root.show()

    def close(self):
        if self._root is not None:
            self._root.close()

    def win_id(self):
        return int(self._root.winId()) if self._root is not None else 0

    def apply_geometry(self, geometry):
        width, height, x, y = parse_geometry(geometry)
        if self._root is None:
            return
        self._root.setWidth(width)
        self._root.setHeight(height)
        if x is not None:
            self._root.setX(x)
        if y is not None:
            self._root.setY(y)

    def geometry_string(self):
        if self._root is None:
            return "1280x760"
        width = int(self._root.width())
        height = int(self._root.height())
        x = int(self._root.x())
        y = int(self._root.y())
        return f"{width}x{height}{x:+d}{y:+d}"

    def apply_titlebar_color(self):
        try:
            set_titlebar_color(
                self.win_id(), self._palette.get("card", "#ffffff"),
                dark=self._theme_name == "dark",
            )
        except Exception:
            pass

    def finish_close(self):
        self._allow_close = True
        self.allowCloseChanged.emit()
        if self._root is not None:
            if sys.platform == "darwin":
                # Cocoa ignores a nested close during QML's onClosing handler.
                QTimer.singleShot(0, self.close)
            else:
                self._root.close()

    def dispose(self):
        # Release QML while its context objects are still alive.
        import shiboken6

        self._root = None
        shiboken6.delete(self._engine)
