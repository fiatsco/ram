import requests
import time
import math
import random
import os
import subprocess
import platform
import webbrowser
import urllib, urllib.parse
import re
import uuid
from datetime import datetime

if __name__ == "__main__":
    import console as console
else:
    import modules.console as console

def check_cookie(cookie : str) -> dict:
    if not cookie:
        raise ValueError("No cookie.")

    if not cookie.startswith("_|WARNING:-DO-NOT-SHARE-THIS.--Sharing-this-will-allow-someone-to-log-in-as-you-and-to-steal-your-ROBUX-and-items.|"):
        raise ValueError("Not a roblox cookie.")
    
    req = requests.get("https://users.roblox.com/v1/users/authenticated", cookies = {
        ".ROBLOSECURITY": cookie
    })

    if req.status_code == 401:
        raise Exception("Invalid cookie.")

    if req.status_code != 200:
        raise Exception(f"Status code {req.status_code}")

    return req.json()

def gather_info(cookie : str) -> dict:
    if not cookie:
        raise ValueError("No cookie.")

    if not cookie.startswith("_|WARNING:-DO-NOT-SHARE-THIS.--Sharing-this-will-allow-someone-to-log-in-as-you-and-to-steal-your-ROBUX-and-items.|"):
        raise ValueError("Not a roblox cookie.")

    basic = requests.get("https://users.roblox.com/v1/users/authenticated", cookies = {
        ".ROBLOSECURITY": cookie
    })

    if basic.status_code == 401:
        raise Exception("Invalid cookie.")

    if basic.status_code != 200:
        raise Exception(f"Status code {basic.status_code}")

    basic = basic.json()
    user_id = basic.get("id", 0)

    if user_id == 0:
        raise Exception("The received user id is invalid.")

    try:
        robux = requests.get(f"https://economy.roblox.com/v1/users/{user_id}/currency", cookies = {
            ".ROBLOSECURITY": cookie
        }).json()['robux']
    except Exception as e:
        robux = 0

    followers = (requests.get(f"https://friends.roblox.com/v1/users/{user_id}/followers/count").json() or {}).get("count", 0)
    following = (requests.get(f"https://friends.roblox.com/v1/users/{user_id}/following/count").json() or {}).get("count", 0)
    friends = (requests.get(f"https://friends.roblox.com/v1/users/{user_id}/friends/count").json() or {}).get("count", 0)

    return {
        "ID": user_id,
        "Username": basic.get("name", "OnlyTwentyCharacters"),
        "Display Name": basic.get("displayName", "Display"),
        "Balance": robux,
        "Followers": followers,
        "Following": following,
        "Friends": friends
    }

