# app_datastore.py
import logging
import Model.datastore
from Constants.constants import CACHE_KEY_PLAYBACK_STATE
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
        self.current_user_playlist_object = []
        self.devices = []
    
    def set_playback_state(self, key, state_model, cache_ttl):

        """Sets the playback state"""
        self._redis_datastore.set_playback_state(key, state_model, cache_ttl)

    
    def get_playback_state(self):
        """Retrieves the playback state"""
        return self._redis_datastore.get_playback_state(CACHE_KEY_PLAYBACK_STATE)
    
    def set_artists(self,key,json_data):
        self._redis_datastore.set_artists(key, json_data)
    
    def set_albums(self,key,json_data):
        self._redis_datastore.set_albums(key, json_data)
    
    def set_current_users_playlists(self,key,json_data):
        self._redis_datastore.set_current_users_playlists(key, json_data)
    
    def set_current_users_saved_shows(self,key,json_data):
        self._redis_datastore.set_current_users_saved_shows(key, json_data)
        
    def get_all_saved_albums(self):
        logging.info("Retrieving all saved albums.")
        return self._redis_datastore.get_all_saved_albums()

    def get_all_saved_playlists(self):
        return self._redis_datastore.get_all_saved_playlists()
    
    def get_all_saved_shows(self):
        return self._redis_datastore.get_all_saved_shows()
    
    def clear(self):
        self._redis_datastore.r.flushdb()
        self.devices.clear()
        logging.info("Application data cleared.")

    def get_all_saved_devices(self):
        return self.devices
        
    def get_active_device_from_cache(self):
        return self._redis_datastore.get_active_device_from_cache()
    
DATASTORE = AppDatastore()