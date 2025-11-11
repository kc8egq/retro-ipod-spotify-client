import redis
import pickle
from functools import lru_cache 
import logging
import redis.exceptions as redis_exceptions
from Constants.constants import CACHE_TTL_SECONDS,CACHE_KEY_ARTIST,CACHE_KEY_PLAYBACK_STATE

class Datastore():
    def __init__(self):
        self.now_playing = None
        self.r = redis.Redis()
        self.logger = logging.getLogger(__name__)
        
    def get_play_list_count(self):
        return len(self.r.keys("playlist-index:*"))

    def get_saved_track_count(self):
        return len(self.r.keys("track:*"))

    def get_artist_count(self):
        return len(self.r.keys("artist:*"))

    def get_album_count(self):
        return len(self.r.keys("album-index:*"))

    def get_new_releases_count(self):
        return len(self.r.keys("nr-index:*"))

    def get_shows_count(self):
        return len(self.r.keys("show-index:*"))

    def set_show(self, show, episodes, index = -1):
        show_id = show.uri.split(":")[-1]
        self.r.set("show-uri:"+str(show_id), pickle.dumps(show))
        self.r.set("show-episodes:"+str(show_id), pickle.dumps(episodes))
        if(index > -1):
            self.r.set("show-index:"+str(index), show_id)

    def set_new_release(self, album, tracks, index = -1):
        album_id = album.uri.split(":")[-1]
        self.r.set(f"nr-uri:{album_id}", pickle.dumps(album))
        # Correct the key prefix here from "playlist-tracks" to "nr-tracks"
        self.r.set(f"nr-tracks:{album_id}", pickle.dumps(tracks))
        if (index > -1):
            self.r.set(f"nr-index:{index}", album_id)

    def set_album(self, album, tracks, index=-1):
        album_id = album.uri.split(":")[-1]
        self.r.set(f"album-uri:{album_id}", pickle.dumps(album))
        # Change the key to "album-tracks"
        self.r.set(f"album-tracks:{album_id}", pickle.dumps(tracks))
        if (index > -1):
            self.r.set("album-index:"+str(index), album_id)

    def set_playlist(self, playlist, tracks, index=-1):
        playlist_id = playlist.uri.split(":")[-1]
        self.r.set(f"playlist-uri:{playlist_id}", pickle.dumps(playlist))
        self.r.set(f"playlist-tracks:{playlist_id}", pickle.dumps(tracks))
        if index > -1:
            self.r.set(f"playlist-index:{index}", playlist_id)

    def set_artist(self, index, artist):
        self.r.set(f"artist:{index}", pickle.dumps(artist))
        
    def set_current_user_playlist(self, index,current_user_playlist):
        try:
            self.r.set(f"current_user_playlist:{index}", pickle.dumps(current_user_playlist))
            self.logger.debug(f"Successfully set key current_user_playlist:{index}") # Optional debug print
        except redis_exceptions.ConnectionError as e:
            self.logger.error(f"Redis connection error during SET operation: {e}")
        except Exception as e:
            self.logger.error(f"An unexpected error occurred during Redis SET: {e}")
    
    def get_current_user_playlist_count(self):
        return len(self.r.keys("current_user_playlist:*"))
    
    @lru_cache(maxsize=50)
    def get_show(self, index):
        show_uri = self.r.get("show-index:"+str(index))
        if(show_uri is None):
            return None
        return self.get_show_uri(show_uri.decode('utf-8'))

    @lru_cache(maxsize=50)
    def get_playlist(self, index):
        playlist_uri_bytes = self.r.get("playlist-index:"+str(index))
        if playlist_uri_bytes is None:
            return None

        playlist_uri = playlist_uri_bytes.decode('utf-8')

        return self.get_playlist_uri(playlist_uri)

    @lru_cache(maxsize=50)
    def get_show_episodes_uri(self, show_uri):
        show_id = show_uri.split(":")[-1]
        episodes = self.r.get(f"show-episodes:{show_id}")
        if episodes:
            return pickle.loads(episodes)
        return []

    def get_show_episodes(self, show_uri):
        show_id = show_uri.split(":")[-1]
        pickled_sh = self.r.get("show-episodes:"+str(show_id))
        if(pickled_sh is None):
            return None
        return pickle.loads(pickled_sh)

    def get_playlist_tracks(self, playlist_uri):
        tracks = self.r.get("playlist-tracks:" + playlist_uri.split(":")[-1])
        if tracks:
            return pickle.loads(tracks)
        return []

    @lru_cache(maxsize=50)
    def get_album(self, index):
        album_uri = self.r.get("album-index:"+str(index))
        if (album_uri is None):
            return None
        return self.get_album_uri(album_uri.decode('utf-8'))

    @lru_cache(maxsize=50)
    def get_album_uri(self, uri):
        album_id = str(uri).split(":")[-1]
        pickled_pl = self.r.get(f"album-uri:{album_id}")
        if (not pickled_pl):
            return None
        return pickle.loads(pickled_pl)
    
    @lru_cache(maxsize=50)
    def get_new_release(self, index):
        album_uri = self.r.get("nr-index:"+str(index))
        if (album_uri is None):
            return None
        return self.get_new_release_uri(album_uri.decode('utf-8'))

    @lru_cache(maxsize=50)
    def get_show_uri(self, uri):
        show_id = str(uri).split(":")[-1]
        pickled_sh = self.r.get("show-uri:"+str(show_id))
        if(not pickled_sh):
            return None
        return pickle.loads(pickled_sh)

    @lru_cache(maxsize=50)
    def get_playlist_uri(self, playlist_uri):
        playlist_obj_bytes = self.r.get(f"playlist-uri:{playlist_uri}")
        
        if playlist_obj_bytes:
            tracks_bytes = self.r.get(f"playlist-tracks:{playlist_uri}")
            if tracks_bytes:
                playlist_obj = pickle.loads(playlist_obj_bytes)
                tracks = pickle.loads(tracks_bytes)
                return {'playlist': playlist_obj, 'tracks': tracks}
        
        self.r.delete(f"playlist-uri:{playlist_uri}")
        self.r.delete(f"playlist-tracks:{playlist_uri}")
        
        return None

    @lru_cache(maxsize=50)
    def get_album_uri(self, uri):
        album_id = str(uri).split(":")[-1]
        pickled_pl = self.r.get(f"album-uri:{album_id}")
        if (not pickled_pl):
            return None
        return pickle.loads(pickled_pl)

    @lru_cache(maxsize=50)
    def get_new_release_uri(self, uri):
        album_id = str(uri).split(":")[-1]
        pickled_pl = self.r.get("nr-uri:"+str(album_id))
        if (not pickled_pl):
            return None
        return pickle.loads(pickled_pl)

    def get_artist(self, index):
        # The arguments list is already correct: takes 'self' and 'index'
        pickled_pl = self.r.get(f"{CACHE_KEY_ARTIST}:{index}")
        
        # You also have a potential error here if pickled_pl is None
        if pickled_pl:
            return pickle.loads(pickled_pl)
        else:
            self.logger.warning(f"Artist not found at index {index}")
            return None # Must handle missing data gracefully

    def set_saved_track(self, index, track):
        self.r.set(f"track:{index}", pickle.dumps(track))

    def get_saved_track(self, index):
        pickled_pl = self.r.get("track:"+str(index))
        return pickle.loads(pickled_pl)

    def set_user_device(self, device):
        # Ensure the device object has 'id' and 'is_active' attributes
        key_name = f"device:{device.id}"
        
        # Correctly access the boolean attribute, not create a string key name
        device_is_active = device.is_active 

        self.logger.info("Attempting to save device with key: " + str(key_name))
        try:
            # Pickle the entire device object.
            # When you unpickle this later, the 'is_active' attribute will be preserved.
            pickled_device = pickle.dumps(device)
            
            # The actual set operation
            result = self.r.set(key_name, pickled_device)
            
            if result:
                self.logger.info(f"Successfully saved key: {key_name}")
                self.logger.info(f"Is Active Status: {device_is_active}")

                if device_is_active:
                    self.r.set("active_device_id", device.id)
                    self.logger.info(f"Set 'active_device_id' to {device.id}")
            else:
                self.logger.error(f"Redis set operation returned False for key: {key_name}. Data not saved.")

        except Exception as e:
            self.logger.error(f"Failed to save device {device.id} to Redis.")
            self.logger.error(f"Exception details: {e}")

    def get_active_device_from_cache(self):
        # self.r.get() retrieves the raw bytes from Redis
        active_id_bytes = self.r.get("active_device_id")
        
        if active_id_bytes:
            # Decode the bytes to a usable string ID
            active_id = active_id_bytes.decode('utf-8')
            
            # If you want this function to return only the ID string:
            return active_id
            
            # If you intended this function to return the full device object:
            # return self.get_saved_device(active_id) 
            
        return None
    
    def get_saved_device(self, id):
        return self._get_saved_item("device:"+id)

    def _get_saved_item(self, key):
        # Assuming the key passed is an nr-uri key
        album_id = key.decode('utf-8').split(':')[-1]
        
        # Fetch the full album object
        pickled_album = self.r.get(f"nr-uri:{album_id}")
        album_obj = pickle.loads(pickled_album)
        
        # Fetch the track data
        pickled_tracks = self.r.get(f"nr-tracks:{album_id}")
        tracks_obj = pickle.loads(pickled_tracks)
        
        return {'album': album_obj, 'tracks': tracks_obj}

    def get_all_saved_devices(self):
        return list(map(lambda idx: self._getSavedItem(idx), self.r.keys("device:*")))

    def get_all_saved_playlists(self):
        playlist_keys = self.r.keys("playlist-index:*")
        playlists_data = []
        for key in playlist_keys:
            index = int(key.decode('utf-8').split(':')[-1])
            playlist_id_bytes = self.r.get(key)
            if playlist_id_bytes:
                playlist_id = playlist_id_bytes.decode('utf-8')
                playlist_obj = pickle.loads(self.r.get(f"playlist-uri:{playlist_id}"))
                tracks = pickle.loads(self.r.get(f"playlist-tracks:{playlist_id}"))
                playlists_data.append({'playlist': playlist_obj, 'tracks': tracks})
        return playlists_data

    def get_all_saved_albums(self):
        self.logger.info("Attempting to get all saved albums.")
        album_keys = self.r.keys("album-index:*")
        self.logger.info(f"Found {len(album_keys)} album index keys.")

        albums_data = []
        for key in album_keys:
            album_id_bytes = self.r.get(key)
            if album_id_bytes:
                album_id = album_id_bytes.decode('utf-8')
                self.logger.info(f"Processing album-id: {album_id}")
                album_obj_bytes = self.r.get(f"album-uri:{album_id}")
                tracks_bytes = self.r.get(f"album-tracks:{album_id}")

                if album_obj_bytes and tracks_bytes:
                    album_obj = pickle.loads(album_obj_bytes)
                    tracks = pickle.loads(tracks_bytes)
                    albums_data.append({'album': album_obj, 'tracks': tracks})
                    self.logger.info(f"Successfully loaded album '{album_obj.name}' with {len(tracks)} tracks.")
                else:
                    self.logger.warning(f"Failed to find complete data for album-id: {album_id}. Missing album_obj or tracks.")

        self.logger.info(f"Returning {len(albums_data)} albums.")
        return albums_data

    def get_all_new_releases(self):
        return list(map(lambda idx: self._getSavedItem(idx), self.r.keys("nr-uri:*")))

    def get_all_saved_shows(self):
        show_keys = self.r.keys("show-index:*")
        shows_data = []
        for key in show_keys:
            index = int(key.decode('utf-8').split(':')[-1])
            show_id_bytes = self.r.get(key)
            if show_id_bytes:
                show_id = show_id_bytes.decode('utf-8')
                show_obj = pickle.loads(self.r.get(f"show-uri:{show_id}"))
                episodes = pickle.loads(self.r.get(f"show-episodes:{show_id}"))
                shows_data.append({'show': show_obj, 'episodes': episodes})
        return shows_data

    def get_all_saved_artists(self):
        artist_keys = self.r.keys("artist:*")
        artists_data = []
        for key in artist_keys:
            artist_obj = pickle.loads(self.r.get(key))
            artists_data.append(artist_obj)
        return artists_data
    
    def clear_devices(self):
        devices = self.r.keys("device:*")
        if (len(devices) == 0):
            return
        self.r.delete(*devices)

    def clear(self):
        self.r.flushdb()
        
    def set_playback_state(self,key,json_data,cache_ttl):
        self.r.set(key, json_data, ex=cache_ttl)
    
    def get_playback_state(self):
        return self.r.get(CACHE_KEY_PLAYBACK_STATE)