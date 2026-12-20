import QtQuick
import QtQuick.Controls

TextField {
    id: root
    property var pal: app.palette

    selectByMouse: true
    color: pal.text
    placeholderTextColor: pal.muted
    font.pixelSize: pal.fontBase
    leftPadding: pal.inputPadX
    rightPadding: pal.inputPadX
    topPadding: pal.inputPadY
    bottomPadding: pal.inputPadY
    implicitHeight: font.pixelSize + pal.inputPadY * 2 + 2

    background: Rectangle {
        color: pal.input
        border.color: root.activeFocus ? pal.accent : pal.border
        border.width: 1
        radius: pal.radius
    }
}