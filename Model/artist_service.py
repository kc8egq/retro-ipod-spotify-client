import logging
from typing import Optional
from Model.domain_objects import Artists, TopTracksResponse
from Model.app_state import  DATASTORE,SPOTIFY_SERVICE
from Constants.constants import CACHE_KEY_ARTISTS,PAGE_SIZE
logger = logging.getLogger(__name__)

class ArtistService:
    def __init__(self, spotify_client):
        self.sp = spotify_client
        
    def fetch_followed_artists_and_cache(self):
        logger.info("Fetching Followed Artists and caching locally.")
        
        # ... your existing try/except block ...
        raw_artist_data = SPOTIFY_SERVICE.sp.current_user_followed_artists(limit=PAGE_SIZE) 

        if not raw_artist_data:
            logger.info("No active playback detected or raw data is empty.")
            return

        # 1. Access the specific data dictionary using the 'artists' key
        artist_pagination_data = raw_artist_data.get('artists')
        
        if artist_pagination_data is None:
            logger.error("API response missing 'artists' key.")
            return

        # 2. Pass the extracted data into your Pydantic model
        validated_artists = Artists(**artist_pagination_data)
              
        DATASTORE.set_artists(
            CACHE_KEY_ARTISTS,
            validated_artists.model_dump_json()
        )
        logger.info(f"{len(validated_artists.items)} Artists successfully fetched and cached.")
        return validated_artists
    
    def fetch_artist_top_tracks(self, artist_uri: str) -> Optional[TopTracksResponse]:
            """Fetches the top 10 tracks for a given artist URI/ID."""
            artist_id = artist_uri.split(":")[-1]
            
            country = 'US' # Default to US for example
            
            try:
                raw_tracks_data = SPOTIFY_SERVICE.sp.artist_top_tracks(artist_id, country=country)
                
                if not raw_tracks_data or 'tracks' not in raw_tracks_data:
                    logger.warning(f"No top track data found for artist ID: {artist_id}")
                    return None

                # Validate using your Pydantic model
                validated_tracks = TopTracksResponse(**raw_tracks_data)

                # Optional: Cache this data in your DATASTORE if desired
                #self.datastore.set_artist_top_tracks(artist_id, validated_tracks.model_dump_json())

                return validated_tracks

            except Exception as e:
                logger.error(f"Error fetching top tracks for {artist_id}: {e}")
                return None