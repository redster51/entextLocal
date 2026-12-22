class VocabularyController:
    def __init__(self, state, service, source, vocabulary, presenter, prompts, dialogs):
        self.state = state
        self.service = service
        self.source = source
        self.vocabulary = vocabulary
        self.presenter = presenter
        self.prompts = prompts
        self.dialogs = dialogs

    def refresh(self):
        self.presenter.refresh()

    def on_row_pressed(self, index, cell, ctrl, shift):
        words = self.vocabulary.rows_words()
        if index < 0 or index >= len(words):
            return
        word = words[index]
        if not word:
            return
        if cell == "speaker":
            self.vocabulary.speakRow(index)
            return
        if cell == "action":
            self.on_action_clicked(word)
            return
        anchor = self.state.selection_anchor
        anchor_index = words.index(anchor) if anchor in words else index
        if shift:
            first, last = sorted((anchor_index, index))
            self.state.selected = {item for item in words[first:last + 1] if item}
        elif ctrl:
            if word in self.state.selected:
                self.state.selected.discard(word)
            else:
                self.state.selected.add(word)
            self.state.selection_anchor = word
        else:
            self.state.selected = {word}
            self.state.selection_anchor = word
        self.vocabulary.set_selected_words(self.state.selected)
        self.presenter.update_selection_ui()

    def on_group_row_pressed(self, index, ctrl, shift):
        words = self.vocabulary.group_words(index)
        if not words:
            return
        if ctrl:
            if all(word in self.state.selected for word in words):
                self.state.selected.difference_update(words)
            else:
                self.state.selected.update(words)
        elif shift:
            self.state.selected.update(words)
        else:
            self.state.selected = set(words)
        self.state.selection_anchor = words[0]
        self.vocabulary.set_selected_words(self.state.selected)
        self.presenter.update_selection_ui()

    def on_rows_dragged(self, start, end):
        words = self.vocabulary.rows_words()
        first, last = sorted((int(start), int(end)))
        first = max(0, first)
        last = min(len(words) - 1, last)
        if first > last:
            return
        self.state.selected = {item for item in words[first:last + 1] if item}
        self.vocabulary.set_selected_words(self.state.selected)
        self.presenter.update_selection_ui()

    def toggle_grouping(self):
        if self.source.matchInfo:
            self.source.set_status_text("")
        self.source.clear_highlights()
        self.state.last_click_word = None
        self.state.grouped = not self.state.grouped
        self.state.selected.clear()
        self.vocabulary.set_grouped(self.state.grouped)
        self.refresh()

    def switch_tab(self, tab):
        if tab not in ("all", "learned"):
            return
        self.state.current_tab = tab
        self.vocabulary.set_current_tab(tab)
        self.state.selected.clear()
        self.state.last_click_word = None
        self.refresh()

    def on_query_changed(self, text):
        self.state.query = text
        self.vocabulary.set_filter_text(text)
        self.state.selected.clear()
        self.vocabulary.set_selected_words(self.state.selected)
        self.refresh()

    def clear_search(self):
        self.state.query = ""
        self.vocabulary.set_filter_text("")
        self.state.selected.clear()
        self.vocabulary.set_selected_words(self.state.selected)
        self.vocabulary.focusFilter()
        self.refresh()

    def sort_by(self, column):
        if column not in ("word", "count", "translation"):
            return
        if column == self.state.sort_column:
            self.state.sort_reverse = not self.state.sort_reverse
        else:
            self.state.sort_column = column
            self.state.sort_reverse = column == "count"
        self.refresh()

    def on_translation_clicked(self, word):
        tr = self.state.tr
        matched_word, definition = self.service.entry(word)
        if not definition:
            return
        title = word if word == matched_word else f"{word} → {matched_word}"
        self.dialogs.show_translation(
            tr("Translation: {title}", title=title), definition
        )

    def on_action_clicked(self, word):
        if self.state.current_tab == "all":
            self.service.mark_learned([word])
        else:
            self.service.mark_unlearned([word])
        self.state.selected.discard(word)
        self.refresh()
        self.vocabulary.set_undo_word(word)
        self.source.set_status_text(self.state.tr("Updated '{word}'.", word=word))

    def undo_action(self):
        word = self.vocabulary.undoWord
        if not word:
            return
        if self.state.current_tab == "all":
            self.service.mark_unlearned([word])
        else:
            self.service.mark_learned([word])
        self.refresh()
        self.source.set_status_text("")
        index = self.vocabulary.model.reveal_word(word)
        if index >= 0:
            self.vocabulary.revealRowRequested.emit(index)

    def on_group_action_clicked(self, words):
        words = {word for word in words if word}
        if not words:
            return
        if self.state.current_tab == "all":
            self.service.mark_learned(words)
            message = self.state.tr(
                "Marked {count} words as learned.", count=len(words)
            )
        else:
            self.service.mark_unlearned(words)
            message = self.state.tr(
                "Moved {count} words back to the learning list.", count=len(words)
            )
        self.state.selected.difference_update(words)
        self.refresh()
        self.source.set_status_text(message)

    def toggle_selected(self):
        if self.state.current_tab == "all":
            self.learn_selected()
        else:
            self.unlearn_selected()

    def learn_selected(self):
        words = set(self.state.selected)
        self.service.mark_learned(words)
        self.state.selected.clear()
        self.refresh()
        self.source.set_status_text(self.state.tr(
            "Marked {count} words as learned.", count=len(words)
        ))

    def unlearn_selected(self):
        words = set(self.state.selected)
        self.service.mark_unlearned(words)
        self.state.selected.clear()
        self.refresh()
        self.source.set_status_text(self.state.tr(
            "Moved {count} words back to the learning list.", count=len(words)
        ))

    def remove_selected(self):
        words = set(self.state.selected)
        if not words:
            return
        tr = self.state.tr
        if not self.prompts.ask_yes_no(
            tr("Remove words"),
            tr("Remove {count} words from this workspace?", count=len(words)),
        ):
            return
        self.service.remove(words)
        self.state.selected.clear()
        self.refresh()
        self.source.set_status_text(tr(
            "Removed {count} words.", count=len(words)
        ))

    def clear_selection(self):
        self.state.selected.clear()
        self.vocabulary.set_selected_words(self.state.selected)
        self.presenter.update_selection_ui()

    def select_all(self):
        self.state.selected = {word for word, _count in self.state.rows_data}
        self.vocabulary.set_selected_words(self.state.selected)
        self.presenter.update_selection_ui()

    def on_escape(self):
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
        if self.state.query:
            self.clear_search()
        else:
            self.clear_selection()
            if self.source.matchInfo:
                self.source.clear_highlights()
                self.source.set_status_text("")
                self.state.last_click_word = None
