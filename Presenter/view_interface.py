import abc
from typing import Any, Dict
from pydantic import BaseModel
from typing import Optional, Union
from Model.domain_objects import GetPlaybackState,Artists, SavedAlbums, ShowEpisodes

class ISpotifyView(abc.ABC):
    """Abstract Base Class (Interface) for the Spotify View."""

    @abc.abstractmethod
    def display_playback_state(self, playback_info: GetPlaybackState):
        """
        Presents the retrieved playback state data in the UI using the Pydantic model.
        """
        pass

class IArtists(abc.ABC):    
    @abc.abstractmethod
    def fetch_user_artists(self, artists_info: Artists):
        """
        Presents the retrieved artists data in the UI using the Pydantic model.
        """
        pass
 
class IAlbums(abc.ABC):    
    @abc.abstractmethod
    def fetch_user_albums(self, albums_info: SavedAlbums):
        """
        Presents the retrieved albums data in the UI using the Pydantic model.
        """
        pass
 
class IPlaylist(abc.ABC):    
    @abc.abstractmethod
    def fetch_user_playlist(self, albums_info: SavedAlbums):
        """
        Presents the retrieved playlists data in the UI using the Pydantic model.
        """
        pass

class IShows(abc.ABC):    
    @abc.abstractmethod
    def fetch_user_shows(self, albums_info: ShowEpisodes):
        """
        Presents the retrieved shows data in the UI using the Pydantic model.
        """
        pass