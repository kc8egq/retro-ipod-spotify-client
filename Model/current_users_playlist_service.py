import logging
from typing import Optional
from Model.domain_objects import CurrentUsersPlaylists, PlaylistItems, PlaylistTracks
from Model.app_state import  DATASTORE,SPOTIFY_SERVICE
from Constants.constants import CACHE_KEY_CURRENT_USERS_PLAYLIST,PAGE_SIZE
logger = logging.getLogger(__name__)
import spotipy 

class CurrentUsersPlaylistService:
    def __init__(self, spotify_client):
        self.sp = spotify_client
        
    def fetch_current_users_playlists_and_cache(self):
        logger.info("Fetching Current Users Playlist and caching locally.")
        try:
            raw_current_users_playlists_data = SPOTIFY_SERVICE.sp.current_user_playlists(limit=PAGE_SIZE,offset=0) 

            if not raw_current_users_playlists_data:
                logger.info("No user playlists detected or raw data is empty.")
                return

            validated_current_users_playlists = CurrentUsersPlaylists(**raw_current_users_playlists_data)
                
            DATASTORE.set_current_users_playlists(
                CACHE_KEY_CURRENT_USERS_PLAYLIST,
                validated_current_users_playlists.model_dump_json()
            )
            logger.info(f"{len(validated_current_users_playlists.items)} Albums successfully fetched and cached.")
            return validated_current_users_playlists
        except spotipy.exceptions.SpotifyException as e:
            logger.error(f"Error fetching current users playlists: {e}", exc_info=True)

        logger.info(f"Saved Current Users Playlists fetched")
        
    def fetch_current_users_playlists(self, playlist_id: str) -> Optional[dict]: # Change return type to dict or your Pydantic model
        """Fetches the playlist tracks or episodes for a given playlist id."""   
        country = 'US'
        
        try:
            raw_tracks_data = SPOTIFY_SERVICE.sp.playlist_items(
            playlist_id, 
            fields=None, 
            limit=100, 
            offset=0, 
            market=country, # Use 'country' variable you defined
            additional_types=('track', 'episode')
        )
            #logger.info(f"Raw tracks: {raw_tracks_data}")

            validated_tracks = PlaylistTracks(**raw_tracks_data)
            return validated_tracks

        except Exception as e:
            logger.error(f"Error playlist ids tracks for {playlist_id}: {e}")
            return None          