class DictionaryController:
    def __init__(self, state, service, source, prompts, refresh):
        self.state = state
        self.service = service
        self.source = source
        self.prompts = prompts
        self.refresh = refresh

    def _dictionary_label(self, dictionary_name):
        label = self.service.dictionary_label(dictionary_name)
        if " → " in label:
            source_label, _, target_label = label.partition(" → ")
            return f"{self.state.tr(source_label)} → {self.state.tr(target_label)}"
        return label

    def sync_ui(self):
        dictionaries = self.service.dictionaries()
        labels = [self._dictionary_label(name) for name, _label in dictionaries]
        current_name = self.service.translator.dictionary_name
        index = next(
            (position for position, (name, _label) in enumerate(dictionaries)
             if name == current_name),
            -1,
        )
        self.source.set_dictionary_labels(labels, index)

    def on_dictionary_changed(self, index):
        tr = self.state.tr
        dictionaries = self.service.dictionaries()
        if index < 0 or index >= len(dictionaries):
            self.sync_ui()
            return
        dictionary_name = dictionaries[index][0]
        if dictionary_name == self.service.translator.dictionary_name:
            return
        error = self.service.switch_dictionary(dictionary_name)
        if error:
            self.sync_ui()
            self.prompts.show_warning(
                tr("Translation dictionary"),
                tr(
                    "Failed to load \"{name}\":\n{error}\n\nThe previous dictionary is still active.",
                    name=dictionary_name, error=error,
                ),
            )
            return
        self.state.selected.clear()
        self.source.clear_highlights()
        self.state.last_click_word = None
        self.sync_ui()
        self.refresh()
        self.source.set_status_text(tr(
            "Using {dictionary}: {count} entries.",
            dictionary=self._dictionary_label(dictionary_name),
            count=len(self.service.translator.full_translations),
        ))

    def show_startup_warning(self):
        error = self.service.translator_error
        if error:
            tr = self.state.tr
            self.prompts.show_warning(
                tr("Translation dictionary"),
                tr(
                    "Failed to load \"{name}\":\n{error}\n\nTranslations will be empty.",
                    name=self.service.translator.dictionary_name, error=error,
                ),
            )
