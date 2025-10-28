import spotipy
from spotipy.oauth2 import SpotifyPKCE
from spotipy.cache_handler import CacheHandler
import datastore
import threading
import time
import json
import os
import logging

_redis_datastore = datastore.Datastore()

logger = logging.getLogger(__name__)

class UserDevice():
    __slots__ = ['id', 'name', 'is_active']
    def __init__(self, id, name, is_active):
        self.id = id
        self.name = name
        self.is_active = is_active

class UserTrack():
    __slots__ = ['title', 'artist', 'album', 'uri']
    def __init__(self, title, artist, album, uri):
        self.title = title
        self.artist = artist
        self.album = album
        self.uri = uri

    def __str__(self):
        return self.title + " - " + self.artist + " - " + self.album

class UserAlbum():
    __slots__ = ['name', 'artist', 'track_count', 'uri']
    def __init__(self, name, artist, track_count, uri):
        self.name = name
        self.artist = artist
        self.uri = uri
        self.track_count = track_count

    def __str__(self):
        return self.name + " - " + self.artist

class UserEpisode():
    __slots__ = ['name', 'publisher', 'show', 'uri']
    def __init__(self, name, publisher, show, uri):
        self.name = name
        self.publisher = publisher
        self.show = show
        self.uri = uri

    def __str__(self):
        return self.name + " - " + self.publisher

class UserShow():
    __slots__ = ['name', 'publisher', 'episode_count', 'uri']
    def __init__(self, name, publisher, episode_count, uri):
        self.name = name
        self.publisher = publisher
        self.episode_count = episode_count
        self.uri = uri

    def __str__(self):
        return self.name + " - " + self.publisher

class UserArtist():
    __slots__ = ['name', 'uri']
    def __init__(self, name, uri):
        self.name = name
        self.uri = uri

    def __str__(self):
        return self.name

class UserPlaylist(): 
    __slots__ = ['name', 'idx', 'uri', 'track_count']
    def __init__(self, name, idx, uri, track_count):
        self.name = name
        self.idx = idx
        self.uri = uri
        self.track_count = track_count

    def __str__(self):
        return self.name

class SearchResults():
    __slots__ = ['tracks', 'artists', 'albums', 'album_track_map']
    def __init__(self, tracks, artists, albums, album_track_map):
        self.tracks = tracks
        self.artists = artists
        self.albums = albums
        self.album_track_map = album_track_map

scope = "user-follow-read,user-library-read,user-library-modify,user-modify-playback-state,user-read-playback-state,user-read-currently-playing,app-remote-control,playlist-read-private,playlist-read-collaborative,playlist-modify-public,playlist-modify-private,streaming"

# scope = "user-follow-read," \
#         "user-library-read," \
#         "user-library-modify," \
#         "user-modify-playback-state," \
#         "user-read-playback-state," \
#         "user-read-currently-playing," \
#         "app-remote-control," \
#         "playlist-read-private," \
#         "playlist-read-collaborative," \
#         "playlist-modify-public," \
#         "playlist-modify-private," \
#         "streaming"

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

class AppDatastore:
    def __init__(self):
        self.saved_albums = []
        self.saved_tracks = []
        self.new_releases = []
        self.saved_artists = []
        self.saved_playlists = []
        self.saved_shows = []
        self.now_playing = None
        self.devices = []

    def clear(self):
        self.saved_albums.clear()
        self.saved_tracks.clear()
        self.new_releases.clear()
        self.saved_artists.clear()
        self.saved_playlists.clear()
        logging.info("Application data cleared.")

    def getAllSavedAlbums(self):
        logging.info("Retrieving all saved albums.")
        return _redis_datastore.getAllSavedAlbums()

    def setNewRelease(self, album, tracks, index):
        if index < len(self.new_releases):
            self.new_releases[index] = {'album': album, 'tracks': tracks}
        else:
            self.new_releases.append({'album': album, 'tracks': tracks})

    def getAllNewReleases(self):
        return _redis_datastore.getAllNewReleases()
    
    def setSavedTrack(self, index, track):
        _redis_datastore.setSavedTrack(index, track)

    def getAllSavedPlaylists(self):
        return _redis_datastore.getAllSavedPlaylists()
    
    def getArtistCount(self):
        return _redis_datastore.getArtistCount()

    def getArtist(self, index):
        return _redis_datastore.getArtist(index)
    
    def getAllSavedShows(self):
        return _redis_datastore.getAllSavedShows()

    def setPlaylist(self, playlist, tracks, index):
        _redis_datastore.setPlaylist(playlist, tracks, index)
            
    def getPlaylistCount(self):
        return _redis_datastore.getPlaylistCount()    

    def setAlbum(self, album, tracks, index):
        _redis_datastore.setAlbum(album, tracks, index)


    def setShow(self, show, episodes, index):
        _redis_datastore.setShow(show, episodes, index)

    def clear(self):
        _redis_datastore.r.flushdb()
        self.devices.clear()
        logging.info("Application data cleared.")

    def clearDevices(self):
        self.devices.clear()

    def getAllSavedDevices(self):
        return self.devices

    def getPlaylistTracks(self, playlist_uri):
        return _redis_datastore.getPlaylistTracks(playlist_uri)

