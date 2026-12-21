# EnText

EnText is a local desktop application for building a frequency-sorted vocabulary from documents or pasted text. It helps you find word occurrences, review translations, track learned words, and import or export vocabulary tables. The interface is built with Qt Quick / QML on top of PySide6.

The application runs entirely on your computer. It has no network service, telemetry, or database.

### Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| Ctrl+O | Open a document |
| Ctrl+S | Export CSV |
| Ctrl+N | New workspace |
| Ctrl+F | Focus the vocabulary filter |
| F5 | Rescan edited source text |
| Ctrl+A | Select all visible vocabulary rows |
| Delete | Remove selected words after confirmation |
| Return | Mark selected words learned or return them to the learning list |
| Escape | Close a dialog, clear the filter, otherwise clear selection |
| Ctrl++ / Ctrl+- | Zoom in or out |
| Ctrl+0 | Reset zoom |
| Ctrl+mouse wheel | Zoom |

### Main features

- Extract words from text files, documents, ebooks, and pasted text.
- Edit source text and rescan it without losing learned status for words that remain.
- Sort and filter vocabulary by word, frequency, or translation.
- Click a word to highlight its occurrences in the source text; repeated clicks cycle through matches.
- Open complete dictionary entries for translated words.
- Right-click the source editor to open the context menu: standard editing actions plus **Speak selection**, which pronounces the selected text aloud (disabled when nothing is selected).
- Click the speaker icon at the start of a row to hear the word pronounced aloud.
- Hovering a table row tints it; hovering a translation underlines it.
- Group vocabulary rows by lemma with the **Group by lemmas** button. Group rows look like ordinary rows, with an expand/collapse arrow in the new first column and the member count in parentheses after the lemma. Clicking the arrow expands or collapses the group; clicking the **I know** / **Move back** action on a group applies it to every word in the group. Lemmas with only a single word remain ordinary rows without an arrow.
- Mark words as learned or return them to the learning list.
- Restrict the **To learn** list to a selected passage with the range slider beside the source text.
- Import and export CSV vocabulary tables.
- Switch between English and Russian interfaces with the **RU/EN** button.
- Use light and dark themes and adjustable interface zoom (50%-300%).

### Running the application

The application saves `state.json` in its current working directory when it closes normally. Launching from a read-only directory prevents session saving.

To run from source, use Python 3.10 or later:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

On Windows, use `.venv\Scripts\python` instead of `.venv/bin/python`.

### Basic workflow

1. Click **Open document**, drag a supported file onto the source editor, or paste text into the source editor.
2. After editing the source, click **Rescan text** or press **F5**. Editing alone does not update word counts.
3. Use **To learn** and **Learned** to switch between vocabulary groups.
4. Type in the filter field to search both words and their loaded translations.
5. Click a word to highlight its source occurrences. Repeated clicks cycle through matches.
6. Click a translation cell to open its complete dictionary entry. The popup closes when you click outside it, press **Escape**, or use **Close**.
7. Select words and mark them learned, return them to the learning list, or remove them.

You can select multiple table rows with Ctrl/Shift modifiers or by pressing the left mouse button and dragging across rows. Dragging does not open translations or trigger source navigation.

### Dictionaries

The dictionary dropdown in the toolbar controls translation lookup. It is separate from the **RU/EN** interface-language button. The toolbar sits above both panels; panel-specific controls (Info and Rescan on the source side; tabs, filter, and CSV buttons on the vocabulary side) stay inside each panel and wrap when the window is narrow or zoomed in.

Thirteen source-to-Russian dictionaries are bundled under `resources/dicts`: Catalan, Czech, German, Greek, English, French, Italian, Japanese, Dutch, Polish, Spanish, Swedish, and Chinese.

Lookup first tries the exact headword and then dictionary-validated lemmas for supported languages. Japanese and Chinese use exact lookup only. Lemmatization is automatic but not perfect or context-sensitive.

### Text range slider

