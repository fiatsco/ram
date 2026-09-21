import pathlib
import random
import string
import time
import modules.config as configmanager
import modules.roblox as robloxapi
import modules.console as console
import modules.gui as gui
import dearpygui.dearpygui as dpg
from functools import partial

class Window:
    window_id = "window"

    @staticmethod
    def show(self):
        dpg.configure_item(self.window_id, show=True)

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

class CookieWindow(Window):
    window_id = "account_cookie_window"

    @staticmethod
    def add_callback(self):
        cookie = dpg.get_value(f"{CookieWindow.window_id}_cookie")
        try:
            data = robloxapi.check_cookie(cookie)
            gui.add_account(username = data.get("name", 'OnlyTwentyCharacters'), cookie = cookie)
            del cookie
            self.hide(self)
        except Exception as e:
            console.err("Failed to retrieve cookie information:", e)

    @staticmethod
    def create(self):
        with dpg.window(label = "New account", tag=self.window_id, show = False, no_close = True, no_resize = True, autosize = True, min_size = (0, 0)):
            dpg.add_input_text(label="Cookie", tag=f"{self.window_id}_cookie", width=200, password=True)

            with dpg.group(horizontal = True):
                dpg.add_button(label="Add", callback = lambda: self.add_callback(self))
                dpg.add_button(label="Cancel", callback = lambda: self.hide(self))

class InfoWindow(Window):
    window_id = "info_window"

    @staticmethod
    def show(self):
        selected = gui.get_selected_accounts()

        if not selected:
            return console.warn("You didn't select any accounts.")

        accounts_data = configmanager.CONFIG.get("Accounts")

        for name in selected:
            account_data = accounts_data.get(name, {})
            cookie = account_data.get("Cookie")
            account_window_id = f"{self.window_id}_{name}"

            if dpg.does_item_exist(account_window_id):
                console.warn("Skipping", name, "because the window already exists.")
                continue

            errored = False

            if not cookie:
                data = {
                    "Error": "No cookie."
                }

            if not errored:
                try:
                    cookie = configmanager.decrypt(cookie)
                except Exception as e:
                    data = {
                        "Error": e
                    }
                    cookie = None

                if cookie:
                    try:
                        data = robloxapi.gather_info(cookie)
                    except Exception as e:
                        data = {
                            "Error": e
                        }

                del cookie

            with dpg.window(label = name, tag=account_window_id, no_resize = True, autosize = True, min_size = (0, 0), on_close=self.hide):
                with dpg.table(header_row=False, row_background=True, borders_innerH=True, borders_outerH=True, borders_innerV=True, borders_outerV=True, policy=dpg.mvTable_SizingStretchProp):
                    dpg.add_table_column()
                    dpg.add_table_column()

                    for name, value in data.items():
                        with dpg.table_row():
                            dpg.add_text(name)
                            dpg.add_text(value)

    @staticmethod
    def hide(sender):
        dpg.delete_item(sender)

class ImportWindow(Window):
    window_id = "import_picker"

    @staticmethod
    def callback(self, sender, app_data):
        selections: dict = app_data.get("selections")

        if not selections or len(selections) == 0:
            return console.warn("No files were selected.")

        _, path = selections.popitem()
        
        file_path = pathlib.Path(path)

        if not file_path.exists():
            return console.err("Path doesn't exist (wtf?)")

        data = file_path.read_text().split("\n")
        
        line_num = 0
        total = 0
        passed = 0
        for v in data:
            line_num += 1

            if not v:
                continue

            total += 1

            splits = v.split(":")
            try:
                index = splits.index('_|WARNING')
            except ValueError:
                console.warn(f"Line {line_num} does not contain the WARNING prefix.")
                continue
            except Exception as e:
                console.err(f"Line {line_num} errored out:", e)
                continue
            
            if not splits[index + 1]:
                console.warn(f"The cookie in line {line_num} is not finished.")
                continue

            cookie = splits[index] + ':' + splits[index + 1]
            
            try:
                data = robloxapi.check_cookie(cookie)
                username = data.get("name")

                if not username:
                    console.warn("Cookie detected as valid, but doesn't return a name")
                    return

                gui.add_account(cookie = cookie, username = username)
                console.log(f"Added {username}")
                passed += 1
            except Exception as e:
                console.err(e)

            del cookie

        console.log("Added", passed, "/", total, "accounts.")
        self.hide(self)

    @staticmethod
    def create(self): 
        with dpg.file_dialog(label="Please choose a file containing account cookies.", directory_selector=False, show=False, modal=True, tag=self.window_id, width=400, height=300, file_count=1, callback=lambda sender, app_data: self.callback(self, sender, app_data), cancel_callback = lambda: self.hide(self)):
            dpg.add_file_extension(".txt", color=(100, 255, 100, 255))

