"""Bridge object for the source panel widget."""
from bisect import bisect_left

import shiboken6
from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtGui import QTextBlockFormat, QTextCursor
from PySide6.QtQuick import QQuickTextDocument

from .source_highlighter import SourceHighlighter, astral_positions, to_utf16_index


class SourcePanelBridge(QObject):
    # QML -> controller intents
    openDocumentRequested = Signal()
    openDocumentPathRequested = Signal(str)
    newWorkspaceRequested = Signal()
    themeToggleRequested = Signal()
    languageToggleRequested = Signal()
    dictionarySelected = Signal(int)
    sourceEdited = Signal()
    rescanTextRequested = Signal()
    infoRequested = Signal()
    rangePreviewRequested = Signal(int, int, int)
    rangeCommitted = Signal(int, int)
    rangeResetRequested = Signal()
    speakTextRequested = Signal(str)
    lookupRequested = Signal(int)
    occurrenceStepRequested = Signal(int)

    # controller -> QML notifications
    sourceTextChanged = Signal()
    statusTextChanged = Signal()
    sourceStatsTextChanged = Signal()
    dictionaryChanged = Signal()
    lineCountChanged = Signal()
    rangeChanged = Signal()
    buttonsChanged = Signal()
    selectPositionsRequested = Signal(int, int)
    clearSelectionRequested = Signal()
    scrollToPositionRequested = Signal(int)
    documentChanged = Signal()
    matchChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._source_text = ""
        self._title = ""
        self._dirty = False
        self._match = {}
        self._status_text = ""
        self._source_stats_text = ""
        self._dictionary_labels = []
        self._dictionary_index = -1
        self._line_count = 1
        self._range_start = 1
        self._range_end = 0
        self._theme_button_text = ""
        self._language_button_text = ""
        self._highlight_ranges = []
        self._current_highlight = []
        self._highlighter = None
        self._highlight_color = "#fff0a6"
        self._current_color = "#ffd166"
        self._line_starts_cache = None
        self._astral_cache = None

    # ------------------------------------------------------------------
    # QML-callable slots
    # ------------------------------------------------------------------
    @Slot()
    def openDocument(self):
        self.openDocumentRequested.emit()

    @Slot(str)
    def fileDropped(self, url):
        path = url
        if path.startswith("file:"):
            from PySide6.QtCore import QUrl

            local = QUrl(path).toLocalFile()
            path = local or path
        if path:
            self.openDocumentPathRequested.emit(path)

    @Slot()
    def newWorkspace(self):
        self.newWorkspaceRequested.emit()

    @Slot()
    def toggleTheme(self):
        self.themeToggleRequested.emit()

    @Slot()
    def toggleLanguage(self):
        self.languageToggleRequested.emit()

    @Slot(int)
    def selectDictionary(self, index):
        self.dictionarySelected.emit(index)

    @Slot(str)
    def sourceTextEdited(self, text):
        if text != self._source_text:
            self._source_text = text
            self._line_starts_cache = None
            self._astral_cache = None
            self.sourceEdited.emit()

    @Slot()
    def rescanText(self):
        self.rescanTextRequested.emit()

    @Slot()
    def showInfo(self):
        self.infoRequested.emit()

    @Slot(int)
    def lookupAt(self, position):
        # TextEdit positions count UTF-16 code units, Python counts code points.
        if position < 0:
            return
        astral = self._astral_positions()
        offset = bisect_left(range(len(astral)), position, key=lambda i: astral[i] + i)
        self.lookupRequested.emit(position - offset)

    @Slot(int)
    def stepOccurrence(self, direction):
        self.occurrenceStepRequested.emit(direction)

    @Slot(int, int, int)
    def rangePreview(self, start, end, line):
        self.rangePreviewRequested.emit(start, end, line)

    @Slot(int, int)
    def rangeCommit(self, start, end):
        self.rangeCommitted.emit(start, end)

    @Slot()
    def rangeReset(self):
        self.rangeResetRequested.emit()

    @Slot(str)
    def speakText(self, text):
        if text:
            self.speakTextRequested.emit(text)

    @Slot(QObject)
    def attachDocument(self, document_object):
        pointer = shiboken6.getCppPointer(document_object)
        wrapped = shiboken6.wrapInstance(int(pointer[0]), QQuickTextDocument)
        document = wrapped.textDocument()
        self._highlighter = SourceHighlighter(
            document, self._highlight_color, self._current_color
        )
        self._format_new_document()
        self._highlighter.set_ranges(self._highlight_ranges, self._current_highlight)

    def _format_new_document(self):
        """Set paragraph leading only on a fresh document, outside the user's undo stack."""
        if self._highlighter is None:
            return
        document = self._highlighter.document()
        if document.isUndoAvailable() or document.isRedoAvailable():
            return
        cursor = QTextCursor(document)
        cursor.select(QTextCursor.SelectionType.Document)
        paragraph = QTextBlockFormat()
        paragraph.setLineHeight(136, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
        undo_enabled = document.isUndoRedoEnabled()
        document.setUndoRedoEnabled(False)
        try:
            cursor.mergeBlockFormat(paragraph)
        finally:
            document.setUndoRedoEnabled(undo_enabled)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @Property(str, notify=sourceTextChanged)
    def sourceText(self):
        return self._source_text

    @Property(str, notify=documentChanged)
    def documentTitle(self):
        return self._title

    @Property(bool, notify=documentChanged)
    def dirty(self):
        return self._dirty

    @Property("QVariantMap", notify=matchChanged)
    def matchInfo(self):
        return self._match

    @Property(str, notify=statusTextChanged)
    def statusText(self):
        return self._status_text

    @Property(str, notify=sourceStatsTextChanged)
    def sourceStatsText(self):
        return self._source_stats_text

    @Property("QVariantList", notify=dictionaryChanged)
    def dictionaryLabels(self):
        return self._dictionary_labels

    @Property(int, notify=dictionaryChanged)
    def dictionaryIndex(self):
        return self._dictionary_index

    @Property(int, notify=lineCountChanged)
    def lineCount(self):
        return self._line_count

    @Property(int, notify=rangeChanged)
    def rangeStart(self):
        return self._range_start

    @Property(int, notify=rangeChanged)
    def rangeEnd(self):
        return self._range_end

    @Property(str, notify=buttonsChanged)
    def themeButtonText(self):
        return self._theme_button_text

    @Property(str, notify=buttonsChanged)
    def languageButtonText(self):
        return self._language_button_text

    # ------------------------------------------------------------------
    # Controller-facing setters and helpers
    # ------------------------------------------------------------------
    def set_source_text(self, text):
        if self._source_text != text:
            self._source_text = text
            self._line_starts_cache = None
            self._astral_cache = None
            self.sourceTextChanged.emit()
            self._format_new_document()

    def set_status_text(self, text):
        if text != self._status_text:
            self._status_text = text
            self.statusTextChanged.emit()

    def set_document_info(self, title, dirty):
        if (self._title, self._dirty) != (title, dirty):
            self._title, self._dirty = title, dirty
            self.documentChanged.emit()

    def set_match_info(self, info):
        if info != self._match:
            self._match = info
            self.matchChanged.emit()

    def set_source_stats_text(self, text):
        if text != self._source_stats_text:
            self._source_stats_text = text
            self.sourceStatsTextChanged.emit()

    def set_dictionary_labels(self, labels, index):
        self._dictionary_labels = list(labels)
        self._dictionary_index = int(index)
        self.dictionaryChanged.emit()

    def set_line_count(self, count):
        count = max(1, int(count))
        if count != self._line_count:
            self._line_count = count
            self.lineCountChanged.emit()

    def set_range(self, start, end):
        start = int(start)
        end = int(end) if end is not None else 0
        if start != self._range_start or end != self._range_end:
            self._range_start = start
            self._range_end = end
            self.rangeChanged.emit()

    def set_theme_button_text(self, text):
        if text != self._theme_button_text:
            self._theme_button_text = text
            self.buttonsChanged.emit()

    def set_language_button_text(self, text):
        if text != self._language_button_text:
            self._language_button_text = text
            self.buttonsChanged.emit()

    def set_highlight_colors(self, highlight_color, current_color):
        self._highlight_color = highlight_color
        self._current_color = current_color
        if self._highlighter is not None:
            self._highlighter.set_colors(highlight_color, current_color)

    def apply_highlights(self, ranges, current):
        """Apply python-index ranges to the editor; return current start in UTF-16."""
        astral = self._astral_positions()
        utf_ranges = [
            (to_utf16_index(start, astral), to_utf16_index(end, astral))
            for start, end in ranges
        ]
        utf_current = ()
        if current and len(current) == 2:
            utf_current = (
                to_utf16_index(current[0], astral),
                to_utf16_index(current[1], astral),
            )
        self._highlight_ranges = utf_ranges
        self._current_highlight = utf_current
        if self._highlighter is not None:
            self._highlighter.set_ranges(utf_ranges, utf_current)
        return utf_current[0] if utf_current else -1

    def clear_highlights(self):
        self.set_match_info({})
        if not self._highlight_ranges and not self._current_highlight:
            return
        self._highlight_ranges = []
        self._current_highlight = []
        if self._highlighter is not None:
            self._highlighter.set_ranges([], ())

    def select_line_range(self, start_line, end_line):
        start_char, end_char = self._line_range_utf16(start_line, end_line)
        self.selectPositionsRequested.emit(start_char, end_char)

    def clear_selection(self):
        self.clearSelectionRequested.emit()

    def scroll_to_position(self, utf16_position):
        self.scrollToPositionRequested.emit(int(utf16_position))

    def scroll_to_line(self, line):
        position = self._line_start_utf16(line)
        self.scrollToPositionRequested.emit(position)

    # ------------------------------------------------------------------
    # Position helpers
    # ------------------------------------------------------------------
    def _astral_positions(self):
        if self._astral_cache is None:
            self._astral_cache = astral_positions(self._source_text)
        return self._astral_cache

    def _line_starts(self):
        if self._line_starts_cache is None:
            starts = [0]
            offset = -1
            while True:
                offset = self._source_text.find("\n", offset + 1)
                if offset == -1:
                    break
                starts.append(offset + 1)
            self._line_starts_cache = starts
        return self._line_starts_cache

    def _line_start_utf16(self, line):
        starts = self._line_starts()
        line = max(1, min(int(line), len(starts)))
        return to_utf16_index(starts[line - 1], self._astral_positions())

    def _line_range_utf16(self, start_line, end_line):
        starts = self._line_starts()
        total = len(starts)
        start_line = max(1, min(int(start_line), total))
        end_line = max(start_line, min(int(end_line), total))
        start_py = starts[start_line - 1]
        line_start = starts[end_line - 1]
        line_text = self._source_text[line_start:].split("\n", 1)[0]
        end_py = line_start + len(line_text)
        astral = self._astral_positions()
        return to_utf16_index(start_py, astral), to_utf16_index(end_py, astral)
