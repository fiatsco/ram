import random
import string
import modules.config as configmanager
import dearpygui.dearpygui as dpg

import modules.gui as gui
import modules.console as console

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
        with dpg.window(label = "Settings", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0)):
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

class GroupsWindow(Window):
    window_id = "groups"

    @staticmethod
    def add(self):
        name = dpg.get_value(f"{self.window_id}_name")

        if not name:
            return console.warn("Please type in the group name.")

        color = dpg.get_value(f"{self.window_id}_color")
        color = [round(x) for x in color[:3]]
        
        try:
            configmanager.add_group(name, color)
            if name in gui.group_themes:
                console.log("Overwrite", name, "with color", color)
                gui.group_themes.pop(name)
            else:
                console.log("Added", name, "with color", color)
            gui.update_accounts()
            self.update_list(self)
        except Exception as e:
            console.err("Failed to add", name, "as a group:", e)

    @staticmethod
    def delete(self, name):
        try:
            configmanager.remove_group(name)
            console.log("Removed", name)
            if name in gui.group_themes:
                gui.group_themes.pop(name)
            gui.update_accounts()
            self.update_list(self)
        except Exception as e:
            console.err(f"Failed to remove group {name}:", e)

    @staticmethod
    def update(self, name, color):
        color = [round(x * 255) for x in color[:3]]

        try:
            configmanager.add_group(name, color)
            if name in gui.group_themes:
                gui.group_themes.pop(name)
            gui.update_accounts()
        except Exception as e:
            console.err(f"Failed to remove group {name}:", e)

    @staticmethod
    def update_list(self):
        rows = dpg.get_item_children(f"{self.window_id}_table", 1)

        for row in rows:
            dpg.delete_item(row)

        for group, color in configmanager.get_groups().items():
            with dpg.table_row(parent = f"{self.window_id}_table"):
                dpg.add_text(group)
                
                with dpg.group(horizontal = True):
                    dpg.add_color_edit(default_value = color, no_alpha = True, user_data = group, callback = lambda _, color, name: self.update(self, name, color))
                    dpg.add_button(label = "Delete", user_data = group, callback = lambda _, __, user_data: self.delete(self, user_data))

    @staticmethod
    def create(self):
        with dpg.window(label = "Group Manager", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0)):
            with dpg.group(horizontal = True):
                dpg.add_button(label = "Create/overwrite a group", callback = lambda: self.add(self))
                dpg.add_input_text(width = 120, tag = f"{self.window_id}_name")
                dpg.add_color_edit(default_value = (0, 0, 0), tag = f"{self.window_id}_color", no_alpha = True, no_inputs = True)

            with dpg.table(header_row=False, row_background=False, policy=dpg.mvTable_SizingStretchProp, tag = f"{self.window_id}_table"):
                dpg.add_table_column()
                dpg.add_table_column()