class JoinWindow(Window):
    window_id = "join_window"

    @staticmethod
    def join_callback(self):
        selected = gui.get_selected_accounts()

        if not selected:
            return console.warn("Select some accounts before joining!")

        game_id = dpg.get_value(f"{self.window_id}_game_id")
        job_id = dpg.get_value(f"{self.window_id}_job_id")
        access_code = dpg.get_value(f"{self.window_id}_access_code")

        self.hide(self)

        accounts_data = configmanager.CONFIG.get("Accounts")

        join_status = StatusWindow("Joining")

        for name in selected:
            account_data = accounts_data.get(name, {})
            cookie = account_data.get("Cookie")

            join_status.change(f"Joining on {name}")

            if not cookie:
                console.err(name, "doesn't have a cookie.")
                continue

            cookie = configmanager.decrypt(cookie)
            
            try:
                robloxapi.check_cookie(cookie)
            except Exception as e:
                console.err("Cookie check for", name, "failed:", e)
                continue

            try:
                robloxapi.join_game(cookie, game_id, job_id, access_code)
                join_status.change(f"Launched the game on {name}")
                console.log("Joined the game as", name)
                time.sleep(5)
            except Exception as e:
                console.err(f"Failed to join the game as {name}:", e)

            del cookie
        
        join_status.remove()

    @staticmethod
    def create(self):
        with dpg.window(label = "Join a game", tag=self.window_id, modal = False, show = False, no_close = True, no_resize = True, autosize = True, min_size = (0, 0)):
            dpg.add_input_text(label="Game ID", tag=f"{self.window_id}_game_id", width=200, decimal=True, no_spaces=True)
            dpg.add_input_text(label="Job ID", tag=f"{self.window_id}_job_id", width=200, password=True)
            dpg.add_input_text(label="Access Code", tag=f"{self.window_id}_faccess_code", width=200, password=True)

            with dpg.group(horizontal = True):
                dpg.add_button(label="Join", callback= lambda:self.join_callback(self))
                dpg.add_button(label="Cancel", callback=lambda:self.hide(self))

class ModifyWindow(Window):
    window_id = "modify_window"

    @staticmethod
    def change_callback(a, b, user_data):
        current_account, account_window_id, account_data = user_data
        new_name = dpg.get_value(f"{account_window_id}_new_name")
        new_alias = dpg.get_value(f"{account_window_id}_new_alias")
        new_desc = dpg.get_value(f"{account_window_id}_new_desc")
        cookie = configmanager.decrypt(account_data.get("Cookie"))

        if new_name == current_account:
            gui.modify_account(username = new_name, cookie = cookie, alias = new_alias, description = new_desc)
        else:
            gui.remove_account(current_account)
            gui.add_account(username = new_name, cookie = cookie, alias = new_alias, description = new_desc)

        dpg.delete_item(account_window_id)
        del new_name, new_alias, new_desc, cookie

    @staticmethod
    def cancel_callback(a, b, account_window_id):
        dpg.delete_item(account_window_id)
    
    @staticmethod
    def show(self):
        selected = gui.get_selected_accounts()

        if not selected:
            return console.warn("Select some accounts before joining!")
        
        for selected_account in list(selected):
            account_data = configmanager.CONFIG.get("Accounts").get(selected_account)
            account_window_id = f"{self.window_id}_{selected_account}"

            if dpg.does_item_exist(account_window_id):
                console.warn("Skipping", selected_account, "because the window already exists.")
                continue

            with dpg.window(label = f"Change data for '{selected_account}'", tag=account_window_id, show = True, modal = False, no_close = True, no_resize = True, autosize = True, min_size = (0, 0)):
                dpg.add_input_text(label="Name", tag=f"{account_window_id}_new_name", width=200, no_spaces=True, default_value=selected_account)
                dpg.add_input_text(label="Alias", tag=f"{account_window_id}_new_alias", width=200, default_value=(account_data.get("Alias") or ""))
                dpg.add_input_text(label="Description", tag=f"{account_window_id}_new_desc", width=200, default_value=(account_data.get("Description") or ""))

                with dpg.group(horizontal = True):
                    dpg.add_button(label="Change", callback = self.change_callback, user_data=(selected_account, account_window_id, account_data))
                    dpg.add_button(label="Cancel", callback = self.cancel_callback, user_data=account_window_id)