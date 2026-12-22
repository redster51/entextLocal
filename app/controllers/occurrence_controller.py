import re
from html import escape

from ..core.documents import DIGIT_RE, TOKEN_RE
from ..core.translations import NUMBER_STRIP_RE, short_translation
from .occurrences import find_word_positions


def context_excerpt(content, start, end):
    """Bound the work and the preview even for a book without line breaks."""
    before = content[max(0, start - 100):start]
    after = content[end:end + 100]
    lead = re.split(r"[.!?。！？\n]", before)[-1].lstrip()
    tail = re.split(r"(?<=[.!?。！？\n])", after, maxsplit=1)[0].rstrip()
    if start > len(before) and lead == before:
        lead = "…" + lead
    if end + len(after) < len(content) and tail == after:
        tail += "…"
    return escape(lead), escape(content[start:end]), escape(tail)


def other_translations(definition):
    """Preview distinct alternatives from the entry, leaving the full text intact."""
    if not definition:
        return ""
    seen = {short_translation(definition).casefold()}
    alternatives = []
    for line in definition.splitlines():
        if not short_translation(line):
            continue
        line = re.sub(r"\s+\d+\.\s*$", "", NUMBER_STRIP_RE.sub("", line))
        for sense in re.split(r"[,;]", line):
            value = sense.strip().replace("[[", "").replace("]]", "")
            key = value.replace("\u0301", "").casefold()
            if key and key not in seen:
                seen.add(key)
                alternatives.append(value)
                if len(alternatives) == 3:
                    return " · ".join(alternatives)
    return " · ".join(alternatives)


class OccurrenceController:
    def __init__(self, state, source, service):
        self.state = state
        self.source = source
        self.service = service

    def word_at(self, position):
        text = self.source.sourceText
        if not 0 <= position <= len(text):
            return None
        start = position
        while start and (text[start - 1].isalnum() or text[start - 1] == "-"):
            start -= 1
        match = TOKEN_RE.match(text, start)
        if not match or position > match.end() or DIGIT_RE.search(match[0]):
            return None
        return match[0].lower(), start

    def on_word_clicked(self, word):
        previous = self.state.last_click_word
        self.jump_to_word(word, self.state.last_occurrence + 1 if previous == word else 0)

    def step(self, direction):
        if self.source.matchInfo.get("total"):
            self.jump_to_word(self.state.last_click_word, self.state.last_occurrence + direction)

    def update_status(self, info=None):
        if info is None:
            info = self.source.matchInfo
        if not info:
            self.source.set_status_text("")
            return
        if info["total"]:
            status = self.state.tr(
                "'{word}': occurrence {occurrence} of {total}",
                word=info["word"], occurrence=info["index"], total=info["total"],
            )
        else:
            status = self.state.tr(
                "'{word}' is not present in the current source text.", word=info["word"]
            )
        self.source.set_match_info(dict(info, status=status))
        self.source.set_status_text(status)

    def jump_to_word(self, word, occurrence=0, start=None):
        content = self.source.sourceText
        positions = find_word_positions(word, content)
        self.state.last_click_word = word
        _, definition = self.service.entry(word)
        info = {"word": word, "total": len(positions), "summary": other_translations(definition)}
        if not positions:
            self.source.clear_highlights()
            self.update_status(info)
            return
        if start is not None:
            occurrence = next((i for i, pos in enumerate(positions) if pos[0] == start), 0)
        occurrence %= len(positions)
        self.state.last_occurrence = occurrence
        current = positions[occurrence]
        before, hit, after = context_excerpt(content, *current)
        info.update(index=occurrence + 1, before=before, hit=hit, after=after)
        self.update_status(info)
        current_utf16 = self.source.apply_highlights(positions, current)
        if start is None and current_utf16 >= 0:
            self.source.scroll_to_position(current_utf16)
