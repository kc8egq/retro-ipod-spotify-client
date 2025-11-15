import logging
from Model.domain_objects import GetPlaybackState
from Model.app_state import  DATASTORE 
from Constants.constants import CACHE_KEY_PLAYBACK_STATE
logger = logging.getLogger(__name__)

class PlaybackService:

    def __init__(self, spotify_client):
        self.sp = spotify_client
    
    def fetch_and_cache_current_state(self):
        """Fetches the current playback state, validates, and caches it."""
        logger.info("Fetching Now Playing data and caching locally.")

        raw_playback_data = self.sp.current_playback(additional_types='episode')
        logger.debug(f"RAW: {raw_playback_data}")
        if not raw_playback_data:
            logger.info("No active playback detected or raw data is empty.")
            return None

        playback_state_model = GetPlaybackState.model_validate(raw_playback_data)
        logger.debug(f"PLAYBACK: {raw_playback_data}")

        # Validation Logic moved here
        if playback_state_model.currently_playing_type is None or not playback_state_model.currently_playing_type.strip():
            logger.warning(f"The playback type {playback_state_model.currently_playing_type} is invalid. Skipping cache.")
            return None

        # Caching Logic moved here
        # Note: You need to decide how to handle duration_ms as cache_ttl (e.g., convert ms to seconds)
        if playback_state_model.item and playback_state_model.item.duration_ms:
            cache_duration_seconds = int(playback_state_model.item.duration_ms / 1000)
        else:
            cache_duration_seconds = 300 # Default to 300 seconds (int)
            
        DATASTORE.set_playback_state(
            CACHE_KEY_PLAYBACK_STATE,
            playback_state_model.model_dump_json(), # Store as JSON string in cache
            cache_duration_seconds
        )
            
        logger.info(f"Playback State successfully fetched and cached.")
        return playback_state_model

