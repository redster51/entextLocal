import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property var pal: app.palette
    property var dlg: dialogs

    visible: dlg.busy
    color: pal.overlay

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.AllButtons
        hoverEnabled: true
        onWheel: function(wheel) { wheel.accepted = true }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.max(260 * pal.scale, messageText.implicitWidth + pal.dialogPad * 4)
        height: 80 * pal.scale
        color: pal.card
        border.color: pal.border
        border.width: 1
        radius: pal.radius

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: pal.dialogPad
            spacing: pal.panelSpacing

            Text {
                id: messageText
                Layout.fillWidth: true
                text: root.dlg.busyMessage
                color: root.pal.text
                font.pixelSize: root.pal.fontDialog
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
            }

            BusyIndicator {
                Layout.alignment: Qt.AlignHCenter
                running: root.visible
                implicitWidth: 30 * root.pal.scale
                implicitHeight: 30 * root.pal.scale
            }
        }
    }
}