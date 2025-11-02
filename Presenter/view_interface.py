# view_interface.py

class ISpotifyView:
    """Interface that the actual UI (View) must implement."""

    def set_playlists_data(self, playlists):
        """Displays a list of playlists."""
        pass

    def display_error(self, message):
        """Shows an error message to the user."""
        pass

    def show_loading_indicator(self):
        """Activates a loading spinner or progress bar."""
        pass

    def hide_loading_indicator(self):
        """Deactivates the loading indicator."""
        pass
    
    def update_device_list(self, devices):
        """Updates the list of available playback devices."""
        pass
    
    # ... Add more methods for any UI updates needed ...
