import logging
import os
from Model.album_service import AlbumService
from dotenv import load_dotenv
load_dotenv()
from Constants.constants import LOG_DIR, LOG_LEVEL, UDP_IP, UDP_PORT
from View.view_pages import RootPage
script_filename = os.path.basename(os.path.abspath(__file__))
log_dirname = os.path.join(LOG_DIR, script_filename.replace('.py', ''))
log_filename = script_filename.replace('.py', '.log')
LOG_FILE_PATH = os.path.join(log_dirname, log_filename)
if not os.path.exists(log_dirname):
    os.makedirs(log_dirname, exist_ok=True)

def setup_root_logger(log_file, level=LOG_LEVEL):
    """Sets up the root logger for the application."""
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # Configure the root logger. `force=True` ensures it works even if
    # another module has implicitly called basicConfig().``
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        filename=log_file,
        filemode='a',
        force=True  # This is the key to overwriting previous config
    )
    
setup_root_logger(LOG_FILE_PATH)
logger = logging.getLogger(__name__)
logger.info("Main application started.")

import socket    
from select import select 

from View.view import tkinterApp # Main View
# Import Presenter
#from Presenter.app_presenter import AppPresenter 
# Import Model components (instantiated singletons)
from Model.app_state import SPOTIFY_SERVICE 
from select import select 
from Model.playback_service import PlaybackService
import signal 
import threading
from power_monitor import PowerMonitor 


app_instance_global = None 
global app_presenter_instance_global
app_presenter_instance_global = None
power_monitor_thread = None

playback_service = PlaybackService(spotify_client=SPOTIFY_SERVICE.sp)
#album_service = AlbumService(spotify_client=SPOTIFY_SERVICE.sp) # <-- Initialize AlbumService here

def initiate_external_spotify_poll():
    """
    Calls the actual PlaybackService function to fetch data from Spotify 
    ONLY IF the global flag is not set.
    """
    # Use the global instance to check the flag
    if app_presenter_instance_global and app_presenter_instance_global.local_update_pending:
        logger.info("Skipping automatic poll because a local update is pending.")
        return

    playback_service.fetch_and_cache_current_state()
            
def signal_handler(signum, frame):
    """Handles system termination signals gracefully."""
    logger.info(f"Signal {signum} received. Initiating graceful shutdown via signal handler.")
    if app_instance_global:
        # Call the existing shutdown logic defined in your View class
        app_instance_global.on_app_close() 
    else:
        # Fallback if the app instance isn't ready for some reason
        import os
        os._exit(1)
            
def main():
    from View.view import tkinterApp 
    from Presenter.app_presenter import AppPresenter 
    from Presenter.view_interface import ISpotifyView
    # 1. Initialize the top-level application instance (View)
    global app_instance_global, app_presenter_instance_global, power_monitor_thread
    local_presenter = AppPresenter(view=None, app_instance=None)

    app_presenter_instance_global = local_presenter
    
    # 2. Initialize the Presenter, linking View and Model
    app = tkinterApp(presenter_instance=local_presenter) 
    app_instance_global = app 
    
     # --- New Functionality: Power Monitoring Callbacks ---
    def handle_gpio_update_callback(battery_state, wheel_lock_state):
        """
        This runs in the separate PowerMonitor thread. 
        It MUST schedule updates to the GUI/Presenter using app.after_idle() 
        for thread safety.
        """
        # Check if the main application instance has a valid 'after_idle' method
        if app_instance_global and hasattr(app_instance_global, 'after_idle'):
            # Schedule the UI/Presenter update safely on the main Tkinter thread
            app_instance_global.after_idle(update_app_state_from_gpio, battery_state, wheel_lock_state)
        else:
            # The main loop isn't running yet, just log for now
            logger.debug("Cannot schedule GPIO update yet, main loop not active.")

    def update_app_state_from_gpio(battery_state, wheel_lock_state):
        """
        This runs on the main Tkinter thread.
        It updates the Presenter's state and triggers shutdown if necessary.
        """
        # 1. Handle Wheel Lock State (Block Input Processing)
        # Assuming HIGH means unlocked/safe, LOW means locked/blocked
        is_locked = not wheel_lock_state 
        local_presenter.set_wheel_lock_status(is_locked)
        logger.debug(f"Main thread updated wheel lock status to is_locked={is_locked}")

        # 2. Handle Battery State (Initiate Shutdown)
        # Assuming HIGH means OK, LOW means critical/shutdown needed
        if not battery_state:
            logger.critical("Critical low battery signal detected. Initiating system shutdown.")
            # Trigger your shutdown script here
            import subprocess
            subprocess.Popen(['python3', 'trigger_shutdown_and_halt.py'])
            # We initiate a graceful app shutdown too
            app_instance_global.on_app_close()

    # 3. Start the Power Monitor Thread
    power_monitor_thread = PowerMonitor(callback_func=handle_gpio_update_callback)
    power_monitor_thread.start()
   
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 3. Give the View a reference to the Presenter
    if not hasattr(app, 'now_playing_frame'):
        raise AttributeError("tkinterApp failed to initialize 'now_playing_frame' in its constructor.")
    if not isinstance(app.now_playing_frame, ISpotifyView):
         raise TypeError("app.now_playing_frame must implement ISpotifyView interface.")

    local_presenter._view = app.now_playing_frame
    local_presenter.app_instance = app

    # 4. Bind keyboard events to the Presenter's handler
    app.bind('<Key>', local_presenter.onKeyPress)

    # 5. Setup the UDP socket listener
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    socket_list = [sock]
    
    # 6. Define the periodic update loop (networking/input)
    def periodic_update_loop():
        # Check sockets without blocking
        read_sockets, _, _ = select(socket_list, [], [], 0)
        for socket_in in read_sockets:
            data, _ = socket_in.recvfrom(128)
            if local_presenter.is_wheel_locked:
                logger.info(f"Input event received but ignored due to wheel lock: {data}")
            else:
                logger.info(f"Processing input event: {data}")
                local_presenter.process_input_event(data)        
        # Reschedule this loop
        app.after(50, periodic_update_loop) # Run every 50ms

    def periodic_spotify_poll_timer():
        # Call the helper function that uses the service
        initiate_external_spotify_poll()
        # Reschedule itself to run again in 5 seconds (5000ms)
        app.after(5000, periodic_spotify_poll_timer) 
        
    # 7. Start the periodic updates and the main GUI loop
    periodic_update_loop()
    app.after(1000, local_presenter.update_playback_info) 
    app.after(100, periodic_spotify_poll_timer) # Start the 5-second polling timer shortly after app start
    #presenter.periodic_now_playing_update() 
    #presenter.periodic_update_devices()
    local_presenter.on_app_start() # Initiates the app's initial state
    
    try:
        # Move the power monitor start here, right before mainloop()
        power_monitor_thread = PowerMonitor(callback_func=handle_gpio_update_callback)
        power_monitor_thread.start()
        logger.info("Starting Tkinter main loop and PowerMonitor thread.")
        app.mainloop()
    finally:
        logger.info("tkinter main loop finished. Stopping PowerMonitor thread.")
        if power_monitor_thread:
            power_monitor_thread.stop()
            power_monitor_thread.join() # Wait for the thread to clean up GPIO

if __name__ == "__main__":
    main()