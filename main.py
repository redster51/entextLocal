import sys

from PySide6.QtGui import QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle

from app.config import APP_NAME
from app.controllers.main_controller import MainController
from app.core.services import EnTextService
from app.ui.main_window import MainWindow


def main():
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    service = EnTextService()
    window = MainWindow()
    controller = MainController(window, service)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()