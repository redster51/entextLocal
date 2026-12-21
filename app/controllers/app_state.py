from ..core.localization import tr
from ..styles.stylesheet import palette_for
from .source_range import LineRange


class AppState:
    def __init__(self, state):
        self.theme_name = state["theme"]
        self.palette = palette_for(self.theme_name)
        self.scale = state["scale"]
        self.current_tab = state["current_tab"]
        self.source_path = state["source_path"]
        self.language = state["language"]
        self.query = ""
        self.selected = set()
        self.selection_anchor = None
        self.rows_data = []
        self.grouped = False
        self.sort_column = state["sort_column"]
        self.sort_reverse = state["sort_reverse"]
        self.last_click_word = None
        self.last_occurrence = 0
        self.source_dirty = False
        self.range = LineRange(state["range_start"], state["range_end"])
        self.startup_pending = False

    def tr(self, text, **values):
        return tr(self.language, text, **values)