import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property var pal: app.palette
    property var texts: app.texts
    property var vb: vocabulary
    readonly property var match: source.matchInfo
    readonly property int inset: Math.min(pal.contentMargin * 1.5, width * 0.045)
    property bool searching: false
    color: pal.heading
    clip: true

    function closeFilter() {
        if (vb.filterText) vb.clearFilter()
        searching = false
        vocabList.forceActiveFocus()
    }

    function revealRow(index) {
        vocabList.positionViewAtIndex(index, ListView.Contain)
        revealAfterLayout.rowIndex = index
        revealAfterLayout.restart()
    }

    // When the new delegate and the selection toolbar have been laid out,
    // fit the entire entry, including the example sentence, into the view.
    Timer {
        id: revealAfterLayout
        property int rowIndex
        interval: 16
        onTriggered: {
            vocabList.forceLayout()
            vocabList.positionViewAtIndex(rowIndex, ListView.Contain)
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: root.inset
        anchors.rightMargin: root.inset
        anchors.bottomMargin: root.pal.editorPad
        spacing: 0

        RowLayout {
            id: tabs
            readonly property real labelWidth: Math.max(0,
                (root.width - 2 * root.inset - 3 * root.pal.toolSize - 5 * spacing) / 2 - 2 * root.pal.inputPadX)
            Layout.fillWidth: true
            Layout.preferredHeight: root.pal.toolSize + root.pal.editorPad * 2
            Layout.maximumHeight: Layout.preferredHeight
            spacing: 1

            ToolAction {
                objectName: "toLearnTab"
                maxTextWidth: tabs.labelWidth
                Layout.fillHeight: true
                tab: true
                text: root.vb.tabLabels["all"] || ""
                active: root.vb.currentTab === "all"
                onClicked: root.vb.selectTab("all")
            }
            ToolAction {
                objectName: "learnedTab"
                maxTextWidth: tabs.labelWidth
                Layout.fillHeight: true
                tab: true
                text: root.vb.tabLabels["learned"] || ""
                active: root.vb.currentTab === "learned"
                onClicked: root.vb.selectTab("learned")
            }
            Item { Layout.fillWidth: true }
            ToolAction {
                objectName: "groupButton"
                glyph: "group"
                hint: root.texts["Group by lemmas"]
                active: root.vb.grouped
                onClicked: root.vb.toggleGrouping()
            }
            ToolAction {
                objectName: "sortButton"
                glyph: "sort"
                hint: root.texts["Sort by"]
                onClicked: sortMenu.open()
                Menu {
                    id: sortMenu
                    y: parent.height + 2
                    x: parent.width - width
                    width: root.pal.fontBase * 13
                    font.pixelSize: root.pal.fontBase
                    MenuItem { text: root.vb.wordHeader; onTriggered: root.vb.sortBy("word") }
                    MenuItem { text: root.vb.countHeader; onTriggered: root.vb.sortBy("count") }
                    MenuItem { text: root.vb.translationHeader; onTriggered: root.vb.sortBy("translation") }
                }
            }
            ToolAction {
                objectName: "searchButton"
                glyph: "search"
                hint: root.texts["Filter words"]
                active: root.searching
                onClicked: root.searching ? root.closeFilter() : root.vb.focusFilter()
            }
        }

        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: root.pal.border }
        RowLayout {
            visible: root.searching
            Layout.fillWidth: true
            Layout.topMargin: root.pal.panelSpacing
            Layout.bottomMargin: root.pal.panelSpacing
            spacing: root.pal.panelSpacing
            AppTextField {
                id: filterField
                objectName: "filterField"
                Layout.fillWidth: true
                placeholderText: root.texts["Filter words"]
                onTextEdited: root.vb.filterTextEdited(text)
            }
            ToolAction {
                glyph: "close"
                hint: root.texts["Clear filter"]
                onClicked: root.vb.filterText ? root.vb.clearFilter() : root.closeFilter()
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.topMargin: root.pal.panelSpacing
            Layout.bottomMargin: root.pal.panelSpacing

            ListView {
                id: vocabList
                objectName: "vocabList"
                anchors.fill: parent
                clip: true
                model: root.vb.vocabularyModel
                focus: true
                boundsBehavior: Flickable.StopAtBounds
                property int dragAnchor: -1

                ScrollBar.vertical: ScrollBar {
                    id: vocabScrollBar
                    policy: ScrollBar.AsNeeded
                    contentItem: Rectangle {
                        implicitWidth: root.pal.scrollBarWidth
                        implicitHeight: 40
                        visible: vocabScrollBar.size < 1
                        radius: width / 2
                        color: vocabScrollBar.pressed ? root.pal.muted : root.pal.scroll
                    }
                }

                Keys.onPressed: function(event) {
                    if (event.key === Qt.Key_A && (event.modifiers & Qt.ControlModifier)) {
                        root.vb.selectAllRows()
                    } else if (event.key === Qt.Key_Delete) {
                        root.vb.removeSelected()
                    } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                        root.vb.primaryAction()
                    } else {
                        return
                    }
                    event.accepted = true
                }

                delegate: VocabularyRow {
                    pal: root.pal
                    vb: root.vb
                    panel: root
                }
            }

            Text {
                anchors.centerIn: parent
                width: parent.width * 0.86
                visible: vocabList.count === 0
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                text: root.vb.emptyText
                color: root.pal.muted
                font.pixelSize: root.pal.fontBase
            }
        }

        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: root.pal.border }
        RowLayout {
            Layout.fillWidth: true
            Layout.minimumHeight: root.pal.toolSize
            Layout.topMargin: root.pal.panelSpacing
            Text {
                Layout.fillWidth: true
                text: root.vb.selectionText || root.vb.statsText
                color: root.vb.selectionText ? root.pal.accent : root.pal.muted
                font.pixelSize: root.pal.fontSmall
                elide: Text.ElideRight
                ToolTip.visible: statsHover.hovered && truncated
                ToolTip.text: text
                HoverHandler { id: statsHover }
            }
            ToolAction {
                objectName: "undoButton"
                visible: root.vb.undoWord.length > 0
                glyph: "undo"
                text: root.texts["Undo"]
                hint: text + " · " + root.vb.undoWord
                onClicked: root.vb.undoAction()
            }
        }

        RowLayout {
            visible: root.vb.canClearSelection
            Layout.fillWidth: true
            spacing: root.pal.panelSpacing
            AppButton {
                text: root.vb.primaryActionText
                isPrimary: true
                enabled: root.vb.primaryActionEnabled
                onClicked: root.vb.primaryAction()
            }
            AppButton {
                text: root.texts["Clear selection"]
                enabled: root.vb.canClearSelection
                onClicked: root.vb.clearSelection()
            }
            Item { Layout.fillWidth: true }
            AppButton {
                text: root.texts["Remove"]
                isDanger: true
                enabled: root.vb.canRemoveSelection
                onClicked: root.vb.removeSelected()
            }
        }
    }

    Connections {
        target: root.vb
        function onFilterChanged() {
            if (filterField.text !== root.vb.filterText)
                filterField.text = root.vb.filterText
        }
        function onFocusFilterRequested() {
            root.searching = true
            filterField.forceActiveFocus()
            Qt.callLater(function() { filterField.selectAll() })
        }
        function onRevealRowRequested(index) { root.revealRow(index) }
    }
}
