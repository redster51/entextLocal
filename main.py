import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle

from app.config import APP_NAME, APP_VERSION
from app.controllers.main_controller import MainController
from app.controllers.workers import StartupWorker
from app.core import localization
from app.ui.main_window import MainWindow


def main():
    QQuickStyle.setStyle("Basic")
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.Round
    )
    app = QGuiApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    QQuickWindow.setTextRenderType(
        QQuickWindow.TextRenderType.NativeTextRendering
    )

    window = MainWindow()
    state = {"language": "en"}
    controller = None
    worker = StartupWorker()

    def close_during_startup():
        window.finish_close()

    def apply_window_state(loaded_state):
        state.update(loaded_state)
        language = state["language"]
        window.set_palette(state["theme"], state["scale"])
        window.set_texts(language)
        window.apply_geometry(state["geometry"])
        window.apply_titlebar_color()
        window.dialogs.set_busy(
            True, localization.tr(language, "Loading dictionary…")
        )

    def fail_startup(error):
        window.dialogs.set_busy(False)
        language = state["language"]
        window.dialogs.show_dialog(
            "error",
            localization.tr(language, "Session"),
            localization.tr(
                language, "Failed to load the session:\n{error}", error=error
            ),
            [localization.tr(language, "OK")],
        )
        window.dialogs.dialogResult.connect(lambda _index: window.finish_close())

    def start_controller(service):
        nonlocal controller
        window.closeRequested.disconnect(close_during_startup)
        controller = MainController(window, service)
        controller.start()

    def save_on_quit():
        # The macOS application menu can quit without closing the window first.
        if controller and not controller.state.startup_pending and not window.allowClose:
            controller.session.save_state()

    if sys.platform == "darwin":
        app.aboutToQuit.connect(save_on_quit)

    window.closeRequested.connect(close_during_startup)
    worker.stateLoaded.connect(apply_window_state)
    worker.serviceReady.connect(start_controller)
    worker.failed.connect(fail_startup)

    window.show()
    worker.start()
    exit_code = app.exec()
    worker.wait()
    if sys.platform == "darwin":
        window.dispose()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
