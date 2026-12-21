from PySide6.QtCore import QThread, Signal

from ..core import storage
from ..core.services import EnTextService


class StartupWorker(QThread):
    stateLoaded = Signal(object)
    serviceReady = Signal(object)
    failed = Signal(object)

    def run(self):
        try:
            state = storage.normalize_state(storage.load_state())
            self.stateLoaded.emit(state)
            service = EnTextService(state=state)
            service.preload_lemmatizer()
        except BaseException as error:
            self.failed.emit(error)
            return
        self.serviceReady.emit(service)


class DocumentExtractWorker(QThread):
    extracted = Signal(str)
    failed = Signal(object)

    def __init__(self, service, path, language, parent=None):
        super().__init__(parent)
        self._service = service
        self._path = path
        self._language = language

    def run(self):
        try:
            text = self._service.extract_text(self._path, self._language)
        except BaseException as error:
            self.failed.emit(error)
            return
        self.extracted.emit(text)