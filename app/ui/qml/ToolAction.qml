import QtQuick
import QtQuick.Controls
import QtQuick.Controls.impl

Button {
    id: control
    property var pal: app.palette
    property string glyph: ""
    property string hint: text
    property bool active: false
    property bool tab: false
    property bool bookFont: false
    property int typeSize: pal.fontBase
    property real maxTextWidth: Infinity
    readonly property color ink: active || hovered ? pal.accent : pal.text

    implicitHeight: pal.toolSize
    implicitWidth: Math.max(pal.toolSize, labelRow.implicitWidth + pal.inputPadX * 2)
    padding: 0
    hoverEnabled: true
    Accessible.name: hint
    ToolTip.visible: hovered && hint.length > 0 && (text === "" || hint !== text || label.truncated)
    ToolTip.text: hint
    ToolTip.delay: 450

    contentItem: Item {
        Row {
            id: labelRow
            anchors.centerIn: parent
            spacing: control.pal.panelSpacing
            IconImage {
                visible: control.glyph !== ""
                source: visible ? "assets/" + control.glyph + ".svg" : ""
                sourceSize: Qt.size(control.pal.iconSize, control.pal.iconSize)
                color: control.ink
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                id: label
                visible: text.length > 0
                width: Math.min(implicitWidth, control.maxTextWidth)
                text: control.text
                color: control.ink
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: Math.min(11, control.typeSize)
                elide: Text.ElideRight
                font.pixelSize: control.typeSize
                font.family: control.bookFont ? control.pal.readerFont : control.font.family
                font.weight: control.tab ? Font.DemiBold : Font.Medium
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    background: Rectangle {
        color: control.down || (control.active && !control.tab) ? control.pal.accent_soft
              : control.hovered ? control.pal.hover : "transparent"
        radius: control.pal.radius
        border.width: control.visualFocus ? 1 : 0
        border.color: control.pal.accent
        Rectangle {
            visible: control.tab && control.active
            anchors.bottom: parent.bottom
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width - control.pal.inputPadX * 2
            height: 2
            color: control.pal.accent
        }
    }
}
