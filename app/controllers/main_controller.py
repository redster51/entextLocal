import csv
import os
from collections import Counter
from datetime import datetime

from PySide6.QtCore import QEventLoop, QObject, QThread, QTimer, Signal, Slot

from ..config import STATE_FILE
from ..core import storage
from ..core.documents import WORD_CHAR_RE
from ..core.localization import tr
from ..core.services import EnTextService
from ..core.speech import speak
from ..styles.stylesheet import palette_for


WARM_BATCH_SIZE = 300


class StartupWorker(QThread):
    stateLoaded = Signal(object)
    serviceReady = Signal(object)
    failed = Signal(object)

    def run(self):
        try:
            state = storage.normalize_state(storage.load_state())
            self.stateLoaded.emit(state)
            service = EnTextService(state=state)
            service.preload_lemmatizer()
        except BaseException as error:
            self.failed.emit(error)
            return
        self.serviceReady.emit(service)


class DocumentExtractWorker(QThread):
    extracted = Signal(str)
    failed = Signal(object)

    def __init__(self, service, path, language, parent=None):
        super().__init__(parent)
        self._service = service
        self._path = path
        self._language = language

    def run(self):
        try:
            text = self._service.extract_text(self._path, self._language)
        except BaseException as error:
            self.failed.emit(error)
            return
        self.extracted.emit(text)


