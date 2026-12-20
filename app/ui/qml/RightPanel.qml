import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property var pal: app.palette
    property var texts: app.texts
    property var vb: vocabulary
    property int hoveredIndex: -1
    property string hoveredCell: ""

    SplitView.minimumWidth: 430

    function arrowCol(total) {
        if (!root.vb.grouped) return 0
        return Math.round(pal.iconSize + pal.inputPadX * 2)
    }
    function speakerCol(total) {
        return Math.max(0, Math.min(pal.speakerWidth, Math.round(total * 0.10)))
    }
    function countCol(total) {
        return Math.max(24, Math.min(pal.countWidth, Math.round(total * 0.18)))
    }
    function actionCol(total) {
        return Math.max(48, Math.min(pal.actionWidth, Math.round(total * 0.25)))
    }
    function wordCol(total) {
        var remaining = total - arrowCol(total) - speakerCol(total) - countCol(total) - actionCol(total)
        return Math.max(40, Math.round(Math.max(80, remaining) * 0.43))
    }
    function translationCol(total) {
        var remain = total - arrowCol(total) - speakerCol(total) - countCol(total) - actionCol(total) - wordCol(total)
        return Math.max(20, Math.round(remain))
    }

    Rectangle {
        anchors.fill: parent
        color: pal.card
        radius: pal.radius

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: pal.editorPad
            spacing: pal.panelSpacing

            Flow {
                Layout.fillWidth: true
                spacing: pal.panelSpacing

                AppButton {
                    text: root.vb.tabLabels["all"] || ""
                    isActive: root.vb.currentTab === "all"
                    onClicked: root.vb.selectTab("all")
                }
                AppButton {
                    text: root.vb.tabLabels["learned"] || ""
                    isActive: root.vb.currentTab === "learned"
                    onClicked: root.vb.selectTab("learned")
                }
                AppButton {
                    text: root.texts["Import table"]
                    onClicked: root.vb.importTable()
                }
                AppButton {
                    text: root.texts["Export table"]
                    onClicked: root.vb.exportTable()
                }
                AppButton {
                    text: root.texts["Group by lemmas"]
                    isActive: root.vb.grouped
                    onClicked: root.vb.toggleGrouping()
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: pal.panelSpacing

                AppTextField {
                    id: filterField
                    Layout.fillWidth: true
                    Layout.minimumWidth: 80
                    placeholderText: root.texts["Filter words"]
                    onTextEdited: root.vb.filterTextEdited(text)
                }
                AppButton {
                    visible: root.vb.filterText.length > 0
                    text: "✕"
                    onClicked: root.vb.clearFilter()
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: pal.headerHeight
                color: pal.heading
                radius: pal.radius
                clip: true

                Row {
                    anchors.fill: parent
                    spacing: 0
                    Item { width: root.arrowCol(parent.width); height: parent.height }
                    Item { width: root.speakerCol(parent.width); height: parent.height }
                    HeaderCell {
                        width: root.wordCol(parent.width)
                        height: parent.height
                        text: root.vb.wordHeader
                        onClicked: root.vb.sortBy("word")
                    }
                    HeaderCell {
                        width: root.countCol(parent.width)
                        height: parent.height
                        text: root.vb.countHeader
                        onClicked: root.vb.sortBy("count")
                    }
                    HeaderCell {
                        width: root.translationCol(parent.width)
                        height: parent.height
                        text: root.vb.translationHeader
                        onClicked: root.vb.sortBy("translation")
                    }
                    HeaderCell {
                        width: root.actionCol(parent.width)
                        height: parent.height
                        text: root.vb.actionHeader
                        sortable: false
                    }
                }
            }

            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                ListView {
                    id: vocabList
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
                            radius: root.pal.scrollBarWidth / 2
                            color: vocabScrollBar.pressed ? root.pal.muted : root.pal.scroll
                        }
                    }

                    Keys.onPressed: function(event) {
                        if (event.key === Qt.Key_A && (event.modifiers & Qt.ControlModifier)) {
                            root.vb.selectAllRows()
                            event.accepted = true
                        } else if (event.key === Qt.Key_Delete) {
                            root.vb.removeSelected()
                            event.accepted = true
                        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                            root.vb.primaryAction()
                            event.accepted = true
                        }
                    }

                    delegate: VocabularyRow {
                        pal: root.pal
                        vb: root.vb
                        panel: root
                    }
                }

                Text {
                    anchors.centerIn: parent
                    width: parent.width * 0.8
                    visible: vocabList.count === 0
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    text: root.vb.emptyText
                    color: root.pal.untranslated
                    font.pixelSize: root.pal.fontBase
                }
            }

            Text {
                Layout.fillWidth: true
                text: root.vb.selectionText.length > 0
                      ? root.vb.selectionText : root.vb.statsText
                color: root.vb.selectionText.length > 0
                       ? root.pal.accent : root.pal.muted
                font.pixelSize: root.pal.fontSmall
                font.bold: root.vb.selectionText.length > 0
                elide: Text.ElideRight
            }

            Flow {
                Layout.fillWidth: true
                spacing: root.pal.panelSpacing

                AppButton {
                    text: root.vb.primaryActionText
                    enabled: root.vb.primaryActionEnabled
                    onClicked: root.vb.primaryAction()
                }
                AppButton {
                    text: root.texts["Clear selection"]
                    enabled: root.vb.canClearSelection
                    onClicked: root.vb.clearSelection()
                }
                AppButton {
                    text: root.texts["Remove"]
                    isDanger: true
                    enabled: root.vb.canRemoveSelection
                    onClicked: root.vb.removeSelected()
                }
            }
        }
    }

    Connections {
        target: root.vb
        function onFilterChanged() {
            if (filterField.text !== root.vb.filterText) {
                filterField.text = root.vb.filterText
            }
        }
        function onFocusFilterRequested() {
            filterField.forceActiveFocus()
            Qt.callLater(function() { filterField.selectAll() })
        }
    }
}