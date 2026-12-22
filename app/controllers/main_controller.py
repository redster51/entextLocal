import sys

from PySide6.QtCore import QObject

from .app_state import AppState
from .appearance_controller import AppearanceController
from .csv_controller import CsvController
from .dictionary_controller import DictionaryController
from .document_controller import DocumentController
from .occurrence_controller import OccurrenceController
from .prompts import PromptHandler
from .session_controller import SessionController
from .source_controller import SourceController
from .startup_controller import StartupController
from .vocabulary_controller import VocabularyController
from .vocabulary_presenter import VocabularyPresenter


class MainController(QObject):
    def __init__(self, window, service, parent=None):
        super().__init__(parent)
        self.window = window
        self.service = service
        self.source = window.source
        self.vocabulary = window.vocabulary
        self.dialogs = window.dialogs
        self.state = AppState(service.state)

        self.prompts = PromptHandler(self.dialogs, self.state)
        self.presenter = VocabularyPresenter(
            self.state, self.service, self.source, self.vocabulary
        )
        self.source_controller = SourceController(
            self.state, self.service, self.source, self.presenter
        )
        self.dictionary = DictionaryController(
            self.state, self.service, self.source, self.prompts,
            self.presenter.refresh,
        )
        self.appearance = AppearanceController(
            self.state, self.window, self.source,
            self.presenter.refresh, self.dictionary.sync_ui,
        )
        self.occurrence = OccurrenceController(self.state, self.source, self.service)
        self.vocabulary_controller = VocabularyController(
            self.state, self.service, self.source, self.vocabulary,
            self.presenter, self.prompts, self.dialogs,
        )
        self.document = DocumentController(
            self.state, self.service, self.source, self.vocabulary,
            self.source_controller, self.presenter, self.prompts, self.dialogs,
        )
        self.csv = CsvController(
            self.state, self.service, self.source, self.prompts,
            self.presenter.refresh,
        )
        self.startup = StartupController(
            self.state, self.service, self.window, self.source,
            self.vocabulary, self.source_controller, self.presenter,
            self.dictionary, self.appearance, self.dialogs,
        )
        self.session = SessionController(
            self.state, self.service, self.window, self.source,
            self.dialogs, self.prompts,
        )

        self._connect_signals()
        self.startup.initial_setup()

    def start(self):
        self.startup.start()

    def _connect_signals(self):
        if sys.platform == "darwin":
            from ..ui.macos_speech import MacSpeech

            self._speech = MacSpeech(self.service.translator, self)
            speak = self._speech.speak
        else:
            from ..core.speech import speak

        self.source.openDocumentRequested.connect(self.document.open_document)
        self.source.openDocumentPathRequested.connect(self.document.open_document_path)
        self.source.newWorkspaceRequested.connect(self.document.new_workspace)
        self.source.themeToggleRequested.connect(self.appearance.toggle_theme)
        self.source.languageToggleRequested.connect(self.appearance.toggle_language)
        self.source.dictionarySelected.connect(self.dictionary.on_dictionary_changed)
        self.source.sourceEdited.connect(self.source_controller.on_source_edited)
        self.source.rescanTextRequested.connect(self.document.rescan_text)
        self.source.infoRequested.connect(self.prompts.show_app_info)
        self.source.rangePreviewRequested.connect(
            self.source_controller.on_range_preview
        )
        self.source.rangeCommitted.connect(self.source_controller.on_range_commit)
        self.source.rangeResetRequested.connect(self.source_controller.on_range_reset)
        self.source.speakTextRequested.connect(speak)
        self.source.lookupRequested.connect(self.lookup_in_text)
        self.source.occurrenceStepRequested.connect(self.occurrence.step)
        self.source.languageToggleRequested.connect(self.source_controller.update_stats)
        self.source.languageToggleRequested.connect(self.occurrence.update_status)

        self.vocabulary.tabSelected.connect(self.vocabulary_controller.switch_tab)
        self.vocabulary.filterEdited.connect(
            self.vocabulary_controller.on_query_changed
        )
        self.vocabulary.clearFilterRequested.connect(
            self.vocabulary_controller.clear_search
        )
        self.vocabulary.sortRequested.connect(self.vocabulary_controller.sort_by)
        self.vocabulary.importRequested.connect(self.csv.load_csv)
        self.vocabulary.exportRequested.connect(self.csv.save_csv)
        self.vocabulary.speakRequested.connect(speak)
        self.vocabulary.wordClicked.connect(self.occurrence.on_word_clicked)
        self.vocabulary.translationClicked.connect(
            self.vocabulary_controller.on_translation_clicked
        )
        self.vocabulary.actionClicked.connect(
            self.vocabulary_controller.on_action_clicked
        )
        self.vocabulary.undoRequested.connect(self.vocabulary_controller.undo_action)
        self.vocabulary.groupActionClicked.connect(
            self.vocabulary_controller.on_group_action_clicked
        )
        self.vocabulary.rowPressed.connect(self.vocabulary_controller.on_row_pressed)
        self.vocabulary.groupPressed.connect(
            self.vocabulary_controller.on_group_row_pressed
        )
        self.vocabulary.rowsDragged.connect(
            self.vocabulary_controller.on_rows_dragged
        )
        self.vocabulary.primaryActionRequested.connect(
            self.vocabulary_controller.toggle_selected
        )
        self.vocabulary.clearSelectionRequested.connect(
            self.vocabulary_controller.clear_selection
        )
        self.vocabulary.removeSelectedRequested.connect(
            self.vocabulary_controller.remove_selected
        )
        self.vocabulary.selectAllRequested.connect(
            self.vocabulary_controller.select_all
        )
        self.vocabulary.groupingRequested.connect(
            self.vocabulary_controller.toggle_grouping
        )

        self.window.escapeRequested.connect(self.vocabulary_controller.on_escape)
        self.window.zoomInRequested.connect(lambda: self.appearance.zoom_by(1))
        self.window.zoomOutRequested.connect(lambda: self.appearance.zoom_by(-1))
        self.window.zoomResetRequested.connect(self.appearance.zoom_reset)
        self.window.zoomWheelRequested.connect(self.appearance.on_zoom_wheel)
        self.window.closeRequested.connect(self.session.on_close)

    def lookup_in_text(self, position):
        match = self.occurrence.word_at(position)
        if not match:
            return
        word, start = match
        if word not in self.service.counts:
            return
        tab = "learned" if word in self.service.learned else "all"
        if self.state.current_tab != tab:
            self.vocabulary_controller.switch_tab(tab)
        index = self.vocabulary.model.reveal_word(word)
        if index < 0 and self.state.query:
            self.vocabulary_controller.on_query_changed("")
            index = self.vocabulary.model.reveal_word(word)
        if index >= 0:
            if self.state.selected:
                self.vocabulary_controller.clear_selection()
            self.occurrence.jump_to_word(word, start=start)
            self.vocabulary.revealRowRequested.emit(index)
