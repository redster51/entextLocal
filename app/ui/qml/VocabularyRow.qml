import QtQuick

Rectangle {
    id: row
    property var pal
    property var vb
    property var panel: null
    property int rowIndex: index
    readonly property bool hovered: panel !== null && panel.hoveredIndex === rowIndex
    readonly property string hoverCell: hovered && panel !== null ? panel.hoveredCell : ""
    readonly property int speakerWidth: panel ? panel.speakerCol(width) : 40
    readonly property int countWidth: panel ? panel.countCol(width) : 95
    readonly property int actionWidth: panel ? panel.actionCol(width) : 125
    readonly property int wordColumnWidth: panel ? panel.wordCol(width) : 120
    readonly property int translationWidth: Math.max(20, width - speakerWidth - countWidth - actionWidth - wordColumnWidth)

    width: ListView.view ? ListView.view.width : 100
    height: pal.rowHeight
    color: model.selected === true ? pal.selection
         : (hovered ? pal.hover
         : (index % 2 === 1 ? pal.zebra : pal.row))

    function cellAt(x) {
        if (x < speakerWidth) return "speaker"
        if (x < speakerWidth + wordColumnWidth) return "word"
        if (x < speakerWidth + wordColumnWidth + countWidth) return "count"
        if (x < width - actionWidth) return "translation"
        return "action"
    }

    Row {
        anchors.fill: parent
        spacing: 0

        Item {
            width: row.speakerWidth
            height: parent.height
            Image {
                anchors.centerIn: parent
                width: Math.min(row.pal.iconSize, row.speakerWidth - 4)
                height: Math.min(row.pal.iconSize, row.speakerWidth - 4)
                source: row.pal.speakerIcon
                smooth: true
            }
        }

        Text {
            width: row.wordColumnWidth
            height: parent.height
            verticalAlignment: Text.AlignVCenter
            leftPadding: row.pal.inputPadX
            rightPadding: row.pal.inputPadX
            text: model.word
            color: row.pal.text
            font.pixelSize: row.pal.fontBase
            elide: Text.ElideRight
        }

        Text {
            width: row.countWidth
            height: parent.height
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: Text.AlignHCenter
            text: model.count
            color: row.pal.text
            font.pixelSize: row.pal.fontBase
        }

        Text {
            width: row.translationWidth
            height: parent.height
            verticalAlignment: Text.AlignVCenter
            leftPadding: row.pal.inputPadX
            rightPadding: row.pal.inputPadX
            text: model.translation
            color: model.translated === true
                 ? (row.hovered && row.hoverCell === "translation" ? row.pal.accent : row.pal.text)
                 : row.pal.untranslated
            font.pixelSize: row.pal.fontBase
            font.underline: model.translated === true && row.hovered && row.hoverCell === "translation"
            elide: Text.ElideRight
        }

        Text {
            width: row.actionWidth
            height: parent.height
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: Text.AlignHCenter
            text: model.action
            color: row.pal.accent
            font.pixelSize: row.pal.fontBase
        }
    }

    MouseArea {
        id: rowMouse
        anchors.fill: parent
        hoverEnabled: true
        property string pressedCell: ""
        property bool dragging: false
        property bool modifiedClick: false
        property real pressX: 0
        property real pressY: 0

        cursorShape: {
            var cell = row.cellAt(mouseX)
            if (cell === "speaker" || cell === "action") return Qt.PointingHandCursor
            if (cell === "translation" && model.translated === true) return Qt.PointingHandCursor
            return Qt.ArrowCursor
        }

        onEntered: {
            if (row.panel) {
                row.panel.hoveredIndex = row.rowIndex
                row.panel.hoveredCell = row.cellAt(mouseX)
            }
        }
        onPositionChanged: function(mouse) {
            if (row.panel) {
                row.panel.hoveredIndex = row.rowIndex
                row.panel.hoveredCell = row.cellAt(mouse.x)
            }
            if (pressed && pressedCell !== "speaker" && pressedCell !== "action") {
                if (!dragging
                    && Math.abs(mouse.x - pressX) + Math.abs(mouse.y - pressY) > 4) {
                    dragging = true
                    row.ListView.view.dragAnchor = row.rowIndex
                }
                if (dragging) {
                    var view = row.ListView.view
                    var point = mapToItem(view, mouse.x, mouse.y)
                    // indexAt() expects content coordinates, not viewport coordinates.
                    var target = view.indexAt(point.x, point.y + view.contentY)
                    if (target >= 0) {
                        row.vb.dragRows(view.dragAnchor, target)
                    }
                }
            }
        }
        onPressed: function(mouse) {
            row.ListView.view.forceActiveFocus()
            var cell = row.cellAt(mouse.x)
            pressedCell = cell
            pressX = mouse.x
            pressY = mouse.y
            dragging = false
            modifiedClick = (mouse.modifiers & (Qt.ControlModifier | Qt.ShiftModifier)) !== 0
            if (cell === "speaker") {
                row.vb.speakRow(row.rowIndex)
            } else if (cell === "action") {
                row.vb.clickAction(row.rowIndex)
            } else {
                row.vb.pressRow(row.rowIndex, cell,
                                (mouse.modifiers & Qt.ControlModifier) !== 0,
                                (mouse.modifiers & Qt.ShiftModifier) !== 0)
            }
        }
        onReleased: function(mouse) {
            var wasDragging = dragging
            pressedCell = ""
            dragging = false
            if (wasDragging) return
            var cell = row.cellAt(mouse.x)
            if (cell === "speaker" || cell === "action") return
            if (cell === "translation") {
                if (!modifiedClick) row.vb.clickTranslation(row.rowIndex)
            } else if (!modifiedClick) {
                row.vb.clickWord(row.rowIndex)
            }
        }
        onExited: {
            if (row.panel && row.panel.hoveredIndex === row.rowIndex) {
                row.panel.hoveredIndex = -1
                row.panel.hoveredCell = ""
            }
        }
    }
}