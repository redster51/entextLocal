import QtQuick
import QtQuick.Controls
import QtQuick.Controls.impl
import QtQuick.Layouts

Rectangle {
    id: bar
    property var pal: app.palette
    property var texts: app.texts
    required property LeftPanel reader
    readonly property bool compact: width < pal.toolSize * 26
    implicitHeight: pal.toolSize + pal.editorPad * 2
    color: pal.card

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: bar.pal.contentMargin
        anchors.rightMargin: bar.pal.contentMargin
        spacing: bar.pal.panelSpacing

        IconImage {
            color: bar.pal.accent
            source: "assets/book.svg"
            sourceSize: Qt.size(bar.pal.fontHeading * 1.5, bar.pal.fontHeading * 1.5)
        }
        Text {
            text: "EnText"
            font.pixelSize: bar.pal.fontHeading + 3
            font.bold: true
            font.letterSpacing: -0.75
            color: bar.pal.text
        }
        Rectangle {
            Layout.leftMargin: bar.pal.editorPad
            Layout.rightMargin: bar.pal.panelSpacing
            implicitHeight: bar.pal.fontHeading * 1.4
            implicitWidth: 1
            color: bar.pal.border
        }
        ToolAction {
            id: documentMenuButton
            objectName: "documentMenuButton"
            glyph: "folder"
            text: bar.texts["Text"] + "  ▾"
            onClicked: documentMenu.open()
            Menu {
                id: documentMenu
                y: parent.height + 3
                width: bar.pal.fontBase * 16
                font.pixelSize: bar.pal.fontBase
                MenuItem { text: bar.texts["Open document"]; onTriggered: source.openDocument() }
                MenuItem { text: bar.texts["New workspace"]; onTriggered: source.newWorkspace() }
                MenuSeparator {}
                MenuItem { text: bar.texts["Import table"]; onTriggered: vocabulary.importTable() }
                MenuItem { text: bar.texts["Export table"]; onTriggered: vocabulary.exportTable() }
            }
        }
        ToolAction {
            objectName: "editButton"
            glyph: bar.reader.editMode ? "check" : "edit"
            text: bar.compact ? "" : hint
            hint: bar.texts[bar.reader.editMode ? "Done" : "Edit"]
            active: bar.reader.editMode
            onClicked: bar.reader.toggleEdit()
        }
        Item { Layout.fillWidth: true }
        AppComboBox {
            id: dictionaryCombo
            objectName: "dictionaryCombo"
            Layout.preferredWidth: Math.min(bar.width * 0.27, bar.pal.fontBase * 17)
            model: source.dictionaryLabels
            enabled: source.dictionaryLabels.length > 0
            Accessible.name: bar.texts["Translation dictionary"]
            onActivated: function(index) { source.selectDictionary(index) }
            Connections {
                target: source
                function onDictionaryChanged() {
                    dictionaryCombo.currentIndex = source.dictionaryIndex
                }
            }
        }
        ToolAction {
            objectName: "languageButton"
            text: source.languageButtonText
            hint: bar.texts["Interface language"] + " · " + text
            onClicked: source.toggleLanguage()
        }
        Rectangle {
            implicitHeight: bar.pal.fontHeading * 1.4
            implicitWidth: 1
            color: bar.pal.border
        }
        ToolAction {
            text: "Aa"
            bookFont: true
            typeSize: bar.pal.fontHeading + 2
            hint: bar.texts["Zoom {percent}%"].replace("{percent}", Math.round(bar.pal.scale * 100))
            onClicked: zoomPopup.open()
            Popup {
                id: zoomPopup
                y: parent.height + 4
                x: parent.width - width
                padding: bar.pal.panelSpacing
                focus: true
                background: Rectangle {
                    color: bar.pal.card
                    border.color: bar.pal.border
                    radius: bar.pal.radius
                }
                contentItem: Row {
                    ToolAction { text: "−"; hint: bar.texts["Zoom out"]; onClicked: app.zoomOut() }
                    ToolAction {
                        text: Math.round(bar.pal.scale * 100) + "%"
                        hint: bar.texts["Reset zoom"]
                        onClicked: app.zoomReset()
                    }
                    ToolAction { text: "+"; hint: bar.texts["Zoom in"]; onClicked: app.zoomIn() }
                }
            }
        }
        ToolAction {
            objectName: "themeButton"
            glyph: bar.pal.dark ? "sun" : "moon"
            hint: source.themeButtonText
            onClicked: source.toggleTheme()
        }
        ToolAction {
            glyph: "info"
            hint: bar.texts["Info"]
            onClicked: source.showInfo()
        }
    }
    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: bar.pal.border
    }
}
