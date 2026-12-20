"""Source occurrence highlighting and character-position conversion helpers."""
from bisect import bisect_left

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat


def astral_positions(text):
    """Indices of code points above the BMP (surrogate pairs in Qt strings)."""
    return [index for index, character in enumerate(text) if ord(character) > 0xFFFF]


def to_utf16_index(index, astral):
    return index + bisect_left(astral, index)


class SourceHighlighter(QSyntaxHighlighter):
    """Highlights word occurrences without scanning all ranges in every block."""

    def __init__(self, document, highlight_color="#fff0a6", current_color="#ffd166"):
        super().__init__(document)
        self._starts = []
        self._ends = []
        self._current = ()
        self._highlight_color = highlight_color
        self._current_color = current_color

    def set_colors(self, highlight_color, current_color):
        self._highlight_color = highlight_color
        self._current_color = current_color
        self.rehighlight()

    def set_ranges(self, ranges, current):
        ordered = sorted(
            (int(start), int(end)) for start, end in ranges if int(end) > int(start)
        )
        self._starts = [start for start, _end in ordered]
        self._ends = [end for _start, end in ordered]
        self._current = tuple(current) if current and len(current) == 2 else ()
        self.rehighlight()

    def highlightBlock(self, text):
        block_start = self.currentBlock().position()
        block_end = block_start + len(text)
        if not self._starts and not self._current:
            return
        highlight_format = QTextCharFormat()
        highlight_format.setBackground(QColor(self._highlight_color))
        current_format = QTextCharFormat()
        current_format.setBackground(QColor(self._current_color))
        index = bisect_left(self._ends, block_start + 1)
        while index < len(self._starts) and self._starts[index] < block_end:
            start = self._starts[index]
            end = self._ends[index]
            if start < block_start:
                start = block_start
            if end > block_end:
                end = block_end
            if end > start:
                self.setFormat(start - block_start, end - start, highlight_format)
            index += 1
        if self._current:
            start, end = self._current
            if start < block_start:
                start = block_start
            if end > block_end:
                end = block_end
            if end > start:
                self.setFormat(start - block_start, end - start, current_format)