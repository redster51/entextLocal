from ..styles.stylesheet import palette_for


class AppearanceController:
    def __init__(self, state, window, source, refresh, sync_dictionary):
        self.state = state
        self.window = window
        self.source = source
        self.refresh = refresh
        self.sync_dictionary = sync_dictionary

    def initial_setup(self):
        self.window.set_palette(self.state.theme_name, self.state.scale)
        self.window.set_texts(self.state.language)
        self.source.set_highlight_colors(
            self.state.palette["highlight"], self.state.palette["current"]
        )
        self.sync_dictionary()
        self.update_theme_button()
        self.update_language_button()

    def toggle_theme(self):
        self.state.theme_name = "dark" if self.state.theme_name == "light" else "light"
        self.apply_theme()

    def apply_theme(self):
        self.state.palette = palette_for(self.state.theme_name)
        self.window.set_palette(self.state.theme_name, self.state.scale)
        self.source.set_highlight_colors(
            self.state.palette["highlight"], self.state.palette["current"]
        )
        self.update_theme_button()
        self.window.apply_titlebar_color()

    def update_theme_button(self):
        self.source.set_theme_button_text(self.state.tr(
            "Use light theme" if self.state.theme_name == "dark" else "Use dark theme"
        ))

    def toggle_language(self):
        self.state.language = "ru" if self.state.language == "en" else "en"
        self.window.set_texts(self.state.language)
        self.sync_dictionary()
        self.update_theme_button()
        self.update_language_button()
        self.refresh()

    def update_language_button(self):
        self.source.set_language_button_text(
            "EN" if self.state.language == "ru" else "RU"
        )

    def zoom_by(self, direction):
        self.set_scale(round(self.state.scale + direction * 0.1, 2))

    def zoom_reset(self):
        self.set_scale(1.0)

    def on_zoom_wheel(self, delta):
        if delta == 0:
            return
        self.zoom_by(1 if delta > 0 else -1)

    def set_scale(self, value):
        value = max(0.5, min(3.0, float(value)))
        if abs(value - self.state.scale) < 0.001:
            return
        self.state.scale = value
        self.window.set_palette(self.state.theme_name, self.state.scale)