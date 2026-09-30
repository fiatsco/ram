import datetime
import threading
import time
import dearpygui.dearpygui as dpg
import modules.config as configmanager
import modules.roblox as robloxapi
import modules.console as console
from modules.ui.windows import StatusWindow, SettingsWindow
from modules.ui.accounts import CookieWindow, InfoWindow, ImportWindow, JoinWindow, ModifyWindow
from modules.ui.search import GameSearchWindow, ServerSearchWindow

configmanager.load_config()
configmanager.load_key()

dpg.create_context()
dpg.create_viewport(title=f"Roblox Account Manager", width=800, height=480)

account_elements = {}
invalid_cookie = []
moderated_cookie = []
selected_accounts = set()

with dpg.theme() as account_table_theme:
    with dpg.theme_component(dpg.mvChildWindow):
        dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, 0)
        dpg.add_theme_style(dpg.mvStyleVar_SelectableTextAlign, 0.005, 0)

    with dpg.theme_component(dpg.mvTooltip):
        dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 8, 4)

with dpg.theme() as account_row_error:
    with dpg.theme_component(dpg.mvTableRow):
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (100, 25, 25, 100))
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (110, 25, 35, 100))

    with dpg.theme_component(dpg.mvAll):
        dpg.add_theme_color(dpg.mvThemeCol_TableHeaderBg, (100, 25, 25, 255))
        dpg.add_theme_color(dpg.mvThemeCol_Header, (100, 25, 25, 255))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (115, 80, 80, 255))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (80, 15, 15, 255))

with dpg.theme() as account_row_warn:
    with dpg.theme_component(dpg.mvTableRow):
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (100, 100, 25, 100))
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (110, 110, 35, 100))

    with dpg.theme_component(dpg.mvAll):
        dpg.add_theme_color(dpg.mvThemeCol_TableHeaderBg, (100, 100, 25, 255))
        dpg.add_theme_color(dpg.mvThemeCol_Header, (100, 100, 25, 255))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (115, 115, 40, 255))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (80, 80, 15, 255))

def show_splash_screen():
    dpg.configure_item("splash", show=True)

def hide_splash_screen():
    dpg.configure_item("splash", show=False)

def get_selected_accounts():
    if len(selected_accounts) == 0:
        return None

    return selected_accounts

def update_accounts():
    accounts = configmanager.CONFIG.get("Accounts")

    for name, element in account_elements.copy().items():
        if dpg.does_item_exist(element):
            dpg.delete_item(element)

    account_elements.clear()

    for name, data in accounts.items():
        if name in account_elements:
            continue

        row_tag = f"account_row_{name}"
        selectable_tag = f"account_{name}"

        with dpg.table_row(parent="account_table", tag=row_tag) as row:
            alias = data.get("Alias")

            if alias:
                display_name = f"{alias} ({name})"
            else:
                display_name = name

            dpg.add_selectable(label=display_name, callback=select_account, tag=selectable_tag, user_data=name)

            if name in invalid_cookie:
                dpg.bind_item_theme(row_tag, account_row_error)
            elif name in moderated_cookie:
                dpg.bind_item_theme(row_tag, account_row_warn)

            description = data.get("Description")

            if description:
                with dpg.tooltip(selectable_tag):
                    dpg.add_text(description)

            account_elements[name] = row

def add_account(*args, **kwargs):
    configmanager.add_account(*args, **kwargs)
    configmanager.save_config()
    update_accounts()

def modify_account(*args, **kwargs):
    configmanager.modify_account(*args, **kwargs)
    configmanager.save_config()
    update_accounts()

def remove_account(name):
    configmanager.remove_account(name)
    configmanager.save_config()
    selected_accounts.discard(name)

    if name in invalid_cookie:
        invalid_cookie.remove(name)
    elif name in moderated_cookie:
        moderated_cookie.remove(name)

    update_accounts()

def remove_accounts():
    if len(selected_accounts) == 0:
        return

    removed_accounts = []

    for name in selected_accounts:
        removed_accounts.append(name)

    for name in removed_accounts:
        try:
            remove_account(name)
        except Exception as e:
            console.err(e)

    del removed_accounts

def select_account(sender, app_data, account_name):
    if app_data:
        selected_accounts.add(account_name)
    else:
        selected_accounts.discard(account_name)

def invalidate_account(name):
    dpg.bind_item_theme(f"account_row_{name}", account_row_error)
    invalid_cookie.append(name)

def warn_account(name):
    dpg.bind_item_theme(f"account_row_{name}", account_row_warn)
    moderated_cookie.append(name)

def check_all_accounts():
    check_account_status = StatusWindow("Checking Acconuts")

    console.log("Checking all accounts.")
    accounts_data = configmanager.CONFIG.get("Accounts")

    for name, account in accounts_data.items():
        cookie = account.get("Cookie")

        check_account_status.change(f"Checking {name}")

        if not cookie:
            console.err(name, "doesn't have a cookie.")
            invalidate_account(name)
            continue
        
        try:
            moderated, data = robloxapi.get_moderation_status(configmanager.decrypt(cookie))
        except Exception as e:
            console.err(name, "errored when checking:", e)
            invalidate_account(name)
            continue
        else:
            if moderated:
                console.warn(name, "is moderated for", data.get("label"), "for", data.get("duration"))
                warn_account(name)

    check_account_status.remove()
    hide_splash_screen()

