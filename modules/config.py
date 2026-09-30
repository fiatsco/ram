import json
import copy
import pathlib
import time
import string
import random
from cryptography.fernet import Fernet

import modules.console as console

BASE_CONFIG = {
    "DO NOT SHARE THIS FILE WITH ANYONE ELSE": "",
    "IT CONTAINS YOUR KEY THAT CAN BE USED TO ENCRYPT YOUR": "COOKIES",
    "THE SECURITY OF THIS PROGRAM SHOULD BE IMPROVED LATER OR": "SOONER",
    "Key": "",
    "Settings": {}, #unused rn
    "Accounts": {}
}

ACCOUNTS_FILE = pathlib.Path("main.json") 
KEY = Fernet.generate_key()
CONFIG = copy.deepcopy(BASE_CONFIG)

def load_key():
    # todo: improve security of this because it's not that hard to get the key and decrypt your cookies
    # idea: something that keepass does, aka encrypted with a password
    global KEY

    KEY_ENTRY = CONFIG.get("Key")

    if not KEY_ENTRY:
        CONFIG.update({
            "Key": KEY.decode()
        })
        save_config()
    else:
        KEY = KEY_ENTRY.encode()

def encrypt(value : str | bytes):
    if not value:
        return ""

    cipher = Fernet(KEY)

    if type(value) == str:
        value = value.encode()

    return cipher.encrypt(value).decode()

def decrypt(value : str | bytes):
    if not value:
        return ""

    cipher = Fernet(KEY)

    if type(value) == str:
        value = value.encode()

    return cipher.decrypt(value).decode()

def read_config():
    console.debug("Reading config.")
    return CONFIG

def load_config():
    global CONFIG

    if not ACCOUNTS_FILE.exists():
        console.warn("Accounts file doesn't exist, creating.")
        save_config()
        return
        
    try: 
        data = ACCOUNTS_FILE.read_text()
        CONFIG = json.loads(data)
        CONFIG.setdefault("Config", {})
        CONFIG.setdefault("Accounts", {})
        check_settings()
            
        console.debug("Loaded config")
    except Exception as e:
        console.fatal("Failed to load accounts.json. Error:", e)

def save_config():
    with open(ACCOUNTS_FILE, "w") as f:
        json.dump(CONFIG, f, indent = 4)

    console.debug("Saved config")

def get_account_names():
    accounts = CONFIG.setdefault("Accounts", {})
    console.debug("Getting account names")

    return list(accounts.keys())

def add_account(username : str, cookie : str = None, alias : str = None, description : str = None):
    accounts = CONFIG.setdefault("Accounts", {})

    if username in accounts:
        raise ValueError(f"'{username}' already exists as an account.")

    accounts.update({
        username: {
            "Alias": alias,
            "Description": description,
            "Cookie": encrypt(cookie)
        }
    })
    console.debug("Added an account:", username)

def modify_account(username : str, cookie : str = None, alias : str = None, description : str = None):
    accounts = CONFIG.setdefault("Accounts", {})

    if not username in accounts:
        raise ValueError(f"'{username}' doesn't exist as an account.")

    accounts.update({
        username: {
            "Alias": alias,
            "Description": description,
            "Cookie": encrypt(cookie)
        }
    })

    console.debug("Modified an account:", username)

def remove_account(username : str):
    accounts = CONFIG.setdefault("Accounts", {})

    if not username in accounts:
        raise ValueError(f"'{username}' doesn't exist as an account.")

    accounts.pop(username)
    console.debug("Removed an account:", username)

def check_settings():
    default_settings = BASE_CONFIG.get("Settings")

    for index, value in default_settings.items():
        if get_setting(index, None) is None:
            set_setting(index, value)
            console.log("Set a default value for setting", index)

    settings = get_settings()

    for index in list(settings.keys()):
        if default_settings.get(index, None) is None:
            remove_setting(index)
            console.log("Removed unused setting", index)

def get_settings() -> dict:
    return CONFIG.get("Settings", {})

def get_setting(index : str, default : any = None):
    settings = get_settings()

    return settings.get(index, default)

def set_setting(index : str, value : any):
    settings = get_settings()
    settings.update({
        index: value
    })
    save_config()

def remove_setting(index : str):
    settings = get_settings()
    del settings[index]
    save_config()

if __name__ == "__main__":
    def test(title, func = lambda: print(), *args, **kwargs):
        print("---", title)
        
        try: 
            func(*args, **kwargs)
            save_config()
            time.sleep(0.1)
        except Exception as e:
            print(e)

    print(CONFIG)
    test("No args", func = add_account)
    test("Only username", func = add_account, username = "test")
    test("Cookie and Username", func = add_account, cookie = "test", username = "test1")
    test("Cookie, Username and Alias", func = add_account, cookie = "test", username = "test2", alias = "Main Account")
    test("Cookie, Username, Description and Alias", func = add_account, cookie = "test", username = "farmbot12345", alias = "Farming Account", description = "meow meow meow meow meow meow")
    test("Cookie and Username Modification", func = modify_account, cookie = "newtest", username = "test1")
    test("Modifying an invalid account", func = modify_account, username = "beasebssaebasebaseb")
    test("Duplicate", func = add_account, cookie = "test", username = "example")
    test("Cookie and Alias", func = add_account, cookie = "test", username = "example2")
    for i in range(10):
        test(f"Account {i}", func = add_account, cookie = "test", username = f"account{i}", alias = ''.join(random.choices(string.ascii_letters, k=10)))