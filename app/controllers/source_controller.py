import os


class SourceController:
    def __init__(self, state, service, source, presenter):
        self.state = state
        self.service = service
        self.source = source
        self.presenter = presenter

    def line_count(self, content):
        return content.count("\n") + 1

    def select_current_range(self, content):
        if self.state.range.is_full():
            self.source.clear_selection()
        else:
            self.source.select_line_range(*self.state.range.line_bounds(content))

    def set_source_text(self, text):
        self.source.clear_highlights()
        self.state.last_click_word = None
        self.source.set_status_text("")
        self.source.set_source_text(text)
        self.source.set_line_count(self.line_count(text))
        self.state.source_dirty = False
        self.state.range.invalidate()
        self.update_stats()

    def on_source_edited(self):
        self.state.source_dirty = True
        self.state.last_click_word = None
        self.source.set_status_text("")
        self.source.clear_highlights()
        content = self.source.sourceText
        self.source.set_line_count(self.line_count(content))
        self.state.range.invalidate()
        self.update_stats()

    def update_stats(self):
        content = self.source.sourceText
        lines = len(content.splitlines()) if content else 0
        suffix = self.state.tr(" · unsaved scan changes") if self.state.source_dirty else ""
        if self.state.source_path:
            name = os.path.basename(self.state.source_path)
        elif content:
            name = self.state.tr("Pasted or edited text")
        else:
            name = self.state.tr("No document loaded")
        title = os.path.splitext(name)[0] if self.state.source_path else self.state.tr("Source text")
        self.source.set_document_info(title if content else "", self.state.source_dirty)
        range_obj = self.state.range
        if not range_obj.is_full():
            start, end = range_obj.line_bounds(content)
            self.source.set_source_stats_text(self.state.tr(
                "{name} · lines {start}-{end} of {total} · {characters} characters{suffix}",
                name=name, start=start, end=end, total=self.line_count(content),
                characters=len(range_obj.text_value(content) or ""), suffix=suffix,
            ))
            return
        self.source.set_source_stats_text(self.state.tr(
            "{name} · {lines} lines · {characters} characters{suffix}",
            name=name, lines=lines, characters=len(content), suffix=suffix,
        ))

    def apply_range_state(self):
        content = self.source.sourceText
        range_obj = self.state.range
        self.source.set_range(range_obj.start, range_obj.end)
        self.select_current_range(content)
        range_obj.invalidate()

    def on_range_preview(self, start, end, line):
        self.state.range.set(start, end)
        self.apply_range_state()
        self.source.scroll_to_line(line)

    def on_range_commit(self, start, end):
        self.state.range.set(start, end)
        self.apply_range_state()
        self.update_stats()
        self.presenter.refresh()

    def on_range_reset(self):
        self.state.range.reset()
        self.apply_range_state()
        self.update_stats()
        self.presenter.refresh()

    def reset_range(self):
        self.state.range.reset()
        self.apply_range_state()

    def restore_range_selection(self, text):
        if not self.state.range.is_full():
            self.source.set_range(self.state.range.start, self.state.range.end)
            self.source.select_line_range(*self.state.range.line_bounds(text))
