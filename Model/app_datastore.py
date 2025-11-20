# app_datastore.py
import logging
import Model.datastore # Assuming this handles the raw Redis connection
from Model.domain_objects import UserDevice # Import the objects defined above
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

    # def get_artist_count(self):
    #     """Retrieves the count of saved artists from the Redis datastore."""
    #     return self._redis_datastore.get_artist_count()
    
    def set_playback_state(self, key, state_model, cache_ttl):

        """Sets the playback state"""
        #json_data = state_model.model_dump_json()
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
        
    # def get_artist(self,index):
    #     """Retrieves the count of saved artists from the Redis datastore."""
    #     return self._redis_datastore.get_artist(index)
    # All methods now reference self._redis_datastore instead of the global variable
    def get_all_saved_albums(self):
        logging.info("Retrieving all saved albums.")
        return self._redis_datastore.get_all_saved_albums()
    
    # ... (all other AppDatastore methods from your original code belong here, 
    #       updated to use 'self._redis_datastore' and imported domain objects) ...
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
    
    def set_user_device(self, device: UserDevice):
        self._redis_datastore.set_user_device(device)            
        
    # def get_playlist_tracks(self):
    #     return self._redis_datastore.get_playlist_tracks()
    
    # def get_album_count(self):
    #     return self._redis_datastore.get_album_count()
    
    # def get_current_user_playlist_count(self):
    #     return self._redis_datastore.get_current_user_playlist_count()   

    # def set_current_user_playlist(self, index, current_user_playlist_object):
    #     self._redis_datastore.set_current_user_playlist(index, current_user_playlist_object)
    
    # def get_playlist_uri(self,playlist_uri):
    #     self._redis_datastore.get_playlist_uri(playlist_uri)
    
    # def set_playlist(self,playlist_obj,fetched_tracks):
    #     self._redis_datastore.set_playlist(playlist_obj,fetched_tracks)
        
    # def get_album_uri(self,uri):
    #     self._redis_datastore.get_album_uri(uri)
        
    # def set_album(self,album,tracks):
    #     self._redis_datastore.set_album(album,tracks)
        
    def get_active_device_from_cache(self):
        return self._redis_datastore.get_active_device_from_cache()
    
DATASTORE = AppDatastore()