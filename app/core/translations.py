import gzip
import os
import re
import zlib

from ..config import resource_path


DICTS_DIR = "dicts"
DEFAULT_DICTIONARY = "eng-rus"
DICT_BASE64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
LANGUAGE_NAMES = {
    "cat": "Catalan", "ces": "Czech", "deu": "German", "ell": "Greek",
    "eng": "English", "fra": "French", "ita": "Italian", "jpn": "Japanese",
    "nld": "Dutch", "pol": "Polish", "rus": "Russian", "spa": "Spanish",
    "swe": "Swedish", "zho": "Chinese",
}
SIMPLEMMA_LANGUAGES = {
    "cat": "ca", "ces": "cs", "deu": "de", "ell": "el", "fra": "fr",
    "ita": "it", "nld": "nl", "pol": "pl", "spa": "es", "swe": "sv",
}
NUMBER_STRIP_RE = re.compile(r"^\s*\d+\.\s*")
LEADING_PAREN_RE = re.compile(r"^(?:\([^)]*\)\s*)+")
CYRILLIC_WORD_RE = re.compile(r"[\u0400-\u04ff][\u0400-\u04ff\u0301'’-]*")
_LEMMATIZER = None


def _english_lemmatizer():
    global _LEMMATIZER
    if _LEMMATIZER is None:
        from lemminflect import Lemmatizer

        _LEMMATIZER = Lemmatizer()
    return _LEMMATIZER


def preload_lemmatizer():
    try:
        _english_lemmatizer()
    except Exception:
        pass


def available_dictionaries():
    dictionaries = []
    try:
        entries = os.scandir(resource_path(DICTS_DIR))
    except OSError:
        return []
    with entries:
        for entry in entries:
            if not entry.is_dir():
                continue
            name = entry.name
            index_path = os.path.join(entry.path, name + ".index")
            data_path = os.path.join(entry.path, name + ".dict.dz")
            if not os.path.isfile(index_path) or not os.path.isfile(data_path):
                continue
            source, separator, target = name.partition("-")
            if separator and source in LANGUAGE_NAMES and target in LANGUAGE_NAMES:
                label = f"{LANGUAGE_NAMES[source]} → {LANGUAGE_NAMES[target]}"
            else:
                label = name
            dictionaries.append((name, label))
    return sorted(
        dictionaries, key=lambda item: (item[0] != DEFAULT_DICTIONARY, item[1])
    )


def _decode_dict_number(value):
    number = 0
    try:
        if not value:
            raise ValueError
        for character in value:
            number = number * 64 + DICT_BASE64_ALPHABET.index(character)
    except ValueError:
        raise ValueError(f"invalid base64 number {value!r}") from None
    return number


def lemma_candidates(word, source_language="eng"):
    if source_language == "eng":
        lemmatizer = _english_lemmatizer()
        candidates = []
        for upos in ("NOUN", "VERB", "ADJ", "ADV"):
            candidates.extend(lemmatizer.getLemma(word, upos=upos))
        return dict.fromkeys(candidates)
    language = SIMPLEMMA_LANGUAGES.get(source_language)
    if not language:
        return ()
    from simplemma import lemmatize

    return (lemmatize(word, lang=language),)


def lemma_of(word, source_language="eng", translations=None):
    word = str(word).lower()
    if source_language == "eng":
        candidates = []
        for candidate in lemma_candidates(word, "eng"):
            candidate = str(candidate).lower()
            if candidate and candidate not in candidates:
                candidates.append(candidate)
        differing = [candidate for candidate in candidates if candidate != word]
        if translations:
            for candidate in differing:
                if candidate in translations:
                    return candidate
        if differing:
            return differing[0]
        return word
    language = SIMPLEMMA_LANGUAGES.get(source_language)
    if not language:
        return word
    from simplemma import lemmatize

    lemma = str(lemmatize(word, lang=language) or "").lower()
    return lemma or word


def lookup_translation(word, translations, source_language="eng"):
    word = word.lower()
    if word in translations:
        return word, translations[word]
    for candidate in lemma_candidates(word, source_language):
        candidate = candidate.lower()
        if candidate in translations:
            return candidate, translations[candidate]
    return None, None


