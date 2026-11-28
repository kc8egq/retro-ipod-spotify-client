import logging
import subprocess
import platform
import time
import threading

logger = logging.getLogger(__name__)

OS_TYPE = platform.system()

UP_KEY_CODE, DOWN_KEY_CODE, LEFT_KEY_CODE, RIGHT_KEY_CODE, PREV_KEY_CODE, NEXT_KEY_CODE, PLAY_KEY_CODE = 8255233, 8320768, 8124162, 8189699, 2818092, 3080238, 3211296

if OS_TYPE == "Darwin":
    UP_KEY_CODE, DOWN_KEY_CODE, LEFT_KEY_CODE, RIGHT_KEY_CODE, PREV_KEY_CODE, NEXT_KEY_CODE, PLAY_KEY_CODE = 2113992448, 2097215233, 2063660802, 2080438019, 855638143, 754974830, 587202672
    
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
        try:
            # Wake the display by simulating a mouse move. Works for both.
            # Using 'check=False' for the xset command prevents errors on Wayland.
            subprocess.run(['xset', '-display', ':0', 'dpms', 'force', 'on'], check=False)
            
            # xdotool simulates user input, which reliably wakes a Wayland display.
            subprocess.run(['xdotool', 'mousemove_relative', '1', '1'], check=True)
            time.sleep(0.1)
            subprocess.run(['xdotool', 'mousemove_relative', '-1', '-1'], check=True)
            
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            logger.error(f"Error waking screen: {e}")
            logger.error("xdotool not found. Mouse movement may not wake Wayland displays.")
        
        screen_on = True

def run_async_task(task_func, callback_func=None):
    """Runs a task function in a separate thread."""
    def run_and_callback():
        try:
            result = task_func()
            if callback_func:
                # In a real Tkinter app, you need to use app.after() 
                # to run the callback on the main GUI thread.
                # For now, a direct call is simpler:
                callback_func(result) 
        except Exception as e:
            logger.error(f"Async task failed: {e}")
            if callback_func:
                callback_func(None)

    thread = threading.Thread(target=run_and_callback, daemon=True)
    thread.daemon = True # Allows program to exit even if thread is running
    thread.start()