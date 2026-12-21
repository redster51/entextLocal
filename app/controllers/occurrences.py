from ..core.documents import WORD_CHAR_RE


def find_word_positions(word, content):
    positions = []
    lowered = content.lower()
    target = word.lower()
    if not target:
        return positions
    start = 0
    while True:
        index = lowered.find(target, start)
        if index == -1:
            break
        end = index + len(target)
        before = content[index - 1] if index > 0 else ""
        after = content[end] if end < len(content) else ""
        if not WORD_CHAR_RE.match(before or " ") and not WORD_CHAR_RE.match(after or " "):
            positions.append((index, end))
        start = end
    return positions