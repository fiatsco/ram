# How I want it to look like
# [00:00:00] [WARNING] Message
# [00:00:00] [ERROR  ] Message
# [00:00:00] [DEBUG  ] Message
# [00:00:00] [INFO   ] Message 
# [00:00:00] [LOG    ] Message

import sys
import traceback
from datetime import datetime

DEBUG_MODE = True

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'): #pyinstaller
    DEBUG_MODE = False

def gray_text(text : str):
    return f"\033[90m{text}\033[0m"

def custom(color: int, prefix: str, *args):
    if color < 0 or color >= 256:
        raise ValueError("Color out of ANSI 8-bit color range. Please make sure the number is between 0 and 255")

    time_format = gray_text(datetime.now().strftime('%H:%M:%S'))
    print(time_format, f"\033[{color}m{prefix.ljust(7)}\033[0m", *args)

def warn(*args):
    custom(33, "WARNING", *args)

def fatal(*args):
    custom(91, "FATAL", *args)
    print(traceback.format_exc())
    sys.exit(1)

def err(*args):
    custom(31, "ERROR", *args)

    if DEBUG_MODE:
        print(traceback.format_exc())

def log(*args):
    custom(37, "LOG", *args)

def info(*args):
    custom(36, "INFO", *args)

def debug(*args):
    if not DEBUG_MODE:
        return
    
    custom(35, "DEBUG", *args)

if __file__ == "__main__":
    warn("hello")
    err("hello")
    log("hello")
    info("hello")
    debug("hello")