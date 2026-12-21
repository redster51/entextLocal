import os
import re

from .localization import tr


TOKEN_RE = re.compile(r"[^\W_]+(?:-[^\W_]+)*")
DIGIT_RE = re.compile(r"\d")
WORD_CHAR_RE = re.compile(r"(?:[^\W\d_]|-)")

FILE_TYPES = [
    (
        "Books and documents",
        "*.txt *.text *.md *.markdown *.rtf *.pdf *.docx *.epub "
        "*.html *.htm *.xhtml *.lit *.log *.srt",
    ),
    ("Text files", "*.txt *.text *.log *.md"),
    ("PDF", "*.pdf"),
    ("DOCX", "*.docx"),
    ("EPUB", "*.epub"),
    ("RTF", "*.rtf"),
    ("HTML", "*.html *.htm *.xhtml"),
    ("LIT (convert first)", "*.lit"),
    ("All files", "*.*"),
]

PLAIN_TEXT_EXTENSIONS = {
    "", ".txt", ".text", ".log", ".md", ".markdown", ".csv", ".tsv",
    ".json", ".xml", ".yml", ".yaml", ".py", ".js", ".ts", ".c", ".h",
    ".cpp", ".java", ".cs", ".go", ".rs", ".rb", ".php", ".sh", ".bat",
    ".ini", ".cfg", ".conf", ".srt", ".tex",
}


def extract_words(text):
    return [
        match.group(0).lower()
        for match in TOKEN_RE.finditer(text)
        if not DIGIT_RE.search(match.group(0))
    ]


def _read_text_bytes(path):
    with open(path, "rb") as file:
        raw = file.read()
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "cp1251", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _html_to_text(raw):
    import html2text

    converter = html2text.HTML2Text()
    converter.ignore_links = True
    converter.ignore_images = True
    return converter.handle(raw)


def _extract_pdf(path):
    import pymupdf

    parts = []
    with pymupdf.open(path) as document:
        for page in document.pages():
            try:
                parts.append(page.get_text() or "")
            except Exception:
                parts.append("")
    return "\n".join(parts)


def _extract_docx(path):
    import docx

    document = docx.Document(path)
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


def _extract_epub(path):
    import ebooklib
    from ebooklib import epub

    book = epub.read_epub(path)
    parts = []
    for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
        try:
            raw = item.get_content().decode("utf-8", errors="replace")
        except Exception:
            continue
        parts.append(_html_to_text(raw))
    return "\n".join(parts)


def _extract_rtf(path):
    from striprtf.striprtf import rtf_to_text

    return rtf_to_text(_read_text_bytes(path))


def extract_text_from_file(path, language="en"):
    extension = os.path.splitext(path)[1].lower()
    if extension in PLAIN_TEXT_EXTENSIONS:
        return _read_text_bytes(path)
    if extension == ".pdf":
        return _extract_pdf(path)
    if extension == ".docx":
        return _extract_docx(path)
    if extension == ".epub":
        return _extract_epub(path)
    if extension == ".rtf":
        return _extract_rtf(path)
    if extension in (".html", ".htm", ".xhtml"):
        return _html_to_text(_read_text_bytes(path))
    if extension == ".lit":
        raise ValueError(tr(
            language,
            "LIT files are not supported directly.\n"
            "Convert the file to TXT or HTML first, for example with Calibre:\n\n"
            "ebook-convert \"book.lit\" \"book.txt\"",
        ))
    try:
        return _read_text_bytes(path)
    except OSError as error:
        raise ValueError(tr(
            language, "Unsupported file type '{extension}': {error}",
            extension=extension, error=error,
        ))