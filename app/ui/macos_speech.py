"""Use the native macOS speech synthesizer through Qt's event loop."""
from PySide6.QtCore import QLocale, QObject, Slot
from PySide6.QtTextToSpeech import QTextToSpeech


class MacSpeech(QObject):
    def __init__(self, translator, parent=None):
        super().__init__(parent)
        self.translator = translator
        self.engine = None

    @Slot(str)
    def speak(self, text):
        text = " ".join(text.split())
        if not text:
            return
        if self.engine is None:
            self.engine = QTextToSpeech("darwin", self)
        target = QLocale(self.translator.source_language)
        engine = self.engine
        engine.stop()
        if engine.locale().language() != target.language():
            locales = engine.availableLocales()
            preferred = next(
                (loc for loc in locales if loc.language() == target.language()), None
            )
            if preferred is None:
                return
            engine.setLocale(target if target in locales else preferred)
        engine.say(text)
