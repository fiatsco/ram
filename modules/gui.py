import datetime
import threading
import time
import sys
import random
import string
import dearpygui.dearpygui as dpg
import modules.config as configmanager
import modules.roblox as robloxapi
import modules.console as console
import modules.vars as gvars
import modules.copy as copy
from modules.ui.windows import StatusWindow, SettingsWindow, GroupsWindow
from modules.ui.accounts import CookieWindow, InfoWindow, ImportWindow, JoinWindow, ModifyWindow, CredentialsWindow, QuickLoginWindow
from modules.ui.search import GameSearchWindow, ServerSearchWindow

dpg.create_context()
dpg.create_viewport(title=f"Roblox Account Manager", width=800, height=480)

invalid_accounts = []
moderated_accounts = []
selected_accounts = set()
group_themes = {}

with dpg.theme() as account_table_theme:
    with dpg.theme_component(dpg.mvChildWindow):
        dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, 0)
        dpg.add_theme_style(dpg.mvStyleVar_SelectableTextAlign, 0.005, 0)

    with dpg.theme_component(dpg.mvTooltip):
        dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 8, 4)

with dpg.theme() as account_row_normal:
    with dpg.theme_component(dpg.mvTableRow):
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (255, 255, 255, 0))
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (255, 255, 255, 15))

    with dpg.theme_component(dpg.mvSelectable):
        dpg.add_theme_color(dpg.mvThemeCol_Header, (66, 150, 250, 100))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (66, 150, 250, 150))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (66, 150, 250, 255))

with dpg.theme() as account_row_error:
    with dpg.theme_component(dpg.mvTableRow):
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (100, 25, 25, 50))
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (100, 25, 35, 60))

    with dpg.theme_component(dpg.mvSelectable):
        dpg.add_theme_color(dpg.mvThemeCol_Header, (100, 25, 35, 100))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (100, 25, 35, 150))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (100, 25, 35, 255))

with dpg.theme() as account_row_warn:
    with dpg.theme_component(dpg.mvTableRow):
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (100, 100, 25, 50))
        dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (100, 100, 25, 60))

    with dpg.theme_component(dpg.mvSelectable):
        dpg.add_theme_color(dpg.mvThemeCol_Header, (100, 100, 25, 100))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (100, 100, 25, 150))
        dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (100, 100, 25, 255))

def show_splash_screen():
    dpg.configure_item("splash", show=True)

def hide_splash_screen():
    dpg.configure_item("splash", show=False)

def get_selected_accounts():
    if len(selected_accounts) == 0:
        return None

    return selected_accounts

def update_accounts():
    rows = dpg.get_item_children("account_table", 1)

    for row in rows:
        dpg.delete_item(row)

    accounts = configmanager.CONFIG.get("Accounts")

    for name, data in accounts.items():
        row_tag = f"account_row_{name}"
        selectable_tag = f"account_{name}"

        with dpg.table_row(parent="account_table", tag=row_tag) as row:
            alias = data.get("Alias")

            if alias and type(alias) == str:
                display_name = f"{alias} ({name})"
            else:
                display_name = name

            selectable = dpg.add_selectable(label=display_name, callback=select_account, tag=selectable_tag, user_data=name, default_value = (name in selected_accounts))

            group_name = data.get("Group")

            if name in invalid_accounts:
                dpg.bind_item_theme(row_tag, account_row_error)
            elif name in moderated_accounts:
                dpg.bind_item_theme(row_tag, account_row_warn)
            elif group_name:
                group_color_value = configmanager.get_group_color(group_name)
                if not group_color_value:
                    data.update({
                        "Group": None
                    })
                else:
                    color = group_themes.get(group_name)

                    if not color:
                        group_color_value = configmanager.get_group_color(group_name)

                        with dpg.theme() as group_theme:
                            r, g, b = group_color_value

                            with dpg.theme_component(dpg.mvTableRow):
                                dpg.add_theme_color(dpg.mvThemeCol_TableRowBg, (r, g, b, 100))
                                dpg.add_theme_color(dpg.mvThemeCol_TableRowBgAlt, (r, g, b, 110))

                            with dpg.theme_component(dpg.mvAll):
                                dpg.add_theme_color(dpg.mvThemeCol_Header, (r, g, b, 100))
                                dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (r, g, b, 150))
                                dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (r, g, b, 255))

                        group_themes[name] = group_theme

                    dpg.bind_item_theme(row_tag, group_theme)
            else:
                dpg.bind_item_theme(row_tag, account_row_normal)

            description = data.get("Description")

            if description and type(description) == str:
                with dpg.tooltip(selectable):
                    dpg.add_text(description)

            with dpg.popup(selectable, mousebutton=dpg.mvMouseButton_Right, min_size = (0, 0)):
                with dpg.menu(label = "Copy", enabled = copy.available):
                    dpg.add_menu_item(label = "Username", user_data = name, enabled = copy.available, callback = lambda _, __, user_data: copy.username(user_data))
                    dpg.add_menu_item(label = "User ID", user_data = name, enabled = copy.available, callback = lambda _, __, user_data: copy.userid(user_data))
                    dpg.add_menu_item(label = "Cookie", user_data = name, enabled = copy.available, callback = lambda _, __, user_data: copy.cookie(user_data))
                    dpg.add_menu_item(label = "Alias", user_data = name, enabled = copy.available, callback = lambda _, __, user_data: copy.alias(user_data))
                    dpg.add_menu_item(label = "Description", user_data = name, enabled = copy.available, callback = lambda _, __, user_data: copy.description(user_data))

                
                dpg.add_menu_item(label="Modify account", user_data=name, callback = lambda _, __, user_data: ModifyWindow.show(ModifyWindow, [user_data]))
                dpg.add_menu_item(label="Retrieve account information", user_data=name, callback = lambda _, __, user_data: InfoWindow.show(InfoWindow, [user_data]))
                dpg.add_menu_item(label="Check account", user_data=name, callback=lambda __, _, user_data: check_account(user_data))
                dpg.add_menu_item(label="Refresh account", user_data=name, callback=lambda __, _, user_data: refresh_account(user_data))
                dpg.add_menu_item(label="Remove account", user_data=name, callback=lambda __, _, user_data: remove_account(user_data))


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
    selected_accounts.discard(name)

    if name in invalid_accounts:
        invalid_accounts.remove(name)
    elif name in moderated_accounts:
        moderated_accounts.remove(name)

    configmanager.save_config()
    update_accounts()