TOKEN_CACHE = FileCacheHandler()
DATASTORE = AppDatastore()
auth_manager = SpotifyPKCE(scope=scope, cache_handler=TOKEN_CACHE)
sp = spotipy.Spotify(auth_manager=auth_manager)

def getDevices():
    try:
        devices = sp.devices()
        
        # The result is a dictionary with a 'devices' key
        if 'devices' in devices:
            for device in devices['devices']:
                logger.info(f"Device ID: {device['id']}")
                logger.info(f"Device Name: {device['name']}")
                logger.info(f"Device Type: {device['type']}")
                logger.info(f"Is Active: {device['is_active']}")
                logger.info("-" * 20)
        else:
            logger.info("Could not retrieve devices. Check your authorization and scopes.")

    except spotipy.exceptions.SpotifyException as e:
        logger.info(f"An error occurred: {e}")

pageSize = 50
has_internet = False

def check_internet(request):
    global has_internet
    try:
        result = request()
        has_internet = True
    except Exception as _:
        logger.info("no ints")
        result = None
        has_internet = False
    return result

def get_playlist(id):
    try:
        results = sp.playlist(id)
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Failed to fetch playlist {id} due to SpotifyException: {e}")
        return None, []

    if results is None:
        logger.warning(f"Spotify API returned None for playlist {id}.")
        return None, []
        
    tracks = []
    for _, item in enumerate(results['tracks']['items']):
        track = item['track']
        tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))    
    return (UserPlaylist(results['name'], 0, results['uri'], len(tracks)), tracks)

def parse_show(show_data):
    if show_data is None:
        logger.warning("parse_show received a None object. Returning defaults.")
        return None, []

    publisher = show_data.get('publisher')
    show_id = show_data.get('id')
    show_name = show_data.get('name')
    show_uri = show_data.get('uri')

    if show_id is None:
        logger.warning(f"Malformed show data received: {show_data}. Missing 'id'.")
        return None, []

    episodes = []
    if 'episodes' in show_data and 'items' in show_data['episodes']:
        for _, episode in enumerate(show_data['episodes']['items']):
            episodes.append(UserEpisode(
                episode.get('name'),
                publisher,
                show_name,
                episode.get('uri')
            ))
    else:
        logger.info(f"Episodes not found in show data for {show_name}. Fetching separately.")
        _, episodes = get_show_episodes_from_id(show_id) # Create a new function for fetching episodes
    
    user_show = UserShow(show_name, publisher, len(episodes), show_uri)
    return user_show, episodes

def get_show_episodes_from_id(show_id):
    try:
        results = sp.show_episodes(show_id)
        if not results or not results.get('items'):
            logger.warning(f"Spotify API returned no episodes for show ID: {show_id}")
            return None, []

        episodes = []

        for item in results.get('items', []):
            if item and isinstance(item, dict) and 'name' in item:
                episodes.append(UserEpisode(item.get('name'), 'unknown', 'unknown', item.get('uri')))
            else:
                logger.warning(f"Skipping malformed episode item for show {show_id}: {item}")
        return results, episodes
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Failed to get episodes for show {show_id} due to API error: {e}", exc_info=True)
        return None, []

def get_show(show_id):
    try:
        show_data = sp.show(show_id)
        if not show_data:
            return None, []
        
        _, episodes = get_show_episodes_from_id(show_id)
        
        user_show = UserShow(show_data.get('name'), show_data.get('publisher'), len(episodes), show_data.get('uri'))
        return user_show, episodes
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Failed to get show {show_id} due to API error: {e}", exc_info=True)
        return None, []

def get_album(id):
    results = sp.album(id)
    album = results['name']
    artist = results['artists'][0]['name']
    tracks = []
    for _, item in enumerate(results['tracks']['items']):
        tracks.append(UserTrack(item['name'], artist, album, item['uri']))
    return (UserAlbum(results['name'], artist, len(tracks), results['uri']), tracks)

