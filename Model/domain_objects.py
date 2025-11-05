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
    __slots__ = ['title', 'artist', 'album', 'uri', 'is_playing', 'progress_ms', 'duration_ms']
    
    def __init__(self, title, artist, album, uri, is_playing=False, progress_ms=0, duration_ms=0):
        self.title = title
        self.artist = artist
        self.album = album
        self.uri = uri
        self.is_playing = is_playing
        self.progress_ms = progress_ms
        self.duration_ms = duration_ms

    def __str__(self):
        return f"{self.artist} - {self.title}"