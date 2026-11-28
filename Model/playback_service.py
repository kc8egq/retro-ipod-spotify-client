import logging
from Model.domain_objects import GetPlaybackState
from Model.app_state import  DATASTORE,SPOTIFY_SERVICE 
from Constants.constants import CACHE_KEY_PLAYBACK_STATE
logger = logging.getLogger(__name__)

class PlaybackService:

    def __init__(self, spotify_client):
        self.sp = spotify_client
    
    def fetch_and_cache_current_state(self):
        """Fetches the current playback state, validates, and caches it."""
        logger.info("Fetching Now Playing data and caching locally.")

        raw_playback_data = SPOTIFY_SERVICE.sp.current_playback(additional_types='episode')
        logger.debug(f"RAW: {raw_playback_data}")
        if not raw_playback_data:
            logger.info("No active playback detected or raw data is empty.")
            return None

        playback_state_model = GetPlaybackState.model_validate(raw_playback_data)
        logger.debug(f"PLAYBACK: {raw_playback_data}")

        if playback_state_model.currently_playing_type is None or not playback_state_model.currently_playing_type.strip():
            logger.warning(f"The playback type {playback_state_model.currently_playing_type} is invalid. Skipping cache.")
            return None

        if playback_state_model.item and playback_state_model.item.duration_ms and playback_state_model.progress_ms is not None:
            # Calculate the remaining time in milliseconds
            remaining_ms = playback_state_model.item.duration_ms - playback_state_model.progress_ms
            # Convert to seconds and ensure it's a positive number (at least 3 seconds)
            cache_duration_seconds = max(3, int(remaining_ms / 1000)) # Changed from 1 to 3
        else:
            # Fallback for when an item or progress data is missing
            cache_duration_seconds = 300
            
        DATASTORE.set_playback_state(
            CACHE_KEY_PLAYBACK_STATE,
            playback_state_model.model_dump_json(),
            cache_duration_seconds
        )
            
        logger.info(f"Playback State successfully fetched and cached.")
        return playback_state_model