def get_playlist_tracks(id):
    tracks = []
    results = sp.playlist_tracks(id, limit=pageSize)
    while(results['next']):
        for _, item in enumerate(results['items']):
            track = item['track']
            tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
        results = sp.next(results)
    for _, item in enumerate(results['items']):
        track = item['track']
        tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
    return tracks

def get_album_tracks(id):
    tracks = []
    results = sp.playlist_tracks(id, limit=pageSize)
    while(results['next']):
        for _, item in enumerate(results['items']):
            track = item['track']
            tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
        results = sp.next(results)
    for _, item in enumerate(results['items']):
        track = item['track']
        tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
    return tracks

logger.info("Refreshing Devices")

def refresh_devices():
    results = sp.devices()
    _redis_datastore.clearDevices()
    for _, item in enumerate(results['devices']):
        logger.info(f"A Device with Id: {item['id']} Item: {item['name']} Active: {item['is_active']}")
        device = UserDevice(item['id'], item['name'], item['is_active'])
        _redis_datastore.setUserDevice(device)
    logger.info("Successfully refreshed and cached all devices.")

def get_devices_from_cache():
    """Retrieves all UserDevice objects from the Redis cache."""
    devices = _redis_datastore.getAllUserDevices()
    if not devices:
        logger.info("No devices found in cache. Refreshing from Spotify API...")
        refresh_devices()
        devices = _redis_datastore.getAllUserDevices()
        
    return devices

def parse_album(album):
    artist = album['artists'][0]['name']
    tracks = []
    if 'tracks' not in album :
        return get_album(album['id'])
    for _, track in enumerate(album['tracks']['items']):
        tracks.append(UserTrack(track['name'], artist, album['name'], track['uri']))
    return (UserAlbum(album['name'], artist, len(tracks), album['uri']), tracks)

def parse_show(show):
    if show is None:
        logger.warning("parse_show received a None object for 'show'. Returning defaults.")
        return None, []

    publisher = show.get('publisher', 'Unknown Publisher')
    show_id = show.get('id')

    if show_id is None:
        logger.warning(f"Malformed show data received: {show}. Missing 'id'.")
        return None, []

    episodes = []
    if 'episodes' in show and 'items' in show['episodes']:
        for _, episode in enumerate(show['episodes']['items']):
            episodes.append(UserEpisode(
                episode.get('name'),
                publisher,
                show.get('name'),
                episode.get('uri')
            ))
    else:
        logger.info(f"Episodes not found in show data for {show.get('name')}. Fetching separately.")
        _, episodes = get_show(show_id)

    return (UserShow(show.get('name'), publisher, len(episodes), show.get('uri')), episodes)
 
def refresh_data():
    _redis_datastore.r.flushdb()
    logger.info("Starting saved tracks refresh...")
    logger.info("Fetching Saved Tracks")

    try:
        results = sp.current_user_saved_tracks(limit=pageSize, offset=0)
        offset = 0
        
        while results:
            for idx, item in enumerate(results['items']):
                track = item.get('track')
                if track:
                    total_index = idx + offset
                    _redis_datastore.setSavedTrack(total_index, UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))

            offset += pageSize
            if results.get('next'):
                results = sp.next(results)
            else:
                results = None

    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching saved tracks: {e}", exc_info=True)

    logger.info(f"Saved Tracks fetched: {_redis_datastore.getSavedTrackCount()}")

    logger.info("Fetching Followed Artists ")
    try:
        offset = 0
        results = sp.current_user_followed_artists(limit=pageSize)
        
        while results:
            for idx, item in enumerate(results['artists']['items']):
                total_index = idx + offset 
                _redis_datastore.setArtist(total_index, UserArtist(item['name'], item['uri']))
            
            offset += pageSize
            
            if results.get('artists', {}).get('next'):
                results = sp.next(results['artists'])
            else:
                results = None
                
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching followed artists: {e}", exc_info=True)

    logger.info(f"Followed Artists fetched: {_redis_datastore.getArtistCount()}")

    logger.info("Fetching Playlists")
    try:
        results = sp.current_user_playlists(limit=pageSize)
        totalindex = 0
        offset = 0

        while results and results.get('items'):
            for idx, item in enumerate(results['items']):
                tracks = get_playlist_tracks(item['id'])
                if tracks:
                    _redis_datastore.setPlaylist(UserPlaylist(item['name'], totalindex, item['uri'], len(tracks)), tracks, index=idx + offset)
                    totalindex += 1
            
            if results.get('next'):
                offset += pageSize
                results = sp.next(results)
            else:
                results = None

    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching user playlists: {e}", exc_info=True)

    logger.info(f"Playlists fetched: {_redis_datastore.getPlaylistCount()}")
 
    logger.info("Fetching Saved Albums")
    try:
        results = sp.current_user_saved_albums(limit=pageSize)
        totalindex = 0
        offset = 0

        while results and results.get('items'):
            for idx, item in enumerate(results['items']):
                album, tracks = parse_album(item['album'])
                if album:
                    _redis_datastore.setAlbum(album, tracks, index=idx + offset)
                    totalindex += 1
            if results.get('next'):
                offset += pageSize
                results = sp.next(results)
            else:
                results = None
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching saved albums: {e}", exc_info=True)

    logger.info(f"Saved Alblums fetched: {_redis_datastore.getAlbumCount()}")

    logger.info("Fetching New Releases")
    try:
        results = sp.new_releases(limit=pageSize)
        if results and results.get('albums', {}).get('items'):
            for idx, item in enumerate(results['albums']['items']):
                album, tracks = parse_album(item)
                _redis_datastore.setNewRelease(album, tracks, index=idx)
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching new releases: {e}", exc_info=True)

    logger.info(f"New Releases fetched: {_redis_datastore.getNewReleasesCount()}")


    logger.info("Fetching Saved Shows")
    try:
        results = sp.current_user_saved_shows(limit=pageSize)
        if results and results.get('items'):
            for idx, item in enumerate(results['items']):
                show, episodes = parse_show(item.get('show'))
                if show and episodes:
                    _redis_datastore.setShow(show, episodes, index=idx)
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching saved shows: {e}", exc_info=True)

    logger.info(f"New Releases fetched: {_redis_datastore.getShowsCount()}")

    refresh_devices()
    logger.info("Refreshed devices")   

