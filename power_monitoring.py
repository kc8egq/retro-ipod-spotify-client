import RPi.GPIO as GPIO
import time
import sys

# Configuration
BATTERY_PIN = 4
WHEEL_LOCK_PIN = 6
TEST_DURATION_SECONDS = 10
POLL_INTERVAL_SECONDS = 1

# Set the pin numbering scheme and disable warnings
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False) # Suppress "channel already in use" warnings

print(f"--- Starting GPIO Test Script ---")
print(f"Monitoring pins {WHEEL_LOCK_PIN} for {TEST_DURATION_SECONDS} seconds.")

try:
    # Set up pins 
    GPIO.setup(BATTERY_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.setup(WHEEL_LOCK_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    
    start_time = time.time()
    counter = 0

    while time.time() - start_time < TEST_DURATION_SECONDS:
        counter += 1
        
        # Read the states
        battery_state = GPIO.input(BATTERY_PIN)
        wheel_lock_state = GPIO.input(WHEEL_LOCK_PIN)
        
        print(f" Bat: {'HIGH' if battery_state else 'LOW'}, "
              f"WheelLock: {'HIGH' if wheel_lock_state else 'LOW'}")
        
        # Wait for the next interval
        time.sleep(POLL_INTERVAL_SECONDS)

    print("\nTest duration complete (120s).")

# Removed 'except KeyboardInterrupt' block

except Exception as e:
    print(f"\nAn error occurred during GPIO testing: {e}")
finally:
    # This runs regardless of normal exit or exception
    GPIO.cleanup()
    print("GPIO pins cleaned up. Exiting script.")
    sys.exit(0)