def bulk_remove(names):
    configmanager.bulk_remove(names)

    for name in names:
        selected_accounts.discard(name)

        if name in invalid_accounts:
            invalid_accounts.remove(name)
        elif name in moderated_accounts:
            moderated_accounts.remove(name)

    configmanager.save_config()
    update_accounts()

def remove_accounts():
    if len(selected_accounts) == 0:
        return

    bulk_remove(list(selected_accounts))

def select_account(sender, app_data, account_name):
    if app_data:
        selected_accounts.add(account_name)
    else:
        selected_accounts.discard(account_name)

def invalidate_account(name):
    if dpg.does_item_exist(f"account_row_{name}"):
        dpg.bind_item_theme(f"account_row_{name}", account_row_error)
    
    invalid_accounts.append(name)

def warn_account(name):
    if dpg.does_item_exist(f"account_row_{name}"):
        dpg.bind_item_theme(f"account_row_{name}", account_row_warn)

    moderated_accounts.append(name)

def check_account(name):
    accounts_data = configmanager.CONFIG.get("Accounts")
    account = accounts_data.get(name)

    if not account:
        console.err("Account", name, "does not exists.")
        return

    cookie = account.get("Cookie")
    if not cookie:
        console.err(name, "doesn't have a cookie.")
        invalidate_account(name)
        return
            
    try:
        moderated, data = robloxapi.get_moderation_status(cookie)
    except Exception as e:
        console.err(name, "errored when checking:", e)
        invalidate_account(name)
        return
    else:
        if moderated:
            console.warn(name, "is moderated for", data.get("label"), "for", data.get("duration"))
            warn_account(name)
        else:
            console.log(name, "doesn't have any violations.")

def check_all_accounts():
    check_account_status = StatusWindow("Checking Acconuts")

    console.log("Checking all accounts.")
    accounts_data = configmanager.CONFIG.get("Accounts")

    for name in accounts_data.keys():
        check_account_status.change(f"Checking {name}")
        check_account(name)

    check_account_status.remove()
    hide_splash_screen()

def refresh_account(name):
    accounts_data = configmanager.CONFIG.get("Accounts")
    account = accounts_data.get(name)

    if not account:
        console.err("Account", name, "does not exists.")
        return
    
    cookie = account.get("Cookie")

    if not cookie:
        console.err(name, "doesn't have a cookie.")
        return

    try:
        data = robloxapi.check_cookie(cookie)
        new_username = data.get("name", name)

        if new_username == name:
            console.log(f"{name} doesn't need to be refreshed.")
            return

        remove_account(name)

        if account.get(new_username):
            console.log("Removed", name, "because the updated entry exists.")
        else:
            add_account(username=new_username, cookie = cookie, alias = account.get("Alias"), description = account.get("Description"))
            console.log("Updated", name, "to", new_username)

        del cookie
    except Exception as e:
        console.err(name, "failed a cookie check:", e)

def refresh_accounts():
    selections = get_selected_accounts()

    if not selections:
        return console.warn("You didn't select any accounts.")

    accounts_data = configmanager.CONFIG.get("Accounts")
    accounts_needed_to_update = {}

    for name in list(selections):
        refresh_account(name)

