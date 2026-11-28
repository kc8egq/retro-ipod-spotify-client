# power_monitor.py
import RPi.GPIO as GPIO
import time
import logging
import threading

logger = logging.getLogger(__name__)

class PowerMonitor(threading.Thread):
    def __init__(self, callback_func):
        super().__init__(daemon=True)
        self.callback_func = callback_func
        self.BATTERY_PIN = 4
        self.WHEEL_LOCK_PIN = 22
        self.POLL_INTERVAL_SECONDS = 1
        self._running = True

        # Set up GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(self.BATTERY_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(self.WHEEL_LOCK_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        logger.info("PowerMonitor initialized and GPIO pins configured.")

    def run(self):
        """The main loop for the thread."""
        while self._running:
            try:
                battery_state = GPIO.input(self.BATTERY_PIN)
                wheel_lock_state = GPIO.input(self.WHEEL_LOCK_PIN)
                logger.debug(f"Battery State: {battery_state}") 
                logger.debug(f"Wheel Lock State: {wheel_lock_state}")
                # Pass the states back to the main thread via the callback
                self.callback_func(battery_state, wheel_lock_state)
                
                time.sleep(self.POLL_INTERVAL_SECONDS)
            except Exception as e:
                logger.error(f"Error in PowerMonitor thread: {e}")
                break
        logger.info("PowerMonitor thread stopping.")
        GPIO.cleanup()

    def stop(self):
        """Stops the thread gracefully."""
        self._running = False
