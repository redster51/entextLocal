import csv
import json
import os

from ..config import MACOS_BUNDLE, STATE_FILE


def normalize_state(state):
    if not isinstance(state, dict):
        state = {}
    theme_name = state.get("theme", "light")
    if theme_name not in ("light", "dark"):
        theme_name = "light"
    try:
        scale = max(0.5, min(3.0, float(state.get("scale", 1.0))))
    except (TypeError, ValueError):
        scale = 1.0
    current_tab = state.get("current_tab", "all")
    if current_tab not in ("all", "learned"):
        current_tab = "all"
    language = state.get("language", "en")
    if language not in ("en", "ru"):
        language = "en"
    try:
        range_start = int(state.get("range_start", 1))
    except (TypeError, ValueError):
        range_start = 1
    if range_start < 1:
        range_start = 1
    range_end = state.get("range_end")
    if range_end is not None:
        try:
            range_end = int(range_end)
        except (TypeError, ValueError):
            range_end = None
        else:
            if range_end < range_start:
                range_end = None
    geometry = state.get("geometry", "")
    text = state.get("text", "")
    source_path = state.get("source_path", "")
    sort_column = state.get("sort_column", "count")
    if sort_column not in ("word", "count", "translation"):
        sort_column = "count"
    sort_reverse = state.get("sort_reverse", True)
    if not isinstance(sort_reverse, bool):
        sort_reverse = True
    return {
        "geometry": geometry if isinstance(geometry, str) and geometry else "1280x760",
        "text": text if isinstance(text, str) else "",
        "dictionary": state.get("dictionary", {}),
        "learned": state.get("learned", []),
        "current_tab": current_tab,
        "theme": theme_name,
        "scale": scale,
        "source_path": source_path if isinstance(source_path, str) else "",
        "translation_dictionary": state.get("translation_dictionary"),
        "language": language,
        "range_start": range_start,
        "range_end": range_end,
        "sort_column": sort_column,
        "sort_reverse": sort_reverse,
    }


def make_session_state(
    geometry, text, counts, learned, current_tab, theme_name, scale, source_path,
    translation_dictionary, language="en", range_start=1, range_end=None,
    sort_column="count", sort_reverse=True,
):
    return {
        "geometry": geometry,
        "text": text,
        "dictionary": counts,
        "learned": sorted(learned),
        "current_tab": current_tab,
        "theme": theme_name,
        "scale": scale,
        "source_path": source_path,
        "translation_dictionary": translation_dictionary,
        "language": language,
        "range_start": range_start,
        "range_end": range_end,
        "sort_column": sort_column,
        "sort_reverse": sort_reverse,
    }


def load_state(state_file=STATE_FILE):
    try:
        with open(state_file, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, json.JSONDecodeError):
        return {}


def save_state(state, state_file=STATE_FILE):
    if MACOS_BUNDLE and state_file == STATE_FILE:
        os.makedirs(os.path.dirname(state_file), mode=0o700, exist_ok=True)
    temporary_path = state_file + ".tmp"
    with open(temporary_path, "w", encoding="utf-8") as file:
        json.dump(state, file, ensure_ascii=False, indent=2)
    os.replace(temporary_path, state_file)


def read_word_table(path):
    counts = {}
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        for row in csv.reader(file):
            if not row or row[0].strip().lower() == "word":
                continue
            word = row[0].strip().lower()
            if not word:
                continue
            try:
                count = max(0, int(row[1])) if len(row) > 1 and row[1].strip() else 0
            except ValueError:
                count = 0
            counts[word] = max(counts.get(word, 0), count)
    return counts


def write_word_table(path, words):
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["word"])
        for word in words:
            writer.writerow([word])
