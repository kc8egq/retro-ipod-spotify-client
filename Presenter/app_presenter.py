# app_presenter.py
import logging
from Presenter.view_interface import ISpotifyView
# Import the Model components (services and datastore)
from Model.spotify_service import SpotifyService 
from Model.app_state import SPOTIFY_SERVICE, DATASTORE

logger = logging.getLogger(__name__)

class AppPresenter:
    def __init__(self, view: ISpotifyView, spotify_service: SpotifyService, app_datastore):
        self.view = view
        self.spotify_service = spotify_service
        self.datastore = app_datastore
        logger.info("AppPresenter initialized.")

    # --- Methods corresponding to User Actions (Called by the View) ---

    def on_app_start(self):
        """Called by the View when the application first loads."""
        self.view.show_loading_indicator()
        # The Presenter orchestrates the Model to refresh data
        self.spotify_service.refresh_devices()
        self.spotify_service.refresh_data() # This calls many model methods internally
        self.view.hide_loading_indicator()
        # After data is ready, tell the View to display what's needed
        devices = self.datastore.getAllSavedDevices()
        self.view.update_device_list(devices)

    def on_login_button_clicked(self):
        """Handles the user clicking the 'Login' button."""
        # In a real app, this would redirect the user to the auth URL
        logger.info("User requested login. Initiating Spotify OAuth flow.")
        # The Presenter tells the Model to start the auth process
        auth_url = self.spotify_service.auth_manager.get_authorize_url()
        # The Presenter then tells the View to navigate to that URL
        self.view.navigate_to_url(auth_url) 

    def on_playlist_selected(self, playlist_id):
        """Handles the user selecting a specific playlist in the UI."""
        self.view.show_loading_indicator()
        # The Presenter asks the Model for specific data
        playlist, tracks = self.spotify_service.get_playlist(playlist_id)
        self.view.hide_loading_indicator()
        
        if playlist and tracks:
            # The Presenter processes and decides how the view should display the data
            self.view.set_current_playlist_title(playlist.name)
            self.view.display_tracks(tracks)
        else:
            self.view.display_error("Could not load playlist tracks.")
    
    def on_device_selected(self, device_id):
        """Handles the user selecting a playback device."""
        # The Presenter tells the Model to change the active device
        self.spotify_service.sp.transfer_playback(device_id)
        self.view.display_message(f"Playback transferred to device: {device_id}")


# In your main execution script (`main_app.py`):

# 1. Initialize your Model components (as before)
# 2. Initialize your specific View implementation (e.g., a CLIView class that implements ISpotifyView)
# 3. Initialize the Presenter, passing the Model and View instances.

# presenter = AppPresenter(my_ui_view_instance, SPOTIFY_SERVICE, DATASTORE)
# presenter.on_app_start() # Start the application loop/flow
