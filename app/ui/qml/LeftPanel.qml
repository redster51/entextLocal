import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property var pal: app.palette
    property var texts: app.texts
    property var sb: source
    property bool dropActive: false
    property bool editMode: false
    readonly property int inset: Math.max(25, Math.round(width * 0.065))
    readonly property var match: sb.matchInfo
    readonly property bool navigating: !!match.total && match.status === sb.statusText
    color: pal.card
    clip: true

    function toggleEdit() {
        editMode = !editMode
        if (editMode) sourceEditor.forceActiveFocus()
        else root.forceActiveFocus()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Text {
            visible: root.sb.documentTitle.length > 0
            Layout.fillWidth: true
            Layout.topMargin: root.pal.contentMargin * 2
            Layout.bottomMargin: root.pal.contentMargin
            Layout.leftMargin: root.inset
            Layout.rightMargin: root.inset
            text: root.sb.documentTitle
            textFormat: Text.PlainText
            color: root.pal.text
            font.pixelSize: root.pal.fontTitle
            font.bold: true
            font.letterSpacing: -1
            elide: Text.ElideMiddle
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.topMargin: root.pal.panelSpacing
            Layout.bottomMargin: root.pal.editorPad

            LineRangeSlider {
                id: rangeSlider
                objectName: "rangeSlider"
                visible: root.sb.lineCount > 1 || root.sb.rangeEnd > 0 || root.sb.rangeStart > 1
                anchors.left: parent.left
                anchors.leftMargin: Math.round((root.inset - width) / 2)
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                width: root.pal.rangeWidth
                src: root.sb
            }

            ScrollView {
                id: sourceScroll
                anchors.fill: parent
                anchors.leftMargin: root.inset
                anchors.rightMargin: root.pal.rangeGap
                clip: true
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ScrollBar.vertical: ScrollBar {
                    id: sourceScrollBar
                    parent: sourceScroll
                    x: sourceScroll.width - width
                    height: sourceScroll.availableHeight
                    policy: ScrollBar.AsNeeded
                    contentItem: Rectangle {
                        implicitWidth: root.pal.scrollBarWidth
                        implicitHeight: 40
                        visible: sourceScrollBar.size < 1
                        radius: width / 2
                        color: sourceScrollBar.pressed ? root.pal.muted : root.pal.scroll
                    }
                }

                TextArea {
                    id: sourceEditor
                    objectName: "sourceEditor"
                    width: sourceScroll.availableWidth
                    background: null
                    color: root.pal.text
                    selectionColor: root.pal.accent_soft2
                    selectedTextColor: root.pal.text
                    wrapMode: TextEdit.Wrap
                    textFormat: TextEdit.PlainText
                    selectByMouse: true
                    font.family: root.pal.readerFont
                    font.pixelSize: root.pal.fontEditor
                    padding: 0
                    rightPadding: root.inset - root.pal.rangeGap
                    Accessible.name: root.texts["Source text"]
                    ContextMenu.menu: SourceContextMenu { editor: sourceEditor }
                    // Undo/redo and context-menu edits may only emit textChanged.
                    property bool loading: true
                    onTextChanged: if (!loading) root.sb.sourceTextEdited(text)
                    Component.onCompleted: {
                        text = root.sb.sourceText
                        root.sb.attachDocument(sourceEditor.textDocument)
                        loading = false
                    }

                    // A passive tap leaves native editing, drag selection and the context menu intact.
                    TapHandler {
                        enabled: !root.editMode && !root.sb.dirty
                        acceptedModifiers: Qt.NoModifier
                        onTapped: function(point, button) {
                            if (sourceEditor.selectionStart !== sourceEditor.selectionEnd) return
                            const p = point.position
                            const pos = sourceEditor.positionAt(p.x, p.y)
                            const caret = sourceEditor.positionToRectangle(pos)
                            if (p.y >= caret.y && p.y < caret.y + caret.height
                                    && Math.abs(p.x - caret.x) <= sourceEditor.font.pixelSize / 2)
                                root.sb.lookupAt(pos)
                        }
                    }
                }
            }

            Column {
                anchors.centerIn: parent
                width: parent.width - root.inset * 2
                visible: !sourceEditor.length && !sourceEditor.activeFocus
                spacing: root.pal.contentMargin
                Text {
                    width: parent.width
                    text: root.texts["Drop text here or paste it"]
                    color: root.pal.muted
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    font.pixelSize: root.pal.fontHeading
                }
                AppButton {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: root.texts["Open document"]
                    isPrimary: true
                    onClicked: root.sb.openDocument()
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: root.inset
            Layout.rightMargin: root.inset
            Layout.bottomMargin: root.pal.editorPad
            spacing: 2

            RowLayout {
                Layout.fillWidth: true
                spacing: 3
                ToolAction {
                    objectName: "previousOccurrence"
                    visible: root.match.total > 1
                    glyph: "left"
                    hint: root.texts["Previous occurrence"]
                    onClicked: root.sb.stepOccurrence(-1)
                }
                Text {
                    id: status
                    Layout.maximumWidth: Math.max(50, root.width - root.inset * 2
                                                   - rescan.width - (root.match.total > 1 ? 2 * root.pal.toolSize : 0) - 16)
                    text: root.sb.dirty ? root.texts["Text changed. Press F5 to update the list."]
                          : root.navigating ? root.match.word + "  " + root.match.index + " / " + root.match.total
                          : root.sb.statusText
                    textFormat: Text.PlainText
                    color: root.sb.dirty || root.navigating ? root.pal.accent : root.pal.muted
                    font.pixelSize: root.navigating ? root.pal.fontBase : root.pal.fontSmall
                    elide: Text.ElideRight
                    ToolTip.visible: statusHover.hovered && (truncated || root.navigating)
                    ToolTip.text: root.navigating ? root.sb.statusText : text
                    HoverHandler { id: statusHover }
                }
                ToolAction {
                    objectName: "nextOccurrence"
                    visible: root.match.total > 1
                    glyph: "right"
                    hint: root.texts["Next occurrence"]
                    onClicked: root.sb.stepOccurrence(1)
                }
                Item { Layout.fillWidth: true }
                AppButton {
                    id: rescan
                    objectName: "rescanButton"
                    text: root.texts["Rescan text  (F5)"]
                    isPrimary: root.sb.dirty
                    Layout.maximumWidth: root.width * 0.50
                    ToolTip.visible: hovered && width < implicitWidth
                    ToolTip.text: text
                    onClicked: root.sb.rescanText()
                }
            }
            Text {
                Layout.fillWidth: true
                text: root.sb.sourceStatsText
                textFormat: Text.PlainText
                color: root.pal.muted
                font.pixelSize: root.pal.fontSmall
                elide: Text.ElideMiddle
                ToolTip.visible: statsHover.hovered && truncated
                ToolTip.text: text
                HoverHandler { id: statsHover }
            }
        }
    }

    Rectangle {
        anchors.fill: parent
        visible: root.dropActive
        color: "transparent"
        border.width: 2
        border.color: root.pal.accent
    }

    DropArea {
        anchors.fill: parent
        keys: ["text/uri-list"]
        onEntered: root.dropActive = true
        onExited: root.dropActive = false
        onDropped: function(drop) {
            root.dropActive = false
            if (drop.hasUrls && drop.urls.length > 0) {
                drop.acceptProposedAction()
                root.sb.fileDropped(drop.urls[0])
            }
        }
    }

    function scrollToPosition(position) {
        var flick = sourceScroll.contentItem
        if (!flick) return
        var rect = sourceEditor.positionToRectangle(position)
        var maxY = Math.max(0, flick.contentHeight - flick.height)
        var target = rect.y - flick.height * 0.4
        flick.contentY = Math.max(0, Math.min(maxY, target))
    }

    Connections {
        target: root.sb
        function onSourceTextChanged() {
            root.editMode = false
            if (sourceEditor.text !== root.sb.sourceText) {
                sourceEditor.loading = true
                sourceEditor.text = root.sb.sourceText
                sourceEditor.loading = false
            }
        }
        function onDocumentChanged() { if (!root.sb.dirty) root.editMode = false }
        function onScrollToPositionRequested(position) {
            Qt.callLater(function() { root.scrollToPosition(position) })
        }
        function onSelectPositionsRequested(start, end) {
            sourceEditor.select(start, end)
            Qt.callLater(function() { root.scrollToPosition(start) })
        }
        function onClearSelectionRequested() {
            sourceEditor.deselect()
        }
    }
}
