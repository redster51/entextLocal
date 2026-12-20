import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: root
    property var pal: app.palette
    property var texts: app.texts
    property var dlg: dialogs

    modal: true
    focus: true
    visible: dlg.infoVisible
    closePolicy: Popup.CloseOnEscape
    width: Math.min(pal.infoWidth * pal.scale, (parent ? parent.width : 800) - pal.contentMargin * 2)
    height: Math.min(pal.infoHeight * pal.scale, (parent ? parent.height : 600) - pal.contentMargin * 2)
    x: Math.round(((parent ? parent.width : 0) - width) / 2)
    y: Math.round(((parent ? parent.height : 0) - height) / 2)

    onVisibleChanged: {
        if (visible) forceActiveFocus()
    }
    onClosed: dlg.infoClosed()

    background: Rectangle {
        color: pal.card
        border.color: pal.border
        border.width: 1
        radius: pal.radius
    }

    contentItem: ColumnLayout {
        anchors.fill: parent
        anchors.margins: pal.dialogPad
        spacing: pal.panelSpacing

        Text {
            Layout.fillWidth: true
            text: root.dlg.infoTitle
            color: root.pal.text
            font.pixelSize: root.pal.fontHeading
            font.bold: true
        }

        ScrollView {
            id: infoScroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            TextArea {
                width: infoScroll.availableWidth
                readOnly: true
                wrapMode: TextEdit.Wrap
                text: root.dlg.infoText
                color: root.pal.text
                selectionColor: root.pal.accent_soft2
                selectedTextColor: root.pal.text
                font.pixelSize: root.pal.fontBase
                padding: root.pal.editorPad
                background: Rectangle {
                    color: root.pal.input
                    border.color: root.pal.border
                    border.width: 1
                    radius: root.pal.radius
                }
            }

            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        }

        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            AppButton {
                text: root.texts["Close"]
                onClicked: root.dlg.closeInfo()
            }
        }
    }
}