def refresh_accounts():
    selections = get_selected_accounts()

    if not selections:
        return console.warn("You didn't select any accounts.")

    accounts_data = configmanager.CONFIG.get("Accounts")
    accounts_needed_to_update = {}

    for name in list(selections):
        account_data = accounts_data.get(name, {})
        cookie = account_data.get("Cookie")

        if not cookie:
            console.err(name, "doesn't have a cookie.")
            continue

        try:
            cookie = configmanager.decrypt(cookie)
        except Exception as e:
            return console.err("Failed to decrypt the cookie:", e)

        try:
            data = robloxapi.check_cookie(cookie)
            new_username = data.get("name", name)

            if new_username == name:
                console.log(f"{name} passed a cookie check.")
                continue

            remove_account(name)

            if account_data.get(new_username):
                console.log("Removed", name, "because the updated entry exists.")
            else:
                add_account(username=new_username, cookie = cookie, alias = account_data.get("Alias"), description = account_data.get("Description"))
                console.log("Updated", name, "to", new_username)

            del cookie
        except Exception as e:
            console.err(f"{name} failed a cookie check:", e)

def create_account_window():
    console.debug("Showing account window.")

    def add_callback():
        name = dpg.get_value("account_name")
        password = dpg.get_value("account_password")
        dpg.delete_item("account_creation_window")

        try:
            add_account(name)
        except Exception as e:
            console.err("Failed to add an account:", e)

    def cancel_callback():
        dpg.delete_item("account_creation_window")

    with dpg.window(label = "New account", tag="account_creation_window", modal = True, no_close = True, no_resize = True, autosize = True, min_size = (0, 0)):
        dpg.add_text("All of these credentials will get typed into a chromium instance.", tag="status")
        dpg.add_input_text(label="Username", hint="OnlyTwentyCharacters", tag="account_name", width=200)
        dpg.add_input_text(label="Password", tag="account_password", width=200, password=True)

        with dpg.group(horizontal = True):
            dpg.add_button(label="Add", callback=add_callback)
            dpg.add_button(label="Cancel", callback=cancel_callback)

def create_windows():
    for c in [GameSearchWindow, ServerSearchWindow, CookieWindow, ImportWindow, JoinWindow]:
        c.create(c)

    #if someones willing to calculate the center of the window i would be very grateful
    with dpg.window(tag="splash", no_title_bar = True, no_move = True, no_collapse = True, no_close = True, no_background = True, modal = True):
        dpg.add_loading_indicator(radius = 10)

    with dpg.window(tag="home"):
        with dpg.menu_bar():
            with dpg.menu(label="Accounts"):
                with dpg.menu(label="Add a new account..."):
                    dpg.add_menu_item(label="Using username and password", callback=create_account_window)
                    dpg.add_menu_item(label="Using a cookie", callback = lambda: CookieWindow.show(CookieWindow))

                dpg.add_menu_item(label="Import accounts from a file", callback=lambda: ImportWindow.show(ImportWindow))
                dpg.add_menu_item(label="Remove selected account(s)", callback=remove_accounts)
                dpg.add_menu_item(label="Refresh selected account(s)", callback=refresh_accounts)
                dpg.add_menu_item(label="Retrieve account(s') information", callback=lambda: InfoWindow.show(InfoWindow))
                dpg.add_menu_item(label="Change account(s') entry information", callback=lambda: ModifyWindow.show(ModifyWindow))
                dpg.add_menu_item(label="Join using the account(s)", callback=lambda: JoinWindow.show(JoinWindow))

            with dpg.menu(label = "Search"):
                dpg.add_menu_item(label = "Game Browser", callback = lambda: GameSearchWindow.show(GameSearchWindow))
                dpg.add_menu_item(label = "Server Browser", callback = lambda: ServerSearchWindow.show(ServerSearchWindow))
            
            # dpg.add_menu_item(label="Settings", callback=lambda: SettingsWindow.show(SettingsWindow))

        with dpg.group(horizontal=True, width=0):
            with dpg.child_window(autosize_x = True, autosize_y = True) as w:
                with dpg.table(header_row=False, row_background=True, tag="account_table"):
                    dpg.add_table_column()

                dpg.bind_item_theme(w, account_table_theme)

    dpg.set_primary_window("home", True)
    # dpg.show_style_editor()

def exit_callback():
    console.log("Exiting")
    configmanager.save_config()

def main():
    console.debug("Starting GUI")
    dpg.setup_dearpygui()
    dpg.show_viewport()

    create_windows()
    update_accounts()
    threading.Thread(target=check_all_accounts).start()
    
    dpg.set_exit_callback(exit_callback)
    dpg.start_dearpygui()
    dpg.destroy_context()