def play_artist(artist_uri, device_id = None):
    if (not device_id):
        _redis_datastore.getAllSavedDevices
        devices = _redis_datastore.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("Can't play artist error! No devices.")
            return
        device_id = devices[0].id
    response = sp.start_playback(device_id=device_id, context_uri=artist_uri)
    refresh_now_playing()
    logger.info(response)

def play_track(track_uri, device_id = None):
    if (not device_id):
        devices = _redis_datastore.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("Can't play track error! No devices.")
            return
        device_id = devices[0].id
    sp.start_playback(device_id=device_id, uris=[track_uri])

def play_episode(episode_uri, device_id = None):
    if(not device_id):
        devices = _redis_datastore.getAllSavedDevices()
        if(len(devices) == 0):
            logger.error("Can't play episode error! No devices.")
            return
        device_id = devices[0].id
    sp.start_playback(device_id=device_id, uris=[episode_uri])

def play_from_playlist(playist_uri, track_uri, device_id = None):
    if (not device_id):
        devices = _redis_datastore.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("Can't play from Playlist error! No devices.")
            return
        device_id = devices[0].id
    sp.start_playback(device_id=device_id, context_uri=playist_uri, offset={"uri": track_uri})
    refresh_now_playing()

def play_from_show(show_uri, episode_uri, device_id = None):
    if(not device_id):
        devices = _redis_datastore.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("Can't play from Show error! No devices.")
            return
        device_id = devices[0].id
    sp.start_playback(device_id=device_id, context_uri=show_uri, offset={"uri": episode_uri})
    refresh_now_playing()

def get_now_playing():
    response = check_internet(lambda: sp.current_playback(additional_types='episode'))
    if (not response):
        return None

    if (response['currently_playing_type'] == 'episode'):
        return get_now_playing_episode(response = response)
    else:
        return get_now_playing_track(response = response)

