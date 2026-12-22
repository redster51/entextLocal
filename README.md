# EnText

EnText is a local desktop application for building a frequency-sorted vocabulary from documents or pasted text. It helps you find word occurrences, review translations, track learned words, and import or export vocabulary tables. The interface is built with Qt Quick / QML on top of PySide6.

The application runs entirely on your computer. It has no network service, telemetry, or database.

### Install on macOS

On macOS 14 or newer, quit EnText and open **Releases** in this repository. Copy the one-line Terminal command from the newest stable **EnText for macOS** release (tag `macos-vX.Y.Z`). Run the same command to update. The [installer](get-macos.sh) chooses the correct CPU package and checks its SHA-256 checksum. If the release has no matching binary, it builds the release source locally.

For a downloaded ZIP, open Terminal in the extracted package or source directory and run the local installer.

```bash
bash install-macos.sh
```

Open `~/Applications/EnText.app` in Finder. To update, quit EnText and run the same command in the new package. The installer checks the application identity and signature before replacing an older copy. It requires no administrator privileges.

- **Prebuilt package** — use the package for your Mac's CPU. It includes the app, Python, Qt and the dictionaries. Installation works offline. A local build has an ad hoc signature and is not notarized by Apple.
- **Source checkout** — the installer builds for the current architecture in a temporary environment. It uses Python 3.13 if available. Otherwise it downloads a checksum-verified uv executable and uses it to provision a temporary Python. Source builds require an internet connection and Apple's command line build tools.
- **Saved work** — the bundled app stores its session in `~/Library/Application Support/EnText/state.json`. Updates leave that file alone. Running from source continues to use the current directory.

The interface starts in English. Use **RU/EN** to switch languages. On macOS, use ⌘ in place of Ctrl for the shortcuts below. The speaker buttons use the native macOS voices through Qt and follow the selected dictionary language.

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

Source runs and the Windows and Linux builds save `state.json` in their current working directory on normal close. Launch them from a writable directory.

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
  - `speech.py` — the existing pyttsx3 pronunciation path for Windows and Linux.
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
  - `macos_speech.py` — speech for rows and selected text through Qt's Darwin voice engine.
  - `main_window.py` — `MainWindow` host for `QQmlApplicationEngine` and window-level intents.
  - `source_panel.py` — source editor bridge (source text, highlights, range, dictionary selector).
  - `vocabulary_panel.py` — vocabulary panel bridge and model operations.
  - `dialogs.py` — translation popup, info dialog, message dialogs, file dialog, waiting overlay bridge.
  - `vocabulary_model.py` — `QAbstractListModel` exposing word rows to QML.
  - `source_highlighter.py` — `QSyntaxHighlighter` painting occurrence highlights in the source editor.
  - `qml/` — QML components: `Main.qml`, `LeftPanel.qml`, `RightPanel.qml`, `VocabularyRow.qml`, `LineRangeSlider.qml`, `SourceContextMenu.qml`, `TranslationPopup.qml`, `InfoDialog.qml`, `MessageDialog.qml`, `FileDialogHost.qml`, `WaitingOverlay.qml`, shared controls, and speaker icon assets.
- `app/styles/stylesheet.py` — palette lookup and scaled QML metrics for each theme and zoom level.
- `resources/dicts/` — bundled dictionary index/data pairs and upstream notices.
- `main.spec` — the desktop PyInstaller configuration.
- `macos.spec` — PyInstaller configuration for the macOS app bundle.
- `install-macos.sh` — install a Mac package or build and install from source.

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

Python 3.10 or later is required (Simplemma 2.0). All document parsers and `PyMuPDF` are regular application imports and included in packaged builds. On Windows and Linux, `pyttsx3` is imported defensively in `speech.py`. On macOS, PySide6 Addons supplies Qt TextToSpeech and pulls in the Qt Essentials modules.

Dictionary resources are resolved from `resources/dicts` relative to the project (or `_MEIPASS/resources` in packaged builds). The development session file `state.json` is resolved relative to the current working directory.

### Publishing an update

The root [VERSION](VERSION) file supplies the Qt application version on Windows, Linux and macOS, the Mac app bundle and the Mac release tag. The [Release workflow](.github/workflows/macos.yml) builds and publishes the two macOS ZIPs. Windows and Linux packaging remain separate.

1. Open **Actions → Release → Run workflow**. In a fork, keep the default branch selected to release `qt-macos`. In the upstream repository choose the Qt branch (`qt`, or `main` once it contains the Qt app).
2. Choose **Patch** for a fix, **Minor** for a feature, or **Major** for a breaking change. From `1.2.3` these give `1.2.4`, `1.3.0` and `2.0.0` respectively.
3. For a test, enable **Preview only**. This builds and verifies the proposed version without updating the repository. For a real release, leave the option unchecked and click **Run workflow**.

The workflow creates a local commit changing only `VERSION`. Both Mac runners build exactly that commit. After all checks pass, a real release pushes the commit to the target branch and publishes `macos-vX.Y.Z` with both ZIPs, source code, checksums and the installer. Ordinary pushes only build and test. Test packages are available for seven days.

If the branch moves during a build, start a new release. For a failed runner, choose **Re-run failed jobs** so GitHub reuses the proposed version. If publication fails after the version commit was pushed, inspect drafts and tags before retrying only the failed job. Starting a new release requests another increment.

### Moving the workflow to another repository

Keep `.github/workflows/macos.yml` on the default branch so GitHub displays the manual button. The Qt branch must contain the same workflow, its scripts and `VERSION`. Enable Actions and allow its built-in `GITHUB_TOKEN` to push the version commit and create a tag and release. No personal token or custom repository variable is required. Branch protection rules still apply.

Merging the files does not publish a release or copy existing tags. Once the new repository publishes its first Mac release, use its installation command. Older commands continue to follow their original repository. The installer selects the newest stable Mac version independently of other desktop releases.

### Building the Mac ZIP locally

On macOS, run `bash install-macos.sh --package` from a clean checkout. It writes the assets for this CPU to `dist/release/` and leaves the installed app untouched. Run `bash get-macos.sh OWNER/REPOSITORY` with the GitHub project name to test a published release from a checkout.

The Mac spec includes the QML interface, dictionaries, lemmatizer data and native speech plugin. Verify startup, translation lookup, document extraction, speech, the window close button, ⌘Q and session restoration. Use a separate test account for bundle tests or a temporary working directory for source tests.

### Verification

GitHub Actions verifies the macOS packages on Apple Silicon and Intel. The package checks cover archive checksums, installation, session preservation, code signatures, bundled resources and QML startup. They do not exercise Windows or Linux.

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