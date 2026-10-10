import pyperclip
from functools import wraps

import modules.config as configmanager
import modules.console as console
import modules.roblox as robloxapi

available = len(pyperclip.determine_clipboard()) != 0

if not available:
    console.warn("You do not have any available clipboards on your machine. Copy features will not work.")

def available_deco(f):
    @wraps(f)
    def wrapper(*args, **kwds):
        if not available:
            return console.warn("Cannot copy because no available clipboards were detected.")

        return f(*args, **kwds)

    return wrapper

@available_deco
def copy(text : str):
    try:
        pyperclip.copy(text)
        console.debug("Copied to clipboard.")
    except Exception as e:
        console.err("Failed to copy to clipboard:", e)

@available_deco
def username(account : str):
    copy(account)

@available_deco
def cookie(account : str):
    data = configmanager.CONFIG.get("Accounts", {}).get(account)

    if not data:
        return console.warn("Failed to find", account, "in accounts.")

    cookie = data.get("Cookie")

    if not cookie:
        return console.warn(account, "doesn't have a cookie.")

    copy(cookie)

@available_deco
def userid(account : str):
    data = configmanager.CONFIG.get("Accounts", {}).get(account)

    if not data:
        return console.warn("Failed to find", account, "in accounts.")

    cookie = data.get("Cookie")

    if not cookie:
        return console.warn(account, "doesn't have a cookie.")

    data = robloxapi.check_cookie(cookie)
    uid = data.get("id")

    if not uid:
        return console.warn("Failed to get user ID for", account)

    copy(uid)

@available_deco
def alias(account : str):
    data = configmanager.CONFIG.get("Accounts", {}).get(account)

    if not data:
        return console.warn("Failed to find the account in accounts.")

    value = data.get("Description")

    if not value:
        return console.warn("Account doesn't have an alias.")

    copy(value)

@available_deco
def description(account : str):
    data = configmanager.CONFIG.get("Accounts", {}).get(account)

    if not data:
        return console.warn("Failed to find the account in accounts.")

    value = data.get("Description")

    if not value:
        return console.warn("Account doesn't have a description.")

    copy(value)