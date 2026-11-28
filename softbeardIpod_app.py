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

    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        filename=log_file,
        filemode='a',
        force=True
    )
    
setup_root_logger(LOG_FILE_PATH)
logger = logging.getLogger(__name__)
logger.info("Main application started.")

import socket    
from select import select 

from View.view import tkinterApp 
from Model.app_state import SPOTIFY_SERVICE 
from Model.playback_service import PlaybackService
import signal 
import threading
from power_monitor import PowerMonitor 

# Global instances (managed within main for better scope control)
app_instance_global = None 
app_presenter_instance_global = None
power_monitor_thread = None

playback_service = PlaybackService(spotify_client=SPOTIFY_SERVICE.sp)
#album_service = AlbumService(spotify_client=SPOTIFY_SERVICE.sp) 
def initiate_external_spotify_poll(presenter_instance):
    """
    Calls the actual PlaybackService function to fetch data from Spotify 
    ONLY IF the global flag is not set.
    """
    # Use the passed-in instance instead of the error-prone global
    if presenter_instance and presenter_instance.local_update_pending:
        logger.info("Skipping automatic poll because a local update is pending.")
        return

    try:
        playback_service.fetch_and_cache_current_state()
    except Exception as e:
        # Keep the 5-second poll alive through network/auth hiccups.
        logger.warning(f"Playback poll failed: {e}")
            
def signal_handler(signum, frame):
    """Handles system termination signals gracefully."""
    logger.info(f"Signal {signum} received. Initiating graceful shutdown via signal handler.")
    if app_instance_global:
        app_instance_global.on_app_close() 
    else:
        import os
        os._exit(1)
            
def main():
    from View.view import tkinterApp 
    from Presenter.app_presenter import AppPresenter 
    from Presenter.view_interface import ISpotifyView
    
    global app_instance_global, app_presenter_instance_global, power_monitor_thread
    
    # 1. Initialize the top-level application instance (View) and Presenter placeholder
    local_presenter = AppPresenter(view=None, app_instance=None)
    app_presenter_instance_global = local_presenter
    
    # 2. Initialize the View, linking it back to the Presenter
    app = tkinterApp(presenter_instance=local_presenter) 
    app_instance_global = app 
    
    # --- New Functionality: Power Monitoring Callbacks ---
    def handle_gpio_update_callback(battery_state, wheel_lock_state):
        """ Runs in PowerMonitor thread. Schedules update on main thread. """
        if app and hasattr(app, 'after_idle'):
            # Pass the states as arguments to the main thread function
            app.after_idle(update_app_state_from_gpio, battery_state, wheel_lock_state)
        else:
            logger.debug("Cannot schedule GPIO update yet, main loop not active.")

    def update_app_state_from_gpio(battery_state, wheel_lock_state):
        """ Runs on the main Tkinter thread. Updates the Presenter/Model. """
        # This function correctly uses the 'local_presenter' instance from the main() scope
        
        # 1. Handle Wheel Lock State (Block Input Processing)
        is_locked = not wheel_lock_state 
        local_presenter.set_wheel_lock_status(is_locked) # <-- Uses local_presenter
        logger.debug(f"Main thread updated wheel lock status to is_locked={is_locked}")

        # 2. Handle Battery State (Initiate Shutdown)
        if not battery_state:
            logger.critical("Critical low battery signal detected. Initiating system shutdown.")
            import subprocess
            subprocess.Popen(['python3', 'trigger_shutdown_and_halt.py'])
            app.on_app_close() # <-- Uses local 'app' instance

    # NOTE: The redundant 'power_monitor_thread = PowerMonitor(...)' initialization 
    # has been removed from this middle section. It will be initialized once 
    # within the try/finally block below.
   
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    if not hasattr(app, 'now_playing_frame'):
        raise AttributeError("tkinterApp failed to initialize 'now_playing_frame' in its constructor.")
    if not isinstance(app.now_playing_frame, ISpotifyView):
         raise TypeError("app.now_playing_frame must implement ISpotifyView interface.")

    local_presenter._view = app.now_playing_frame
    local_presenter.app_instance = app

    # 4. Bind keyboard events
    app.bind('<Key>', local_presenter.onKeyPress)

    # 5. Setup the UDP socket listener
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    socket_list = [sock]
    
    # 6. Define the periodic update loop (networking/input)
    def periodic_update_loop():
        # This function also uses the correct local_presenter instance
        read_sockets, _, _ = select(socket_list, [], [], 0)
        for socket_in in read_sockets:
            data, _ = socket_in.recvfrom(128)
            if local_presenter.is_wheel_locked:
                logger.info(f"Input event received but ignored due to wheel lock: {data}")
            else:
                logger.info(f"Processing input event: {data}")
                local_presenter.process_input_event(data)        
        app.after(50, periodic_update_loop) 

    def periodic_spotify_poll_timer():
        # Pass the local presenter instance explicitly to the helper function
        initiate_external_spotify_poll(local_presenter) 
        app.after(5000, periodic_spotify_poll_timer) 
        
    # 7. Start the periodic updates and the main GUI loop
    periodic_update_loop()
    app.after(1000, local_presenter.update_playback_info) 
    app.after(100, periodic_spotify_poll_timer) 
    local_presenter.on_app_start() 
    
    try:
        power_monitor_thread = PowerMonitor(callback_func=handle_gpio_update_callback)
        power_monitor_thread.start()
        logger.info("Starting Tkinter main loop and PowerMonitor thread.")
        app.mainloop()
    finally:
        logger.info("tkinter main loop finished. Stopping PowerMonitor thread.")
        if power_monitor_thread:
            power_monitor_thread.stop()
            power_monitor_thread.join()

if __name__ == "__main__":
    main()