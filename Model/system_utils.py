import logging
import subprocess
import platform
import time

logger = logging.getLogger(__name__)

OS_TYPE = platform.system()
# Key code definitions (move these constants here or keep in constants.py)
if OS_TYPE == "Darwin":
    UP_KEY_CODE, DOWN_KEY_CODE, LEFT_KEY_CODE, RIGHT_KEY_CODE, PREV_KEY_CODE, NEXT_KEY_CODE, PLAY_KEY_CODE = 2113992448, 2097215233, 2063660802, 2080438019, 855638143, 754974830, 587202672
else:
    UP_KEY_CODE, DOWN_KEY_CODE, LEFT_KEY_CODE, RIGHT_KEY_CODE, PREV_KEY_CODE, NEXT_KEY_CODE, PLAY_KEY_CODE = 111, 116, 113, 114, 0, 0, 0
    
# Global state for screen status (can be managed here)
screen_on = True

def screen_sleep():
    # ... (implementation using subprocess, using the global screen_on) ...
    global screen_on
    if screen_on:
        logger.info("Attempting to use xset to turn off the screen (X11/Wayland).")
        # ... (subprocess calls for xset/dbus) ...
        screen_on = False

def screen_wake():
    # ... (implementation using subprocess, using the global screen_on) ...
    global screen_on
    if not screen_on:
        logger.info("Waking the screen.")
        # ... (subprocess calls for xset/xdotool) ...
        screen_on = True