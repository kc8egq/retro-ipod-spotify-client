# main_app.py
import os
from dotenv import load_dotenv
from Constants.constants import SPOTIFY_SCOPE # Assuming constants file is updated
from Model.spotify_service import FileCacheHandler, SpotifyService
from Model.app_datastore import DATASTORE
import spotipy
from spotipy.oauth2 import SpotifyPKCE

load_dotenv()

# Initialize core services
TOKEN_CACHE = FileCacheHandler()
auth_manager = SpotifyPKCE(scope=SPOTIFY_SCOPE, cache_handler=TOKEN_CACHE)
sp = spotipy.Spotify(auth_manager=auth_manager)

# Initialize the SpotifyService instance (the main model interface for the presenter)
SPOTIFY_SERVICE = SpotifyService(spotify_client=sp)

# Now other parts of the application (like the Presenter) import SPOTIFY_SERVICE and DATASTORE
