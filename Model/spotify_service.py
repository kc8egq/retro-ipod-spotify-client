# spotify_service.py
import logging
import json
from spotipy.cache_handler import CacheHandler
import threading

from Model.domain_objects import * 
logger = logging.getLogger(__name__)

class FileCacheHandler(CacheHandler):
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

        logger.info("SpotifyService initialized.")

    def run_async(self, func):
        """
        Runs the provided function in a separate thread to prevent blocking 
        the main application GUI thread.
        """
        if not callable(func):
            logger.error(f"Attempted to run a non-callable object asynchronously: {func}")
            return
            
        thread = threading.Thread(target=func, daemon=True)
        thread.start()
        logger.debug(f"Started async task in new thread: {func.__name__}")
        
    def check_internet(self, request):
        try:
            result = request()
            self.has_internet = True
            return result
        except Exception as e:
            logger.error(f"Connection failed: {e}") 
            self.has_internet = False
            return None
