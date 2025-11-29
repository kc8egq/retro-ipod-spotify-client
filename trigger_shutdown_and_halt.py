import time
import subprocess
import logging
import signal
import os

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

APP_NAME = "softbeardIpod_app.py" # The name of your main Python script
WAIT_TIME = 4  # Seconds to wait for the screen to show up

def get_app_pid(name):
    """Finds the PID of the running Python application using pgrep."""
    try:
        # Use pgrep to find the process ID by name. 
        # -f flag matches the full command line (which includes the script name)
        result = subprocess.run(
            ["pgrep", "-f", name], 
            capture_output=True, 
            text=True, 
            check=True
        )
        # Return the first PID found
        return int(result.stdout.strip().split('\n')[0])
    except subprocess.CalledProcessError:
        logging.error(f"Could not find PID for {name}.")
        return None
    except ValueError:
        logging.error(f"Found non-integer PID result.")
        return None

# 1. Find the application PID
pid = get_app_pid(APP_NAME)

if pid:
    logging.info(f"Found {APP_NAME} running with PID {pid}. Sending SIGTERM.")
    
    # 2. Send SIGTERM to the app (This triggers your on_app_close logic/ShutdownFrame)
    try:
        # os.kill sends a signal to the process ID
        os.kill(pid, signal.SIGTERM) 
        logging.info(f"Signal sent. Waiting {WAIT_TIME} seconds for GUI update.")
        
        # 3. Wait for the Shutdown screen to display
        time.sleep(WAIT_TIME)
        
        # 4. Force a hard system halt (since the app is already showing its final screen)
        logging.info("Wait finished. Halting system now.")
        subprocess.run(["sudo", "shutdown", "-h", "now"], check=True)

    except OSError as e:
        logging.error(f"Error sending signal or executing shutdown: {e}")

else:
    logging.error("Application not found running. Cannot initiate graceful shutdown.")

