from collections import OrderedDict

from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt


class VocabularyModel(QAbstractListModel):
    WordRole = Qt.UserRole + 1
    CountRole = Qt.UserRole + 2
    TranslationRole = Qt.UserRole + 3
    ActionRole = Qt.UserRole + 4
    TranslatedRole = Qt.UserRole + 5
    SelectedRole = Qt.UserRole + 6
    KindRole = Qt.UserRole + 7
    ExpandedRole = Qt.UserRole + 8
    MembersRole = Qt.UserRole + 9
    GroupLemmaRole = Qt.UserRole + 10
    LastChildRole = Qt.UserRole + 11

    _ROLE_NAMES = {
        WordRole: b"word",
        CountRole: b"count",
        TranslationRole: b"translation",
        ActionRole: b"action",
        TranslatedRole: b"translated",
        SelectedRole: b"selected",
        KindRole: b"kind",
        ExpandedRole: b"expanded",
        MembersRole: b"members",
        GroupLemmaRole: b"groupLemma",
        LastChildRole: b"lastChild",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._base_rows = []
        self._rows = []
        self._groups = {}
        self._grouped = False
        self._expanded = set()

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
        if role == self.KindRole:
            return row.get("kind", "word")
        if role == self.ExpandedRole:
            return bool(row.get("expanded", False))
        if role == self.MembersRole:
            return row.get("members", 0)
        if role == self.GroupLemmaRole:
            return row.get("group_lemma", "")
        if role == self.LastChildRole:
            return bool(row.get("last_child", False))
        return None

    def is_grouped(self):
        return self._grouped

    def _build_grouped_rows(self):
        groups = OrderedDict()
        for base in self._base_rows:
            lemma = base.get("lemma") or base["word"]
            groups.setdefault(lemma, []).append(base)
        rows = []
        for lemma, members in groups.items():
            if len(members) < 2:
                member = members[0]
                member["kind"] = "word"
                member["expanded"] = False
                member["members"] = 0
                member.pop("group_lemma", None)
                member["last_child"] = False
                rows.append(member)
                continue
            expanded = lemma in self._expanded
            translation = ""
            for member in members:
                if member["word"] == lemma and member.get("translated"):
                    translation = member["translation"]
                    break
            if not translation:
                translation = members[0].get("lemma_translation", "")
            group_row = {
                "word": lemma,
                "count": sum(member["count"] for member in members),
                "translation": translation,
                "action": members[0].get("action", ""),
                "translated": bool(translation),
                "selected": all(bool(member.get("selected")) for member in members),
                "kind": "group",
                "expanded": expanded,
                "members": len(members),
            }
            rows.append(group_row)
            if expanded:
                rows.extend(self._grouped_member_rows(members, lemma))
        self._groups = groups
        return rows

    def _grouped_member_rows(self, members, lemma):
        rows = []
        last_index = len(members) - 1
        for position, member in enumerate(members):
            member["kind"] = "word"
            member["expanded"] = False
            member["members"] = 0
            member["group_lemma"] = lemma
            member["last_child"] = position == last_index
            rows.append(member)
        return rows

    def _build_plain_rows(self):
        rows = []
        for base in self._base_rows:
            base["kind"] = "word"
            base["expanded"] = False
            base["members"] = 0
            base.pop("group_lemma", None)
            base["last_child"] = False
            rows.append(base)
        self._groups = {row["word"]: [row] for row in rows}
        return rows

    def _rebuild(self):
        self.beginResetModel()
        if self._grouped:
            self._rows = self._build_grouped_rows()
        else:
            self._rows = self._build_plain_rows()
        self.endResetModel()

    def set_rows(self, rows):
        self._base_rows = [dict(row) for row in rows]
        if self._grouped:
            lemmas = {row.get("lemma") or row["word"] for row in self._base_rows}
            self._expanded.intersection_update(lemmas)
        self._rebuild()

    def set_grouped(self, grouped):
        grouped = bool(grouped)
        if grouped == self._grouped:
            return
        self._grouped = grouped
        self._rebuild()

    def toggle_group(self, row_index):
        if not self._grouped or row_index < 0 or row_index >= len(self._rows):
            return
        group_row = self._rows[row_index]
        if group_row.get("kind") != "group":
            return
        lemma = group_row["word"]
        members = self._groups.get(lemma, [])
        if group_row["expanded"]:
            last = row_index
            while last + 1 < len(self._rows):
                candidate = self._rows[last + 1]
                if candidate.get("kind") != "word" or candidate.get("group_lemma") != lemma:
                    break
                last += 1
            self.beginRemoveRows(QModelIndex(), row_index + 1, last)
            del self._rows[row_index + 1:last + 1]
            self.endRemoveRows()
            group_row["expanded"] = False
            self._expanded.discard(lemma)
        else:
            new_rows = self._grouped_member_rows(members, lemma)
            self.beginInsertRows(QModelIndex(), row_index + 1, row_index + len(new_rows))
            self._rows[row_index + 1:row_index + 1] = new_rows
            self.endInsertRows()
            group_row["expanded"] = True
            self._expanded.add(lemma)
        index = self.index(row_index)
        self.dataChanged.emit(index, index, [self.ExpandedRole])

    def set_selected_words(self, selected_words):
        if not self._rows:
            return
        first = -1
        last = -1
        for row_index, row in enumerate(self._rows):
            if row.get("kind") == "group":
                members = self._groups[row["word"]]
                if not row["expanded"]:
                    for member in members:
                        member["selected"] = member["word"] in selected_words
                selected = all(member["word"] in selected_words for member in members)
            else:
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

    def reveal_word(self, word):
        """Resolve a real word, including a member of a collapsed lemma."""
        for index, row in enumerate(self._rows):
            if row.get("kind") == "group":
                for offset, member in enumerate(self._groups[row["word"]], start=1):
                    if member["word"] == word:
                        if not row["expanded"]:
                            self.toggle_group(index)
                        return index + offset
            elif row["word"] == word:
                return index
        return -1

    def is_group(self, row):
        return (
            0 <= row < len(self._rows)
            and self._rows[row].get("kind") == "group"
        )

    def group_words_at(self, row):
        if not self._grouped or not self.is_group(row):
            return []
        lemma = self._rows[row]["word"]
        return [member["word"] for member in self._groups.get(lemma, [])]

    def translated_at(self, row):
        if 0 <= row < len(self._rows):
            return self._rows[row]["translated"]
        return False

    def rows_words(self):
        return [
            row["word"] if row.get("kind", "word") == "word" else ""
            for row in self._rows
        ]

    def selected_words(self):
        return [
            row["word"] for row in self._rows
            if row.get("kind", "word") == "word" and row["selected"]
        ]

    def selected_at(self, row):
        if 0 <= row < len(self._rows):
            return bool(self._rows[row]["selected"])
        return False
