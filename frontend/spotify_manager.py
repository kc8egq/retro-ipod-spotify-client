import spotipy
import datastore
from spotipy.oauth2 import SpotifyOAuth
import threading
import time
import json
import os
import logging

redirect_uri = os.getenv("SPOTIPY_REDIRECT_URI")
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

scope = "user-follow-read," \
        "user-library-read," \
        "user-library-modify," \
        "user-modify-playback-state," \
        "user-read-playback-state," \
        "user-read-currently-playing," \
        "app-remote-control," \
        "playlist-read-private," \
        "playlist-read-collaborative," \
        "playlist-modify-public," \
        "playlist-modify-private," \
        "streaming"

DATASTORE = datastore.Datastore()

sp = spotipy.Spotify(auth_manager=SpotifyOAuth(scope=scope))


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

#def get_playlist(id):
    # TODO optimize query
#    results = sp.playlist(id)
#    tracks = []
#    for _, item in enumerate(results['tracks']['items']):
#        track = item['track']
#        tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
#    return (UserPlaylist(results['name'], 0, results['uri'], len(tracks)), tracks) # return playlist index as 0 because it won't have a idx parameter when fetching directly from Spotify (and we don't need it here anyway)
def get_playlist(id):
    # TODO optimize query
    try:
        results = sp.playlist(id)
    except spotipy.exceptions.SpotifyException as e:
        # Log the specific error from the API call
        logger.error(f"Failed to fetch playlist {id} due to SpotifyException: {e}")
        # Return a default, non-crashing value
        return None, []

    # If the API call succeeded, proceed with the original logic
    if results is None:
        logger.warning(f"Spotify API returned None for playlist {id}.")
        return None, []
        
    tracks = []
    for _, item in enumerate(results['tracks']['items']):
        track = item['track']
        tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
    
    # Return the playlist and its tracks
    return (UserPlaylist(results['name'], 0, results['uri'], len(tracks)), tracks)



#def get_show(id):
#    results = sp.show(id)
#    show = results['name']
#    publisher = results['publisher']
#    episodes = []
#    for _, item in enumerate(results['episodes']['items']):
#        episodes.append(UserEpisode(item['name'], publisher, show, item['uri']))
#    return (UserShow(results['name'], publisher, len(episodes), results['uri']), episodes)
# In spotify_manager.py, around line 163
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
    # Check if the episodes are already included in the show_data
    if 'episodes' in show_data and 'items' in show_data['episodes']:
        for _, episode in enumerate(show_data['episodes']['items']):
            episodes.append(UserEpisode(
                episode.get('name'),
                publisher,
                show_name,  # Pass the name, not the whole potentially incomplete dict
                episode.get('uri')
            ))
    else:
        # If episodes are not present, make a separate API call
        logger.info(f"Episodes not found in show data for {show_name}. Fetching separately.")
        _, episodes = get_show_episodes_from_id(show_id) # Create a new function for fetching episodes
    
    # Return the parsed show and its episodes
    user_show = UserShow(show_name, publisher, len(episodes), show_uri)
    return user_show, episodes

def get_show_episodes_from_id(show_id):
    try:
        results = sp.show_episodes(show_id)
        if not results or not results.get('items'):
            logger.warning(f"Spotify API returned no episodes for show ID: {show_id}")
            return None, []

        episodes = []
        # In get_show_episodes_from_id, you don't have access to publisher or show name.
        # You should only return the episode data.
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
    # This function is not used in the updated parse_show logic, but keep it robust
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
    # TODO optimize query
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

def refresh_devices():

    logger.info("Inside referesh devices: {redirect_uri}")

    results = sp.devices()
    DATASTORE.clearDevices()
    for _, item in enumerate(results['devices']):
        if "Spotifypod" in item['name']:
            logger.info(item['name'])
            device = UserDevice(item['id'], item['name'], item['is_active'])
            DATASTORE.setUserDevice(device)

def parse_album(album):
    artist = album['artists'][0]['name']
    tracks = []
    if 'tracks' not in album :
        return get_album(album['id'])
    for _, track in enumerate(album['tracks']['items']):
        tracks.append(UserTrack(track['name'], artist, album['name'], track['uri']))
    return (UserAlbum(album['name'], artist, len(tracks), album['uri']), tracks)

#def parse_show(show):
#    publisher = show['publisher']
#    episodes = []
#    if 'episodes' not in show :
#        return get_show(show['id'])
#    for _, episode in enumerate(show['episodes']['items']):
#        episodes.append(UserEpisode(episode['name'], publisher, show['name'], episode['uri']))
#    return (UserShow(show['name'], publisher, len(episodes), show['uri']), episodes)
# In spotify_manager.py, around line 227