def get_moderation_status(cookie : str):
    if not cookie:
        raise ValueError("No cookie.")

    if not cookie.startswith("_|WARNING:-DO-NOT-SHARE-THIS.--Sharing-this-will-allow-someone-to-log-in-as-you-and-to-steal-your-ROBUX-and-items.|"):
        raise ValueError("Not a roblox cookie.")

    req = requests.get("https://usermoderation.roblox.com/v1/not-approved", headers = {
        "Referer": "https://www.roblox.com/"
    }, cookies = {
        ".ROBLOSECURITY": cookie
    })

    if req.status_code == 401:
        raise Exception("Invalid cookie.")

    if req.status_code != 200:
        raise Exception(f"Status code {req.status_code}")

    restriction = req.json()
    
    if len(restriction) == 0:
        return False, "None"

    start_date = restriction.get("beginDate")
    if start_date:
        start_date = datetime.fromisoformat(start_date)

    end_date = restriction.get("endDate")
    if end_date:
        end_date = datetime.fromisoformat(end_date)
    
    duration = 0
    if start_date and not end_date:
        duration = "Terminated"
    elif start_date and end_date:
        diff = end_date - start_date
        parts = []

        if diff.days != 0:
            parts.append(f"{diff.days} day(s)")
        
        if diff.seconds != 0:
            hours = (diff.seconds // 3600) % 60
            minutes = (diff.seconds % 3600) // 60
            seconds = diff.seconds % 60

            if hours != 0:
                parts.append(f"{hours} hour(s)")

            if minutes != 0:
                parts.append(f"{minutes} minute(s)")

            if seconds != 0:
                parts.append(f"{seconds} second(s)")

        duration = ", ".join(parts)
    else:
        duration = "Unknown"
    
    data = {
        "label": restriction.get("labelTranslationKey", "unknown").removeprefix("Label."), # to avoid language barriers, we can just print the label key directly
        "message": restriction.get("messageToUser", "No message."),
        "decision": restriction.get("consequenceTransparencyMessage", "Unknown decision."),
        "duration": duration
    }

    return True, data

def get_csrf_token(cookie : str):
    if not cookie:
        raise ValueError("No cookie.")

    if not cookie.startswith("_|WARNING:-DO-NOT-SHARE-THIS.--Sharing-this-will-allow-someone-to-log-in-as-you-and-to-steal-your-ROBUX-and-items.|"):
        raise ValueError("Not a roblox cookie.")

    req = requests.post("https://auth.roblox.com/v2/login", headers = {
        "Referer": "https://www.roblox.com/"
    }, cookies = {
        ".ROBLOSECURITY": cookie
    })

    return req.headers.get("x-csrf-token")

def get_auth_ticket(cookie : str, csrf_token : str = None):
    if not cookie:
        raise ValueError("No cookie.")

    if not cookie.startswith("_|WARNING:-DO-NOT-SHARE-THIS.--Sharing-this-will-allow-someone-to-log-in-as-you-and-to-steal-your-ROBUX-and-items.|"):
        raise ValueError("Not a roblox cookie.")

    if not csrf_token:
        csrf_token = get_csrf_token(cookie)

    req = requests.post("https://auth.roblox.com/v1/authentication-ticket/", headers = {
        "Content-Type": "application/json",
        "Referer": "https://www.roblox.com/",
        "RBX-For-Gameauth": "true",
        "X-CSRF-TOKEN": csrf_token
    }, cookies = {
        ".ROBLOSECURITY": cookie
    })

    if req.status_code == 401:
        raise Exception("Invalid cookie.")

    if req.status_code != 200:
        raise Exception(f"Status code {req.status_code}")

    return req.headers.get('rbx-authentication-ticket', None)

reserved_links = {}
vip_pattern = re.compile(r"privateServerLinkCode=(.+)", flags=re.MULTILINE)
share_link_pattern = re.compile(r"[?&]code=([^&]+)")
access_code_pattern = re.compile(r"Roblox.GameLauncher.joinPrivateGame\(\d+\,\s*'(\w+\-\w+\-\w+\-\w+\-\w+)'", flags=re.MULTILINE)

def retrieve_codes_from_linkcode(game : int, code : str, cookie : str, csrf_token : str):
    content = requests.get(f"https://www.roblox.com/games/{game}", headers = {
        "Referer": "https://www.roblox.com/",
        "X-CSRF-TOKEN": csrf_token
    }, cookies = {
        ".ROBLOSECURITY": cookie
    }, params = {
        "privateServerLinkCode": code
    })

    if content.status_code != 200:
        raise Exception(f"Status code {content.status_code}")

    match = access_code_pattern.search(content.text)

    if match:
        return match.group(1)
    else:
        raise Exception("Failed to retrieve access code.")

def join_game(cookie : str, game_id : int, job_id : str = None, vip_link : str = None):
    csrf_token = get_csrf_token(cookie)
    ticket = get_auth_ticket(cookie, csrf_token)
    launch_time = math.floor(time.time() * 1000)
    browser_tracker_id = random.randint(1, 1_000_000_000)

    link_code = None
    access_code = None

    if vip_link:
        vip_match = vip_pattern.search(vip_link)
        share_match = share_link_pattern.search(vip_link)

        if vip_match:
            link_code = vip_match.group(1)
            access_code = retrieve_codes_from_linkcode(game_id, link_code, cookie, csrf_token)
        elif share_match:
            req = requests.post("https://apis.roblox.com/sharelinks/v1/resolve-link", json = {
                "linkId": share_match.group(1), 
                "linkType": "Server"
            }, headers = {
                "X-CSRF-TOKEN": csrf_token
            }, cookies = {
                ".ROBLOSECURITY": cookie
            })

            if req.status_code == 200:
                data = req.json()
                invite_data = data.get("privateServerInviteData")
                link_code = invite_data.get("linkCode")
                access_code = retrieve_codes_from_linkcode(game_id, link_code, cookie, csrf_token)
            else:
                console.warn("Failed to resolve share link.")
        else:
            console.warn("Failed to match the link to vip and share patterns.")

    place_launcher = (
        "https://assetgame.roblox.com/game/PlaceLauncher.ashx?request=" +
        ("RequestPrivateGame" if link_code else f"RequestGame{'Job' if job_id else ''}") +
        f"&browserTrackerId={browser_tracker_id}" +
        f"&placeId={game_id}" +
        (f"&accessCode={access_code}&linkCode={link_code}" if (link_code and access_code) else f'&gameId={job_id}' if job_id else '')
    )

    uri = (
        "roblox-player:1" +
        "+launchmode:play" +
        f"+gameinfo:{ticket}" + 
        f"+launchtime:{launch_time}" +
        f"+placelauncherurl:{place_launcher}" +
        f"+browsertrackerid:{browser_tracker_id}" +
        "+robloxLocale:en_us" +
        "+gameLocale:en_us" +
        "+channel:"
    )

    system = platform.system()

    kwargs = dict(
        stdin = subprocess.DEVNULL,
        stdout = subprocess.DEVNULL,
        stderr = subprocess.DEVNULL,
        close_fds = True
    )

    try:
        if system == "Windows":
            kwargs["creationflags"] = (
                subprocess.DETACHED_PROCESS |
                subprocess.CREATE_NEW_PROCESS_GROUP
            )

            subprocess.Popen(["cmd", "/c", "start", "", uri], **kwargs)
        elif system == "Darwin":
            subprocess.Popen(["open", "-g", uri], start_new_session=True, **kwargs)
        else:
            subprocess.Popen(["xdg-open", uri], start_new_session=True, **kwargs)
    except (subprocess.CalledProcessError, FileNotFoundError):
        console.warn("Opening the URI in a webbrowser.")
        webbrowser.open(uri)
    except Exception as e:
        raise Exception(e)

    del cookie, csrf_token, ticket

class Search:
    @staticmethod
    def game(query : str, cursor : str = ""):
        results = requests.get("https://apis.roblox.com/search-api/omni-search", params = {
            "searchQuery": query,
            "sessionId": str(uuid.uuid1()), # can be anything but just to be safe
            "cursor": type(cursor) == "NoneType" and "" or cursor
        })

        if results.status_code == 429:
            raise Exception("You are being ratelimited.")

        if results.status_code != 200:
            raise Exception(f"Status Code {results.status_code}")

        return results.json()

    @staticmethod
    def server(game : int, exclude_full_servers : bool = True, sort : str = "Desc", cursor : str = ""):
        results = requests.get(f"https://games.roblox.com/v1/games/{game}/servers/Public", params = {
            "limit": 100,
            "sortOrder": sort,
            "excludeFullGames": exclude_full_servers,
            "cursor": type(cursor) == "NoneType" and "" or cursor
        })

        if results.status_code == 429:
            raise Exception("You are being ratelimited.")

        if results.status_code != 200:
            raise Exception(f"Status Code {results.status_code}")

        return results.json()