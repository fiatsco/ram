import pathlib
import time
import modules.config as configmanager
import modules.roblox as robloxapi
import modules.console as console
import modules.gui as gui
import dearpygui.dearpygui as dpg
from modules.ui.windows import StatusWindow, Window
from fake_useragent import UserAgent
from selenium import webdriver
from selenium.common.exceptions import NoSuchWindowException, InvalidSessionIdException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

ua = UserAgent()

def retrieve_selenium_cookie(driver):
    while True:
        cookie = driver.get_cookie(".ROBLOSECURITY")

        if cookie and type(cookie) == dict and cookie.get("value"):
            break

        time.sleep(1)

    try:
        data = robloxapi.check_cookie(cookie.get("value"))
    except Exception as e:
        console.warn(e)
        return

    username = data.get("name", "OnlyTwentyCharacters")
    gui.add_account(username = username, cookie = cookie.get("value"))
    driver.quit()
    console.log("Added", username)
    del cookie

def prepare_selenium_options():
    options = webdriver.ChromeOptions()
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-blink-features=AutomationControlled")
    user_agent = ua.random
    options.add_argument(f"--user-agent={user_agent}")
    return options

def click_cookie(driver):
    try:
        wait = WebDriverWait(driver, 120)
        accept_all = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="cookie-banner-wrapper"]/div[1]/div[2]/div/div/button[2]')))
        accept_all.click()
    except Exception as e:
        console.warn("Failed to click 'Accept All':", e)

class CredentialsWindow(Window):
    window_id = "account_credential_window"

    @staticmethod
    def add_callback(self):
        username = dpg.get_value("account_name")
        password = dpg.get_value("account_password")

        self.hide(self)
        account_status = StatusWindow("Credential Login")
        account_status.change("Starting a selenium instance")

        driver = None

        def leave():
            account_status.remove()
            
            if driver:
                driver.quit()

        try:
            driver = webdriver.Chrome(options = prepare_selenium_options())
            driver.get("https://roblox.com/login")
        except Exception as e:
            console.warn("Failed to startup a selenium instance:", e)
            return leave()

        wait = WebDriverWait(driver, 120)
        account_status.change("Waiting for input boxes")
        click_cookie(driver)

        try:
            username_box = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="login-username"]')))
            password_box = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="login-password"]')))
            login_button = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="login-button"]')))
        except Exception as e:
            console.warn("Failed to find input boxes:", e)
            return leave()

        account_status.change("Typing in credentials")
        try:
            username_box.send_keys(username)
            password_box.send_keys(password)
            login_button.click()
        except Exception as e:
            console.warn("Failed to type in credentials:", e)
            return leave()

        account_status.change("Waiting for login. (You might need to solve a captcha)")

        try:
            retrieve_selenium_cookie(driver)
        except Exception as e:
            console.warn("Failed to retrieve the cookie:", e)
        finally:
            leave()

    @staticmethod
    def create(self):
        with dpg.window(label = "New account", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0)):
            dpg.add_text("All of these credentials will get typed into a chromium instance.")
            dpg.add_input_text(label="Username", hint="OnlyTwentyCharacters", tag="account_name", width=200)
            dpg.add_input_text(label="Password", tag="account_password", width=200, password=True)

            with dpg.group(horizontal = True):
                dpg.add_button(label="Add", callback=lambda: self.add_callback(self))
                dpg.add_button(label="Cancel", callback=lambda: self.hide(self))

