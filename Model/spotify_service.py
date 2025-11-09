# spotify_service.py
import logging
import json
import os
import spotipy
from spotipy.cache_handler import CacheHandler
from spotipy.oauth2 import SpotifyPKCE

# Import domain objects and the DATASTORE instance
from Model.domain_objects import * 
from Model.app_datastore import DATASTORE 
logger = logging.getLogger(__name__)
from Constants.constants import PAGE_SIZE
# Note: FileCacheHandler class definition needs to be here or imported 
# if it's used to instantiate TOKEN_CACHE elsewhere.
class FileCacheHandler(CacheHandler):
    # ... (definition as before) ...
    def __init__(self, filename="token_cache.json"):
        self.filename = filename

    def get_cached_token(self):
        try:
            with open(self.filename, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    def save_token_to_cache(self, token_info):
        with open(self.filename, 'w') as f:
            json.dump(token_info, f)

class SpotifyService:
    def __init__(self, spotify_client):
        self.sp = spotify_client
        self.PAGE_SIZE = 50
        self.has_internet = False
        # Assuming _redis_datastore access will be via DATASTORE or needs to be passed in
        # We will use DATASTORE where needed.

        logger.info("SpotifyService initialized.")

    def check_internet(self, request):
        # ... implementation for try/except/logging ...
        try:
            result = request()
            self.has_internet = True
            return result
        except Exception as e:
            logger.error(f"Connection failed: {e}") 
            self.has_internet = False
            return None

    def devices(self):
        return self.check_internet(
            lambda: self.sp.devices()
        )

    def current_playback(self, additional_types='episode'):
        """Calls the underlying spotipy current_playback method with error checking."""
        return self.check_internet(
            lambda: self.sp.current_playback(additional_types=additional_types)
        )
    
    def current_user_playing_track(self):
        return self.sp.current_user_playing_track()
    
    def pause_playback(self, device_id):
        """Calls the underlying spotipy current_playback method with error checking."""
        device_id = None
        return self.check_internet(
            lambda: self.sp.pause_playback(device_id)
        )

    def start_playback(self, device_id,context_uri,uris,offset,position_ms):
        """Calls the underlying spotipy current_playback method with error checking."""
        device_id = None
        return self.check_internet(
            lambda: self.sp.start_playback(device_id,context_uri,uris,offset,position_ms)
        )
        
    # def play_artist(artist_uri, device_id = None):
    #     if (not device_id):
    #         _redis_datastore.getAllSavedDevices
    #         devices = _redis_datastore.getAllSavedDevices()
    #         if (len(devices) == 0):
    #             logger.error("Can't play artist error! No devices.")
    #             return
    #         device_id = devices[0].id
    #     response = sp.start_playback(device_id=device_id, context_uri=artist_uri)
    #     refresh_now_playing()
    #     logger.info(response)

    # def play_track(track_uri, device_id = None):
    #     if (not device_id):
    #         devices = self.sp.getAllSavedDevices()
    #         if (len(devices) == 0):
    #             logger.error("Can't play track error! No devices.")
    #             return
    #         device_id = devices[0].id
    #     self.sp.start_playback(device_id=device_id, uris=[track_uri])

    # def play_episode(episode_uri, device_id = None):
    #     if(not device_id):
    #         devices = _redis_datastore.getAllSavedDevices()
    #         if(len(devices) == 0):
    #             logger.error("Can't play episode error! No devices.")
    #             return
    #         device_id = devices[0].id
    #     sp.start_playback(device_id=device_id, uris=[episode_uri])

    # def play_from_playlist(playist_uri, track_uri, device_id = None):
    #     if (not device_id):
    #         devices = _redis_datastore.getAllSavedDevices()
    #         if (len(devices) == 0):
    #             logger.error("Can't play from Playlist error! No devices.")
    #             return
    #         device_id = devices[0].id
    #     sp.start_playback(device_id=device_id, context_uri=playist_uri, offset={"uri": track_uri})
    #     refresh_now_playing()

    # def play_from_show(show_uri, episode_uri, device_id = None):
    #     if(not device_id):
    #         devices = _redis_datastore.getAllSavedDevices()
    #         if (len(devices) == 0):
    #             logger.error("Can't play from Show error! No devices.")
    #             return
    #         device_id = devices[0].id
    #     sp.start_playback(device_id=device_id, context_uri=show_uri, offset={"uri": episode_uri})
    #     refresh_now_playing()

    # def get_now_playing():
    #     response = check_internet(lambda: sp.current_playback(additional_types='episode'))
    #     if (not response):
    #         return None

    #     if (response['currently_playing_type'] == 'episode'):
    #         return get_now_playing_episode(response = response)
    #     else:
    #         return get_now_playing_track(response = response)

    # def get_now_playing_track(response=None):
    #     if not response or not response.get('item'):
    #         return None
        
    def playlist(self, playlist_id):
        """Fetches a playlist using the underlying spotipy client with error checking."""
        return self.check_internet(
            lambda: self.sp.playlist(playlist_id)
        )

    # ADD THIS METHOD (used by get_album in the presenter)
    def album(self, album_id):
        """Fetches an album using the underlying spotipy client with error checking."""
        return self.check_internet(
            lambda: self.sp.album(album_id)
        )
    
    def get_playlist(self, id):
        try:
            results = self.sp.playlist(id)
        except spotipy.exceptions.SpotifyException as e:
            logger.error(f"Failed to fetch playlist {id} due to SpotifyException: {e}")
            return None, []

        if results is None:
            logger.warning(f"Spotify API returned None for playlist {id}.")
            return None, []
            
        tracks = []
        for _, item in enumerate(results['tracks']['items']):
            track = item['track']
            tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))    
        return (UserPlaylist(results['name'], 0, results['uri'], len(tracks)), tracks)

    def parse_show(self, show_data):
        if show_data is None:
            logger.warning("parse_show received a None object. Returning defaults.")
            return None, []

        publisher = show_data.get('publisher')
        show_id = show_data.get('id')
        show_name = show_data.get('name')
        show_uri = show_data.get('uri')

        if show_id is None:
            logger.warning(f"Malformed show data received: {show_data}. Missing 'id'.")
            return None, []

        episodes = []
        if 'episodes' in show_data and 'items' in show_data['episodes']:
            for _, episode in enumerate(show_data['episodes']['items']):
                episodes.append(UserEpisode(
                    episode.get('name'),
                    publisher,
                    show_name,
                    episode.get('uri')
                ))
        else:
            logger.info(f"Episodes not found in show data for {show_name}. Fetching separately.")
            # Use self.get_show_episodes_from_id as it is now a method
            _, episodes = self.get_show_episodes_from_id(show_id) 
        
        user_show = UserShow(show_name, publisher, len(episodes), show_uri)
        return user_show, episodes

    def get_show_episodes_from_id(self, show_id):
        try:
            results = self.sp.show_episodes(show_id)
            if not results or not results.get('items'):
                logger.warning(f"Spotify API returned no episodes for show ID: {show_id}")
                return None, []

            episodes = []

            for item in results.get('items', []):
                if item and isinstance(item, dict) and 'name' in item:
                    episodes.append(UserEpisode(item.get('name'), 'unknown', 'unknown', item.get('uri')))
                else:
                    logger.warning(f"Skipping malformed episode item for show {show_id}: {item}")
            return results, episodes
        except spotipy.exceptions.SpotifyException as e:
            logger.error(f"Failed to get episodes for show {show_id} due to API error: {e}", exc_info=True)
            return None, []

    def get_show(self, show_id):
        try:
            show_data = self.sp.show(show_id)
            if not show_data:
                return None, []
            
            # Use self.get_show_episodes_from_id as it is now a method
            _, episodes = self.get_show_episodes_from_id(show_id)
            
            user_show = UserShow(show_data.get('name'), show_data.get('publisher'), len(episodes), show_data.get('uri'))
            return user_show, episodes
        except spotipy.exceptions.SpotifyException as e:
            logger.error(f"Failed to get show {show_id} due to API error: {e}", exc_info=True)
            return None, []

    def get_album(self, id):
        results = self.sp.album(id)
        album = results['name']
        artist = results['artists'][0]['name']
        tracks = []
        for _, item in enumerate(results['tracks']['items']):
            tracks.append(UserTrack(item['name'], artist, album, item['uri']))
        return (UserAlbum(results['name'], artist, len(tracks), results['uri']), tracks)

    def get_playlist_tracks(self, id):
        tracks = []
        results = self.sp.playlist_tracks(id, limit=self.PAGE_SIZE)
        while(results['next']):
            for _, item in enumerate(results['items']):
                track = item['track']
                tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
            results = self.sp.next(results)
        for _, item in enumerate(results['items']):
            track = item['track']
            tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
        return tracks

    def get_album_tracks(self, id):
        tracks = []
        results = self.sp.playlist_tracks(id, limit=self.PAGE_SIZE)
        while(results['next']):
            for _, item in enumerate(results['items']):
                track = item['track']
                tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
            results = self.sp.next(results)
        for _, item in enumerate(results['items']):
            track = item['track']
            tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
        return tracks

    def refresh_devices(self):
        logger.info("Refreshing Devices")
        results = self.sp.devices()
        DATASTORE.clearDevices() # Access the imported DATASTORE singleton
        for _, item in enumerate(results['devices']):
            if "Spotifypod" in item['name']:
                logger.info(item['name'])
                device = UserDevice(item['id'], item['name'], item['is_active'])
                DATASTORE.setUserDevice(device) # Access the imported DATASTORE singleton

    def parse_album(self, album):
        artist = album['artists'][0]['name']
        tracks = []
        if 'tracks' not in album :
            return self.get_album(album['id']) # Use self.get_album
        for _, track in enumerate(album['tracks']['items']):
            tracks.append(UserTrack(track['name'], artist, album['name'], track['uri']))
        return (UserAlbum(album['name'], artist, len(tracks), album['uri']), tracks)

    def parse_show(self, show):
        if show is None:
            logger.warning("parse_show received a None object for 'show'. Returning defaults.")
            return None, []

        publisher = show.get('publisher', 'Unknown Publisher')
        show_id = show.get('id')

        if show_id is None:
            logger.warning(f"Malformed show data received: {show}. Missing 'id'.")
            return None, []

        episodes = []
        if 'episodes' in show and 'items' in show['episodes']:
            for _, episode in enumerate(show['episodes']['items']):
                episodes.append(UserEpisode(
                    episode.get('name'),
                    publisher,
                    show.get('name'),
                    episode.get('uri')
                ))
        else:
            logger.info(f"Episodes not found in show data for {show.get('name')}. Fetching separately.")
            _, episodes = self.get_show(show_id) # Use self.get_show

        return (UserShow(show.get('name'), publisher, len(episodes), show.get('uri')), episodes)
    
    def refresh_data(self):
        # We need access to the low-level Redis DAO, either via DATASTORE or a new self variable
        # Assuming DATASTORE has a public access to the raw redis client 'r'
        # Or better yet, move flushdb functionality into a method in AppDatastore
        # For now, let's assume AppDatastore handles it.
        # DATASTORE.clear() # This clears the in-memory lists, but maybe not the DB

        # If you meant to flush the DB: 
        # DATASTORE._redis_datastore.r.flushdb() # This assumes _redis_datastore is public/accessible

        logger.info("Starting saved tracks refresh...")
        logger.info("Fetching Saved Tracks")

        try:
            results = self.sp.current_user_saved_tracks(limit=PAGE_SIZE, offset=0)
            offset = 0
            
            while results:
                for idx, item in enumerate(results['items']):
                    track = item.get('track')
                    if track:
                        total_index = idx + offset
                        # Access redis via DATASTORE or a dedicated method
                        # DATASTORE._redis_datastore.setSavedTrack(total_index, UserTrack(...))
                        # Or better, define setSavedTrack in AppDatastore
                        DATASTORE.setSavedTrack(total_index, UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))

                offset += self.PAGE_SIZE
                if results.get('next'):
                    results = self.sp.next(results)
                else:
                    results = None

        except spotipy.exceptions.SpotifyException as e:
            logger.error(f"Error fetching saved tracks: {e}", exc_info=True)

        # logger.info(f"Saved Tracks fetched: {_redis_datastore.getSavedTrackCount()}")
    # def fetch_followed_albums_and_cache(self):
    #         logger.info("Fetching Saved Albums")
    #         try:
    #             results = self.sp.current_user_saved_albums(limit=PAGE_SIZE)
    #             totalindex = 0
    #             offset = 0

    #             while results and results.get('items'):
    #                 for idx, item in enumerate(results['items']):
    #                     album, tracks = parse_album(item['album'])
    #                     if album:
    #                         DATASTORE.set_album(album, tracks, index=idx + offset)
    #                         totalindex += 1
    #                 if results.get('next'):
    #                     offset += PAGE_SIZE
    #                     results = self.sp.next(results)
    #                 else:
    #                     results = None
    #         except spotipy.exceptions.SpotifyException as e:
    #             logger.error(f"Error fetching saved albums: {e}", exc_info=True)

    #         logger.info(f"Saved Alblums fetched: {DATASTORE.get_album_count()}")
    
    def fetch_user_playlists_and_cache(self):
        logger.info("Fetching Followed Artists and caching locally.")  
        try:
            offset = 0
            # Initial call
            results = self.sp.current_user_playlists(limit=PAGE_SIZE)

            while results:
                for idx, item in enumerate(results['items']):
                    total_index = idx + offset 
                    DATASTORE.set_current_user_playlist(total_index, CurrentUserPlaylist(item['id'], item['name'], item['owner'], item['public'], item['collaborative'], item['tracks'], item['images'])) 
                    logger.debug(f"Adding Playlist Name: {item['name']} Owner: {item['owner']}")
                offset += PAGE_SIZE
                
                # Check if there is a next page
                if results.get('next'):
                    # Pass the entire results dictionary to get the next page
                    results = self.sp.next(results) 
                else:
                    results = None # No more pages, exit the loop
            
            logger.info(f"Successfully cached playlists.")

        except spotipy.exceptions.SpotifyException as e:
            logger.error(f"Error fetching playlists: {e}", exc_info=True)
        except Exception as e:
            logger.error(f"An unexpected error occurred during playlist fetch: {e}", exc_info=True)
            
        logger.info(f"Followed Playlists fetched: {DATASTORE.get_current_user_playlist_count()}")
    
    def fetch_followed_artists_and_cache(self):
            logger.info("Fetching Followed Artists and caching locally.")
            
            try:
                offset = 0
                # Ensure self.sp (Spotipy client) is initialized
                results = self.sp.current_user_followed_artists(limit=PAGE_SIZE)
                
                # Clear existing cache if necessary before loading fresh data
                # DATASTORE.clear_artists() 
                
                while results:
                    for idx, item in enumerate(results['artists']['items']):
                        total_index = idx + offset 
                        # Use DATASTORE to set artist (this is correct placement)
                        DATASTORE.set_artist(total_index, UserArtist(item['name'], item['uri'])) 

                    offset += PAGE_SIZE
                    
                    if results.get('artists', {}).get('next'):
                        results = self.sp.next(results['artists'])
                    else:
                        results = None
                
                logger.info(f"Successfully cached {DATASTORE.get_artist_count()} artists.")

            except spotipy.exceptions.SpotifyException as e:
                logger.error(f"Error fetching followed artists: {e}", exc_info=True)
            except Exception as e:
                logger.error(f"An unexpected error occurred during artist fetch: {e}", exc_info=True)
                
            logger.info(f"Followed Artists fetched: {DATASTORE.get_artist_count()}")

    def update_now_playing_state(self):
        """Fetches the current playback state and updates the DATASTORE."""
        current_playback = self.sp.current_playback()
        if current_playback and current_playback['is_playing']:
            track = current_playback['item']
            # Create a local domain object with all necessary info
            now_playing_info = NowPlayingInfo(
                title=track['name'],
                artist=track['artists'][0]['name'], # Simplified, might need more logic
                album=track['album']['name'],
                uri=track['uri'],
                is_playing=False,
                progress_ms=0,
                duration_ms=0
            )
            DATASTORE.now_playing = now_playing_info
            logger.info(f"DATASTORE.now_playing updated to: {now_playing_info.title}")
        else:
            DATASTORE.now_playing = None
            logger.info("Playback stopped or nothing is playing.")