def get_now_playing_track(response=None):
    if not response or not response.get('item'):
        return None

    context = response.get('context')
    track = response['item']
    track_uri = track['uri']
    artist = track['artists'][0]['name']
    now_playing = {
        'name': track['name'],
        'track_uri': track_uri,
        'artist': artist,
        'album': track['album']['name'],
        'duration': track['duration_ms'],
        'is_playing': response['is_playing'],
        'progress': response['progress_ms'],
        'context_name': artist,
        'track_index': -1,
        'timestamp': time.time()
    }

    if not context:
        return now_playing

    context_type = context.get('type')
    if context_type == 'playlist':
        uri = context.get('uri')
        if uri:
            # 1. Try to get playlist and tracks from Redis first
            playlist_data = _redis_datastore.getPlaylistUri(uri)
            
            playlist = None
            tracks = None
            if playlist_data:
                playlist = playlist_data.get('playlist')
                tracks = playlist_data.get('tracks')
                
            # 2. If not in Redis, fetch from Spotify and store it
            if not playlist:
                playlist_obj, fetched_tracks = get_playlist(uri.split(":")[-1])
                if playlist_obj:
                    _redis_datastore.setPlaylist(playlist_obj, fetched_tracks)
                    playlist = playlist_obj
                    tracks = fetched_tracks
                else:
                    logger.warning(f"Playlist with URI {uri} could not be fetched.")
            
            # 3. If a playlist was found (either from Redis or Spotify), process it
            if playlist:
                now_playing['context_name'] = playlist.name
                if tracks:
                    track_index = -1
                    for i, track in enumerate(tracks):
                        if track.uri == track_uri:
                            track_index = i
                            break
                    
                    if track_index != -1:
                        now_playing['track_index'] = track_index + 1
                        now_playing['track_total'] = len(tracks)
                    else:
                        logger.warning(f"Track {track_uri} not found in playlist {uri}.")

    elif context_type == 'album':
        uri = context.get('uri')
        if uri:
            # Try to get album and tracks from Redis first
            album_data = _redis_datastore.getAlbumUri(uri)
            
            album = None
            tracks = None
            if album_data:
                album = album_data.get('album')
                tracks = album_data.get('tracks')
            
            # If not in Redis, fetch from Spotify and store it
            if not album:
                album_obj, fetched_tracks = get_album(uri.split(":")[-1])
                if album_obj:
                    _redis_datastore.setAlbum(album_obj, fetched_tracks)
                    album = album_obj
                    tracks = fetched_tracks
                else:
                    logger.warning(f"Album with URI {uri} could not be fetched.")
            
            # If a valid album was found, process it
            if album:
                now_playing['context_name'] = album.name
                if tracks:
                    track_index = -1
                    for i, track in enumerate(tracks):
                        if track.uri == track_uri:
                            track_index = i
                            break
                    
                    if track_index != -1:
                        now_playing['track_index'] = track_index + 1
                        now_playing['track_total'] = len(tracks)
                    else:
                        logger.warning(f"Track {track_uri} not found in album {uri}.")
    return now_playing

def get_now_playing_episode(response = None):
    if(not response or not response['item']):
        return None

    episode = response['item']
    episode_uri = episode['uri']
    publisher = episode['show']['publisher']
    now_playing = {
        'name': episode['name'],
        'track_uri': episode_uri,
        'artist': publisher,
        'album': episode['show']['name'],
        'duration': episode['duration_ms'],
        'is_playing': response['is_playing'],
        'progress': response['progress_ms'],
        'context_name': publisher,
        'track_index': -1,
        'timestamp': time.time()
    }
    
    return now_playing

def search(query):
    track_results = sp.search(query, limit=5, type='track')
    tracks = []
    for _, item in enumerate(track_results['tracks']['items']):
        tracks.append(UserTrack(item['name'], item['artists'][0]['name'], item['album']['name'], item['uri']))
    artist_results = sp.search(query, limit=5, type='artist')
    artists = []
    for _, item in enumerate(artist_results['artists']['items']):
        artists.append(UserArtist(item['name'], item['uri']))
    album_results = sp.search(query, limit=5, type='album')
    albums = []
    album_track_map = {}
    for _, item in enumerate(album_results['albums']['items']):
        album, album_tracks = parse_album(item)
        albums.append(album)
        album_track_map[album.uri] = album_tracks
    return SearchResults(tracks, artists, albums, album_track_map)

def refresh_now_playing():
    DATASTORE.now_playing = get_now_playing()

def play_next():
    global sleep_time
    sp.next_track()
    sleep_time = 0.4
    refresh_now_playing()

def play_previous():
    global sleep_time
    sp.previous_track()
    sleep_time = 0.4
    refresh_now_playing()

def pause():
    global sleep_time
    sp.pause_playback()
    sleep_time = 0.4
    refresh_now_playing()

def resume():
    global sleep_time
    sp.start_playback()
    sleep_time = 0.4
    refresh_now_playing()

def toggle_play():
    now_playing = DATASTORE.now_playing
    if not now_playing:
        return
    if now_playing['is_playing']:
        pause()
    else:
        resume()

def bg_loop():
     global sleep_time
     while True:
         try:
             refresh_now_playing()
         except Exception as e:
             logger.error("An unhandled exception occurred in the background loop:", exc_info=True)

         time.sleep(sleep_time)
         sleep_time = min(4, sleep_time * 2)

sleep_time = 0.3
thread = threading.Thread(target=bg_loop, args=())
thread.daemon = True                            # Daemonize thread
thread.start()

def run_async(fun):
    threading.Thread(target=fun, args=()).start()
