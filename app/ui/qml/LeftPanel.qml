import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property var pal: app.palette
    property var texts: app.texts
    property var sb: source
    property bool dropActive: false

    SplitView.minimumWidth: 320

    Rectangle {
        anchors.fill: parent
        color: pal.card
        radius: pal.radius

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: pal.editorPad
            spacing: pal.panelSpacing

            Text {
                Layout.fillWidth: true
                text: root.sb.statusText
                color: root.pal.muted
                font.pixelSize: root.pal.fontSmall
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: root.pal.input
                border.color: root.dropActive ? root.pal.accent
                            : (sourceEditor.activeFocus ? root.pal.accent : root.pal.border)
                border.width: root.dropActive ? 2 : 1
                radius: root.pal.radius
                clip: true

                RowLayout {
                    anchors.fill: parent
                    spacing: 0

                    LineRangeSlider {
                        id: rangeSlider
                        Layout.fillHeight: true
                        Layout.preferredWidth: root.pal.rangeWidth
                        Layout.leftMargin: root.pal.rangeGap
                        Layout.rightMargin: root.pal.editorPad * 0.3
                        src: root.sb
                    }
                    
                    ScrollView {
                        id: sourceScroll
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true

                        ScrollBar.vertical: ScrollBar {
                            id: sourceScrollBar
                            parent: sourceScroll
                            x: sourceScroll.mirrored ? 0 : sourceScroll.width - width
                            y: sourceScroll.topPadding
                            height: sourceScroll.availableHeight
                            policy: ScrollBar.AsNeeded
                            contentItem: Rectangle {
                                implicitWidth: root.pal.scrollBarWidth
                                implicitHeight: 40
                                radius: root.pal.scrollBarWidth / 2
                                color: sourceScrollBar.pressed ? root.pal.muted : root.pal.scroll
                            }
                        }

                        TextArea {
                            id: sourceEditor
                            width: sourceScroll.availableWidth
                            background: null
                            color: root.pal.text
                            selectionColor: root.pal.accent_soft2
                            selectedTextColor: root.pal.text
                            wrapMode: TextEdit.Wrap
                            selectByMouse: true
                            font.family: Qt.platform.pluginName === "cocoa" ? "Menlo" : "Consolas"
                            font.pixelSize: root.pal.fontEditor
                            padding: root.pal.editorPad
                            text: ""
                            ContextMenu.menu: SourceContextMenu {
                                editor: sourceEditor
                            }
                            onTextEdited: root.sb.sourceTextEdited(text)
                            Component.onCompleted: {
                                text = root.sb.sourceText
                                root.sb.attachDocument(sourceEditor.textDocument)
                            }
                        }
                    }

                }

                Text {
                    anchors.centerIn: parent
                    width: parent.width * 0.8
                    visible: sourceEditor.text.length === 0
                    enabled: false
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    text: root.texts["Drop text here or paste it"]
                    color: root.pal.untranslated
                    font.pixelSize: root.pal.fontEditor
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
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.pal.panelSpacing

                Text {
                    Layout.fillWidth: true
                    text: root.sb.sourceStatsText
                    color: root.pal.muted
                    font.pixelSize: root.pal.fontSmall
                    elide: Text.ElideRight
                }
                AppButton {
                    text: root.texts["Info"]
                    onClicked: root.sb.showInfo()
                }
                AppButton {
                    text: root.texts["Rescan text  (F5)"]
                    onClicked: root.sb.rescanText()
                }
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
            if (sourceEditor.text !== root.sb.sourceText) {
                sourceEditor.text = root.sb.sourceText
            }
        }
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
