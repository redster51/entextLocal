"""Source occurrence highlighting and character-position conversion helpers."""
from bisect import bisect_left

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat, QTextLayout


def astral_positions(text):
    """Indices of code points above the BMP (surrogate pairs in Qt strings)."""
    return [index for index, character in enumerate(text) if ord(character) > 0xFFFF]


def to_utf16_index(index, astral):
    return index + bisect_left(astral, index)


class SourceHighlighter(QSyntaxHighlighter):
    """Highlights ranges through text layouts; QSyntaxHighlighter repaints edits."""

    def __init__(self, document, highlight_color="#fff0a6", current_color="#ffd166"):
        super().__init__(document)
        self._starts = []
        self._ends = []
        self._current = ()
        self._highlight_color = highlight_color
        self._current_color = current_color
        self._highlight_format = QTextCharFormat()
        self._current_format = QTextCharFormat()
        self._update_formats()

    def _update_formats(self):
        self._highlight_format = QTextCharFormat()
        self._highlight_format.setFontUnderline(True)
        self._highlight_format.setUnderlineColor(QColor(self._highlight_color))
        self._current_format = QTextCharFormat()
        self._current_format.setBackground(QColor(self._current_color))
        self._current_format.setForeground(QColor("#22251d"))

    def set_colors(self, highlight_color, current_color):
        self._highlight_color = highlight_color
        self._current_color = current_color
        self._update_formats()
        self._apply_layout_formats()

    def set_ranges(self, ranges, current):
        ordered = sorted(
            (int(start), int(end)) for start, end in ranges if int(end) > int(start)
        )
        self._starts = [start for start, _end in ordered]
        self._ends = [end for _start, end in ordered]
        self._current = tuple(current) if current and len(current) == 2 else ()
        self._apply_layout_formats()

    def _block_ranges(self, block_start, block_end):
        result = []
        index = bisect_left(self._ends, block_start + 1)
        while index < len(self._starts) and self._starts[index] < block_end:
            start = max(self._starts[index], block_start)
            end = min(self._ends[index], block_end)
            if end > start:
                result.append((start - block_start, end - start, False))
            index += 1
        if self._current:
            start = max(self._current[0], block_start)
            end = min(self._current[1], block_end)
            if end > start:
                result.append((start - block_start, end - start, True))
        return result

    def _clear_layout_formats(self, document):
        block = document.begin()
        cleared = False
        while block.isValid():
            layout = block.layout()
            if layout is not None and layout.formats():
                layout.setFormats([])
                cleared = True
            block = block.next()
        return cleared

    def _apply_layout_formats(self):
        document = self.document()
        if document is None:
            return
        cleared = self._clear_layout_formats(document)
        if not self._starts and not self._current:
            if cleared:
                document.markContentsDirty(0, document.characterCount())
            return

        touched = {}
        for index, start in enumerate(self._starts):
            end = self._ends[index]
            block = document.findBlock(start)
            while block.isValid() and block.position() < end:
                touched.setdefault(block.blockNumber(), block)
                block = block.next()
        if self._current:
            block = document.findBlock(self._current[0])
            end = self._current[1]
            while block.isValid() and block.position() < end:
                touched.setdefault(block.blockNumber(), block)
                block = block.next()

        changed = cleared
        for number in sorted(touched):
            block = touched[number]
            layout = block.layout()
            if layout is None:
                continue
            block_start = block.position()
            block_end = block_start + block.length() - 1
            format_ranges = []
            for start, length, is_current in self._block_ranges(block_start, block_end):
                format_range = QTextLayout.FormatRange()
                format_range.start = start
                format_range.length = length
                format_range.format = (
                    self._current_format if is_current else self._highlight_format
                )
                format_ranges.append(format_range)
            if not format_ranges:
                continue
            layout.setFormats(format_ranges)
            changed = True
        if changed:
            document.markContentsDirty(0, document.characterCount())

    def highlightBlock(self, text):
        block = self.currentBlock()
        block_start = block.position()
        block_end = block_start + block.length() - 1
        if not self._starts and not self._current:
            return
        ranges = self._block_ranges(block_start, block_end)
        if not ranges:
            return
        for start, length, is_current in ranges:
            self.setFormat(
                start,
                length,
                self._current_format if is_current else self._highlight_format,
            )