- The slider to the right of the source editor has two draggable handles: the top one marks the beginning of the text, the bottom one the end. Handles snap to whole lines.
- While a handle moves, the matching lines are selected in the source editor and the editor scrolls to show the handle's line.
- The **To learn** table is filtered when the handle is released: it then shows only words inside the selected lines, counted within them. The **To learn** tab count and the status line under the editor switch to the selected range (lines, characters) while a range is active. The **Learned** tab always shows the whole list.
- Double-click the slider to reset the full range. Opening a document or starting a new workspace also resets it.
- The range is kept across theme, zoom, and interface-language changes, and it is saved between app restarts, as are the active vocabulary tab and the vocabulary sort column and direction.

### CSV import and export

- Export writes the words of the active tab, regardless of the current filter.
- CSV files use UTF-8 with a BOM and the header `word`.
- Import reads words and counts but ignores translation columns.
- Importing into **Learned** marks the words learned and keeps the counts already collected from the source text for words already in the vocabulary.
- Importing into **To learn** merges the words with the existing vocabulary, keeping the larger count for duplicate or existing words.
- Imported words receive the learned status associated with the active tab.

### Supported document formats

Plain text and several common source/document extensions work without additional packages. Unknown extensions are also tried as plain text.

PDF, DOCX, EPUB, RTF, HTML, and XHTML parsing is included through required dependencies installed from `requirements.txt`: `PyMuPDF`, `python-docx`, `EbookLib`, `striprtf`, and `html2text`.

Notes:

- Scanned PDFs require external OCR before text extraction.
- LIT files must first be converted externally, for example with Calibre.
- Chinese and Japanese text needs spaces or another external segmentation step between words.

### Session data and privacy

The complete session is saved only during normal window close. It includes source text, word counts, learned words, interface settings, source path, selected dictionary, and the selected source line range.

On startup the window appears immediately with a waiting overlay that reports progress (`Restoring session…`, `Loading dictionary…`, `Preparing dictionary`). Session state and the dictionary are loaded on a background thread, and source text and translations are restored in small steps so the interface stays responsive. Closing the app before startup finishes exits without saving.

**The source text in `state.json` may be sensitive.** Do not share or commit that file unless you are comfortable sharing its contents. Both `state.json` and `state.json.tmp` are excluded from Git.

The Info button near the source editor contains an application overview, usage instructions, and shortcuts.

## For developers

### Project structure

- `main.py` — entry point: sets the Qt Quick `Basic` style, shows the QML application window with the waiting overlay, starts the background session/dictionary loader, applies saved window settings, and then creates the controller.
- `app/config.py` — application name, resource paths (`resources/dicts`), and session file name.
- `app/core/` — Qt-free domain logic:
  - `documents.py` — document decoding, HTML cleanup, text extraction, word regular expressions.
  - `library.py` — vocabulary counts, learned words, filtering, sorting, totals, and table actions.
  - `translations.py` — dictionary discovery/loading, lemmatization, lookup caching, and translation summaries.
  - `storage.py` — session normalization, JSON persistence, and CSV reading/writing.
  - `localization.py` — English interface strings and Russian translations.
  - `theme.py` — light and dark color palettes.
  - `speech.py` — pyttsx3 pronunciation on a daemon thread, silent no-op when unavailable.
  - `windowing.py` — Windows titlebar tinting with a no-op fallback elsewhere.
  - `services.py` — `EnTextService` facade over vocabulary, translations, documents, and storage.
- `app/controllers/` — the application controller layer:
  - `main_controller.py` — thin composition root that creates the focused controllers, exposes `start()`, and wires QML bridge and window signals.
  - `app_state.py` — shared application state (`AppState`) and translation helper.
  - `source_range.py` — source line-range bounds, text caching, and range mutation.
  - `occurrences.py` — pure word-occurrence search over source text.
  - `workers.py` — background session/dictionary startup worker and document extraction worker.
  - `prompts.py` — blocking message/file dialog prompts and application info dialog.
  - `source_controller.py` — source text updates, dirty state, source stats, and line-range workflows.
  - `vocabulary_presenter.py` — vocabulary refresh pipeline, tab labels, sorting headings, stats, and selection UI.
  - `vocabulary_controller.py` — tab, filter, sort, grouping, selection, row actions, and Escape handling.
  - `dictionary_controller.py` — dictionary labels, switching, and startup dictionary warning.
  - `appearance_controller.py` — palette/theme, language switching, and zoom.
  - `occurrence_controller.py` — word click occurrence cycling, highlights, and scrolling.
  - `document_controller.py` — open/rescan document, new workspace, and extraction worker flow.
  - `csv_controller.py` — CSV import and export workflows.
  - `startup_controller.py` — initial UI setup and staged session restore/prewarm startup.
  - `session_controller.py` — session state saving and close handling.
