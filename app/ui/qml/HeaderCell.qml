import QtQuick

Item {
    id: root
    property var pal: app.palette
    property string text: ""
    property bool sortable: true

    signal clicked()

    Rectangle {
        anchors.fill: parent
        color: root.sortable && mouse.containsMouse ? root.pal.accent_soft : "transparent"
    }

    Text {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: root.pal.inputPadX
        anchors.rightMargin: root.pal.inputPadX
        anchors.verticalCenter: parent.verticalCenter
        text: root.text
        color: root.sortable && mouse.containsMouse ? root.pal.accent : root.pal.muted
        font.pixelSize: root.pal.fontSmall
        font.bold: true
        elide: Text.ElideRight
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: root.sortable
        enabled: root.sortable
        cursorShape: root.sortable ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.clicked()
    }
}