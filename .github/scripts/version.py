"""Read the project version, optionally computing its next release."""
import re
import sys
from pathlib import Path


def next_version(value, bump):
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", value):
        raise ValueError(f"Expected X.Y.Z in VERSION, got {value!r}")
    if not bump:
        return value
    index = ("Major", "Minor", "Patch").index(bump)
    parts = list(map(int, value.split(".")))
    parts[index] += 1
    parts[index + 1:] = [0] * (2 - index)
    return ".".join(map(str, parts))


if __name__ == "__main__":
    current = Path("VERSION").read_text(encoding="ascii").strip()
    print(next_version(current, sys.argv[1] if len(sys.argv) > 1 else ""))
