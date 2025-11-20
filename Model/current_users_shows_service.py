import logging
from typing import Optional
from Model.domain_objects import CurrentUsersPlaylists, ShowEpisodes, UserSavedShows
from Model.app_state import  DATASTORE,SPOTIFY_SERVICE
from Constants.constants import CACHE_KEY_CURRENT_USERS_SAVED_SHOWS,PAGE_SIZE
logger = logging.getLogger(__name__)
import spotipy 

class CurrentUsersShowsService:
    def __init__(self, spotify_client):
        self.sp = spotify_client
        
    def fetch_current_users_shows_and_cache(self):
        logger.info("Fetching Current Users Shows and caching locally.")
        try:
            raw_current_users_shows_data = SPOTIFY_SERVICE.sp.current_user_saved_shows(limit=PAGE_SIZE,offset=0, market=None) 

            if not raw_current_users_shows_data:
                logger.info("No user shows detected or raw data is empty.")
                return

            validated_current_users_shows = UserSavedShows(**raw_current_users_shows_data)
                
            DATASTORE.set_current_users_saved_shows(
                CACHE_KEY_CURRENT_USERS_SAVED_SHOWS,
                validated_current_users_shows.model_dump_json()
            )
            logger.info(f"{len(validated_current_users_shows.items)} Albums successfully fetched and cached.")
            return validated_current_users_shows
        except spotipy.exceptions.SpotifyException as e:
            logger.error(f"Error fetching current users shows: {e}", exc_info=True)

        logger.info(f"Saved Current Users shows fetched")
        
    def fetch_current_users_shows(self, show_id: str) -> Optional[dict]: # Change return type to dict or your Pydantic model
        """Fetches the playlist tracks or episodes for a given playlist id."""   
        country = 'US'
        
        try:
            raw_tracks_data = SPOTIFY_SERVICE.sp.show_episodes(
            show_id, 
            limit=50, 
            offset=0, 
            market=country, # Use 'country' variable you defined
        )
            #logger.info(f"Raw tracks: {raw_tracks_data}")

            validated_tracks = ShowEpisodes(**raw_tracks_data)
            return validated_tracks

        except Exception as e:
            logger.error(f"Error show ids tracks for {show_id}: {e}")
            return None          