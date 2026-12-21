from .occurrences import find_word_positions


class OccurrenceController:
    def __init__(self, state, source):
        self.state = state
        self.source = source

    def on_word_clicked(self, word):
        if word == self.state.last_click_word:
            self.state.last_occurrence += 1
        else:
            self.state.last_occurrence = 0
            self.state.last_click_word = word
        self.jump_to_word(word, self.state.last_occurrence)

    def jump_to_word(self, word, occurrence=0):
        tr = self.state.tr
        content = self.source.sourceText
        positions = find_word_positions(word, content)
        if not positions:
            self.source.clear_highlights()
            self.source.set_status_text(tr(
                "'{word}' is not present in the current source text.", word=word
            ))
            return
        current = positions[occurrence % len(positions)]
        current_utf16 = self.source.apply_highlights(positions, current)
        if current_utf16 >= 0:
            self.source.scroll_to_position(current_utf16)
        self.source.set_status_text(tr(
            "'{word}': occurrence {occurrence} of {total}",
            word=word, occurrence=occurrence % len(positions) + 1, total=len(positions),
        ))