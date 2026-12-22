import QtQuick
import QtQuick.Controls
import QtQuick.Controls.impl

Rectangle {
    id: row
    property var pal
    property var vb
    property var panel
    readonly property int rowIndex: index
    readonly property bool isGroup: model.kind === "group"
    readonly property bool showEntry: panel.match.word === model.word && !(isGroup && model.expanded)
    readonly property bool hasContext: showEntry && !!panel.match.total
    readonly property int arrowWidth: vb.grouped ? pal.iconSize + 4 : 0
    readonly property int actionWidth: pal.toolSize
    readonly property int speakerWidth: pal.toolSize
    readonly property int lineHeight: showEntry ? Math.max(pal.rowHeight, pal.fontEntry * 1.65) : pal.rowHeight
    readonly property int wordWidth: Math.round((width - arrowWidth - speakerWidth - actionWidth) * 0.52)
    readonly property string hoverCell: rowMouse.containsMouse ? cellAt(rowMouse.mouseX) : ""
    readonly property string summary: showEntry ? (panel.match.summary || "") : ""

    objectName: "vocabularyRow"
    width: ListView.view ? ListView.view.width - pal.scrollBarWidth - 3 : 100
    height: lineHeight + (showEntry ? details.implicitHeight + pal.editorPad : 0) + 1
    color: model.selected ? pal.selection : (rowMouse.containsMouse ? pal.hover : "transparent")

    function cellAt(x) {
        if (x < arrowWidth && isGroup) return "arrow"
        if (x < arrowWidth + wordWidth) return "word"
        if (x >= width - actionWidth) return "action"
        if (x >= width - actionWidth - speakerWidth) return "speaker"
        return "translation"
    }

    Row {
        id: line
        width: parent.width
        height: row.lineHeight
        Item {
            width: row.arrowWidth
            height: parent.height
            IconImage {
                visible: row.isGroup
                anchors.centerIn: parent
                source: model.expanded ? "assets/down.svg" : "assets/right.svg"
                sourceSize: Qt.size(row.pal.iconSize, row.pal.iconSize)
                color: row.pal.accent
            }
            Text {
                visible: !row.isGroup && !!model.groupLemma
                anchors.centerIn: parent
                text: model.lastChild ? "└" : "├"
                color: row.pal.muted
                font.pixelSize: row.pal.fontSmall
            }
        }

        Item {
            width: row.wordWidth
            height: parent.height
            Text {
                id: wordLabel
                x: 4
                width: Math.max(0, Math.min(implicitWidth, parent.width - countLabel.width - 14))
                anchors.verticalCenter: parent.verticalCenter
                text: row.isGroup ? model.word + " (" + model.members + ")" : model.word
                textFormat: Text.PlainText
                color: row.showEntry || row.hoverCell === "word" ? row.pal.accent : row.pal.text
                font.pixelSize: row.showEntry ? row.pal.fontEntry : row.pal.fontWord
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: Math.min(font.pixelSize, row.pal.fontBase)
                font.weight: row.showEntry ? Font.Bold : Font.Medium
                elide: Text.ElideRight
            }
            Text {
                id: countLabel
                anchors.left: wordLabel.right
                anchors.leftMargin: row.pal.panelSpacing
                anchors.verticalCenter: parent.verticalCenter
                text: "×" + model.count
                color: row.pal.muted
                font.pixelSize: row.pal.fontSmall
            }
        }

        Text {
            id: translationLabel
            width: row.width - row.arrowWidth - row.wordWidth - row.speakerWidth - row.actionWidth
            height: parent.height
            horizontalAlignment: Text.AlignRight
            verticalAlignment: Text.AlignVCenter
            rightPadding: row.pal.inputPadX
            text: model.translation
            textFormat: Text.PlainText
            color: !model.translated ? row.pal.untranslated
                   : row.hoverCell === "translation" ? row.pal.accent
                   : row.showEntry ? row.pal.text : row.pal.muted
            font.pixelSize: row.pal.fontWord + (row.showEntry ? 2 : -1)
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: Math.min(font.pixelSize, row.pal.fontBase)
            font.weight: row.showEntry ? Font.DemiBold : Font.Normal
            font.underline: model.translated === true && row.hoverCell === "translation"
            elide: Text.ElideRight
        }

        Item {
            width: row.speakerWidth
            height: parent.height
            IconImage {
                anchors.centerIn: parent
                source: "assets/sound.svg"
                color: row.hoverCell === "speaker" ? row.pal.accent : row.pal.muted
                sourceSize: Qt.size(row.pal.iconSize, row.pal.iconSize)
            }
        }
        Rectangle {
            width: row.actionWidth
            height: row.actionWidth
            anchors.verticalCenter: parent.verticalCenter
            radius: row.pal.radius
            color: row.hoverCell === "action" ? row.pal.accent : "transparent"
            IconImage {
                anchors.centerIn: parent
                source: row.vb.currentTab === "all" ? "assets/check.svg" : "assets/undo.svg"
                color: row.hoverCell === "action" ? row.pal.onAccent : row.pal.muted
                sourceSize: Qt.size(row.pal.iconSize, row.pal.iconSize)
            }
        }
    }

    Column {
        id: details
        visible: row.showEntry
        anchors.top: line.bottom
        anchors.left: parent.left
        anchors.leftMargin: row.arrowWidth + 4
        anchors.right: parent.right
        anchors.rightMargin: row.pal.inputPadX
        spacing: row.pal.inputPadY

        Text {
            width: parent.width
            visible: text.length > 0 && text !== model.translation
            text: row.summary
            textFormat: Text.PlainText
            color: row.pal.muted
            font.pixelSize: row.pal.fontWord - 1
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
        Item {
            width: parent.width
            visible: row.hasContext
            implicitHeight: quote.implicitHeight
            Rectangle {
                height: parent.height
                width: 2
                color: row.pal.accent
            }
            Text {
                id: quote
                objectName: "contextQuote"
                anchors.left: parent.left
                anchors.leftMargin: row.pal.editorPad
                anchors.right: parent.right
                text: row.hasContext ? row.panel.match.before + "<b><font color='" + row.pal.accent + "'>"
                      + row.panel.match.hit + "</font></b>" + row.panel.match.after : ""
                textFormat: Text.StyledText
                color: row.pal.text
                font.family: row.pal.readerFont
                font.italic: true
                font.pixelSize: row.pal.fontWord + 1
                wrapMode: Text.Wrap
                lineHeight: 1.22
                maximumLineCount: 5
                elide: Text.ElideRight
            }
        }
    }

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: row.pal.border
    }

    MouseArea {
        id: rowMouse
        anchors.fill: line
        hoverEnabled: true
        preventStealing: true
        property string pressedCell: ""
        property bool dragging: false
        property bool modifiedClick: false
        property real pressX: 0
        property real pressY: 0
        cursorShape: row.hoverCell === "translation" && !model.translated
                     ? Qt.ArrowCursor : Qt.PointingHandCursor
        ToolTip.text: {
            if (row.hoverCell === "action") return model.action
            if (row.hoverCell === "speaker") return row.panel.texts["Speaker: {word}"].replace("{word}", model.word)
            if (row.hoverCell === "word" && wordLabel.truncated) return wordLabel.text
            if (row.hoverCell === "translation" && translationLabel.truncated) return translationLabel.text
            return ""
        }
        ToolTip.visible: containsMouse && ToolTip.text.length > 0 && !pressed
        ToolTip.delay: 450

        onPressed: function(mouse) {
            row.ListView.view.forceActiveFocus()
            pressedCell = row.cellAt(mouse.x)
            pressX = mouse.x
            pressY = mouse.y
            dragging = false
            modifiedClick = (mouse.modifiers & (Qt.ControlModifier | Qt.ShiftModifier)) !== 0
            if (pressedCell === "word" || pressedCell === "translation")
                row.vb.pressRow(row.rowIndex, pressedCell,
                                (mouse.modifiers & Qt.ControlModifier) !== 0,
                                (mouse.modifiers & Qt.ShiftModifier) !== 0)
        }

        onPositionChanged: function(mouse) {
            if (!pressed || (pressedCell !== "word" && pressedCell !== "translation")) return
            if (!dragging && Math.abs(mouse.x - pressX) + Math.abs(mouse.y - pressY) > 4) {
                dragging = true
                row.ListView.view.dragAnchor = row.rowIndex
            }
            if (dragging) {
                var view = row.ListView.view
                var point = mapToItem(view, mouse.x, mouse.y)
                var target = view.indexAt(point.x, point.y + view.contentY)
                if (target >= 0) row.vb.dragRows(view.dragAnchor, target)
            }
        }

        onReleased: function(mouse) {
            if (dragging || !containsMouse || pressedCell !== row.cellAt(mouse.x)) return
            if (pressedCell === "arrow") row.vb.toggleGroup(row.rowIndex)
            else if (pressedCell === "speaker") row.vb.speakRow(row.rowIndex)
            else if (pressedCell === "action") row.vb.clickAction(row.rowIndex)
            else if (!modifiedClick && pressedCell === "translation") row.vb.clickTranslation(row.rowIndex)
            else if (!modifiedClick) {
                row.vb.clickWord(row.rowIndex)
                row.panel.revealRow(row.rowIndex)
            }
        }
    }
}
