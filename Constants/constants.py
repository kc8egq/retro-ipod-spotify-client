LARGEFONT =("ChicagoFLF", 90) 
MED_FONT =("ChicagoFLF", 70) 
SCALE = 1
SPOT_GREEN = "#1DB954"
SPOT_BLACK = "#191414"
SPOT_WHITE = "#FFFFFF"
DIVIDER_HEIGHT = 3
MENU_PAGE_SIZE = 6
LINE_NORMAL = 0
LINE_HIGHLIGHT = 1

# Screen render types
MENU_RENDER_TYPE = 0
NOW_PLAYING_RENDER = 1
SEARCH_RENDER = 2
# Menu line item types
LINE_NORMAL = 0
LINE_HIGHLIGHT = 1
LINE_TITLE = 2

#look into how to use these
MAX_LOG_SIZE_MB = 10
API_TIMEOUT_SECONDS = 30

UDP_IP = '127.0.0.1'
UDP_PORT = 9090

LOG_LEVEL = 'INFO'
REDIS_HOST = '127.0.0.1'
REDIS_PORT = 6379
LOG_DIR = '/tmp/'

SPOTIFY_SCOPE = (
    "user-follow-read,"
    "user-library-read,"
    "user-library-modify,"
    "user-modify-playback-state,"
    "user-read-playback-state,"
    "user-read-currently-playing,"
    "app-remote-control,"
    "playlist-read-private,"
    "playlist-read-collaborative,"
    "playlist-modify-public,"
    "playlist-modify-private,"
    "streaming"
)

PAGE_SIZE = 50
COUNTRY_CODES = ['AD', 'AR', 'AU', 'AT', 'BE', 'BO', 'BR', 'BG', 'CA', 'CL', 'CO', 'CR', 'CY', 'CZ', 'DK', 'DO', 'EC', 'SV', 'EE', 'FI', 'FR', 'DE', 'GR', 'GT', 'HN', 'HK', 'HU', 'IS', 'ID', 'IE', 'IT', 'JP', 'LV', 'LI', 'LT', 'LU', 'MY', 'MT', 'MX', 'MC', 'NL', 'NZ', 'NI', 'NO', 'PA', 'PY', 'PE', 'PH', 'PL', 'PT', 'SG', 'ES', 'SK', 'SE', 'CH', 'TW', 'TR', 'GB', 'US', 'UY']

CACHE_KEY_PLAYBACK_STATE = "user:playback_state:"
CACHE_KEY_ARTIST = "artist"
CACHE_KEY_ARTISTS = "artists"
CACHE_KEY_ALBUMS = "albums"
CACHE_KEY_ALBUM_TRACKS="album:tracks"
# Set a Time-To-Live (TTL) for the cache entry (e.g., 5 minutes in seconds)
# This prevents stale data from persisting forever if the webhook fails.
CACHE_TTL_SECONDS = 300 