def clear_selection():
    selected_accounts.clear()
    update_accounts()

def debug_add_account():
    for i in range(10):
        username = ''.join(random.choices(string.ascii_letters, k = 10))
        add_account(username = username)

def on_load():
    update_accounts()
    threading.Thread(target=check_all_accounts).start()
    GroupsWindow.update_list(GroupsWindow)

def password_handler():
    if gvars.DEBUG_MODE:
        configmanager.load_config()
        on_load()
        configmanager.saved_password = "DevelopmentPassword"
        return

    def unlock():
        password = dpg.get_value("unlock_password")
        
        try:
            configmanager.load_config(password)
            on_load()
            configmanager.saved_password = password
            dpg.delete_item("password_window")
        except Exception as e:
            console.err("Unlocking failed:", e)

    def gexit():
        dpg.stop_dearpygui()
    
    with dpg.window(label = "Password", tag="password_window", autosize = True, min_size = (0, 0), modal = True):
        if configmanager.exists():
            dpg.add_text("Please type in your password to access your configuration:")
        else:
            dpg.add_text("Please type in a password that will be used to encrypt your configuration:")
            dpg.add_text("MAKE SURE TO REMEMBER IT AFTERWARDS, OTHERWISE YOU WILL BE LOCKED OUT!")
        
        with dpg.group(horizontal = True):
            dpg.add_input_text(label = "", width = 200, tag = "unlock_password", password=True)
            dpg.add_button(label = "Unlock", callback=unlock)
            dpg.add_button(label = "Exit", callback=gexit)

def create_windows():
    for c in [GameSearchWindow, ServerSearchWindow, CookieWindow, ImportWindow, JoinWindow, CredentialsWindow, QuickLoginWindow, GroupsWindow]:
        c.create(c)

    #if someones willing to calculate the center of the window i would be very grateful
    with dpg.window(tag="splash", no_title_bar = True, show = False, no_move = True, no_collapse = True, no_close = True, no_background = True, modal = True):
        dpg.add_loading_indicator(radius = 10)

    with dpg.window(tag="home"):
        with dpg.menu_bar():
            with dpg.menu(label="Accounts"):
                with dpg.menu(label="Add a new account..."):
                    dpg.add_menu_item(label="Using username and password", callback = lambda: CredentialsWindow.show(CredentialsWindow))
                    dpg.add_menu_item(label="Using quick sign in", callback = lambda: QuickLoginWindow.show(QuickLoginWindow))
                    dpg.add_menu_item(label="Using a cookie", callback = lambda: CookieWindow.show(CookieWindow))

                dpg.add_menu_item(label="Import accounts from a file", callback=lambda: ImportWindow.show(ImportWindow))
                dpg.add_menu_item(label="Remove selected account(s)", callback=remove_accounts)
                dpg.add_menu_item(label="Refresh selected account(s)", callback=refresh_accounts)
                dpg.add_menu_item(label="Retrieve account(s') information", callback=lambda: InfoWindow.show(InfoWindow))
                dpg.add_menu_item(label="Change account(s') entry information", callback=lambda: ModifyWindow.show(ModifyWindow))
                dpg.add_menu_item(label="Join using the account(s)", callback=lambda: JoinWindow.show(JoinWindow))
                dpg.add_menu_item(label="Clear account selection", callback=clear_selection)

            with dpg.menu(label = "Search"):
                dpg.add_menu_item(label = "Game Browser", callback = lambda: GameSearchWindow.show(GameSearchWindow))
                dpg.add_menu_item(label = "Server Browser", callback = lambda: ServerSearchWindow.show(ServerSearchWindow))
            
            dpg.add_menu_item(label="Groups", callback=lambda: GroupsWindow.show(GroupsWindow))
            # dpg.add_menu_item(label="Settings", callback=lambda: SettingsWindow.show(SettingsWindow))

            if gvars.DEBUG_MODE:
                with dpg.menu(label = "Debug"):
                    dpg.add_menu_item(label = "Add garbage accounts", callback = debug_add_account)

        with dpg.group(horizontal=True, width=0):
            with dpg.child_window(autosize_x = True, autosize_y = True) as w:
                with dpg.table(header_row=False, row_background=True, tag="account_table"):
                    dpg.add_table_column()

                dpg.bind_item_theme(w, account_table_theme)

    dpg.set_primary_window("home", True)
    # dpg.show_style_editor()

def exit_callback():
    console.log("Exiting")

    if configmanager.saved_password:
        configmanager.save_config()

def main():
    console.debug("Starting GUI")
    dpg.setup_dearpygui()
    dpg.show_viewport()

    create_windows()
    password_handler()
    
    dpg.set_exit_callback(exit_callback)
    dpg.start_dearpygui()
    dpg.destroy_context()