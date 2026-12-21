import QtQuick
import QtQuick.Controls
import QtQuick.Controls.impl

Menu {
    id: menu
    property var pal: app.palette
    property var texts: app.texts
    required property Item editor

    popupType: Qt.platform.pluginName !== "wayland" ? Popup.Window : Popup.Item

    MenuItem {
        text: menu.texts["Speak selection"]
        icon.source: menu.pal.speakerIcon
        icon.width: menu.pal.iconSize
        icon.height: menu.pal.iconSize
        enabled: menu.editor.selectedText.length > 0
        onTriggered: source.speakText(menu.editor.selectedText)
    }

    MenuSeparator {}

    UndoAction { editor: menu.editor }
    RedoAction { editor: menu.editor }

    MenuSeparator {}

    CutAction { editor: menu.editor }
    CopyAction { editor: menu.editor }
    PasteAction { editor: menu.editor }
    DeleteAction { editor: menu.editor }

    MenuSeparator {}

    SelectAllAction { editor: menu.editor }
}