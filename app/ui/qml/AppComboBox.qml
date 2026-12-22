import QtQuick
import QtQuick.Controls

ComboBox {
    id: root
    property var pal: app.palette

    font.pixelSize: pal.fontBase
    implicitHeight: font.pixelSize + pal.inputPadY * 2 + 4
    implicitWidth: 220

    background: Rectangle {
        color: root.hovered ? pal.hover : "transparent"
        border.color: root.visualFocus ? pal.accent : "transparent"
        border.width: 1
        radius: pal.radius
    }

    contentItem: Text {
        text: root.displayText
        color: pal.muted
        font.pixelSize: pal.fontBase
        horizontalAlignment: Text.AlignRight
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        leftPadding: pal.inputPadX
        rightPadding: pal.inputPadX * 2
    }

    indicator: Text {
        x: root.width - width - pal.inputPadX
        y: (root.height - height) / 2
        text: "▾"
        color: pal.muted
        font.pixelSize: pal.fontSmall
    }

    delegate: ItemDelegate {
        width: root.popup.availableWidth
        contentItem: Text {
            text: modelData
            color: pal.text
            font.pixelSize: pal.fontBase
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
            leftPadding: pal.inputPadX
        }
        background: Rectangle {
            color: parent.highlighted || parent.hovered ? pal.accent_soft : pal.input
        }
    }

    popup: Popup {
        y: root.height + 2
        width: Math.max(root.width, pal.fontBase * 19)
        x: root.width - width
        padding: 1
        background: Rectangle {
            color: pal.input
            border.color: pal.border
            border.width: 1
            radius: pal.radius
        }
        contentItem: ListView {
            clip: true
            implicitHeight: Math.min(contentHeight, 240)
            model: root.popup.visible ? root.delegateModel : null
            currentIndex: root.highlightedIndex
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        }
    }
}
