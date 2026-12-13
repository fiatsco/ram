import json
import copy
import pathlib
import time
import string
import random
import os
import base64
import threading
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

import modules.console as console
import modules.vars as gvars
import modules.gui as gui

BASE_CONFIG = {
    # "Flag": some value
    "Settings": {}, #unused rn

    # "Group": [1, 2, 3]
    "Groups": {},

    # "Name": {"Cookie": "", "Description": "", "Alias": "", "Group": ""}
    "Accounts": {}
}

ACCOUNTS_FILE = pathlib.Path(gvars.DEBUG_MODE and "dev.json" or "main.json")
CONFIG = copy.deepcopy(BASE_CONFIG)
MAGIC = b"\x02\x01\x03\x07\x06\x09\x04\x02\x00"
SALT_LEN = 16

saved_password = ""

def derive_key(password : str, salt : bytes):
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA512(),
        salt=salt, 
        length=32, 
        iterations=1000,
        backend=default_backend()
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))

def exists():
    return ACCOUNTS_FILE.exists()

def save_config(password : str = None):
    if not password:
        if gvars.DEBUG_MODE:
            password = "DevelopmentPassword"
        elif saved_password:
            password = saved_password
        else:
            raise Exception("The password is empty.")

    salt = os.urandom(SALT_LEN)
    key = derive_key(password, salt)
    token = Fernet(key).encrypt(json.dumps(CONFIG).encode())

    with open(ACCOUNTS_FILE, "wb") as f:
        f.write(MAGIC + salt + token)

    console.debug("Saved config")

def load_config(password : str = None):
    global CONFIG

    if not password:
        if gvars.DEBUG_MODE:
            password = "DevelopmentPassword"
        elif saved_password:
            password = saved_password
        else:
            raise Exception("The password is empty.")

    if not ACCOUNTS_FILE.exists():
        console.warn("Creating the config file.")
        save_config(password)
        return
    
    data = ACCOUNTS_FILE.read_bytes()

    if not data.startswith(MAGIC):
        raise ValueError("Missing magic bytes")

    salt = data[len(MAGIC):len(MAGIC) + SALT_LEN]
    token = data[len(MAGIC) + SALT_LEN:]

    data = Fernet(derive_key(password, salt)).decrypt(token)
    CONFIG = json.loads(data)
    CONFIG.setdefault("Config", {})
    CONFIG.setdefault("Accounts", {})
    CONFIG.setdefault("Groups", {})
    check_settings()
    console.debug("Loaded config")

def get_account_names():
    accounts = CONFIG.setdefault("Accounts", {})

    return list(accounts.keys())

def get_group_names():
    groups = CONFIG.setdefault("Groups", {})

    return list(groups.keys())

def add_account(username : str, cookie : str = None, alias : str = None, description : str = None, group : str = None):
    accounts = CONFIG.setdefault("Accounts", {})

    if username in accounts:
        raise ValueError(f"'{username}' already exists as an account.")

    accounts.update({
        username: {
            "Alias": alias,
            "Description": description,
            "Cookie": cookie,
            "Group": group
        }
    })
    
    console.debug("Added an account:", username)
    threading.Thread(target = gui.check_account, args=(username, )).start()

def modify_account(username : str, cookie : str = None, alias : str = None, description : str = None, group : str = None):
    accounts = CONFIG.setdefault("Accounts", {})

    if not username in accounts:
        raise ValueError(f"'{username}' doesn't exist as an account.")

    accounts.update({
        username: {
            "Alias": alias,
            "Description": description,
            "Cookie": cookie,
            "Group": group
        }
    })

    console.debug("Modified an account:", username)
    threading.Thread(target = gui.check_account, args=(username, )).start()

def remove_account(username : str):
    accounts = CONFIG.setdefault("Accounts", {})

    if not username in accounts:
        raise ValueError(f"'{username}' doesn't exist as an account.")

    accounts.pop(username)
    console.debug("Removed an account:", username)

def bulk_remove(usernames : list):
    for name in usernames:
        accounts = CONFIG.setdefault("Accounts", {})

        if not name in accounts:
            raise ValueError(f"'{name}' doesn't exist as an account.")

        accounts.pop(name)
        console.debug("Removed an account:", name)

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

def get_groups() -> dict:
    return CONFIG.get("Groups", {})

def get_group_color(name : str):
    groups = get_groups()
    return groups.get(name)

def add_group(name : str, color : list = None):
    if color is None:
        color = (255, 255, 255)

    if type(color) != list:
        raise TypeError("Color is not a valid list.")

    if len(color) != 3:
        raise TypeError("Color does not contain 3 values.")

    groups = get_groups()
    should_save = True

    if name in groups:
        should_save = False

    groups.update({
        name: color
    })

    # note: dont always save the group, it really fucks with the performance.
    # it's probably better to only save it once instead of saving it everytime. if the user will normally close dpg window, it will save anyway, and if not, then at worst it will be differently miscolored
    if should_save:
        save_config()

def remove_group(name : str):
    groups = get_groups()

    if name not in groups:
        raise Exception(name, "is not a valid group.")

    del groups[name]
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