import random
import string
import modules.config as configmanager
import dearpygui.dearpygui as dpg

class Window:
    window_id = "window"

    @staticmethod
    def show(self):
        configuration = dpg.get_item_configuration(self.window_id)

        dpg.configure_item(self.window_id, show=(not configuration.get("show", False)))

    @staticmethod
    def hide(self):
        dpg.configure_item(self.window_id, show=False)

class StatusWindow(Window):
    def __init__(self, task : str):
        self.window_id = ''.join(random.choices(string.ascii_letters, k=20))
        self.task = task
        self.create()

    def create(self):
        with dpg.window(label = f"Status: {self.task}", show = True, modal = False, tag = self.window_id, no_close = True, no_resize = True, autosize = True, min_size = (0, 0)):
            with dpg.group(horizontal = True):
                dpg.add_loading_indicator(radius = 1.5)
                dpg.add_text("No status yet...", tag = f"{self.window_id}_text")

    def change(self, text : str):
        dpg.configure_item(f"{self.window_id}_text", default_value = text)

    def remove(self):
        dpg.delete_item(self.window_id)

class SettingsWindow(Window):
    window_id = "settings_window"

    @staticmethod
    def create(self):
        with dpg.window(label = "Settings", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0), on_close = lambda: self.hide(self)):
            all_settings = configmanager.get_settings()
            set_lambda = lambda __, value, index: configmanager.set_setting(index, value)

            for index, value in all_settings.items():
                if isinstance(value, bool):
                    dpg.add_checkbox(label = index, default_value = value, user_data = index, callback = set_lambda)
                elif isinstance(value, int) or isinstance(value, float):
                    dpg.add_input_float(label = index, default_value = value, user_data = index, callback = set_lambda)
                elif isinstance(value, str):
                    dpg.add_input_text(label = index, default_value = value, user_data = index, callback = set_lambda)
                else:
                    dpg.add_text("Unsupported type.")