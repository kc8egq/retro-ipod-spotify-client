# power_monitor.py
#
# Background thread that watches the hold switch (GPIO 22) and the battery
# (MAX17048 fuel gauge on I2C). It never touches Tkinter: it hands each update to
# callback_func, which marshals it onto the UI thread with app.after_idle().
#
# GPIO 4 is NOT watched here any more. It is the Witty Pi 4's button / shutdown
# line, so a low reading there means "button pressed" (the Witty Pi daemon already
# shuts down cleanly for that), not "battery low".
import logging
import threading
import time

from Model.battery_gauge import Max17048

try:
    import RPi.GPIO as GPIO
except ImportError:  # macOS dev machine
    GPIO = None

logger = logging.getLogger(__name__)

WHEEL_LOCK_PIN = 22
POLL_INTERVAL_SECONDS = 1
BATTERY_POLL_SECONDS = 10

# Shut down when the battery is this low...
LOW_BATTERY_PERCENT = 5.0
LOW_BATTERY_VOLTS = 3.40
# ...on this many readings in a row (one bad reading is not enough)...
LOW_BATTERY_READINGS = 3
# ...unless it is charging faster than this (% per hour).
CHARGING_RATE = 0.5


def is_battery_low(reading):
    if reading is None or reading.charge_rate > CHARGING_RATE:
        return False
    return reading.percent <= LOW_BATTERY_PERCENT or reading.voltage <= LOW_BATTERY_VOLTS


class PowerMonitor(threading.Thread):
    def __init__(self, callback_func, gauge=None):
        """callback_func(wheel_lock_state, battery_reading, battery_low) runs on this
        thread every POLL_INTERVAL_SECONDS. wheel_lock_state is the raw pin (0 = hold
        on), battery_reading is a BatteryReading or None, and battery_low turns True
        (once) when the app should shut down."""
        super().__init__(daemon=True)
        self.callback_func = callback_func
        self.gauge = gauge or Max17048()
        self._running = True
        self._low_count = 0
        self._low_reported = False
        self._battery = None
        self._next_battery_poll = 0.0

        if GPIO is not None:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            GPIO.setup(WHEEL_LOCK_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        logger.info("PowerMonitor initialized.")

    def _read_wheel_lock(self):
        return GPIO.input(WHEEL_LOCK_PIN) if GPIO is not None else 1

    def _poll_battery(self):
        """Reads the gauge and returns True when the app should shut down."""
        self._battery = self.gauge.read()
        if self._battery is not None:
            logger.debug(f"Battery: {self._battery}")
        if is_battery_low(self._battery):
            self._low_count += 1
            logger.warning(f"Low battery reading {self._low_count}/{LOW_BATTERY_READINGS}: {self._battery}")
        else:
            self._low_count = 0
        if self._low_count >= LOW_BATTERY_READINGS and not self._low_reported:
            self._low_reported = True
            logger.critical(f"Battery low ({self._battery}); asking the app to shut down.")
            return True
        return False

    def run(self):
        while self._running:
            try:
                battery_low = False
                now = time.monotonic()
                if now >= self._next_battery_poll:
                    self._next_battery_poll = now + BATTERY_POLL_SECONDS
                    battery_low = self._poll_battery()
                wheel_lock_state = self._read_wheel_lock()
                logger.debug(f"Wheel Lock State: {wheel_lock_state}")
                self.callback_func(wheel_lock_state, self._battery, battery_low)
            except Exception as e:
                # Keep watching the battery even if one poll goes wrong.
                logger.error(f"Error in PowerMonitor thread: {e}")
            time.sleep(POLL_INTERVAL_SECONDS)
        logger.info("PowerMonitor thread stopping.")
        self.gauge.close()
        if GPIO is not None:
            GPIO.cleanup()

    def stop(self):
        """Stops the thread gracefully."""
        self._running = False
