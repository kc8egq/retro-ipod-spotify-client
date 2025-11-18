import logging
from typing import Optional
from Model.domain_objects import AlbumTracks, Artists, SavedAlbums, TopTracksResponse
from Model.app_state import  DATASTORE,SPOTIFY_SERVICE
from Constants.constants import CACHE_KEY_ALBUMS, CACHE_KEY_ARTISTS,PAGE_SIZE
logger = logging.getLogger(__name__)

class AlbumService:
    def __init__(self, spotify_client):
        self.sp = spotify_client
        
    def fetch_followed_albums_and_cache(self):    
        logger.info("Fetching Saved Albums")
        try:
            raw_album_data = SPOTIFY_SERVICE.sp.current_user_saved_albums(limit=PAGE_SIZE,offset=0,market='US')
   
            if not raw_album_data:
                logger.info("No albums or raw data is empty.")
                return

            validated_albums = SavedAlbums(**raw_album_data)
                
            DATASTORE.set_albums(
                CACHE_KEY_ALBUMS,
                validated_albums.model_dump_json()
            )
            logger.info(f"{len(validated_albums.items)} Albums successfully fetched and cached.")
            return validated_albums
        except SPOTIFY_SERVICE.sp.exceptions.SpotifyException as e:
            logger.error(f"Error fetching saved albums: {e}", exc_info=True)

        logger.info(f"Saved Alblums fetched")
        
    def fetch_album_tracks(self, album_id: str) -> Optional[AlbumTracks]:
            """Fetches the album tracks for a given album id."""
            
            country = 'US' # Default to US for example
            
            try:
                raw_tracks_data = SPOTIFY_SERVICE.sp.album_tracks(album_id, limit=50, offset=0, market=country)
                
                # Validate using your Pydantic model
                validated_tracks = AlbumTracks(**raw_tracks_data)

                return validated_tracks

            except Exception as e:
                logger.error(f"Error fetching tracks for {album_id}: {e}")
                return None