class QuickLoginWindow(Window):
    window_id = "account_quick_window"

    @staticmethod
    def launch(self):
        self.hide(self)
        headless_value = dpg.get_value(f"{self.window_id}_headless")

        account_status = StatusWindow("Quick Sign in")
        account_status.change(headless_value and "Starting a headless selenium instance" or "Starting a selenium instance")

        driver = None

        def leave():
            account_status.remove()
            
            if driver:
                driver.quit()

            if headless_value:
                console.log("Closed the instance.") # so that the user knows the instance was closed

        try:
            options = prepare_selenium_options()
            if headless_value:
                options.add_argument("--headless=new")
            driver = webdriver.Chrome(options = options)
            driver.get("https://roblox.com/login")
        except Exception as e:
            console.warn("Failed to startup a selenium instance:", e)
            return leave()

        wait = WebDriverWait(driver, 120)
        account_status.change("Waiting for input boxes")
        click_cookie(driver)
        
        try:
            quicksignin_button = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="cross-device-login-button"]')))
        except Exception as e:
            console.warn("Failed to find input boxes:", e)
            return leave()

        account_status.change("Clicking the button")
        try:
            quicksignin_button.click()
        except Exception as e:
            console.warn("Failed to click the button:", e)
            return leave()

        account_status.change("Waiting for code.")

        try:
            code_label = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="radix-12"]/div/div[2]/div/div[4]')))
            account_status.change(f"Your code: {code_label.text}")
        except Exception as e:
            console.warn("Failed to show the code:", e)

            if headless_value:
                return leave()

        try:
            retrieve_selenium_cookie(driver)
        except Exception as e:
            console.warn("Failed to retrieve the cookie:", e)
        finally:
            leave()

    @staticmethod
    def create(self):
        with dpg.window(label = "New account", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0)):
            dpg.add_text("This will launch a selenium session for quick sign in.")
            dpg.add_checkbox(label = "Start headless (will print out the code)", default_value = False, tag=f"{self.window_id}_headless")

            with dpg.group(horizontal = True):
                dpg.add_button(label="Launch", callback=lambda: self.launch(self))
                dpg.add_button(label="Cancel", callback=lambda: self.hide(self))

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
        with dpg.window(label = "New account", tag=self.window_id, show = False, no_resize = True, autosize = True, min_size = (0, 0)):
            dpg.add_input_text(label="Cookie", tag=f"{self.window_id}_cookie", width=200, password=True)

            with dpg.group(horizontal = True):
                dpg.add_button(label="Add", callback = lambda: self.add_callback(self))
                dpg.add_button(label="Cancel", callback = lambda: self.hide(self))

