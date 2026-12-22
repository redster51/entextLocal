import os

from PySide6.QtCore import QObject, QTimer, Slot

from .workers import DocumentExtractWorker


class DocumentController(QObject):
    def __init__(self, state, service, source, vocabulary, source_controller,
                 presenter, prompts, dialogs, parent=None):
        super().__init__(parent)
        self.state = state
        self.service = service
        self.source = source
        self.vocabulary = vocabulary
        self.source_controller = source_controller
        self.presenter = presenter
        self.prompts = prompts
        self.dialogs = dialogs
        self._worker = None
        self._pending_path = None

    def _confirm_discard(self):
        tr = self.state.tr
        if not self.service.counts and not self.source.sourceText.strip():
            return True
        return self.prompts.ask_yes_no(
            tr("Replace workspace"),
            tr(
                "Replace the current text and word counts? Your previous session is saved only when the app closes."
            ),
        )

    def new_workspace(self):
        tr = self.state.tr
        if not self._confirm_discard():
            return
        self.service.clear()
        self.state.source_path = ""
        self.state.selected.clear()
        self.state.query = ""
        self.vocabulary.set_filter_text("")
        self.source_controller.set_source_text("")
        self.source_controller.reset_range()
        self.presenter.refresh()
        self.source.set_status_text(tr("New workspace ready."))

    def open_document(self):
        tr = self.state.tr
        if self.dialogs.busy:
            return
        if not self._confirm_discard():
            return
        filters = [
            f"{tr(label)} ({patterns})"
            for label, patterns in self.service.file_types
        ]
        path = self.prompts.ask_file(False, tr("Open document"), filters)
        if path:
            self._start_open_document(path)

    def open_document_path(self, path):
        if self.dialogs.busy or not path:
            return
        if not self._confirm_discard():
            return
        self._start_open_document(path)

    def _start_open_document(self, path):
        tr = self.state.tr
        self._pending_path = path
        name = os.path.basename(path)
        self.dialogs.set_busy(True, tr("Loading {name}...", name=name))
        worker = DocumentExtractWorker(self.service, path, self.state.language, self)
        self._worker = worker
        worker.extracted.connect(self._on_document_extracted)
        worker.failed.connect(self._on_document_failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    @Slot(str)
    def _on_document_extracted(self, text):
        self.dialogs.set_busy(True, self.state.tr("Preparing dictionary"))
        QTimer.singleShot(0, lambda: self._finish_open_document(text))

    @Slot(object)
    def _on_document_failed(self, error):
        tr = self.state.tr
        self._pending_path = None
        self.dialogs.set_busy(False)
        if isinstance(error, (ValueError, OSError)):
            message = str(error)
        else:
            message = tr("The document could not be parsed:\n{error}", error=error)
        self.prompts.show_error(tr("Open document"), message)

    def _finish_open_document(self, text):
        tr = self.state.tr
        path = self._pending_path
        self._pending_path = None
        if path is None:
            self.dialogs.set_busy(False)
            return
        name = os.path.basename(path)
        if not text.strip():
            self.dialogs.set_busy(False)
            self.prompts.show_warning(
                tr("Open document"),
                tr(
                    "No text could be extracted from {name}.\n\nIf this is a scanned PDF, OCR is required first.",
                    name=name,
                ),
            )
            return
        self.service.clear()
        unique_count = self.service.replace_text(text)
        if not unique_count:
            self.dialogs.set_busy(False)
            self.prompts.show_warning(
                tr("Scan document"), tr("No words found in the text.")
            )
            return
        self.state.source_path = path
        self.state.current_tab = "all"
        self.vocabulary.set_current_tab("all")
        self.state.selected.clear()
        self.state.query = ""
        self.vocabulary.set_filter_text("")
        self.source_controller.set_source_text(text)
        self.source_controller.reset_range()
        self.presenter.refresh()
        self.source.set_status_text(tr(
            "Loaded {name}: {unique} unique words, {occurrences} occurrences.",
            name=name, unique=unique_count,
            occurrences=sum(self.service.counts.values()),
        ))
        self.dialogs.set_busy(False)

    def rescan_text(self):
        tr = self.state.tr
        text = self.source.sourceText
        if not text.strip():
            self.prompts.show_info(
                tr("Rescan text"), tr("Paste or open some text first.")
            )
            return
        count = self.service.replace_text(text)
        if not count:
            self.prompts.show_warning(
                tr("Rescan text"), tr("No words found in the text.")
            )
            return
        self.state.selected.clear()
        self.state.source_dirty = False
        self.state.last_click_word = None
        self.source.clear_highlights()
        self.source.set_line_count(self.source_controller.line_count(text))
        self.source_controller.update_stats()
        self.presenter.refresh()
        self.source.set_status_text(tr(
            "Scan complete: {count} unique words.", count=count
        ))
