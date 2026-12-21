import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: win
    objectName: "mainWindow"

    visible: false
    width: 1280
    height: 760
    minimumWidth: 960
    minimumHeight: 600
    title: app.windowTitle
    color: app.palette.bg

    onClosing: function(close) {
        if (!app.allowClose) {
            close.accepted = false
            app.windowClosing()
        }
    }

    WheelHandler {
        acceptedModifiers: Qt.ControlModifier
        enabled: !dialogs.busy
        onWheel: function(event) {
            app.zoomWheel(event.angleDelta.y)
        }
    }

    Shortcut { sequences: ["Ctrl+O"]; enabled: !dialogs.busy; onActivated: source.openDocument() }
    Shortcut { sequences: ["Ctrl+S"]; enabled: !dialogs.busy; onActivated: vocabulary.exportTable() }
    Shortcut { sequences: ["Ctrl+N"]; enabled: !dialogs.busy; onActivated: source.newWorkspace() }
    Shortcut { sequences: ["Ctrl+F"]; enabled: !dialogs.busy; onActivated: vocabulary.focusFilter() }
    Shortcut { sequences: ["F5"]; enabled: !dialogs.busy; onActivated: source.rescanText() }
    Shortcut { sequences: ["Esc"]; enabled: !dialogs.busy; onActivated: app.escapePressed() }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; enabled: !dialogs.busy; onActivated: app.zoomIn() }
    Shortcut { sequences: ["Ctrl+-"]; enabled: !dialogs.busy; onActivated: app.zoomOut() }
    Shortcut { sequences: ["Ctrl+0"]; enabled: !dialogs.busy; onActivated: app.zoomReset() }

    Item {
        id: mainRoot
        objectName: "mainRoot"
        anchors.fill: parent
        anchors.margins: app.palette.contentMargin
        enabled: !dialogs.busy

        ColumnLayout {
            anchors.fill: parent
            spacing: app.palette.panelSpacing

            Rectangle {
                Layout.fillWidth: true
                color: app.palette.card
                radius: app.palette.radius
                implicitHeight: headerFlow.implicitHeight + app.palette.editorPad * 2

                Flow {
                    id: headerFlow
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: app.palette.editorPad
                    anchors.rightMargin: app.palette.editorPad
                    spacing: app.palette.panelSpacing

                    AppButton {
                        text: app.texts["Open document"]
                        isPrimary: true
                        onClicked: source.openDocument()
                    }
                    AppButton {
                        text: app.texts["New workspace"]
                        onClicked: source.newWorkspace()
                    }
                    AppComboBox {
                        id: dictionaryCombo
                        width: Math.min(280 * app.palette.scale, mainRoot.width)
                        model: source.dictionaryLabels
                        enabled: source.dictionaryLabels.length > 0
                        onActivated: function(index) { source.selectDictionary(index) }
                    }
                    AppButton {
                        text: source.languageButtonText
                        onClicked: source.toggleLanguage()
                    }
                    AppButton {
                        text: source.themeButtonText
                        onClicked: source.toggleTheme()
                    }

                    Connections {
                        target: source
                        function onDictionaryChanged() {
                            dictionaryCombo.currentIndex = source.dictionaryIndex
                        }
                    }
                }
            }

            SplitView {
                id: split
                Layout.fillWidth: true
                Layout.fillHeight: true
                orientation: Qt.Horizontal

                handle: Rectangle {
                    implicitWidth: app.palette.splitHandle
                    color: SplitHandle.pressed ? app.palette.accent : app.palette.bg
                }

                LeftPanel {
                    id: leftPanel
                    objectName: "leftPanel"
                    pal: app.palette
                    texts: app.texts
                    sb: source
                    SplitView.preferredWidth: 680
                    SplitView.minimumWidth: 320
                }

                RightPanel {
                    id: rightPanel
                    objectName: "rightPanel"
                    pal: app.palette
                    texts: app.texts
                    vb: vocabulary
                    SplitView.fillWidth: true
                    SplitView.minimumWidth: 430
                }
            }
        }
    }

    TranslationPopup {
        id: translationPopup
        parent: win.contentItem
        pal: app.palette
        texts: app.texts
        dlg: dialogs
    }

    InfoDialog {
        id: infoDialog
        parent: win.contentItem
        pal: app.palette
        texts: app.texts
        dlg: dialogs
    }

    MessageDialog {
        id: messageDialog
        parent: win.contentItem
        pal: app.palette
        texts: app.texts
        dlg: dialogs
    }

    FileDialogHost {
        id: fileDialogHost
        dlg: dialogs
    }

    WaitingOverlay {
        id: waitingOverlay
        parent: win.contentItem
        anchors.fill: parent
        z: 1000
        pal: app.palette
        dlg: dialogs
    }
}