class InfoWindow(Window):
    window_id = "info_window"

    @staticmethod
    def show(self, selected = None):
        if type(selected) != list:
            selected = gui.get_selected_accounts()

        if not selected:
            return console.warn("Select some accounts before changing!")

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

        import_status = StatusWindow("Import")
        
        line_num = 0
        total = 0
        passed = 0
        for v in data:
            line_num += 1

            if not v:
                continue

            total += 1

            import_status.change(f"Checking line {line_num} ({passed}/{total})")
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

        import_status.remove()

        console.log("Added", passed, "/", total, "accounts.")
        self.hide(self)

    @staticmethod
    def create(self): 
        with dpg.file_dialog(label="Please choose a file containing account cookies.", directory_selector=False, show=False, modal=True, tag=self.window_id, width=400, height=300, file_count=1, callback=lambda sender, app_data: self.callback(self, sender, app_data)):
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
        delay = dpg.get_value(f"{self.window_id}_delay")

        self.hide(self)

        accounts_data = configmanager.CONFIG.get("Accounts")

        join_status = StatusWindow("Joining")

        index = 0
        for name in selected:
            index += 1
            account_data = accounts_data.get(name, {})
            cookie = account_data.get("Cookie")

            join_status.change(f"Joining on {name}")

            if not cookie:
                console.err(name, "doesn't have a cookie.")
                continue
            
            try:
                robloxapi.check_cookie(cookie)
            except Exception as e:
                console.err("Cookie check for", name, "failed:", e)
                continue

            try:
                robloxapi.join_game(cookie, game_id, job_id, access_code)
                join_status.change(f"Launched the game on {name}")
                console.log("Joined the game as", name)

                if index != len(selected):
                    time.sleep(delay)
            except Exception as e:
                console.err(f"Failed to join the game as {name}:", e)

            del cookie
        
        join_status.remove()

    @staticmethod
    def create(self):
        with dpg.window(label = "Join a game", tag=self.window_id, modal = False, show = False, no_resize = True, autosize = True, min_size = (0, 0)):
            dpg.add_input_text(label="Game ID", tag=f"{self.window_id}_game_id", width=200, decimal=True, no_spaces=True)
            dpg.add_input_text(label="Job ID", tag=f"{self.window_id}_job_id", width=200, password=True)
            dpg.add_input_text(label="Access Code", tag=f"{self.window_id}_access_code", width=200, password=True)
            dpg.add_input_int(label = "Delay between joins", tag=f"{self.window_id}_delay", default_value = 10, width = 200)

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
        new_group = dpg.get_value(f"{account_window_id}_new_group")
        cookie = account_data.get("Cookie")

        if new_name == current_account:
            gui.modify_account(username = new_name, cookie = cookie, alias = new_alias, description = new_desc, group = new_group)
        else:
            gui.remove_account(current_account)
            gui.add_account(username = new_name, cookie = cookie, alias = new_alias, description = new_desc, group = new_group)

        dpg.delete_item(account_window_id)
        del new_name, new_alias, new_desc, cookie

    @staticmethod
    def multi_change_feedback(self, user_data):
        accounts = user_data
        new_group = dpg.get_value(f"{self.window_id}_multi_group")

        for name in accounts:
            account_data = configmanager.CONFIG.get("Accounts").get(name)

            if not account_data:
                continue

            gui.modify_account(
                username = name, 
                cookie = account_data.get("Cookie"), 
                alias = account_data.get("Alias"), 
                description = account_data.get("Description"), 
                group = new_group
            )

        dpg.delete_item(f"{self.window_id}_multi")

    @staticmethod
    def close(account_window_id):
        dpg.delete_item(account_window_id)
    
    @staticmethod
    def show(self, selected = None):
        if type(selected) != list:
            selected = gui.get_selected_accounts()

        if not selected:
            return console.warn("Select some accounts before changing!")

        if len(selected) == 1:
            selected_account = list(selected)[0]
            account_data = configmanager.CONFIG.get("Accounts").get(selected_account)
            account_window_id = f"{self.window_id}_{selected_account}"

            if dpg.does_item_exist(account_window_id):
                console.warn("Skipping", selected_account, "because the window already exists.")
                return

            with dpg.window(label = f"Change data for '{selected_account}'", tag=account_window_id, show = True, modal = False, no_resize = True, autosize = True, min_size = (0, 0), user_data=account_window_id, on_close = lambda _, __, user_data: self.close(user_data)):
                dpg.add_input_text(label="Name", tag=f"{account_window_id}_new_name", width=200, no_spaces=True, default_value=selected_account)
                dpg.add_input_text(label="Alias", tag=f"{account_window_id}_new_alias", width=200, default_value=(account_data.get("Alias") or ""))
                dpg.add_input_text(label="Description", tag=f"{account_window_id}_new_desc", width=200, default_value=(account_data.get("Description") or ""))
                dpg.add_combo(label="Group", tag=f"{account_window_id}_new_group", width=200, items = configmanager.get_group_names() + ["None"], default_value=(account_data.get("Group", "None") or "None"))

                with dpg.group(horizontal = True):
                    dpg.add_button(label="Change", callback = self.change_callback, user_data=(selected_account, account_window_id, account_data))
                    dpg.add_button(label="Cancel", callback = lambda _, __, user_data: self.close(user_data), user_data=account_window_id)
        else:
            with dpg.window(label = f"Change data for multiple accounts", tag=f"{self.window_id}_multi", no_resize = True, autosize = True, min_size = (0, 0)):
                dpg.add_combo(label="Group", tag=f"{self.window_id}_multi_group", width=200, items = configmanager.get_group_names() + ["None"], default_value="None")

                with dpg.group(horizontal = True):
                    dpg.add_button(label="Change", callback = lambda a, b, user_data: self.multi_change_feedback(self, user_data), user_data=selected)
                    dpg.add_button(label="Cancel", callback = lambda _, __, user_data: self.close(user_data), user_data=f"{self.window_id}_multi")