class MainController(QObject):
    def __init__(self, window, service, parent=None):
        super().__init__(parent)
        self.window = window
        self.service = service
        self.source = window.source
        self.vocabulary = window.vocabulary
        self.dialogs = window.dialogs

        state = service.state
        self.theme_name = state["theme"]
        self.palette = palette_for(self.theme_name)
        self.scale = state["scale"]
        self.current_tab = state["current_tab"]
        self.source_path = state["source_path"]
        self.language = state["language"]
        self.query = ""
        self.selected = set()
        self._selection_anchor = None
        self.rows_data = []
        self.grouped = False
        self.sort_column = state["sort_column"]
        self.sort_reverse = state["sort_reverse"]
        self.last_click_word = None
        self.last_occurrence = 0
        self.source_dirty = False
        self.range_start = state["range_start"]
        self.range_end = state["range_end"]
        self._range_text_cache = None
        self._worker = None
        self._pending_path = None
        self._startup_pending = False
        self._warm_queue = []

        self._connect_signals()
        self._initial_setup()

    def start(self):
        self._startup_pending = True
        QTimer.singleShot(0, self._startup_begin_restore)

    def _startup_begin_restore(self):
        self.dialogs.set_busy(True, self._tr("Restoring session…"))
        QTimer.singleShot(0, self._startup_restore_session)

    def _startup_restore_session(self):
        self._restore_state()
        self.dialogs.set_busy(True, self._tr("Preparing dictionary"))
        self._warm_queue = list(self.service.counts)
        QTimer.singleShot(0, self._startup_warm_translations)

    def _startup_warm_translations(self):
        if not self._warm_queue:
            QTimer.singleShot(0, self._startup_finish)
            return
        chunk = self._warm_queue[:WARM_BATCH_SIZE]
        del self._warm_queue[:WARM_BATCH_SIZE]
        self.service.warm_translations(chunk)
        QTimer.singleShot(0, self._startup_warm_translations)

    def _startup_finish(self):
        self._refresh()
        self._startup_pending = False
        self.dialogs.set_busy(False)
        QTimer.singleShot(100, self._show_startup_warning)

    # ------------------------------------------------------------------
    # Setup and signal wiring
    # ------------------------------------------------------------------
    def _tr(self, text, **values):
        return tr(self.language, text, **values)

    def _connect_signals(self):
        self.source.openDocumentRequested.connect(self.open_document)
        self.source.openDocumentPathRequested.connect(self.open_document_path)
        self.source.newWorkspaceRequested.connect(self.new_workspace)
        self.source.themeToggleRequested.connect(self.toggle_theme)
        self.source.languageToggleRequested.connect(self.toggle_language)
        self.source.dictionarySelected.connect(self._on_dictionary_changed)
        self.source.sourceEdited.connect(self._on_source_edited)
        self.source.rescanTextRequested.connect(self.rescan_text)
        self.source.infoRequested.connect(self.show_app_info)
        self.source.rangePreviewRequested.connect(self._on_range_preview)
        self.source.rangeCommitted.connect(self._on_range_commit)
        self.source.rangeResetRequested.connect(self._on_range_reset)
        self.source.speakTextRequested.connect(speak)

        self.vocabulary.tabSelected.connect(self.switch_tab)
        self.vocabulary.filterEdited.connect(self._on_query_changed)
        self.vocabulary.clearFilterRequested.connect(self.clear_search)
        self.vocabulary.sortRequested.connect(self.sort_by)
        self.vocabulary.importRequested.connect(self.load_csv)
        self.vocabulary.exportRequested.connect(self.save_csv)
        self.vocabulary.speakRequested.connect(speak)
        self.vocabulary.wordClicked.connect(self._on_word_clicked)
        self.vocabulary.translationClicked.connect(self._on_translation_clicked)
        self.vocabulary.actionClicked.connect(self._on_action_clicked)
        self.vocabulary.groupActionClicked.connect(self._on_group_action_clicked)
        self.vocabulary.rowPressed.connect(self._on_row_pressed)
        self.vocabulary.groupPressed.connect(self._on_group_row_pressed)
        self.vocabulary.rowsDragged.connect(self._on_rows_dragged)
        self.vocabulary.primaryActionRequested.connect(self.toggle_selected)
        self.vocabulary.clearSelectionRequested.connect(self.clear_selection)
        self.vocabulary.removeSelectedRequested.connect(self.remove_selected)
        self.vocabulary.selectAllRequested.connect(self._select_all)
        self.vocabulary.groupingRequested.connect(self.toggle_grouping)

        self.window.escapeRequested.connect(self._on_escape)
        self.window.zoomInRequested.connect(lambda: self._zoom_by(1))
        self.window.zoomOutRequested.connect(lambda: self._zoom_by(-1))
        self.window.zoomResetRequested.connect(self._zoom_reset)
        self.window.zoomWheelRequested.connect(self._on_zoom_wheel)
        self.window.closeRequested.connect(self._on_close)

    def _initial_setup(self):
        self.window.set_palette(self.theme_name, self.scale)
        self.window.set_texts(self.language)
        self.source.set_highlight_colors(
            self.palette["highlight"], self.palette["current"]
        )
        self._sync_dictionary_ui()
        self._update_theme_button()
        self._update_language_button()
        self.vocabulary.set_current_tab(self.current_tab)
        self.source.set_status_text(self._tr("Open a document or paste text to begin."))

    def _restore_state(self):
        self.window.apply_geometry(self.service.state["geometry"])
        text = self.service.state["text"]
        self._set_source_text(text)
        if not self._range_is_full():
            self.source.set_range(self.range_start, self.range_end)
            self.source.select_line_range(*self._range_line_bounds())

    # ------------------------------------------------------------------
    # Dictionary helpers
    # ------------------------------------------------------------------
    def _dictionary_label(self, dictionary_name):
        label = self.service.dictionary_label(dictionary_name)
        if " → " in label:
            source_label, _, target_label = label.partition(" → ")
            return f"{self._tr(source_label)} → {self._tr(target_label)}"
        return label

    def _sync_dictionary_ui(self):
        dictionaries = self.service.dictionaries()
        labels = [self._dictionary_label(name) for name, _label in dictionaries]
        current_name = self.service.translator.dictionary_name
        index = next(
            (position for position, (name, _label) in enumerate(dictionaries)
             if name == current_name),
            -1,
        )
        self.source.set_dictionary_labels(labels, index)

    def _on_dictionary_changed(self, index):
        dictionaries = self.service.dictionaries()
        if index < 0 or index >= len(dictionaries):
            self._sync_dictionary_ui()
            return
        dictionary_name = dictionaries[index][0]
        if dictionary_name == self.service.translator.dictionary_name:
            return
        error = self.service.switch_dictionary(dictionary_name)
        if error:
            self._sync_dictionary_ui()
            self._show_warning(
                self._tr("Translation dictionary"),
                self._tr(
                    "Failed to load \"{name}\":\n{error}\n\nThe previous dictionary is still active.",
                    name=dictionary_name, error=error,
                ),
            )
            return
        self.selected.clear()
        self._sync_dictionary_ui()
        self._refresh()
        self.source.set_status_text(self._tr(
            "Using {dictionary}: {count} entries.",
            dictionary=self._dictionary_label(dictionary_name),
            count=len(self.service.translator.full_translations),
        ))

    def _show_startup_warning(self):
        error = self.service.translator_error
        if error:
            self._show_warning(
                self._tr("Translation dictionary"),
                self._tr(
                    "Failed to load \"{name}\":\n{error}\n\nTranslations will be empty.",
                    name=self.service.translator.dictionary_name, error=error,
                ),
            )

    # ------------------------------------------------------------------
    # Source panel
    # ------------------------------------------------------------------
    def _line_count(self, content):
        return content.count("\n") + 1

    def _range_is_full(self):
        return self.range_start <= 1 and self.range_end is None

    def _range_line_bounds(self, content=None):
        content = self.source.sourceText if content is None else content
        total = self._line_count(content)
        start = min(max(1, self.range_start), total)
        end = total if self.range_end is None else min(max(self.range_end, start), total)
        return start, end

    def _range_text(self, content):
        start, end = self._range_line_bounds(content)
        lines = content.split("\n")
        total = len(lines)
        if end < total:
            return "\n".join(lines[start - 1:end])
        return "\n".join(lines[start - 1:])

    def _range_text_value(self):
        if self._range_is_full():
            return None
        if self._range_text_cache is None:
            self._range_text_cache = self._range_text(self.source.sourceText)
        return self._range_text_cache

    def _range_counts(self):
        text = self._range_text_value()
        if text is None:
            return None
        return dict(Counter(self.service.extract_words(text)))

    def _set_source_text(self, text):
        self.source.clear_highlights()
        self.source.set_source_text(text)
        self.source.set_line_count(self._line_count(text))
        self.source_dirty = False
        self._range_text_cache = None
        self._update_source_stats()

    def _on_source_edited(self):
        self.source_dirty = True
        self.source.clear_highlights()
        content = self.source.sourceText
        self.source.set_line_count(self._line_count(content))
        self._range_text_cache = None
        self._update_source_stats()

    def _update_source_stats(self):
        content = self.source.sourceText
        lines = len(content.splitlines()) if content else 0
        suffix = self._tr(" · unsaved scan changes") if self.source_dirty else ""
        if self.source_path:
            name = os.path.basename(self.source_path)
        elif content:
            name = self._tr("Pasted or edited text")
        else:
            name = self._tr("No document loaded")
        if not self._range_is_full():
            start, end = self._range_line_bounds(content)
            self.source.set_source_stats_text(self._tr(
                "{name} · lines {start}-{end} of {total} · {characters} characters{suffix}",
                name=name, start=start, end=end, total=self._line_count(content),
                characters=len(self._range_text_value() or ""), suffix=suffix,
            ))
            return
        self.source.set_source_stats_text(self._tr(
            "{name} · {lines} lines · {characters} characters{suffix}",
            name=name, lines=lines, characters=len(content), suffix=suffix,
        ))

    def _apply_range_state(self):
        content = self.source.sourceText
        self.source.set_range(self.range_start, self.range_end)
        if self._range_is_full():
            self.source.clear_selection()
        else:
            self.source.select_line_range(*self._range_line_bounds(content))
        self._range_text_cache = None

    def _on_range_preview(self, start, end, line):
        self.range_start = max(1, int(start))
        self.range_end = None if int(end) <= 0 else int(end)
        self._apply_range_state()
        self.source.scroll_to_line(line)

    def _on_range_commit(self, start, end):
        self.range_start = max(1, int(start))
        self.range_end = None if int(end) <= 0 else int(end)
        self._apply_range_state()
        self._update_source_stats()
        self._refresh()

    def _on_range_reset(self):
        self.range_start = 1
        self.range_end = None
        self._apply_range_state()
        self._update_source_stats()
        self._refresh()

    def _reset_range(self):
        self.range_start = 1
        self.range_end = None
        self._apply_range_state()

    # ------------------------------------------------------------------
    # Vocabulary refresh
    # ------------------------------------------------------------------
    def _refresh(self):
        translations = self.service.update_translations()
        scope = self._range_counts()
        self._update_tab_labels(scope)
        self._update_sort_headings()
        entries = self.service.entries(
            self.current_tab, self.query, translations,
            self.sort_column, self.sort_reverse, scope,
        )
        visible_words = {word for word, _count in entries}
        self.selected.intersection_update(visible_words)
        self.rows_data = entries
        action_label = self._tr(
            "Move back" if self.current_tab == "learned" else "I know"
        )
        rows = []
        for word, count in entries:
            translation = translations.get(word, "")
            if self.grouped:
                lemma, lemma_translation = self.service.lemma_translation(
                    word, translations
                )
            else:
                lemma, lemma_translation = word, translation
            rows.append({
                "word": word,
                "count": count,
                "translation": translation or "—",
                "action": action_label,
                "translated": bool(translation),
                "selected": word in self.selected,
                "lemma": lemma,
                "lemma_translation": lemma_translation or "—",
            })
        self.vocabulary.set_model_rows(rows)
        self._update_stats(scope)
        self._update_selection_ui()

    def _update_tab_labels(self, scope=None):
        counts = self.service.counts
        learned = self.service.learned
        if scope is None:
            to_learn_words = [word for word in counts if word not in learned]
        else:
            to_learn_words = [
                word for word in scope if word in counts and word not in learned
            ]
        learned_words = learned
        if self.grouped:
            to_learn = len({self.service.lemma(word) for word in to_learn_words})
            learned_count = len({
                self.service.lemma(word) for word in learned_words
            })
        else:
            to_learn = len(to_learn_words)
            learned_count = len(learned_words)
        self.vocabulary.set_tab_labels(
            f"{self._tr('To learn')}  {to_learn}",
            f"{self._tr('Learned')}  {learned_count}",
        )

    def _update_sort_headings(self):
        labels = {
            "word": self._tr("Word"),
            "count": self._tr("Count"),
            "translation": self._tr("Translation"),
        }
        headers = {}
        for column, label in labels.items():
            suffix = ""
            if column == self.sort_column:
                suffix = "  ▼" if self.sort_reverse else "  ▲"
            headers[column] = label + suffix
        self.vocabulary.set_sort_state(
            headers["word"], headers["count"], headers["translation"],
            self._tr("Action"),
        )

    def _update_stats(self, scope=None):
        if not self.service.counts:
            self.vocabulary.set_stats_text(self._tr("Your word list is empty"))
            self.vocabulary.set_empty_text(self._tr("Drop text here or paste it"))
            return
        translations = self.service.translations
        totals = self.service.totals(
            self.current_tab, self.query, translations, scope,
            visible_occurrences=sum(count for _, count in self.rows_data),
        )
        if not self.rows_data:
            self.vocabulary.set_empty_text(
                self._tr("No matches") if self.query.strip() else self._tr("Nothing here yet")
            )
        else:
            self.vocabulary.set_empty_text("")
        translated = sum(
            bool(translations.get(word)) for word, _count in self.rows_data
        )
        text = self._tr(
            "{occurrences} occurrences · {translated} translated",
            occurrences=totals["visible_occurrences"], translated=translated,
        )
        if self.query.strip():
            text += self._tr(" · of {total} total", total=totals["total_words"])
        if scope is not None and self.current_tab == "all":
            text += self._tr(" · selection")
        self.vocabulary.set_stats_text(text)

    def _update_selection_ui(self):
        count = len(self.selected)
        has_selection = count > 0
        primary_text = self._tr("I know" if self.current_tab == "all" else "Move back")
        self.vocabulary.set_action_buttons(
            primary_text, has_selection, has_selection, has_selection
        )
        if has_selection:
            self.vocabulary.set_selection_text(
                self._tr("Selected: {count} · Esc to clear", count=count)
            )
        else:
            self.vocabulary.set_selection_text("")

    # ------------------------------------------------------------------
    # Vocabulary interactions
    # ------------------------------------------------------------------
    def _on_row_pressed(self, index, cell, ctrl, shift):
        words = self.vocabulary.rows_words()
        if index < 0 or index >= len(words):
            return
        word = words[index]
        if not word:
            return
        if cell == "speaker":
            speak(word)
            return
        if cell == "action":
            self._on_action_clicked(word)
            return
        anchor = self._selection_anchor
        anchor_index = words.index(anchor) if anchor in words else index
        if shift:
            first, last = sorted((anchor_index, index))
            self.selected = {item for item in words[first:last + 1] if item}
        elif ctrl:
            if word in self.selected:
                self.selected.discard(word)
            else:
                self.selected.add(word)
            self._selection_anchor = word
        else:
            self.selected = {word}
            self._selection_anchor = word
        self.vocabulary.set_selected_words(self.selected)
        self._update_selection_ui()

    def _on_group_row_pressed(self, index, ctrl, shift):
        words = self.vocabulary.group_words(index)
        if not words:
            return
        if ctrl:
            if all(word in self.selected for word in words):
                self.selected.difference_update(words)
            else:
                self.selected.update(words)
        elif shift:
            self.selected.update(words)
        else:
            self.selected = set(words)
        self._selection_anchor = words[0]
        self.vocabulary.set_selected_words(self.selected)
        self._update_selection_ui()

    def _on_rows_dragged(self, start, end):
        words = self.vocabulary.rows_words()
        first, last = sorted((int(start), int(end)))
        first = max(0, first)
        last = min(len(words) - 1, last)
        if first > last:
            return
        self.selected = {item for item in words[first:last + 1] if item}
        self.vocabulary.set_selected_words(self.selected)
        self._update_selection_ui()

    def toggle_grouping(self):
        self.grouped = not self.grouped
        self.selected.clear()
        self.vocabulary.set_grouped(self.grouped)
        self._refresh()

    def switch_tab(self, tab):
        if tab not in ("all", "learned"):
            return
        self.current_tab = tab
        self.vocabulary.set_current_tab(tab)
        self.selected.clear()
        self.last_click_word = None
        self._refresh()

    def _on_query_changed(self, text):
        self.query = text
        self.vocabulary.set_filter_text(text)
        self.selected.clear()
        self.vocabulary.set_selected_words(self.selected)
        self._refresh()

    def clear_search(self):
        self.query = ""
        self.vocabulary.set_filter_text("")
        self.selected.clear()
        self.vocabulary.set_selected_words(self.selected)
        self.vocabulary.focusFilter()
        self._refresh()

    def sort_by(self, column):
        if column not in ("word", "count", "translation"):
            return
        if column == self.sort_column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = column == "count"
        self._refresh()

    def _on_word_clicked(self, word):
        if word == self.last_click_word:
            self.last_occurrence += 1
        else:
            self.last_occurrence = 0
            self.last_click_word = word
        self._jump_to_word(word, self.last_occurrence)

    def _on_translation_clicked(self, word):
        matched_word, definition = self.service.entry(word)
        if not definition:
            return
        title = word if word == matched_word else f"{word} → {matched_word}"
        self.dialogs.show_translation(
            self._tr("Translation: {title}", title=title), definition
        )

    def _on_action_clicked(self, word):
        if self.current_tab == "all":
            self.service.mark_learned([word])
        else:
            self.service.mark_unlearned([word])
        self.selected.discard(word)
        self._refresh()
        self.source.set_status_text(self._tr("Updated '{word}'.", word=word))

    def _on_group_action_clicked(self, words):
        words = {word for word in words if word}
        if not words:
            return
        if self.current_tab == "all":
            self.service.mark_learned(words)
            message = self._tr(
                "Marked {count} words as learned.", count=len(words)
            )
        else:
            self.service.mark_unlearned(words)
            message = self._tr(
                "Moved {count} words back to the learning list.", count=len(words)
            )
        self.selected.difference_update(words)
        self._refresh()
        self.source.set_status_text(message)

    def toggle_selected(self):
        if self.current_tab == "all":
            self.learn_selected()
        else:
            self.unlearn_selected()

    def learn_selected(self):
        words = set(self.selected)
        self.service.mark_learned(words)
        self.selected.clear()
        self._refresh()
        self.source.set_status_text(self._tr(
            "Marked {count} words as learned.", count=len(words)
        ))

    def unlearn_selected(self):
        words = set(self.selected)
        self.service.mark_unlearned(words)
        self.selected.clear()
        self._refresh()
        self.source.set_status_text(self._tr(
            "Moved {count} words back to the learning list.", count=len(words)
        ))

    def remove_selected(self):
        words = set(self.selected)
        if not words:
            return
        if not self._ask_yes_no(
            self._tr("Remove words"),
            self._tr("Remove {count} words from this workspace?", count=len(words)),
        ):
            return
        self.service.remove(words)
        self.selected.clear()
        self._refresh()
        self.source.set_status_text(self._tr(
            "Removed {count} words.", count=len(words)
        ))

    def clear_selection(self):
        self.selected.clear()
        self.vocabulary.set_selected_words(self.selected)
        self._update_selection_ui()

    def _select_all(self):
        self.selected = {word for word, _count in self.rows_data}
        self.vocabulary.set_selected_words(self.selected)
        self._update_selection_ui()

    def _on_escape(self):
        if self.dialogs.dialogVisible:
            buttons = self.dialogs.dialogButtons
            if buttons:
                self.dialogs.dialogButtonClicked(len(buttons) - 1)
            return
        if self.dialogs.infoVisible:
            self.dialogs.closeInfo()
            return
        if self.dialogs.translationVisible:
            self.dialogs.closeTranslation()
            return
        if self.query:
            self.clear_search()
        else:
            self.clear_selection()

    # ------------------------------------------------------------------
    # Occurrence highlighting
    # ------------------------------------------------------------------
    def _find_word_positions(self, word, content):
        positions = []
        lowered = content.lower()
        target = word.lower()
        if not target:
            return positions
        start = 0
        while True:
            index = lowered.find(target, start)
            if index == -1:
                break
            end = index + len(target)
            before = content[index - 1] if index > 0 else ""
            after = content[end] if end < len(content) else ""
            if not WORD_CHAR_RE.match(before or " ") and not WORD_CHAR_RE.match(after or " "):
                positions.append((index, end))
            start = end
        return positions

    def _jump_to_word(self, word, occurrence=0):
        content = self.source.sourceText
        positions = self._find_word_positions(word, content)
        if not positions:
            self.source.clear_highlights()
            self.source.set_status_text(self._tr(
                "'{word}' is not present in the current source text.", word=word
            ))
            return
        current = positions[occurrence % len(positions)]
        current_utf16 = self.source.apply_highlights(positions, current)
        if current_utf16 >= 0:
            self.source.scroll_to_position(current_utf16)
        self.source.set_status_text(self._tr(
            "'{word}': occurrence {occurrence} of {total}",
            word=word, occurrence=occurrence % len(positions) + 1, total=len(positions),
        ))

    # ------------------------------------------------------------------
    # Dialogs and file prompts
    # ------------------------------------------------------------------
    def _run_dialog(self, kind, title, text, buttons):
        loop = QEventLoop()
        result = {"index": -1}

        def on_result(index):
            result["index"] = index
            if loop.isRunning():
                loop.quit()

        self.dialogs.dialogResult.connect(on_result)
        self.dialogs.show_dialog(kind, title, text, buttons)
        loop.exec()
        self.dialogs.dialogResult.disconnect(on_result)
        return result["index"]

    def _show_info(self, title, text):
        self._run_dialog("info", title, text, [self._tr("OK")])

    def _show_warning(self, title, text):
        self._run_dialog("warning", title, text, [self._tr("OK")])

    def _show_error(self, title, text):
        self._run_dialog("error", title, text, [self._tr("OK")])

    def _ask_yes_no(self, title, text):
        return self._run_dialog(
            "question", title, text, [self._tr("Yes"), self._tr("No")]
        ) == 0

    def _ask_file(self, save, title, filters, suffix="", initial_file=""):
        loop = QEventLoop()
        result = {"path": ""}

        def on_finished(accepted, path):
            result["path"] = path if accepted else ""
            if loop.isRunning():
                loop.quit()

        self.dialogs.fileDialogFinished.connect(on_finished)
        self.dialogs.show_file_dialog(save, title, filters, suffix, initial_file)
        loop.exec()
        self.dialogs.fileDialogFinished.disconnect(on_finished)
        return result["path"]

    def show_app_info(self):
        sections = (
            (
                "About EnText (https://github.com/valadyan/entextLocal)",
                "EnText creates a frequency-sorted vocabulary from documents or pasted text. You can edit the source, track learned words, view translations, and import or export CSV tables.",
            ),
            (
                "How to use",
                "1. Open a document or paste text into the source editor.\n2. Press Rescan text or F5 after editing.\n3. Click a word to find its occurrences; click a translation for the full entry.\n4. Select words to mark them learned, return them to the learning list, or remove them.",
            ),
            (
                "Shortcuts",
                "Ctrl+O — open document\nCtrl+S — export CSV\nCtrl+N — new workspace\nCtrl+F — filter words\nF5 — rescan text\nCtrl+A — select all visible words\nDelete — remove selected words\nEscape — clear filter or selection\nCtrl + / - / 0 — zoom in, out, or reset",
            ),
        )
        content = "\n\n".join(
            f"{self._tr(heading)}\n{self._tr(body)}" for heading, body in sections
        )
        self.dialogs.show_info(self._tr("Info"), content)

    # ------------------------------------------------------------------
    # Document and workspace operations
    # ------------------------------------------------------------------
    def _confirm_discard(self):
        if not self.service.counts and not self.source.sourceText.strip():
            return True
        return self._ask_yes_no(
            self._tr("Replace workspace"),
            self._tr(
                "Replace the current text and word counts? Your previous session is saved only when the app closes."
            ),
        )

    def new_workspace(self):
        if not self._confirm_discard():
            return
        self.service.clear()
        self.source_path = ""
        self.selected.clear()
        self.query = ""
        self.vocabulary.set_filter_text("")
        self._set_source_text("")
        self._reset_range()
        self._refresh()
        self.source.set_status_text(self._tr("New workspace ready."))

    def open_document(self):
        if self.dialogs.busy:
            return
        if not self._confirm_discard():
            return
        filters = [
            f"{self._tr(label)} ({patterns})"
            for label, patterns in self.service.file_types
        ]
        path = self._ask_file(False, self._tr("Open document"), filters)
        if path:
            self._start_open_document(path)

    def open_document_path(self, path):
        if self.dialogs.busy or not path:
            return
        if not self._confirm_discard():
            return
        self._start_open_document(path)

    def _start_open_document(self, path):
        self._pending_path = path
        name = os.path.basename(path)
        self.dialogs.set_busy(True, self._tr("Loading {name}...", name=name))
        worker = DocumentExtractWorker(self.service, path, self.language, self)
        self._worker = worker
        worker.extracted.connect(self._on_document_extracted)
        worker.failed.connect(self._on_document_failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    @Slot(str)
    def _on_document_extracted(self, text):
        self.dialogs.set_busy(True, self._tr("Preparing dictionary"))
        QTimer.singleShot(0, lambda: self._finish_open_document(text))

    @Slot(object)
    def _on_document_failed(self, error):
        self._pending_path = None
        self.dialogs.set_busy(False)
        if isinstance(error, (ValueError, OSError)):
            message = str(error)
        else:
            message = self._tr("The document could not be parsed:\n{error}", error=error)
        self._show_error(self._tr("Open document"), message)

    def _finish_open_document(self, text):
        path = self._pending_path
        self._pending_path = None
        if path is None:
            self.dialogs.set_busy(False)
            return
        name = os.path.basename(path)
        if not text.strip():
            self.dialogs.set_busy(False)
            self._show_warning(
                self._tr("Open document"),
                self._tr(
                    "No text could be extracted from {name}.\n\nIf this is a scanned PDF, OCR is required first.",
                    name=name,
                ),
            )
            return
        self.service.clear()
        unique_count = self.service.replace_text(text)
        if not unique_count:
            self.dialogs.set_busy(False)
            self._show_warning(
                self._tr("Scan document"), self._tr("No words found in the text.")
            )
            return
        self.source_path = path
        self.current_tab = "all"
        self.vocabulary.set_current_tab("all")
        self.selected.clear()
        self.query = ""
        self.vocabulary.set_filter_text("")
        self._set_source_text(text)
        self._reset_range()
        self._refresh()
        self.source.set_status_text(self._tr(
            "Loaded {name}: {unique} unique words, {occurrences} occurrences.",
            name=name, unique=unique_count,
            occurrences=sum(self.service.counts.values()),
        ))
        self.dialogs.set_busy(False)

    def rescan_text(self):
        text = self.source.sourceText
        if not text.strip():
            self._show_info(
                self._tr("Rescan text"), self._tr("Paste or open some text first.")
            )
            return
        count = self.service.replace_text(text)
        if not count:
            self._show_warning(
                self._tr("Rescan text"), self._tr("No words found in the text.")
            )
            return
        self.selected.clear()
        self.source_dirty = False
        self.source.clear_highlights()
        self.source.set_line_count(self._line_count(text))
        self._update_source_stats()
        self._refresh()
        self.source.set_status_text(self._tr(
            "Scan complete: {count} unique words.", count=count
        ))

    def load_csv(self):
        filters = [
            f"{self._tr('CSV files')} (*.csv)",
            f"{self._tr('All files')} (*.*)",
        ]
        path = self._ask_file(False, self._tr("Import CSV"), filters)
        if not path:
            return
        try:
            counts = self.service.read_word_table(path)
        except (OSError, csv.Error) as error:
            self._show_error(
                self._tr("Import CSV"),
                self._tr("Failed to load the CSV file:\n{error}", error=error),
            )
            return
        learned = self.current_tab == "learned"
        self.service.merge_counts(counts, learned=learned, keep_existing=learned)
        self._refresh()
        self.source.set_status_text(self._tr(
            "Imported {count} words into the active tab.", count=len(counts)
        ))

    def save_csv(self):
        entries = self.service.tab_entries(self.current_tab, self.service.translations)
        if not entries:
            self._show_info(
                self._tr("Export CSV"),
                self._tr("The active tab has no words to export."),
            )
            return
        filters = [
            f"{self._tr('CSV files')} (*.csv)",
            f"{self._tr('All files')} (*.*)",
        ]
        initial_file = (
            f"{self.current_tab}_{datetime.now().strftime('%Y-%m-%d-%H-%M-%S')}.csv"
        )
        path = self._ask_file(
            True, self._tr("Export CSV"), filters, suffix="csv",
            initial_file=initial_file,
        )
        if not path:
            return
        try:
            self.service.write_word_table(path, [word for word, _ in entries])
        except OSError as error:
            self._show_error(
                self._tr("Export CSV"),
                self._tr("Failed to save the file:\n{error}", error=error),
            )
            return
        self.source.set_status_text(self._tr(
            "Exported {count} words to {path}.", count=len(entries), path=path
        ))

    # ------------------------------------------------------------------
    # Theme, language, zoom
    # ------------------------------------------------------------------
    def toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._apply_theme()

    def _apply_theme(self):
        self.palette = palette_for(self.theme_name)
        self.window.set_palette(self.theme_name, self.scale)
        self.source.set_highlight_colors(
            self.palette["highlight"], self.palette["current"]
        )
        self._update_theme_button()
        self.window.apply_titlebar_color()

    def _update_theme_button(self):
        self.source.set_theme_button_text(self._tr(
            "Use light theme" if self.theme_name == "dark" else "Use dark theme"
        ))

    def toggle_language(self):
        self.language = "ru" if self.language == "en" else "en"
        self.window.set_texts(self.language)
        self._sync_dictionary_ui()
        self._update_theme_button()
        self._update_language_button()
        self._refresh()

    def _update_language_button(self):
        self.source.set_language_button_text(
            "EN" if self.language == "ru" else "RU"
        )

    def _zoom_by(self, direction):
        self._set_scale(round(self.scale + direction * 0.1, 2))

    def _zoom_reset(self):
        self._set_scale(1.0)

    def _on_zoom_wheel(self, delta):
        if delta == 0:
            return
        self._zoom_by(1 if delta > 0 else -1)

    def _set_scale(self, value):
        value = max(0.5, min(3.0, float(value)))
        if abs(value - self.scale) < 0.001:
            return
        self.scale = value
        self.window.set_palette(self.theme_name, self.scale)

    # ------------------------------------------------------------------
    # Session persistence
    # ------------------------------------------------------------------
    def _save_state(self):
        state = self.service.make_session_state(
            geometry=self.window.geometry_string(),
            text=self.source.sourceText,
            counts=dict(self.service.counts),
            learned=self.service.learned,
            current_tab=self.current_tab,
            theme_name=self.theme_name,
            scale=self.scale,
            source_path=self.source_path,
            translation_dictionary=self.service.translator.dictionary_name,
            language=self.language,
            range_start=self.range_start,
            range_end=self.range_end,
            sort_column=self.sort_column,
            sort_reverse=self.sort_reverse,
        )
        try:
            self.service.save_state(state)
        except OSError as error:
            self._show_warning(
                self._tr("Session"),
                self._tr("Failed to save \"{path}\":\n{error}", path=STATE_FILE, error=error),
            )

    def _on_close(self):
        if self._startup_pending:
            self.dialogs.set_busy(False)
            self.window.finish_close()
            return
        self._save_state()
        self.window.finish_close()