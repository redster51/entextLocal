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
    visible: dlg.dialogVisible
    closePolicy: Popup.NoAutoClose
    width: Math.min(
        (parent ? parent.width : 800) - pal.contentMargin * 2,
        Math.max(pal.dialogWidth * pal.scale, textColumn.implicitWidth + pal.dialogPad * 2)
    )
    height: Math.min(
        (parent ? parent.height : 600) - pal.contentMargin * 2,
        Math.max(pal.dialogMinHeight, contentColumn.implicitHeight + pal.dialogPad * 2)
    )
    x: Math.round(((parent ? parent.width : 0) - width) / 2)
    y: Math.round(((parent ? parent.height : 0) - height) / 2)

    onVisibleChanged: {
        if (visible) forceActiveFocus()
    }

    background: Rectangle {
        color: pal.card
        border.color: kindBadge.color
        border.width: 1
        radius: pal.radius
    }

    contentItem: ColumnLayout {
        id: contentColumn
        anchors.fill: parent
        anchors.margins: root.pal.dialogPad
        spacing: root.pal.panelSpacing

        RowLayout {
            Layout.fillWidth: true
            spacing: root.pal.panelSpacing

            Rectangle {
                id: kindBadge
                Layout.preferredWidth: root.pal.iconSize * 0.75
                Layout.preferredHeight: root.pal.iconSize * 0.75
                radius: width / 2
                color: {
                    if (root.dlg.dialogKind === "error") return root.pal.danger
                    if (root.dlg.dialogKind === "warning") return root.pal.current
                    if (root.dlg.dialogKind === "question") return root.pal.accent
                    return root.pal.muted
                }
            }

            Text {
                Layout.fillWidth: true
                text: root.dlg.dialogTitle
                color: root.pal.text
                font.pixelSize: root.pal.fontHeading
                font.bold: true
                elide: Text.ElideRight
            }
        }

        ScrollView {
            id: dialogScroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            TextArea {
                id: textColumn
                width: dialogScroll.availableWidth
                readOnly: true
                wrapMode: TextEdit.Wrap
                text: root.dlg.dialogText
                color: root.pal.text
                selectionColor: root.pal.accent_soft2
                selectedTextColor: root.pal.text
                font.pixelSize: root.pal.fontBase
                padding: root.pal.inputPadX
                background: Rectangle {
                    color: root.pal.input
                    border.color: root.pal.border
                    border.width: 1
                    radius: root.pal.radius
                }
                implicitHeight: Math.min(contentHeight + padding * 2, 280 * root.pal.scale)
            }

            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        }

        Flow {
            Layout.fillWidth: true
            spacing: root.pal.panelSpacing
            layoutDirection: Qt.RightToLeft

            Repeater {
                model: root.dlg.dialogButtons
                delegate: AppButton {
                    text: modelData
                    isPrimary: index === 0
                    onClicked: root.dlg.dialogButtonClicked(index)
                }
            }
        }
    }
}