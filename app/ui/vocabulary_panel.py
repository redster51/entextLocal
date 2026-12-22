"""Bridge object for the vocabulary panel widget."""
from PySide6.QtCore import Property, QObject, Signal, Slot

from .vocabulary_model import VocabularyModel


class VocabularyPanelBridge(QObject):
    # QML -> controller intents
    tabSelected = Signal(str)
    filterEdited = Signal(str)
    clearFilterRequested = Signal()
    focusFilterRequested = Signal()
    sortRequested = Signal(str)
    importRequested = Signal()
    exportRequested = Signal()
    speakRequested = Signal(str)
    wordClicked = Signal(str)
    translationClicked = Signal(str)
    actionClicked = Signal(str)
    groupActionClicked = Signal("QVariantList")
    rowPressed = Signal(int, str, bool, bool)
    groupPressed = Signal(int, bool, bool)
    rowsDragged = Signal(int, int)
    primaryActionRequested = Signal()
    clearSelectionRequested = Signal()
    removeSelectedRequested = Signal()
    selectAllRequested = Signal()
    groupingRequested = Signal()
    revealRowRequested = Signal(int)
    undoRequested = Signal()
    undoChanged = Signal()

    # controller -> QML notifications
    tabChanged = Signal()
    filterChanged = Signal()
    statsChanged = Signal()
    sortChanged = Signal()
    buttonsChanged = Signal()
    emptyTextChanged = Signal()
    selectionTextChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._model = VocabularyModel(self)
        self._current_tab = "all"
        self._tab_labels = {"all": "", "learned": ""}
        self._filter_text = ""
        self._stats_text = ""
        self._empty_text = ""
        self._selection_text = ""
        self._word_header = ""
        self._count_header = ""
        self._translation_header = ""
        self._action_header = ""
        self._primary_action_text = ""
        self._primary_action_enabled = False
        self._can_clear = False
        self._can_remove = False
        self._grouped = False
        self._undo_word = ""

    # ------------------------------------------------------------------
    # Controller-facing model helpers
    # ------------------------------------------------------------------
    @property
    def model(self):
        return self._model

    def rows_words(self):
        return self._model.rows_words()

    def row_count(self):
        return self._model.rowCount()

    def set_model_rows(self, rows):
        self.set_undo_word("")
        self._model.set_rows(rows)

    def set_undo_word(self, word):
        if self._undo_word != word:
            self._undo_word = word
            self.undoChanged.emit()

    @Property(str, notify=undoChanged)
    def undoWord(self):
        return self._undo_word

    @Slot()
    def undoAction(self):
        self.undoRequested.emit()

    def set_selected_words(self, selected_words):
        self._model.set_selected_words(selected_words)

    # ------------------------------------------------------------------
    # QML-callable slots
    # ------------------------------------------------------------------
    @Slot(str)
    def selectTab(self, tab):
        self.tabSelected.emit(tab)

    @Slot(str)
    def filterTextEdited(self, text):
        self.filterEdited.emit(text)

    @Slot()
    def clearFilter(self):
        self.clearFilterRequested.emit()

    @Slot()
    def focusFilter(self):
        self.focusFilterRequested.emit()

    @Slot()
    def clearSelection(self):
        self.clearSelectionRequested.emit()

    @Slot(str)
    def sortBy(self, column):
        self.sortRequested.emit(column)

    @Slot()
    def importTable(self):
        self.importRequested.emit()

    @Slot()
    def exportTable(self):
        self.exportRequested.emit()

    @Slot(int)
    def speakRow(self, index):
        word = self._model.word_at(index)
        if word:
            self.speakRequested.emit(word)

    @Slot(int, str, bool, bool)
    def pressRow(self, index, cell, ctrl, shift):
        if self._model.is_group(index):
            self.groupPressed.emit(index, ctrl, shift)
            return
        self.rowPressed.emit(index, cell, ctrl, shift)

    def group_words(self, index):
        return self._model.group_words_at(index)

    @Slot(int, int)
    def dragRows(self, start, end):
        self.rowsDragged.emit(start, end)

    @Slot(int)
    def clickWord(self, index):
        word = self._model.word_at(index)
        if word:
            self.wordClicked.emit(word)

    @Slot(int)
    def clickTranslation(self, index):
        word = self._model.word_at(index)
        if word:
            self.translationClicked.emit(word)

    @Slot(int)
    def clickAction(self, index):
        if self._model.is_group(index):
            words = self._model.group_words_at(index)
            if words:
                self.groupActionClicked.emit(words)
            return
        word = self._model.word_at(index)
        if word:
            self.actionClicked.emit(word)

    @Slot(int)
    def toggleGroup(self, index):
        self._model.toggle_group(index)

    @Slot()
    def toggleGrouping(self):
        self.groupingRequested.emit()

    @Slot()
    def primaryAction(self):
        self.primaryActionRequested.emit()

    @Slot()
    def removeSelected(self):
        self.removeSelectedRequested.emit()

    @Slot()
    def selectAllRows(self):
        self.selectAllRequested.emit()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @Property(QObject, constant=True)
    def vocabularyModel(self):
        return self._model

    @Property(str, notify=tabChanged)
    def currentTab(self):
        return self._current_tab

    @Property("QVariantMap", notify=tabChanged)
    def tabLabels(self):
        return self._tab_labels

    @Property(str, notify=filterChanged)
    def filterText(self):
        return self._filter_text

    @Property(str, notify=statsChanged)
    def statsText(self):
        return self._stats_text

    @Property(str, notify=emptyTextChanged)
    def emptyText(self):
        return self._empty_text

    @Property(str, notify=selectionTextChanged)
    def selectionText(self):
        return self._selection_text

    @Property(str, notify=sortChanged)
    def wordHeader(self):
        return self._word_header

    @Property(str, notify=sortChanged)
    def countHeader(self):
        return self._count_header

    @Property(str, notify=sortChanged)
    def translationHeader(self):
        return self._translation_header

    @Property(str, notify=sortChanged)
    def actionHeader(self):
        return self._action_header

    @Property(str, notify=buttonsChanged)
    def primaryActionText(self):
        return self._primary_action_text

    @Property(bool, notify=buttonsChanged)
    def primaryActionEnabled(self):
        return self._primary_action_enabled

    @Property(bool, notify=buttonsChanged)
    def canClearSelection(self):
        return self._can_clear

    @Property(bool, notify=buttonsChanged)
    def canRemoveSelection(self):
        return self._can_remove

    @Property(bool, notify=buttonsChanged)
    def grouped(self):
        return self._grouped

    # ------------------------------------------------------------------
    # Controller-facing setters
    # ------------------------------------------------------------------
    def set_current_tab(self, tab):
        if tab != self._current_tab:
            self._current_tab = tab
            self.tabChanged.emit()

    def set_tab_labels(self, all_label, learned_label):
        self._tab_labels = {"all": all_label, "learned": learned_label}
        self.tabChanged.emit()

    def set_filter_text(self, text):
        if text != self._filter_text:
            self._filter_text = text
            self.filterChanged.emit()

    def set_stats_text(self, text):
        if text != self._stats_text:
            self._stats_text = text
            self.statsChanged.emit()

    def set_empty_text(self, text):
        if text != self._empty_text:
            self._empty_text = text
            self.emptyTextChanged.emit()

    def set_selection_text(self, text):
        if text != self._selection_text:
            self._selection_text = text
            self.selectionTextChanged.emit()

    def set_sort_state(self, word_header, count_header, translation_header, action_header):
        self._word_header = word_header
        self._count_header = count_header
        self._translation_header = translation_header
        self._action_header = action_header
        self.sortChanged.emit()

    def set_action_buttons(self, primary_text, primary_enabled, can_clear, can_remove):
        self._primary_action_text = primary_text
        self._primary_action_enabled = bool(primary_enabled)
        self._can_clear = bool(can_clear)
        self._can_remove = bool(can_remove)
        self.buttonsChanged.emit()

    def set_grouped(self, grouped):
        grouped = bool(grouped)
        if grouped == self._grouped:
            return
        self._grouped = grouped
        self._model.set_grouped(grouped)
        self.buttonsChanged.emit()
