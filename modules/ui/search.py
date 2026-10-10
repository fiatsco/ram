import modules.roblox as robloxapi
import modules.console as console
import dearpygui.dearpygui as dpg

from modules.ui.windows import StatusWindow, Window

class GameSearchWindow(Window):
    window_id = "game_search_window"
    next_cursor = None
    back_cursor = None

    @staticmethod
    def set_game_id(_, __, game_id): # why cant you set __ twice
        if dpg.is_item_ok("join_window_game_id"):
            dpg.configure_item("join_window_game_id", default_value = game_id)

    @staticmethod
    def set_server_browser(_, __, game_id): # why cant you set __ twice
        if dpg.is_item_ok("server_search_window_id"):
            dpg.configure_item("server_search_window_id", default_value = game_id)

    @staticmethod
    def search(self, next_page : bool = False, previous_page : bool = False):
        query = dpg.get_value(f"{self.window_id}_query")

        try:
            results = robloxapi.Search.game(
                query, 
                cursor = (next_page and self.next_cursor) or (previous_page and self.back_cursor) or ""
            )

            rows = dpg.get_item_children(f"{self.window_id}_table", 1)
            
            for row in rows:
                dpg.delete_item(row)

            self.next_cursor = results.get("nextPageCursor")
            self.back_cursor = results.get("previousPageCursor")

            for game in results.get("searchResults"):
                contents = game.get("contents")[0]
                gameid = contents.get("rootPlaceId", 0)
                name = contents.get("name", "Unknown")
                players = contents.get("playerCount", "0")

                with dpg.table_row(parent = f"{self.window_id}_table"):
                    dpg.add_text(name.encode('ascii', errors='ignore').decode())

                    with dpg.popup(dpg.last_item(), mousebutton=dpg.mvMouseButton_Right, min_size = (0, 0)):
                        dpg.add_menu_item(label = "Set as game id in job window", user_data = gameid, callback = self.set_game_id)
                        dpg.add_menu_item(label = "Set the id for server browser", user_data = gameid, callback = self.set_server_browser)

                    dpg.add_text(players)
        except Exception as e:
            console.err("Game search failed:", e)

    @staticmethod
    def create(self):
        with dpg.window(label = "Game Browser", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0), width = 200):
            with dpg.group(horizontal = True):
                dpg.add_input_text(tag = f"{self.window_id}_query", on_enter = True, callback = lambda: self.search(self), width=150)
                # dpg.add_button(label = "Search", callback = lambda: self.search(self))
                dpg.add_button(label = "Next", callback = lambda: self.search(self, next_page=True))
                dpg.add_button(label = "Previous", callback = lambda: self.search(self, previous_page=True))

            with dpg.table(tag = f"{self.window_id}_table", row_background=True, borders_innerH=True, borders_outerH=True, borders_innerV=True, borders_outerV=True, policy=dpg.mvTable_SizingStretchProp):
                dpg.add_table_column(label = "Name") # name
                dpg.add_table_column(label = "Player Count") # players

class ServerSearchWindow(Window):
    window_id = "server_search_window"
    next_cursor = None
    back_cursor = None

    @staticmethod
    def set_job_id(_, __, game_id): 
        if dpg.is_item_ok("join_window_job_id"):
            dpg.configure_item("join_window_job_id", default_value = game_id)

    @staticmethod
    def search(self, next_page : bool = False, previous_page : bool = False):
        query = dpg.get_value(f"{self.window_id}_id")
        order = dpg.get_value(f"{self.window_id}_order")
        exclude_full_servers = dpg.get_value(f"{self.window_id}_full")

        if order == "Descending":
            order = "Desc"
        elif order == "Ascending":
            order = "Asc"

        try:
            results = robloxapi.Search.server(
                int(query), 
                exclude_full_servers,
                order,
                ((next_page and self.next_cursor) or (previous_page and self.back_cursor) or "")
            )

            rows = dpg.get_item_children(f"{self.window_id}_table", 1)
            
            for row in rows:
                dpg.delete_item(row)

            self.next_cursor = results.get("nextPageCursor")
            self.back_cursor = results.get("previousPageCursor")

            for server in results.get("data", []):
                jobid = server.get("id", "Unknown")
                playing = server.get("playing", 0)
                ping = server.get("ping", 0)

                with dpg.table_row(parent = f"{self.window_id}_table"):
                    dpg.add_text(jobid)

                    with dpg.popup(dpg.last_item(), mousebutton=dpg.mvMouseButton_Right, min_size = (0, 0)):
                        dpg.add_menu_item(label = "Set as job id in join window", user_data = jobid, callback = self.set_job_id)

                    dpg.add_text(playing)
                    dpg.add_text(ping)
        except Exception as e:
            console.err("Game search failed:", e)

    @staticmethod
    def create(self):
        with dpg.window(label = "Server Browser", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0), width = 200):
            with dpg.group(horizontal = True):
                dpg.add_input_text(tag = f"{self.window_id}_id", decimal = True, no_spaces = True, on_enter = True, callback = lambda: self.search(self), width=100)
                dpg.add_combo(tag = f"{self.window_id}_order", items = ["Descending", "Ascending"], width=100)
                dpg.add_checkbox(tag = f"{self.window_id}_full", label = "Exclude full servers", default_value = True)
                # dpg.add_button(label = "Search", callback = lambda: self.search(self))
                dpg.add_button(label = "Next", callback = lambda: self.search(self, next_page=True))
                dpg.add_button(label = "Previous", callback = lambda: self.search(self, previous_page=True))

            with dpg.table(tag = f"{self.window_id}_table", row_background=True, borders_innerH=True, borders_outerH=True, borders_innerV=True, borders_outerV=True, policy=dpg.mvTable_SizingStretchProp):
                dpg.add_table_column(label = "ID")
                dpg.add_table_column(label = "Player Count")
                dpg.add_table_column(label = "Ping")