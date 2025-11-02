# app_datastore.py
import logging
import Model.datastore # Assuming this handles the raw Redis connection
from Model.domain_objects import UserDevice # Import the objects defined above

logger = logging.getLogger(__name__)

class AppDatastore:
    def __init__(self):
        self._redis_datastore = Model.datastore.Datastore()
        self.saved_albums = []
        self.saved_tracks = []
        self.new_releases = []
        self.saved_artists = []
        self.saved_playlists = []
        self.saved_shows = []
        self.now_playing = None
        self.devices = []

    # All methods now reference self._redis_datastore instead of the global variable
    def getAllSavedAlbums(self):
        logging.info("Retrieving all saved albums.")
        return self._redis_datastore.getAllSavedAlbums()
    
    # ... (all other AppDatastore methods from your original code belong here, 
    #       updated to use 'self._redis_datastore' and imported domain objects) ...
    def getAllSavedPlaylists(self):
        return self._redis_datastore.getAllSavedPlaylists()
    
    def getAllSavedShows(self):
        return self._redis_datastore.getAllSavedShows()
    
    def clear(self):
        self._redis_datastore.r.flushdb()
        self.devices.clear()
        logging.info("Application data cleared.")

    def getAllSavedDevices(self):
        return self.devices
    
    # Add this missing method used in spotify_manager
    def setUserDevice(self, device: UserDevice):
        self.devices.append(device)

# Instantiate the DATASTORE once as a singleton
DATASTORE = AppDatastore()
