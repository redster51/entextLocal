class LineRange:
    def __init__(self, start=1, end=None):
        self.start = start
        self.end = end
        self._text_cache = None

    def is_full(self):
        return self.start <= 1 and self.end is None

    def line_bounds(self, content):
        total = content.count("\n") + 1
        start = min(max(1, self.start), total)
        end = total if self.end is None else min(max(self.end, start), total)
        return start, end

    def text(self, content):
        start, end = self.line_bounds(content)
        lines = content.split("\n")
        total = len(lines)
        if end < total:
            return "\n".join(lines[start - 1:end])
        return "\n".join(lines[start - 1:])

    def text_value(self, content):
        if self.is_full():
            return None
        if self._text_cache is None:
            self._text_cache = self.text(content)
        return self._text_cache

    def set(self, start, end):
        self.start = max(1, int(start))
        self.end = None if int(end) <= 0 else int(end)
        self.invalidate()

    def reset(self):
        self.start = 1
        self.end = None

    def invalidate(self):
        self._text_cache = None