def short_translation(definition):
    for line in definition.splitlines():
        line = NUMBER_STRIP_RE.sub("", line)
        line = re.split(r"[,;]", line, maxsplit=1)[0].strip()
        line = LEADING_PAREN_RE.sub("", line)
        match = CYRILLIC_WORD_RE.match(line)
        if match:
            return match.group().replace("\u0301", "").strip("-'’")
    return ""


def _load_dict_translations(index_path, data_path):
    with gzip.open(data_path, "rb") as file:
        data = file.read()
    translations = {}
    with open(index_path, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, 1):
            try:
                word, encoded_offset, encoded_size = line.rstrip("\r\n").split("\t")
                offset = _decode_dict_number(encoded_offset)
                size = _decode_dict_number(encoded_size)
            except ValueError as error:
                raise ValueError(f"{index_path}: line {line_number}: {error}") from None
            end = offset + size
            if end > len(data):
                raise ValueError(
                    f"{index_path}: line {line_number}: entry exceeds dictionary data"
                )
            definition = data[offset:end].decode("utf-8").strip()
            word = word.lower()
            if word and definition:
                previous = translations.get(word)
                translations[word] = f"{previous}\n\n{definition}" if previous else definition
    return translations


def load_translations(dictionary_name=DEFAULT_DICTIONARY):
    if dictionary_name not in {name for name, _label in available_dictionaries()}:
        return {}, f'Unknown dictionary "{dictionary_name}".'
    base_path = resource_path(
        os.path.join(DICTS_DIR, dictionary_name, dictionary_name)
    )
    try:
        return _load_dict_translations(
            base_path + ".index", base_path + ".dict.dz"
        ), None
    except (OSError, ValueError, EOFError, zlib.error) as error:
        return {}, str(error)


class TranslationManager:
    def __init__(self, dictionary_name=DEFAULT_DICTIONARY):
        self.dictionaries = available_dictionaries()
        dictionary_names = {name for name, _label in self.dictionaries}
        if not isinstance(dictionary_name, str) or dictionary_name not in dictionary_names:
            dictionary_name = (
                DEFAULT_DICTIONARY if DEFAULT_DICTIONARY in dictionary_names
                else self.dictionaries[0][0] if self.dictionaries else ""
            )
        self.dictionary_name = dictionary_name
        self.full_translations = {}
        self.translations = {}
        self._entry_cache = {}
        self._lemma_cache = {}
        self._short_cache = {}
        self.error = None
        if dictionary_name:
            self.full_translations, self.error = load_translations(dictionary_name)
        else:
            self.error = 'No valid dictionaries found in "dicts".'

    @property
    def source_language(self):
        return self.dictionary_name.partition("-")[0]

    def dictionary_label(self, dictionary_name=None):
        name = self.dictionary_name if dictionary_name is None else dictionary_name
        return next(
            (label for candidate, label in self.dictionaries if candidate == name), ""
        )

    def switch(self, dictionary_name):
        translations, error = load_translations(dictionary_name)
        if error:
            return error
        self.dictionary_name = dictionary_name
        self.full_translations = translations
        self.translations = {}
        self._entry_cache.clear()
        self._lemma_cache.clear()
        self._short_cache.clear()
        self.error = None
        return None

    def _entry(self, word):
        key = (self.dictionary_name, word)
        entry = self._entry_cache.get(key)
        if entry is None:
            entry = lookup_translation(
                word, self.full_translations, source_language=self.source_language
            )
            self._entry_cache[key] = entry
        return entry

    def entry(self, word):
        return self._entry(word)

    def lemma(self, word):
        word = str(word).lower()
        key = (self.dictionary_name, word)
        cached = self._lemma_cache.get(key)
        if cached is None:
            cached = lemma_of(word, self.source_language, self.full_translations)
            self._lemma_cache[key] = cached
        return cached

    def _short(self, word):
        key = (self.dictionary_name, word)
        short = self._short_cache.get(key)
        if short is None:
            short = short_translation(self._entry(word)[1] or "")
            self._short_cache[key] = short
        return short

    def warm(self, words):
        for word in words:
            self._short(word)

    def update(self, words):
        translations = {}
        for word in words:
            translations[word] = self._short(word)
        self.translations = translations
        return translations