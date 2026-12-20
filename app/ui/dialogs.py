"""Bridge object for dialogs, popups, and the waiting overlay."""
import os

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication


class DialogsBridge(QObject):
    dialogResult = Signal(int)
    fileDialogFinished = Signal(bool, str)
    showFileDialogRequested = Signal()

    busyChanged = Signal()
    translationChanged = Signal()
    infoChanged = Signal()
    dialogChanged = Signal()
    fileDialogChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._busy = False
        self._busy_message = ""
        self._translation_visible = False
        self._translation_title = ""
        self._translation_text = ""
        self._info_visible = False
        self._info_title = ""
        self._info_text = ""
        self._dialog_visible = False
        self._dialog_kind = "info"
        self._dialog_title = ""
        self._dialog_text = ""
        self._dialog_buttons = []
        self._file_dialog_save = False
        self._file_dialog_title = ""
        self._file_dialog_filters = []
        self._file_dialog_suffix = ""
        self._file_dialog_initial_file = ""

    # ------------------------------------------------------------------
    # QML-callable slots
    # ------------------------------------------------------------------
    @Slot()
    def copyTranslation(self):
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None and self._translation_text:
            clipboard.setText(self._translation_text)

    @Slot()
    def closeTranslation(self):
        self.set_translation_visible(False)

    @Slot()
    def translationClosed(self):
        self.set_translation_visible(False)

    @Slot()
    def closeInfo(self):
        self.set_info_visible(False)

    @Slot()
    def infoClosed(self):
        self.set_info_visible(False)

    @Slot(int)
    def dialogButtonClicked(self, index):
        if self._dialog_visible:
            self._dialog_visible = False
            self.dialogChanged.emit()
        self.dialogResult.emit(index)

    @Slot("QVariant")
    def fileDialogAccepted(self, url):
        if isinstance(url, QUrl):
            path = url.toLocalFile() if url.isLocalFile() else url.toString()
        else:
            path = str(url or "")
        self.fileDialogFinished.emit(True, path)

    @Slot()
    def fileDialogRejected(self):
        self.fileDialogFinished.emit(False, "")

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property(str, notify=busyChanged)
    def busyMessage(self):
        return self._busy_message

    @Property(bool, notify=translationChanged)
    def translationVisible(self):
        return self._translation_visible

    @Property(str, notify=translationChanged)
    def translationTitle(self):
        return self._translation_title

    @Property(str, notify=translationChanged)
    def translationText(self):
        return self._translation_text

    @Property(bool, notify=infoChanged)
    def infoVisible(self):
        return self._info_visible

    @Property(str, notify=infoChanged)
    def infoTitle(self):
        return self._info_title

    @Property(str, notify=infoChanged)
    def infoText(self):
        return self._info_text

    @Property(bool, notify=dialogChanged)
    def dialogVisible(self):
        return self._dialog_visible

    @Property(str, notify=dialogChanged)
    def dialogKind(self):
        return self._dialog_kind

    @Property(str, notify=dialogChanged)
    def dialogTitle(self):
        return self._dialog_title

    @Property(str, notify=dialogChanged)
    def dialogText(self):
        return self._dialog_text

    @Property("QVariantList", notify=dialogChanged)
    def dialogButtons(self):
        return self._dialog_buttons

    @Property(bool, notify=fileDialogChanged)
    def fileDialogSave(self):
        return self._file_dialog_save

    @Property(str, notify=fileDialogChanged)
    def fileDialogTitle(self):
        return self._file_dialog_title

    @Property("QVariantList", notify=fileDialogChanged)
    def fileDialogFilters(self):
        return self._file_dialog_filters

    @Property(str, notify=fileDialogChanged)
    def fileDialogSuffix(self):
        return self._file_dialog_suffix

    @Property(str, notify=fileDialogChanged)
    def fileDialogInitialFile(self):
        return self._file_dialog_initial_file

    # ------------------------------------------------------------------
    # Setters used by the controller
    # ------------------------------------------------------------------
    def set_busy(self, busy, message=""):
        self._busy = bool(busy)
        self._busy_message = message
        self.busyChanged.emit()

    def show_translation(self, title, text):
        self._translation_title = title
        self._translation_text = text
        self._translation_visible = True
        self.translationChanged.emit()

    def set_translation_visible(self, visible):
        visible = bool(visible)
        if self._translation_visible != visible:
            self._translation_visible = visible
            self.translationChanged.emit()

    def show_info(self, title, text):
        self._info_title = title
        self._info_text = text
        self._info_visible = True
        self.infoChanged.emit()

    def set_info_visible(self, visible):
        visible = bool(visible)
        if self._info_visible != visible:
            self._info_visible = visible
            self.infoChanged.emit()

    def show_dialog(self, kind, title, text, buttons):
        self._dialog_kind = kind
        self._dialog_title = title
        self._dialog_text = text
        self._dialog_buttons = list(buttons)
        self._dialog_visible = True
        self.dialogChanged.emit()

    def show_file_dialog(self, save, title, filters, suffix="", initial_file=""):
        self._file_dialog_save = bool(save)
        self._file_dialog_title = title
        self._file_dialog_filters = list(filters)
        self._file_dialog_suffix = suffix
        if initial_file:
            full_path = os.path.join(os.getcwd(), initial_file)
            self._file_dialog_initial_file = QUrl.fromLocalFile(full_path).toString()
        else:
            self._file_dialog_initial_file = ""
        self.fileDialogChanged.emit()
        self.showFileDialogRequested.emit()