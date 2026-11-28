#!/usr/bin/env python3
"""Sign the Pi back in to Spotify when the saved login has expired
("invalid_grant ... Refresh token expired").

Run ON THE PI from the app folder, interactively (it asks you to paste a URL):
    cd ~/retro-ipod-spotify-client
    /home/kennethsebastian/env/bin/python ~/spotify_reauth.py

It prints a Spotify login link. Open it on any computer, log in / approve, and the
browser goes to the app's redirect address (that page may fail to load - that's fine).
Copy the FULL address from the browser's address bar and paste it back here.
The new login is written to token_cache.json, the same file the app uses.
Never prints the token itself.
"""
import os
import sys

APP_DIR = os.getcwd()
if not os.path.exists(os.path.join(APP_DIR, "softbeardIpod_app.py")):
    sys.exit("Run this from the app folder: cd ~/retro-ipod-spotify-client")
sys.path.insert(0, APP_DIR)

from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join(APP_DIR, ".env"))

import spotipy  # noqa: E402
from spotipy.oauth2 import SpotifyPKCE  # noqa: E402
from Constants.constants import SPOTIFY_SCOPE  # noqa: E402
from Model.spotify_service import FileCacheHandler  # noqa: E402

auth = SpotifyPKCE(scope=SPOTIFY_SCOPE, cache_handler=FileCacheHandler(), open_browser=False)
auth.get_access_token(check_cache=False)  # skip the expired cached token; prompts for the URL
me = spotipy.Spotify(auth_manager=auth).me()
print(f"\nSigned in to Spotify as: {me.get('display_name') or me.get('id')}. New login saved.")
