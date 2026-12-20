import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: root
    property var pal: app.palette
    property var texts: app.texts
    property var dlg: dialogs

    modal: false
    focus: true
    visible: dlg.translationVisible
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    width: Math.min(pal.popupWidth * pal.scale, (parent ? parent.width : 800) - pal.contentMargin * 2)
    height: Math.min(pal.popupHeight * pal.scale, (parent ? parent.height : 600) - pal.contentMargin * 2)
    x: Math.round(((parent ? parent.width : 0) - width) / 2)
    y: Math.round(((parent ? parent.height : 0) - height) / 2)

    onVisibleChanged: {
        if (visible) forceActiveFocus()
    }
    onClosed: dlg.translationClosed()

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

        RowLayout {
            Layout.fillWidth: true
            spacing: pal.panelSpacing

            Text {
                Layout.fillWidth: true
                text: root.dlg.translationTitle
                color: root.pal.text
                font.pixelSize: root.pal.fontHeading
                font.bold: true
                elide: Text.ElideRight
            }

            AppButton {
                text: root.texts["Copy"]
                onClicked: root.dlg.copyTranslation()
            }
            AppButton {
                text: root.texts["Close"]
                onClicked: root.dlg.closeTranslation()
            }
        }

        ScrollView {
            id: translationScroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            TextArea {
                width: translationScroll.availableWidth
                readOnly: true
                wrapMode: TextEdit.Wrap
                text: root.dlg.translationText
                color: root.pal.text
                selectionColor: root.pal.accent_soft2
                selectedTextColor: root.pal.text
                font.pixelSize: root.pal.fontDialog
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
    }
}