- `app/ui/` — QML bridge objects and the QML interface:
  - `main_window.py` — `MainWindow` host for `QQmlApplicationEngine` and window-level intents.
  - `source_panel.py` — source editor bridge (source text, highlights, range, dictionary selector).
  - `vocabulary_panel.py` — vocabulary panel bridge and model operations.
  - `dialogs.py` — translation popup, info dialog, message dialogs, file dialog, waiting overlay bridge.
  - `vocabulary_model.py` — `QAbstractListModel` exposing word rows to QML.
  - `source_highlighter.py` — `QSyntaxHighlighter` painting occurrence highlights in the source editor.
  - `qml/` — QML components: `Main.qml`, `LeftPanel.qml`, `RightPanel.qml`, `VocabularyRow.qml`, `LineRangeSlider.qml`, `SourceContextMenu.qml`, `TranslationPopup.qml`, `InfoDialog.qml`, `MessageDialog.qml`, `FileDialogHost.qml`, `WaitingOverlay.qml`, shared controls, and speaker icon assets.
- `app/styles/stylesheet.py` — palette lookup and scaled QML metrics for each theme and zoom level.
- `resources/dicts/` — bundled dictionary index/data pairs and upstream notices.
- `main.spec` — one-file, windowed PyInstaller configuration.

The normal data flow is:

```text
document or edited source
    -> documents.extract_words()
    -> WordLibrary
    -> VocabularyPresenter -> VocabularyModel -> QML ListView
```

Keep document parsing, vocabulary logic, translation management, localization, and storage independent of Qt. QML views call bridge slots and emit signals; `AppState` owns shared UI state, focused controllers update the bridges/model, and `MainController` wires signals and composes the pieces.

### Development setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Python 3.10 or later is required (Simplemma 2.0). All document parsers and `PyMuPDF` are regular application imports and included in packaged builds. `pyttsx3` powers the speaker icons; it is imported defensively in `speech.py`, so the app still runs when it or a speech driver is missing.

Dictionary resources are resolved from `resources/dicts` relative to the project (or `_MEIPASS/resources` in packaged builds). The development session file `state.json` is resolved relative to the current working directory.

### Verification

There is no automated test suite or configured linter, formatter, type-checker, or CI.

After Python changes, syntax-check all files:

```bash
.venv/bin/python -B -c "import ast, pathlib; [ast.parse(p.read_text(encoding='utf-8')) for p in list(pathlib.Path('.').glob('*.py')) + list(pathlib.Path('app').rglob('*.py'))]"
```

To smoke-test without a display, run with the offscreen QML backend:

```bash
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software .venv/bin/python -B main.py
```

Exercise affected helpers directly without constructing the UI, using temporary paths for storage checks; never overwrite the real `state.json` for testing. With a real display, manually check affected workflows, including document scanning, source rescanning, filtering, sorting, row clicks and dragging, occurrence navigation, translation popups, CSV round-trips, session restoration, dictionary switching, themes, interface languages, and zoom.

### PyInstaller build

Build from the project virtual environment using the checked-in spec:

```bash
.venv/bin/pyinstaller --clean --noconfirm main.spec
```

`main.spec` bundles:

- Application modules discovered through `main.py`.
- `resources/` (bundled dictionaries) and `app/ui/qml/` (QML components and assets).
- LemmInflect resource files and Simplemma `.plzma` language dictionaries.
- Required PDF, DOCX, EPUB, RTF, and HTML parser packages.
- NumPy through PyInstaller's hooks, including the `numpy.core.multiarray` compatibility import required by LemmInflect's pickled models.
- QML-related PySide6 modules and pyttsx3 speech drivers.

Verify startup, translation lookup, the waiting overlay, and every document format on each target operating system. Launch packaged builds from a writable directory so the session can be saved.