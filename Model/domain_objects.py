from Constants.constants import NOW_PLAYING_RENDER

class UserDevice():
    __slots__ = ['id', 'is_active', 'is_private_session','is_restricted','name','type','volume_percent','supports_volume']
    def __init__(self, id, is_active, is_private_session,is_restricted,name,type,volume_percent,supports_volume):
        self.id = id
        self.is_active = is_active
        self.is_private_session = is_private_session
        self.is_restricted = is_restricted
        self.name = name
        self.type = type
        self.volume_percent = volume_percent
        self.supports_volume = supports_volume
        self.supports_volume = supports_volume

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

class CurrentUserPlaylist(): 
    __slots__ = ['id', 'name', 'owner', 'public', 'collaborative', 'tracks', 'images']
    def __init__(self, id, name, owner, public,collaborative,tracks,images):
        self.id = id
        self.name = name
        self.owner = owner
        self.public = public
        self.collaborative = collaborative
        self.tracks = tracks
        self.images = images
    def __str__(self):
        return self.name

class SearchResults():
    __slots__ = ['tracks', 'artists', 'albums', 'album_track_map']
    def __init__(self, tracks, artists, albums, album_track_map):
        self.tracks = tracks
        self.artists = artists
        self.albums = albums
        self.album_track_map = album_track_map

class NowPlayingInfo():
    # Use __slots__ for memory efficiency if you have many instances
    __slots__ = ['currently_playing_type','title', 'name', 'track_uri', 'artist', 'album', 
                 'duration', 'is_playing', 'progress', 'context_name', 'track_index', 
                 'timestamp', 'total_episodes', 'error_message']

    # Set default values to None in the definition:
    def __init__(self, title=None, name=None, track_uri=None, artist=None, album=None, 
                 duration=None, is_playing=None, progress=None, context_name=None, 
                 track_index=None, timestamp=None, total_episodes=None, error_message=None):
        self.currently_playing_type = None
        self.title = title
        self.name = name
        self.album = album
        if track_uri is None:
            self.track_uri = [] # Default to an empty list
        else:
            # Ensure the input is treated as a list of strings if provided
            self.track_uri = track_uri if isinstance(track_uri, list) else [track_uri]
        self.artist = artist
        self.duration = duration
        self.is_playing = is_playing
        self.progress = progress
        self.context_name = context_name
        self.track_index = track_index
        self.timestamp = timestamp
        self.total_episodes =total_episodes
        self.error_message = error_message  
        
        @classmethod
        def clear_info(cls):
            cls.track_name = None
            cls.artist_name = None
            cls.currently_playing_type = None
            cls.error_message = None
            
        @classmethod
        def set_error(cls, message):
            cls.clear_info() # Clear normal info
            cls.error_message = message
        
class UserPlaylist(): 
    __slots__ = ['name', 'idx', 'uri', 'track_count']
    def __init__(self, name, idx, uri, track_count):
        self.name = name
        self.idx = idx
        self.uri = uri
        self.track_count = track_count

    def __str__(self):
        return self.name

class NowPlayingPage():
    def __init__(self, previous_page, header, command):
        self.has_sub_page = False
        self.previous_page = previous_page
        self.command = command
        self.header = header
        self.live_render = NowPlayingRendering()
        self.is_title = False

    def play_previous(self):
        SpotifyService.spotify_manager.play_previous()
        self.live_render.refresh()

    def play_next(self):
        SpotifyService.spotify_manager.play_next()
        self.live_render.refresh()

    def toggle_play(self):
        SpotifyService.spotify_manager.toggle_play()
        self.live_render.refresh()

    def nav_prev(self):
        SpotifyService.spotify_manager.run_async(lambda: self.play_previous()) 

    def nav_next(self):
        SpotifyService.spotify_manager.run_async(lambda: self.play_next()) 

    def nav_play(self):
        SpotifyService.spotify_manager.run_async(lambda: self.toggle_play()) 

    def nav_up(self):
        pass

    def nav_down(self):
        pass

    def nav_select(self):
        return self

    def nav_back(self):
        return self.previous_page

    def render(self):
        if (not self.command.has_run):
            self.command.run()
        return self.live_render

class Rendering():
    def __init__(self, type):
        self.type = type

    def unsubscribe(self):
        pass

class NowPlayingRendering(Rendering):
    def __init__(self):
        super().__init__(NOW_PLAYING_RENDER)
        self.callback = None
        self.after_id = None

    def subscribe(self, app, callback):
        if callback == self.callback:
            return
        new_callback = self.callback is None
        self.callback = callback
        self.app = app
        if new_callback:
            self.refresh()

    def refresh(self):
        if not self.callback:
            return
        if self.after_id:
            self.app.after_cancel(self.after_id)
        self.callback(SpotifyService.spotify_manager.DATASTORE.now_playing)
        self.after_id = self.app.after(500, lambda: self.refresh())

    def unsubscribe(self):
        super().unsubscribe()
        self.callback = None
        self.app = None

class NowPlayingCommand():
    def __init__(self, runnable = lambda:()):
        self.has_run = False
        self.runnable = runnable
    
    def run(self):
        self.has_run = True
        self.runnable()
        
