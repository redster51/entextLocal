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
    palette.window: app.palette.card
    palette.windowText: app.palette.text
    palette.base: app.palette.input
    palette.text: app.palette.text
    palette.button: app.palette.card
    palette.buttonText: app.palette.text
    palette.mid: app.palette.border
    palette.highlight: app.palette.selection
    palette.highlightedText: app.palette.text
    palette.toolTipBase: app.palette.card
    palette.toolTipText: app.palette.text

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
        enabled: !dialogs.busy

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            WorkspaceBar {
                Layout.fillWidth: true
                reader: leftPanel
            }

            SplitView {
                id: split
                Layout.fillWidth: true
                Layout.fillHeight: true
                orientation: Qt.Horizontal

                handle: Rectangle {
                    implicitWidth: app.palette.splitHandle
                    color: SplitHandle.pressed || SplitHandle.hovered ? app.palette.accent_soft : app.palette.heading
                    Rectangle {
                        width: 1
                        height: parent.height
                        color: app.palette.border
                    }
                }

                LeftPanel {
                    id: leftPanel
                    objectName: "leftPanel"
                    pal: app.palette
                    texts: app.texts
                    sb: source
                    SplitView.preferredWidth: Math.round(split.width * 0.62)
                    SplitView.minimumWidth: 320
                }

                RightPanel {
                    id: rightPanel
                    objectName: "rightPanel"
                    pal: app.palette
                    texts: app.texts
                    vb: vocabulary
                    SplitView.fillWidth: true
                    SplitView.minimumWidth: Math.max(374, 342 * Math.min(app.palette.scale, 1.25))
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