from PySide6.QtCore import QTimer

WARM_BATCH_SIZE = 300


class StartupController:
    def __init__(self, state, service, window, source, vocabulary,
                 source_controller, presenter, dictionary, appearance, dialogs):
        self.state = state
        self.service = service
        self.window = window
        self.source = source
        self.vocabulary = vocabulary
        self.source_controller = source_controller
        self.presenter = presenter
        self.dictionary = dictionary
        self.appearance = appearance
        self.dialogs = dialogs
        self._warm_queue = []

    def initial_setup(self):
        self.appearance.initial_setup()
        self.vocabulary.set_current_tab(self.state.current_tab)
        self.source.set_status_text(
            self.state.tr("Open a document or paste text to begin.")
        )

    def start(self):
        self.state.startup_pending = True
        QTimer.singleShot(0, self._begin_restore)

    def _begin_restore(self):
        self.dialogs.set_busy(True, self.state.tr("Restoring session…"))
        QTimer.singleShot(0, self._restore_session)

    def _restore_session(self):
        self._restore_state()
        self.dialogs.set_busy(True, self.state.tr("Preparing dictionary"))
        self._warm_queue = list(self.service.counts)
        QTimer.singleShot(0, self._warm_translations)

    def _restore_state(self):
        self.window.apply_geometry(self.service.state["geometry"])
        text = self.service.state["text"]
        self.source_controller.set_source_text(text)
        self.source_controller.restore_range_selection(text)

    def _warm_translations(self):
        if not self._warm_queue:
            QTimer.singleShot(0, self._finish)
            return
        chunk = self._warm_queue[:WARM_BATCH_SIZE]
        del self._warm_queue[:WARM_BATCH_SIZE]
        self.service.warm_translations(chunk)
        QTimer.singleShot(0, self._warm_translations)

    def _finish(self):
        self.presenter.refresh()
        self.state.startup_pending = False
        self.dialogs.set_busy(False)
        QTimer.singleShot(100, self.dictionary.show_startup_warning)