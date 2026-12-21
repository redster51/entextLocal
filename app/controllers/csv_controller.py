import csv
from datetime import datetime


class CsvController:
    def __init__(self, state, service, source, prompts, refresh):
        self.state = state
        self.service = service
        self.source = source
        self.prompts = prompts
        self.refresh = refresh

    def load_csv(self):
        tr = self.state.tr
        filters = [
            f"{tr('CSV files')} (*.csv)",
            f"{tr('All files')} (*.*)",
        ]
        path = self.prompts.ask_file(False, tr("Import CSV"), filters)
        if not path:
            return
        try:
            counts = self.service.read_word_table(path)
        except (OSError, csv.Error) as error:
            self.prompts.show_error(
                tr("Import CSV"),
                tr("Failed to load the CSV file:\n{error}", error=error),
            )
            return
        learned = self.state.current_tab == "learned"
        self.service.merge_counts(counts, learned=learned, keep_existing=learned)
        self.refresh()
        self.source.set_status_text(tr(
            "Imported {count} words into the active tab.", count=len(counts)
        ))

    def save_csv(self):
        tr = self.state.tr
        entries = self.service.tab_entries(
            self.state.current_tab, self.service.translations
        )
        if not entries:
            self.prompts.show_info(
                tr("Export CSV"),
                tr("The active tab has no words to export."),
            )
            return
        filters = [
            f"{tr('CSV files')} (*.csv)",
            f"{tr('All files')} (*.*)",
        ]
        initial_file = (
            f"{self.state.current_tab}_{datetime.now().strftime('%Y-%m-%d-%H-%M-%S')}.csv"
        )
        path = self.prompts.ask_file(
            True, tr("Export CSV"), filters, suffix="csv",
            initial_file=initial_file,
        )
        if not path:
            return
        try:
            self.service.write_word_table(path, [word for word, _ in entries])
        except OSError as error:
            self.prompts.show_error(
                tr("Export CSV"),
                tr("Failed to save the file:\n{error}", error=error),
            )
            return
        self.source.set_status_text(tr(
            "Exported {count} words to {path}.", count=len(entries), path=path
        ))