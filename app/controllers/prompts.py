import sys

from PySide6.QtCore import QEventLoop


class PromptHandler:
    def __init__(self, dialogs, state):
        self.dialogs = dialogs
        self.state = state

    def run_dialog(self, kind, title, text, buttons):
        loop = QEventLoop()
        result = {"index": -1}

        def on_result(index):
            result["index"] = index
            if loop.isRunning():
                loop.quit()

        self.dialogs.dialogResult.connect(on_result)
        self.dialogs.show_dialog(kind, title, text, buttons)
        loop.exec()
        self.dialogs.dialogResult.disconnect(on_result)
        return result["index"]

    def show_info(self, title, text):
        self.run_dialog("info", title, text, [self.state.tr("OK")])

    def show_warning(self, title, text):
        self.run_dialog("warning", title, text, [self.state.tr("OK")])

    def show_error(self, title, text):
        self.run_dialog("error", title, text, [self.state.tr("OK")])

    def ask_yes_no(self, title, text):
        return self.run_dialog(
            "question", title, text, [self.state.tr("Yes"), self.state.tr("No")]
        ) == 0

    def ask_file(self, save, title, filters, suffix="", initial_file=""):
        loop = QEventLoop()
        result = {"path": ""}

        def on_finished(accepted, path):
            result["path"] = path if accepted else ""
            if loop.isRunning():
                loop.quit()

        self.dialogs.fileDialogFinished.connect(on_finished)
        self.dialogs.show_file_dialog(save, title, filters, suffix, initial_file)
        loop.exec()
        self.dialogs.fileDialogFinished.disconnect(on_finished)
        return result["path"]

    def show_app_info(self):
        tr = self.state.tr
        sections = (
            (
                "About EnText (https://github.com/valadyan/entextLocal)",
                "EnText creates a frequency-sorted vocabulary from documents or pasted text. You can edit the source, track learned words, view translations, and import or export CSV tables.",
            ),
            (
                "How to use",
                "1. Open a document or paste text into the source editor.\n2. Press Rescan text or F5 after editing.\n3. Click a word to find its occurrences; click a translation for the full entry.\n4. Select words to mark them learned, return them to the learning list, or remove them.",
            ),
            (
                "Shortcuts",
                "Ctrl+O — open document\nCtrl+S — export CSV\nCtrl+N — new workspace\nCtrl+F — filter words\nF5 — rescan text\nCtrl+A — select all visible words\nDelete — remove selected words\nEscape — clear filter or selection\nCtrl + / - / 0 — zoom in, out, or reset",
            ),
        )
        content = "\n\n".join(
            f"{tr(heading)}\n{tr(body)}" for heading, body in sections
        )
        if sys.platform == "darwin":
            content = content.replace("Ctrl+", "⌘").replace("Ctrl ", "⌘ ")
        self.dialogs.show_info(tr("Info"), content)
