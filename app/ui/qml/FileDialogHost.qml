import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs

Item {
    id: root
    property var dlg: dialogs

    FileDialog {
        id: fileDialog
        fileMode: root.dlg.fileDialogSave ? FileDialog.SaveFile : FileDialog.OpenFile
        title: root.dlg.fileDialogTitle
        nameFilters: root.dlg.fileDialogFilters
        defaultSuffix: root.dlg.fileDialogSuffix
        onAccepted: root.dlg.fileDialogAccepted(selectedFile)
        onRejected: root.dlg.fileDialogRejected()
    }

    Connections {
        target: root.dlg
        function onShowFileDialogRequested() {
            if (root.dlg.fileDialogInitialFile !== "") {
                fileDialog.currentFile = root.dlg.fileDialogInitialFile
            }
            fileDialog.open()
        }
    }
}