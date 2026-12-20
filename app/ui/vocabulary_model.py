from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt


class VocabularyModel(QAbstractListModel):
    WordRole = Qt.UserRole + 1
    CountRole = Qt.UserRole + 2
    TranslationRole = Qt.UserRole + 3
    ActionRole = Qt.UserRole + 4
    TranslatedRole = Qt.UserRole + 5
    SelectedRole = Qt.UserRole + 6

    _ROLE_NAMES = {
        WordRole: b"word",
        CountRole: b"count",
        TranslationRole: b"translation",
        ActionRole: b"action",
        TranslatedRole: b"translated",
        SelectedRole: b"selected",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = []

    def roleNames(self):
        return dict(self._ROLE_NAMES)

    def rowCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self._rows)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or index.row() >= len(self._rows):
            return None
        row = self._rows[index.row()]
        if role == self.WordRole:
            return row["word"]
        if role == self.CountRole:
            return row["count"]
        if role == self.TranslationRole:
            return row["translation"]
        if role == self.ActionRole:
            return row["action"]
        if role == self.TranslatedRole:
            return row["translated"]
        if role == self.SelectedRole:
            return row["selected"]
        return None

    def set_rows(self, rows):
        self.beginResetModel()
        self._rows = [dict(row) for row in rows]
        self.endResetModel()

    def set_selected_words(self, selected_words):
        if not self._rows:
            return
        first = -1
        last = -1
        for row_index, row in enumerate(self._rows):
            selected = row["word"] in selected_words
            if row["selected"] != selected:
                row["selected"] = selected
                if first == -1:
                    first = row_index
                last = row_index
        if first != -1:
            start = self.index(first)
            end = self.index(last)
            self.dataChanged.emit(start, end, [self.SelectedRole])

    def word_at(self, row):
        if 0 <= row < len(self._rows):
            return self._rows[row]["word"]
        return ""

    def translated_at(self, row):
        if 0 <= row < len(self._rows):
            return self._rows[row]["translated"]
        return False

    def rows_words(self):
        return [row["word"] for row in self._rows]

    def selected_words(self):
        return [row["word"] for row in self._rows if row["selected"]]

    def selected_at(self, row):
        if 0 <= row < len(self._rows):
            return bool(self._rows[row]["selected"])
        return False