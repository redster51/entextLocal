"""Integration checks with a real QML engine, without using the user's session."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest

from app.controllers.main_controller import MainController
from app.core import storage
from app.core.services import EnTextService
from app.ui.main_window import MainWindow


class LiveDictionaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        QQuickStyle.setStyle("Basic")
        cls.app = QGuiApplication.instance() or QGuiApplication([])
        cls.service = EnTextService({})

    def setUp(self):
        self.service.clear()
        self.window = MainWindow()
        self.root = self.window._root
        self.controller = MainController(self.window, self.service)
        self.source = self.window.source
        self.words = self.window.vocabulary
        self.window.show()
        self.window.dialogs.set_busy(False)
        self.root.requestActivate()
        self.load("Tea tea. Cats and a cat. Tea at the pier.")
        self.editor = self.item("sourceEditor")

    def tearDown(self):
        self.window.dispose()

    def load(self, text):
        self.controller.source_controller.set_source_text(text)
        self.source.rescanText()
        QTest.qWait(40)

    def item(self, name):
        item = self.root.findChild(QQuickItem, name)
        self.assertIsNotNone(item, name)
        return item

    def click(self, item, x=None, y=None, modifiers=Qt.NoModifier):
        if isinstance(item, str):
            item = self.item(item)
        self.assertTrue(item.isVisible())
        point = QPointF(item.width() / 2 if x is None else x, item.height() / 2 if y is None else y)
        QTest.mouseClick(self.root, Qt.LeftButton, modifiers, item.mapToScene(point).toPoint())
        QTest.qWait(40)

    def row(self, word):
        index = self.words.rows_words().index(word)
        view = self.item("vocabList")
        for item in view.property("contentItem").childItems():
            if item.objectName() == "vocabularyRow" and item.property("rowIndex") == index:
                return item
        self.fail(f"No visible row for {word}")

    def test_theme_language_and_session(self):
        self.assertEqual(self.controller.state.language, "en")
        self.assertFalse(self.window.palette["dark"])
        self.click("themeButton")
        self.click("languageButton")
        self.assertTrue(self.window.palette["dark"])
        self.assertEqual(self.controller.state.language, "ru")
        self.controller.appearance.zoom_by(1)
        self.click(self.row("tea"), x=18)
        self.click("nextOccurrence")
        self.assertEqual(self.source.matchInfo["index"], 2)
        with patch.object(self.service, "save_state") as save:
            self.controller.session.save_state()
            restored = storage.normalize_state(save.call_args.args[0])
        self.assertEqual(restored["language"], "ru")
        self.assertEqual(restored["theme"], "dark")
        self.assertEqual(restored["scale"], 1.1)
        self.assertEqual(restored["text"], self.source.sourceText)
        self.assertEqual(restored["dictionary"], self.service.counts)
        self.click("themeButton")
        self.assertFalse(self.window.palette["dark"])
        self.assertEqual(self.source.matchInfo["index"], 2)
        self.assertIn("вхождение", self.source.statusText)
        self.click("languageButton")
        self.assertIn("occurrence 2 of 3", self.source.statusText)

    def test_editor_lookup_navigation_and_plain_text(self):
        self.load("😀 Tea at the pier.\nA <boat> & tea.")
        text = self.source.sourceText
        position = len(text[:text.rindex('tea')].encode('utf-16-le')) // 2
        rect = self.editor.positionToRectangle(position + 1)
        self.click(self.editor, rect.x(), rect.center().y())
        info = self.source.matchInfo
        self.assertEqual((info["word"], info["index"], info["total"]), ("tea", 2, 2))
        self.assertIn("&lt;boat&gt; &amp;", info["before"])
        self.assertEqual(self.source._current_highlight, (position, position + 3))
        self.click("nextOccurrence")
        self.assertEqual(self.source.matchInfo["index"], 1)
        self.click("previousOccurrence")
        self.assertEqual(self.source.matchInfo["index"], 2)
        self.click("editButton")
        QTest.keyClick(self.root, Qt.Key_End)
        QTest.keyClick(self.root, Qt.Key_X)
        self.assertTrue(self.source.dirty)
        self.assertFalse(self.source.matchInfo)
        self.editor.undo()
        self.assertEqual(self.source.sourceText, text)
        QTest.keyClick(self.root, Qt.Key_F5)
        self.assertFalse(self.source.dirty)
        self.assertEqual(self.service.counts["tea"], 2)

    def test_inline_full_translation_and_undo(self):
        row = self.row("tea")
        height = row.height()
        self.click(row, x=20)
        self.assertTrue(row.property("showEntry"))
        self.assertGreater(row.height(), height)
        self.assertEqual(self.source.matchInfo["hit"], "Tea")
        self.click(row, x=20, y=12)
        self.assertEqual(self.source.matchInfo["index"], 2)
        self.click(row, x=row.width() * 0.65, y=12)
        self.assertTrue(self.window.dialogs.translationVisible)
        self.assertIn("чай", self.window.dialogs.translationText)
        self.window.dialogs.closeTranslation()
        QTest.qWait(40)
        self.click(row, x=row.width() - 15, y=12)
        self.assertIn("tea", self.service.learned)
        self.click("undoButton")
        self.assertNotIn("tea", self.service.learned)
        self.assertIn("tea", self.words.rows_words())

    def test_selection_filter_grouping_and_sort(self):
        self.click(self.row("tea"), x=20)
        self.click(self.row("cat"), x=20, modifiers=Qt.ControlModifier)
        self.assertEqual(self.controller.state.selected, {"tea", "cat"})
        QTest.keyClick(self.root, Qt.Key_A, Qt.ControlModifier)
        self.assertEqual(self.controller.state.selected, set(self.service.counts))
        QTest.keyClick(self.root, Qt.Key_Escape)
        self.assertFalse(self.controller.state.selected)
        QTest.keyClick(self.root, Qt.Key_F, Qt.ControlModifier)
        QTest.qWait(30)
        self.assertTrue(self.item("filterField").hasActiveFocus())
        QTest.keyClick(self.root, Qt.Key_C)
        self.assertEqual(set(self.words.rows_words()), {"cat", "cats"})
        self.words.clearFilter()
        self.words.sortBy("word")
        self.assertEqual(self.words.rows_words(), sorted(self.service.counts))
        self.click("groupButton")
        self.assertTrue(self.words.grouped)
        self.assertNotIn("cats", self.words.rows_words())
        self.source.lookupAt(self.source.sourceText.index("Cats") + 1)
        self.assertEqual(self.source.matchInfo["word"], "cats")
        self.assertIn("cats", self.words.rows_words())
        self.click("groupButton")
        self.words.selectAllRows()
        self.words.primaryAction()
        self.assertEqual(self.service.learned, set(self.service.counts))
        self.click("learnedTab")
        self.assertEqual(set(self.words.rows_words()), self.service.learned)

    def test_range_csv_and_unmatched_word(self):
        self.load("Cat.\nTea tea.\nBoat.")
        self.source.rangePreview(2, 2, 2)
        self.assertEqual(self.editor.property("selectedText"), "Tea tea.")
        self.source.rangeCommit(2, 2)
        self.assertEqual(self.words.rows_words(), ["tea"])
        self.source.rangeReset()
        self.assertEqual(self.words.row_count(), 3)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "words.csv"
            with patch.object(self.controller.prompts, "ask_file", return_value=str(path)):
                self.words.exportTable()
                self.assertEqual(set(self.service.read_word_table(path)), set(self.service.counts))
                self.service.write_word_table(path, ["ferry"])
                self.words.importTable()
        self.words.clickWord(self.words.rows_words().index("ferry"))
        self.assertEqual(self.source.matchInfo["total"], 0)
        self.assertIn("not present", self.source.statusText)

    def test_drag_selection_keyboard_and_removal_prompt(self):
        first, last = self.row("tea"), self.row("and")
        start = first.mapToScene(QPointF(14, 14)).toPoint()
        end = last.mapToScene(QPointF(14, 14)).toPoint()
        QTest.mousePress(self.root, Qt.LeftButton, Qt.NoModifier, start)
        QTest.mouseMove(self.root, end, 30)
        QTest.mouseRelease(self.root, Qt.LeftButton, Qt.NoModifier, end)
        self.assertEqual(self.controller.state.selected, {"tea", "a", "and"})
        self.assertFalse(self.source.matchInfo)
        self.assertFalse(self.window.dialogs.translationVisible)
        with patch.object(self.controller.prompts, "ask_yes_no", return_value=False) as confirm:
            QTest.keyClick(self.root, Qt.Key_Delete)
            confirm.assert_called_once()
        QTest.keyClick(self.root, Qt.Key_Return)
        self.assertEqual(self.service.learned, {"tea", "a", "and"})
        self.source.lookupAt(1)
        self.assertEqual(self.words.currentTab, "learned")
        self.assertEqual(self.source.matchInfo["word"], "tea")
        self.words.clickAction(self.words.rows_words().index("tea"))
        self.assertNotIn("tea", self.service.learned)
        self.words.undoAction()
        self.assertIn("tea", self.service.learned)

    def test_collapsed_group_selection_and_action(self):
        self.words.toggleGrouping()
        model = self.words.model
        group = next(i for i in range(model.rowCount()) if model.is_group(i))
        self.words.pressRow(group, "word", False, False)
        self.assertEqual(self.controller.state.selected, {"cat", "cats"})
        self.assertTrue(model.selected_at(group))
        self.words.toggleGroup(group)
        self.assertEqual(set(model.selected_words()), {"cat", "cats"})
        self.words.clickAction(group)
        self.assertEqual(self.service.learned, {"cat", "cats"})
        self.assertFalse(self.words.undoWord)

    def test_open_document_and_preserve_learned_after_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Morning Ferry.txt"
            path.write_text("A ferry. A second ferry.", encoding="utf-8")
            with patch.object(self.controller.prompts, "ask_yes_no", return_value=True):
                self.source.fileDropped(path.as_uri())
                for _ in range(100):
                    if not self.window.dialogs.busy:
                        break
                    QTest.qWait(20)
            self.assertFalse(self.window.dialogs.busy)
            self.assertEqual(self.source.documentTitle, "Morning Ferry")
            self.assertEqual(self.service.counts["ferry"], 2)
            self.words.clickAction(self.words.rows_words().index("ferry"))
            self.editor.forceActiveFocus()
            self.editor.insert(0, "Ferry. ")
            self.assertTrue(self.source.dirty)
            self.click("rescanButton")
            self.assertEqual(self.service.counts["ferry"], 3)
            self.assertIn("ferry", self.service.learned)

    def test_narrow_window_keeps_search_and_expanded_row_visible(self):
        self.root.resize(960, 600)
        self.controller.appearance.set_scale(1.25)
        self.words.set_tab_labels("To learn  111431", "Learned  15531")
        QTest.qWait(60)
        search = self.item("searchButton")
        self.assertLessEqual(search.mapToScene(QPointF(search.width(), 0)).x(), self.root.width())
        self.load("A couple of times each week, we take a boat to the store. "
                  "A cup of tea is always welcome on our return.")
        view = self.item("vocabList")
        visible = [row for row in view.property("contentItem").childItems()
                   if row.objectName() == "vocabularyRow" and row.y() + row.height() <= view.height()]
        row = max(visible, key=lambda item: item.y())
        self.click(row, x=20)
        QTest.qWait(50)
        self.assertTrue(row.property("showEntry"))
        bottom = row.mapToItem(view, QPointF(0, row.height())).y()
        self.assertLessEqual(bottom, view.height() + 1)

    def test_speaker_and_dictionary_switch(self):
        with patch.object(self.service, "switch_dictionary", wraps=self.service.switch_dictionary) as switch:
            self.source.selectDictionary(1)
            switch.assert_called_once()
            self.assertEqual(self.source.dictionaryIndex, 1)
            self.source.selectDictionary(0)
        # Capture the requests without playing sound on the host.
        heard = []
        self.words.speakRequested.disconnect()
        self.source.speakTextRequested.disconnect()
        self.words.speakRequested.connect(heard.append)
        self.source.speakTextRequested.connect(heard.append)
        row = self.row("tea")
        self.click(row, x=row.width() - 1.5 * self.window.palette["toolSize"])
        self.source.speakText("Tea at the pier.")
        self.assertEqual(heard, ["tea", "Tea at the pier."])
        self.assertFalse(self.controller.state.selected)