def parse_show(show):
    # First, handle the case where 'show' itself is None
    if show is None:
        logger.warning("parse_show received a None object for 'show'. Returning defaults.")
        return None, []

    # Safely get the publisher and show ID
    publisher = show.get('publisher', 'Unknown Publisher')
    show_id = show.get('id')

    # If the show object is malformed, log and return defaults
    if show_id is None:
        logger.warning(f"Malformed show data received: {show}. Missing 'id'.")
        return None, []

    episodes = []
    # Check if the 'episodes' key exists and is a valid dictionary
    if 'episodes' in show and 'items' in show['episodes']:
        for _, episode in enumerate(show['episodes']['items']):
            episodes.append(UserEpisode(
                episode.get('name'),
                publisher,
                show.get('name'),
                episode.get('uri')
            ))
    else:
        # If 'episodes' is not in the show data, make an API call to get them
        logger.info(f"Episodes not found in show data for {show.get('name')}. Fetching separately.")
        _, episodes = get_show(show_id)  # get_show must return (show, episodes)

    # Return the parsed show and its episodes
    return (UserShow(show.get('name'), publisher, len(episodes), show.get('uri')), episodes)
 
def refresh_data():
    DATASTORE.clear()
    logger.info("Starting saved tracks refresh...")
    # --- Fetch Saved Tracks ---
    try:
        results = sp.current_user_saved_tracks(limit=pageSize, offset=0)
        while results and results.get('next'):
            offset = results.get('offset', 0)
            for idx, item in enumerate(results['items']):
                track = item.get('track')
                if track:
                    DATASTORE.setSavedTrack(idx + offset, UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
            results = sp.next(results)

        # Process the final page of results
        if results:
            offset = results.get('offset', 0)
            for idx, item in enumerate(results['items']):
                track = item.get('track')
                if track:
                    DATASTORE.setSavedTrack(idx + offset, UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching saved tracks: {e}", exc_info=True)
    
    logger.info("Spotify tracks fetched")

    # --- Fetch Followed Artists ---
    try:
        offset = 0
        results = sp.current_user_followed_artists(limit=pageSize)
        while results and results.get('artists', {}).get('next'):
            for idx, item in enumerate(results['artists']['items']):
                DATASTORE.setArtist(idx + offset, UserArtist(item['name'], item['uri']))
            results = sp.next(results['artists'])
            offset = offset + pageSize
        
        if results and 'artists' in results:
            for idx, item in enumerate(results['artists']['items']):
                DATASTORE.setArtist(idx + offset, UserArtist(item['name'], item['uri']))
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching followed artists: {e}", exc_info=True)

    logger.info(f"Spotify artists fetched: {DATASTORE.getArtistCount()}")

    # --- Fetch Playlists ---
    try:
        results = sp.current_user_playlists(limit=pageSize)
        totalindex = 0
        while results and results.get('next'):
            offset = results.get('offset', 0)
            for idx, item in enumerate(results['items']):
                tracks = get_playlist_tracks(item['id'])
                DATASTORE.setPlaylist(UserPlaylist(item['name'], totalindex, item['uri'], len(tracks)), tracks, index=idx + offset)
                totalindex += 1
            results = sp.next(results)

        if results:
            offset = results.get('offset', 0)
            for idx, item in enumerate(results['items']):
                tracks = get_playlist_tracks(item['id'])
                DATASTORE.setPlaylist(UserPlaylist(item['name'], totalindex, item['uri'], len(tracks)), tracks, index=idx + offset)
                totalindex += 1
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching user playlists: {e}", exc_info=True)

    logger.info(f"Spotify playlists fetched: {DATASTORE.getPlaylistCount()}")

    # --- Fetch Saved Albums ---
    try:
        results = sp.current_user_saved_albums(limit=pageSize)
        while results and results.get('next'):
            offset = results.get('offset', 0)
            for idx, item in enumerate(results['items']):
                album, tracks = parse_album(item['album'])
                DATASTORE.setAlbum(album, tracks, index=idx + offset)
            results = sp.next(results)

        if results:
            offset = results.get('offset', 0)
            for idx, item in enumerate(results['items']):
                album, tracks = parse_album(item['album'])
                DATASTORE.setAlbum(album, tracks, index=idx + offset)
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching saved albums: {e}", exc_info=True)

    logger.info("Refreshed user albums")

    # --- Fetch New Releases ---
    try:
        results = sp.new_releases(limit=pageSize)
        if results and results.get('albums', {}).get('items'):
            for idx, item in enumerate(results['albums']['items']):
                album, tracks = parse_album(item)
                DATASTORE.setNewRelease(album, tracks, index=idx)
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching new releases: {e}", exc_info=True)

    logger.info("Refreshed new releases")

    # --- Fetch Saved Shows ---
    try:
        results = sp.current_user_saved_shows(limit=pageSize)
        if results and results.get('items'):
            # The original code's loop was a bit complex; this is a simplified version.
            for idx, item in enumerate(results['items']):
                show, episodes = parse_show(item.get('show'))
                if show and episodes:
                    DATASTORE.setShow(show, episodes, index=idx)
    except spotipy.exceptions.SpotifyException as e:
        logger.error(f"Error fetching saved shows: {e}", exc_info=True)

    logger.info("Spotify Shows fetched")

    refresh_devices()
    logger.info("Refreshed devices")   
#def refresh_data():
#    DATASTORE.clear()
#    results = sp.current_user_saved_tracks(limit=pageSize, offset=0)
#    while(results['next']):
#        offset = results['offset']
#        for idx, item in enumerate(results['items']):
#            track = item['track']
#            DATASTORE.setSavedTrack(idx + offset, UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))
#        results = sp.next(results)

#    offset = results['offset']
#    for idx, item in enumerate(results['items']):
#        track = item['track']
#        DATASTORE.setSavedTrack(idx + offset, UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))

#    logger.info("Spotify tracks fetched")

#    offset = 0
#    results = sp.current_user_followed_artists(limit=pageSize)
#    while(results['artists']['next']):
#        for idx, item in enumerate(results['artists']['items']):
#            DATASTORE.setArtist(idx + offset, UserArtist(item['name'], item['uri']))
#        results = sp.next(results['artists'])
#        offset = offset + pageSize

#    for idx, item in enumerate(results['artists']['items']):
#        DATASTORE.setArtist(idx + offset, UserArtist(item['name'], item['uri']))

#    logger.info("Spotify artists fetched: " + str(DATASTORE.getArtistCount()))

#    results = sp.current_user_playlists(limit=pageSize)
#    totalindex = 0 # variable to preserve playlist sort index when calling offset loop down below
#    while(results['next']):
#        offset = results['offset']
#        for idx, item in enumerate(results['items']):
#            tracks = get_playlist_tracks(item['id'])
#            DATASTORE.setPlaylist(UserPlaylist(item['name'], totalindex, item['uri'], len(tracks)), tracks, index=idx + offset)
#            totalindex = totalindex + 1
#        results = sp.next(results)

#    offset = results['offset']
#    for idx, item in enumerate(results['items']):
#        tracks = get_playlist_tracks(item['id'])
#        DATASTORE.setPlaylist(UserPlaylist(item['name'], totalindex, item['uri'], len(tracks)), tracks, index=idx + offset)
#        totalindex = totalindex + 1

#    logger.info("Spotify playlists fetched: " + str(DATASTORE.getPlaylistCount()))

#    results = sp.current_user_saved_albums(limit=pageSize)
#    while(results['next']):
#        offset = results['offset']
#        for idx, item in enumerate(results['items']):
#            album, tracks = parse_album(item['album'])
#            DATASTORE.setAlbum(album, tracks, index=idx + offset)
#        results = sp.next(results)

#    offset = results['offset']
#    for idx, item in enumerate(results['items']):
#        album, tracks = parse_album(item['album'])
#        DATASTORE.setAlbum(album, tracks, index=idx + offset)

#    logger.info("Refreshed user albums")

#    results = sp.new_releases(limit=pageSize)
#    for idx, item in enumerate(results['albums']['items']):
#        album, tracks = parse_album(item)
#        DATASTORE.setNewRelease(album, tracks, index=idx)

#    logger.info("Refreshed new releases")

#    results = sp.current_user_saved_shows(limit=pageSize)
#    if(len(results['items']) > 0):
#        offset = results['offset']
#        for idx, item in enumerate(results['items']):
#            show, episodes = parse_show(item['show'])
#            DATASTORE.setShow(show, episodes, index=idx)

#    logger.info("Spotify Shows fetched")

#    refresh_devices()
#    logger.info("Refreshed devices")

def play_artist(artist_uri, device_id = None):
    if (not device_id):
        devices = DATASTORE.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("error! no devices")
            return
        device_id = devices[0].id
    response = sp.start_playback(device_id=device_id, context_uri=artist_uri)
    refresh_now_playing()
    logger.info(response)

def play_track(track_uri, device_id = None):
    if (not device_id):
        devices = DATASTORE.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("error! no devices")
            return
        device_id = devices[0].id
    sp.start_playback(device_id=device_id, uris=[track_uri])

def play_episode(episode_uri, device_id = None):
    if(not device_id):
        devices = DATASTORE.getAllSavedDevices()
        if(len(devices) == 0):
            logger.error("error! no devices")
            return
        device_id = devices[0].id
    sp.start_playback(device_id=device_id, uris=[episode_uri])

def play_from_playlist(playist_uri, track_uri, device_id = None):
    logger.info("playing ", playist_uri, track_uri)
    if (not device_id):
        devices = DATASTORE.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("error! no devices")
            return
        device_id = devices[0].id
    sp.start_playback(device_id=device_id, context_uri=playist_uri, offset={"uri": track_uri})
    refresh_now_playing()

def play_from_show(show_uri, episode_uri, device_id = None):
    logger.info("playing ", show_uri, episode_uri)
    if(not device_id):
        devices = DATASTORE.getAllSavedDevices()
        if (len(devices) == 0):
            logger.error("error! no devices")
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
        'context_name': artist, # Default to artist's name
        'track_index': -1,
        'timestamp': time.time()
    }

    if not context:
        return now_playing

    context_type = context.get('type')
    if context_type == 'playlist':
        uri = context.get('uri')
        if uri:
            playlist = DATASTORE.getPlaylistUri(uri)
            tracks = DATASTORE.getPlaylistTracks(uri)
            if not playlist:
                # Call the updated get_playlist() that handles exceptions
                playlist, tracks = get_playlist(uri.split(":")[-1])
                if playlist:
                    DATASTORE.setPlaylist(playlist, tracks)
                else:
                    logger.warning(f"Playlist with URI {uri} could not be fetched or stored.")
            
            # Check if playlist is valid before accessing attributes
            if playlist:
                now_playing['context_name'] = playlist.name
                if tracks:
                    try:
                        now_playing['track_index'] = next(x for x, val in enumerate(tracks) 
                                                          if val.uri == track_uri) + 1
                        now_playing['track_total'] = len(tracks)
                    except StopIteration:
                        logger.warning(f"Track {track_uri} not found in playlist {uri}.")

    elif context_type == 'album':
        uri = context.get('uri')
        if uri:
            album = DATASTORE.getAlbumUri(uri)
            tracks = DATASTORE.getPlaylistTracks(uri)
            if not album:
                album, tracks = get_album(uri.split(":")[-1])
                if album:
                    DATASTORE.setAlbum(album, tracks)
                else:
                    logger.warning(f"Album with URI {uri} could not be fetched or stored.")

            # Check if album is valid before accessing attributes
            if album:
                now_playing['context_name'] = album.name
                if tracks:
                    try:
                        now_playing['track_index'] = next(x for x, val in enumerate(tracks) 
                                                          if val.uri == track_uri) + 1
                        now_playing['track_total'] = len(tracks)
                    except StopIteration:
                        logger.warning(f"Track {track_uri} not found in album {uri}.")

    return now_playing

#def get_now_playing_track(response = None):
#    if(not response or not response['item']):
#        return None

#    context = response['context']
#    track = response['item']
#    track_uri = track['uri']
#    artist = track['artists'][0]['name']
#    now_playing = {
#        'name': track['name'],
#        'track_uri': track_uri,
#        'artist': artist,
#        'album': track['album']['name'],
#        'duration': track['duration_ms'],
#        'is_playing': response['is_playing'],
#        'progress': response['progress_ms'],
#        'context_name': artist,
#        'track_index': -1,
#        'timestamp': time.time()
#    }
#    if not context:
#        return now_playing
#    if (context['type'] == 'playlist'):
#        uri = context['uri']
#        playlist = DATASTORE.getPlaylistUri(uri)
#        tracks = DATASTORE.getPlaylistTracks(uri)
#        if (not playlist):
#            playlist, tracks = get_playlist(uri.split(":")[-1])
#            DATASTORE.setPlaylist(playlist, tracks)
#        now_playing['track_index'] = next(x for x, val in enumerate(tracks) 
#                                  if val.uri == track_uri) + 1
#        now_playing['track_total'] = len(tracks)
#        now_playing['context_name'] = playlist.name
#    elif (context['type'] == 'album'):
#        uri = context['uri']
#        album = DATASTORE.getAlbumUri(uri)
#        tracks = DATASTORE.getPlaylistTracks(uri)
#        if (not album):
#            album, tracks = get_album(uri.split(":")[-1])
#            DATASTORE.setAlbum(album, tracks)
#        now_playing['track_index'] = next(x for x, val in enumerate(tracks) 
#                                  if val.uri == track_uri) + 1
#        now_playing['track_total'] = len(tracks)
#        now_playing['context_name'] = album.name
#    return now_playing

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
