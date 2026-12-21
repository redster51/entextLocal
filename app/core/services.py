"""Application service facade for EnText.

Owns the vocabulary and translation state and exposes Qt-free operations used by
the controller: document scanning, CSV import/export, session persistence, and
vocabulary actions.
"""
from . import documents, storage, translations
from .library import WordLibrary
from .translations import TranslationManager, short_translation


class EnTextService:
    def __init__(self, state=None):
        if state is None:
            state = storage.load_state()
        state = storage.normalize_state(state)
        self.state = state
        self.library = WordLibrary(state["dictionary"], state["learned"])
        self.translator = TranslationManager(state["translation_dictionary"])
        self.file_types = documents.FILE_TYPES

    @property
    def counts(self):
        return self.library.counts

    @property
    def learned(self):
        return self.library.learned

    @property
    def translator_error(self):
        return self.translator.error

    def dictionaries(self):
        return self.translator.dictionaries

    def dictionary_label(self, dictionary_name):
        return self.translator.dictionary_label(dictionary_name)

    def switch_dictionary(self, dictionary_name):
        return self.translator.switch(dictionary_name)

    def update_translations(self):
        return self.translator.update(self.library.counts)

    def warm_translations(self, words):
        self.translator.warm(words)

    def preload_lemmatizer(self):
        translations.preload_lemmatizer()

    @property
    def translations(self):
        return self.translator.translations

    def entry(self, word):
        return self.translator.entry(word)

    def lemma(self, word):
        return self.translator.lemma(word)

    def lemma_translation(self, word, translations):
        lemma = self.translator.lemma(word)
        translation = translations.get(lemma, "")
        if not translation:
            _matched, definition = self.translator.entry(lemma)
            if definition:
                translation = short_translation(definition)
        return lemma, translation

    def entries(self, tab, query, translations, sort, reverse, scope):
        return self.library.entries(tab, query, translations, sort, reverse, scope)

    def totals(self, tab, query, translations, scope, visible_occurrences=None):
        return self.library.totals(
            tab, query, translations, scope=scope,
            visible_occurrences=visible_occurrences,
        )

    def tab_entries(self, tab, translations=None):
        return self.library.tab_entries(tab, translations)

    def replace_text(self, text):
        return self.library.replace_text(text)

    def merge_counts(self, counts, learned=False, keep_existing=False):
        self.library.merge_counts(counts, learned=learned, keep_existing=keep_existing)

    def mark_learned(self, words):
        self.library.mark_learned(words)

    def mark_unlearned(self, words):
        self.library.mark_unlearned(words)

    def remove(self, words):
        self.library.remove(words)

    def clear(self):
        self.library.clear()

    def extract_text(self, path, language):
        return documents.extract_text_from_file(path, language)

    def extract_words(self, text):
        return documents.extract_words(text)

    def read_word_table(self, path):
        return storage.read_word_table(path)

    def write_word_table(self, path, words):
        return storage.write_word_table(path, words)

    def load_state(self):
        return storage.load_state()

    def save_state(self, state):
        return storage.save_state(state)

    def make_session_state(self, **values):
        return storage.make_session_state(**values)

    def normalize_state(self, state):
        return storage.normalize_state(state)