import QtQuick
import QtQuick.Controls

Button {
    id: root
    property bool isPrimary: false
    property bool isDanger: false
    property bool isActive: false
    property var pal: app.palette

    hoverEnabled: true
    padding: 0
    implicitHeight: contentText.implicitHeight + pal.buttonPadY * 2 + 2
    implicitWidth: contentText.implicitWidth + pal.buttonPadX * 2

    contentItem: Text {
        id: contentText
        text: root.text
        color: {
            if (!root.enabled) return root.pal.muted
            if (root.isPrimary) return root.pal.onAccent
            if (root.isDanger) return root.pal.danger
            if (root.isActive) return root.pal.accent
            return root.pal.text
        }
        font.pixelSize: root.pal.fontBase
        font.bold: root.isPrimary || root.isActive
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        color: {
            if (root.isPrimary) return root.enabled
                ? (root.hovered ? root.pal.accent_hover : root.pal.accent)
                : root.pal.accent_soft2
            if (root.isDanger) return root.enabled
                ? (root.hovered ? root.pal.danger_hover : root.pal.danger_bg)
                : root.pal.heading
            if (root.isActive) return root.enabled ? root.pal.accent_soft : root.pal.heading
            if (!root.enabled) return root.pal.heading
            return root.hovered ? root.pal.accent_soft : root.pal.heading
        }
        border.color: root.isPrimary ? root.pal.accent : root.pal.border
        border.width: 1
        radius: root.pal.radius
    }
}