from collections import Counter


class VocabularyPresenter:
    def __init__(self, state, service, source, vocabulary):
        self.state = state
        self.service = service
        self.source = source
        self.vocabulary = vocabulary

    def refresh(self):
        tr = self.state.tr
        translations = self.service.update_translations()
        scope = self._range_counts()
        self.update_tab_labels(scope)
        self.update_sort_headings()
        entries = self.service.entries(
            self.state.current_tab, self.state.query, translations,
            self.state.sort_column, self.state.sort_reverse, scope,
        )
        visible_words = {word for word, _count in entries}
        if self.source.matchInfo and self.state.last_click_word not in visible_words:
            self.source.clear_highlights()
            self.source.set_status_text("")
            self.state.last_click_word = None
        self.state.selected.intersection_update(visible_words)
        self.state.rows_data = entries
        action_label = tr(
            "Move back" if self.state.current_tab == "learned" else "I know"
        )
        rows = []
        for word, count in entries:
            translation = translations.get(word, "")
            if self.state.grouped:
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
                "selected": word in self.state.selected,
                "lemma": lemma,
                "lemma_translation": lemma_translation or "—",
            })
        self.vocabulary.set_model_rows(rows)
        self.update_stats(scope)
        self.update_selection_ui()

    def _range_counts(self):
        text = self.state.range.text_value(self.source.sourceText)
        if text is None:
            return None
        return dict(Counter(self.service.extract_words(text)))

    def update_tab_labels(self, scope=None):
        tr = self.state.tr
        counts = self.service.counts
        learned = self.service.learned
        if scope is None:
            to_learn_words = [word for word in counts if word not in learned]
        else:
            to_learn_words = [
                word for word in scope if word in counts and word not in learned
            ]
        learned_words = learned
        if self.state.grouped:
            to_learn = len({self.service.lemma(word) for word in to_learn_words})
            learned_count = len({
                self.service.lemma(word) for word in learned_words
            })
        else:
            to_learn = len(to_learn_words)
            learned_count = len(learned_words)
        self.vocabulary.set_tab_labels(
            f"{tr('To learn')}  {to_learn}",
            f"{tr('Learned')}  {learned_count}",
        )

    def update_sort_headings(self):
        tr = self.state.tr
        labels = {
            "word": tr("Word"),
            "count": tr("Count"),
            "translation": tr("Translation"),
        }
        headers = {}
        for column, label in labels.items():
            suffix = ""
            if column == self.state.sort_column:
                suffix = "  ▼" if self.state.sort_reverse else "  ▲"
            headers[column] = label + suffix
        self.vocabulary.set_sort_state(
            headers["word"], headers["count"], headers["translation"],
            tr("Action"),
        )

    def update_stats(self, scope=None):
        tr = self.state.tr
        if not self.service.counts:
            self.vocabulary.set_stats_text(tr("Your word list is empty"))
            self.vocabulary.set_empty_text(tr("Words will appear here after scanning."))
            return
        translations = self.service.translations
        totals = self.service.totals(
            self.state.current_tab, self.state.query, translations, scope,
            visible_occurrences=sum(count for _, count in self.state.rows_data),
        )
        if not self.state.rows_data:
            self.vocabulary.set_empty_text(
                tr("No matches") if self.state.query.strip() else tr("Nothing here yet")
            )
        else:
            self.vocabulary.set_empty_text("")
        translated = sum(
            bool(translations.get(word)) for word, _count in self.state.rows_data
        )
        text = tr(
            "{occurrences} occurrences · {translated} translated",
            occurrences=totals["visible_occurrences"], translated=translated,
        )
        if self.state.query.strip():
            text += tr(" · of {total} total", total=totals["total_words"])
        if scope is not None and self.state.current_tab == "all":
            text += tr(" · selection")
        self.vocabulary.set_stats_text(text)

    def update_selection_ui(self):
        tr = self.state.tr
        count = len(self.state.selected)
        has_selection = count > 0
        primary_text = tr("I know" if self.state.current_tab == "all" else "Move back")
        self.vocabulary.set_action_buttons(
            primary_text, has_selection, has_selection, has_selection
        )
        if has_selection:
            self.vocabulary.set_selection_text(
                tr("Selected: {count} · Esc to clear", count=count)
            )
        else:
            self.vocabulary.set_selection_text("")
