from ..config import STATE_FILE


class SessionController:
    def __init__(self, state, service, window, source, dialogs, prompts):
        self.state = state
        self.service = service
        self.window = window
        self.source = source
        self.dialogs = dialogs
        self.prompts = prompts

    def save_state(self):
        state = self.service.make_session_state(
            geometry=self.window.geometry_string(),
            text=self.source.sourceText,
            counts=dict(self.service.counts),
            learned=self.service.learned,
            current_tab=self.state.current_tab,
            theme_name=self.state.theme_name,
            scale=self.state.scale,
            source_path=self.state.source_path,
            translation_dictionary=self.service.translator.dictionary_name,
            language=self.state.language,
            range_start=self.state.range.start,
            range_end=self.state.range.end,
            sort_column=self.state.sort_column,
            sort_reverse=self.state.sort_reverse,
        )
        try:
            self.service.save_state(state)
        except OSError as error:
            self.prompts.show_warning(
                self.state.tr("Session"),
                self.state.tr(
                    "Failed to save \"{path}\":\n{error}", path=STATE_FILE, error=error
                ),
            )

    def on_close(self):
        if self.state.startup_pending:
            self.dialogs.set_busy(False)
            self.window.finish_close()
            return
        self.save_state()
        self.window.finish_close()