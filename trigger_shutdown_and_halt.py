import time
import subprocess
import logging
import signal
import os

# --- ADDED: Import GPIO library (adjust name if you use pigpio/gpiod etc) ---
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    logging.warning("RPi.GPIO not found. Skipping pin cleanup functionality.")
    GPIO_AVAILABLE = False
# -------------------------------------------------------------------------


# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

APP_NAME = "softbeardIpod_app.py" # The name of your main Python script
WAIT_TIME = 4  # Seconds to wait for the screen to show up

def get_app_pid(name):
    """Finds the PID of the running Python application using pgrep."""
    try:
        result = subprocess.run(
            ["pgrep", "-f", name], 
            capture_output=True, 
            text=True, 
            check=True
        )
        return int(result.stdout.strip().split('\n')[0])
    except subprocess.CalledProcessError:
        logging.error(f"Could not find PID for {name}.")
        return None
    except ValueError:
        logging.error(f"Found non-integer PID result.")
        return None

# --- ADDED FUNCTION: GPIO Cleanup ---
def cleanup_pins():
    """Resets all GPIO pins to a safe, default state."""
    if GPIO_AVAILABLE:
        logging.info("Starting GPIO pin cleanup...")
        try:
            # This single command resets all pins used by the library
            GPIO.cleanup() 
            logging.info("GPIO pins successfully cleaned up.")
        except Exception as e:
            logging.error(f"Error during GPIO cleanup: {e}")
    else:
        logging.info("Skipping GPIO cleanup (library not available).")
# -----------------------------------


# 1. Find the application PID
pid = get_app_pid(APP_NAME)

if pid:
    logging.info(f"Found {APP_NAME} running with PID {pid}. Sending SIGTERM.")
    
    try:
        # 2. Send SIGTERM to the app
        os.kill(pid, signal.SIGTERM) 
        logging.info(f"Signal sent. Waiting {WAIT_TIME} seconds for GUI update.")
        
        # 3. Wait for the Shutdown screen to display
        time.sleep(WAIT_TIME)
        
        # 4. Perform the cleanup before halting the OS
        cleanup_pins() # <--- CALL THE NEW FUNCTION HERE

        # 5. Force a hard system halt
        logging.info("Wait finished. Halting system now.")
        subprocess.run(["sudo", "shutdown", "-h", "now"], check=True)

    except OSError as e:
        logging.error(f"Error sending signal, during cleanup, or executing shutdown: {e}")

else:
    # If the app wasn't running, we might still want to clean up pins
    # just in case a previous run crashed.
    logging.error("Application not found running.")
    cleanup_pins() # <--- Optional cleanup even if the app wasn't found
    logging.info("Attempting to halt system anyway.")
    subprocess.run(["sudo", "shutdown", "-h", "now"], check=True)
